"""
Multi-Agent Handoff 演示版

基于 customer_service.py 改造为 multi-agent 架构（概念演示，不稳定）：
  Triage 做路由 + FAQ，Order 做订单/物流，Refund 做退款

MiniMax 支持：设置环境变量 MINIMAX_API_KEY + MINIMAX_GROUP_ID 后，
Triage 路由自动切换为 MiniMax 模型（abab6.5s-chat）。

生产环境请用 customer_service.py（单 Agent 版），更稳定。

运行方式：
    python 09_complete_example/customer_service_multi_agent.py
"""

import os
import sys
import re
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from pydantic import BaseModel
from agents import (
    Agent, Runner, function_tool,
    # 输入安全护栏
    input_guardrail, GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    # 输出安全护栏
    output_guardrail, OutputGuardrailTripwireTriggered,
    # 记忆
    SQLiteSession, 
    RunContextWrapper, trace,
    ModelBehaviorError,
)


# ==================== 数据模型 ====================

@dataclass
class UserContext:
    '''用户信息'''
    user_id: str
    name: str
    is_vip: bool


class RelevanceCheck(BaseModel):
    '''输入是否相关的校验数据'''
    is_relevant: bool
    reasoning: str


# ==================== 工具定义 ====================

@function_tool
def lookup_order(order_id: str) -> str:
    """查询订单状态。Args: order_id: 订单编号"""
    orders = {
        "ORD001": {"status": "已发货", "tracking": "SF123456", "eta": "明天"},
        "ORD002": {"status": "待发货", "tracking": None, "eta": "3天后"},
        "ORD003": {"status": "已签收", "tracking": "YT789012", "eta": None},
        "ORD004": {"status": "退款中", "tracking": None, "eta": None},
    }
    order = orders.get(order_id)
    if not order:
        return f"未找到订单 {order_id}"
    result = f"订单 {order_id}：{order['status']}"
    if order['tracking']:
        result += f"，快递单号 {order['tracking']}"
    if order['eta']:
        result += f"，预计 {order['eta']} 到达"
    return result


@function_tool
def get_logistics(tracking_number: str) -> str:
    """查询物流信息。Args: tracking_number: 快递单号"""
    logistics = {
        "SF123456": [
            "2024-01-15 10:00 已揽收",
            "2024-01-15 18:00 运输中",
            "2024-01-16 08:00 派送中",
        ],
        "YT789012": [
            "2024-01-10 09:00 已揽收",
            "2024-01-12 14:00 已签收",
        ],
    }
    records = logistics.get(tracking_number)
    if not records:
        return f"未找到单号 {tracking_number} 的物流信息"
    return "物流记录：\n" + "\n".join(records)


@function_tool
def process_refund(order_id: str, reason: str) -> str:
    """提交退款申请。Args: order_id: 订单编号, reason: 退款原因"""
    return f"退款申请已提交\n订单：{order_id}\n原因：{reason}\n预计3个工作日处理"


@function_tool
def get_faq(question: str) -> str:
    """查询常见问题。Args: question: 用户问题"""
    faqs = {
        "退货": "7天无理由退货，请在订单页面申请。退款3-5个工作日到账。",
        "配送": "标准配送3-5天，加急1-2天。VIP用户享免费加急。",
        "支付": "支持支付宝、微信、银行卡、花呗。",
        "发票": "订单完成后可在个人中心申请电子发票。",
        "VIP": "VIP用户享专属客服、免费加急、生日礼包等特权。",
    }
    for key, answer in faqs.items():
        if key in question:
            return answer
    return "暂未找到相关答案，建议转人工客服。"


# ==================== 护栏定义 ====================

GUARDRAIL_KEYWORDS = [
    "天气", "股票", "游戏", "吃饭", "电影",
    "新闻", "体育", "旅游", "星座", "算命",
]

relevance_checker = Agent(
    name="RelevanceCheck",
    instructions="""判断用户输入是否与客服相关（订单、退款、配送、产品等）。
严格按以下 JSON 格式返回（只返回 JSON，不要其他内容）：
{"is_relevant": true或false, "reasoning": "判断理由"}""",
    model="deepseek-v4-flash",
)


@input_guardrail
async def check_relevance(ctx, agent, input) -> GuardrailFunctionOutput:
    # 1.先用关键词过滤
    for keyword in GUARDRAIL_KEYWORDS:
        if keyword in input:
            return GuardrailFunctionOutput(
                output_info={"reasoning": f"关键词过滤: {keyword}"},
                tripwire_triggered=True,
            )
    # 2. 关键词没命中才调 LLM
    result = await Runner.run(relevance_checker, input)
    try:
        check = RelevanceCheck.model_validate_json(result.final_output)
    except Exception:
        return GuardrailFunctionOutput(
            output_info={"error": "parse failed"},
            tripwire_triggered=False,
        )
    return GuardrailFunctionOutput(
        output_info=check,
        tripwire_triggered=not check.is_relevant,
    )


# ==================== 输出护栏 ====================

@output_guardrail
async def detect_emoji(ctx, agent, output) -> GuardrailFunctionOutput:
    import re as _re
    has_emoji = bool(_re.search(r"[\U0001F300-\U0001F9FF\U0001FA00-\U0001FAFF]", str(output)))
    return GuardrailFunctionOutput(
        output_info={"has_emoji": has_emoji},
        tripwire_triggered=False,
    )


# ==================== Multi-Agent 定义 ====================

def create_agents():
    """Multi-Agent: Triage(路由+FAQ) -> Order(订单) / Refund(退款)"""

    order_agent = Agent[UserContext](
        name="Order",
        instructions=lambda ctx, agent: (
            "你的工具: lookup_order, get_logistics。\n"
            "必须: 用户提到订单号 -> 立刻调 lookup_order。用户要看物流 -> 立刻调 get_logistics。\n"
            "禁止: 说'无法查询''系统不支持''联系人工'。禁止自己编造信息。\n"
            + ("语气: 尊敬、客气。" if ctx.context.is_vip else "语气: 友好、简洁。")
        ),
        tools=[lookup_order, get_logistics],
        handoff_description="查询订单状态和物流信息",
        output_guardrails=[detect_emoji],
        model="deepseek-v4-flash",
    )

    refund_agent = Agent[UserContext](
        name="Refund",
        instructions=lambda ctx, agent: (
            "你的工具: process_refund。\n"
            "必须: 用户给了订单号和退款原因 -> 立刻调 process_refund。\n"
            "禁止: 说'无法处理''系统不支持'。禁止不调工具就回复'已提交'。\n"
            + ("语气: 恭敬、致歉。" if ctx.context.is_vip else "语气: 专业、简洁。")
        ),
        tools=[process_refund],
        handoff_description="处理退款申请",
        output_guardrails=[detect_emoji],
        model="deepseek-v4-flash",
    )

    triage_agent = Agent[UserContext](
        name="Triage",
        instructions=lambda ctx, agent: (
            f"当前用户: {ctx.context.name}{'（VIP）' if ctx.context.is_vip else ''}。\n"
            "你只有 get_faq。你没有 lookup_order/get_logistics/process_refund。\n"
            "必须: FAQ(退货/配送/支付/VIP) -> 用 get_faq。\n"
            "必须: 订单/物流 -> handoff to Order，不允许自己回复。\n"
            "必须: 退款/退货 -> handoff to Refund，不允许自己回复。\n"
            "禁止: 自己编造回复。禁止调你没有的工具。"
        ),
        tools=[get_faq],
        handoffs=[order_agent, refund_agent],
        input_guardrails=[check_relevance],
        output_guardrails=[detect_emoji],
        model="deepseek-v4-flash",
    )

    return triage_agent


# ==================== 运行入口 ====================

def simulate_conversation(agent, session, user_ctx, messages):
    emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2702-\u27B0\uFE0F]")
    for msg in messages:
        print(f"\n[User] {user_ctx.name}: {msg}")
        try:
            result = Runner.run_sync(agent, msg, context=user_ctx, session=session)
            clean = emoji_re.sub("", str(result.final_output))
            print(f"[客服] {clean}")
        except InputGuardrailTripwireTriggered:
            print("[系统] 输入不相关，已拦截")
        except ModelBehaviorError as e:
            print(f"[系统] 模型行为异常: {e}")


def main():
    print("\n" + "=" * 60)
    print(">> Multi-Agent Handoff 演示")
    print("=" * 60)

    triage_agent = create_agents()

    print("\n" + "=" * 60)
    print("【场景1】普通用户查询订单 -> Triage handoff Order")
    print("=" * 60)
    with trace("场景1"):
        simulate_conversation(triage_agent, SQLiteSession("u1"),
            UserContext("u001", "小明", False),
            ["你好，我想查一下订单", "订单号是ORD001", "帮我看看物流到哪了"])

    print("\n" + "=" * 60)
    print("【场景2】VIP用户退款 -> Triage handoff Refund")
    print("=" * 60)
    with trace("场景2"):
        simulate_conversation(triage_agent, SQLiteSession("u2"),
            UserContext("u002", "王总", True),
            ["我要退款", "订单ORD002，收到的东西有问题"])

    print("\n" + "=" * 60)
    print("【场景3】FAQ咨询 -> Triage直接处理")
    print("=" * 60)
    with trace("场景3"):
        simulate_conversation(triage_agent, SQLiteSession("u3"),
            UserContext("u003", "小红", False),
            ["你们的退货政策是什么？", "VIP有什么特权吗？"])

    print("\n" + "=" * 60)
    print("【场景4】不相关问题 -> 护栏拦截")
    print("=" * 60)
    with trace("场景4"):
        simulate_conversation(triage_agent, SQLiteSession("u4"),
            UserContext("u004", "路人", False),
            ["今天天气怎么样？"])

    print("\n" + "=" * 60)
    print("[OK] 演示完成")
    print("=" * 60)
    print("\n生产环境请用: python 09_complete_example/customer_service.py")
    for db_file in ["u1.db", "u2.db", "u3.db", "u4.db"]:
        if os.path.exists(db_file):
            os.remove(db_file)


if __name__ == "__main__":
    main()
