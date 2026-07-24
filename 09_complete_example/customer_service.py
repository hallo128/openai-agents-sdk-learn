"""
第8步：完整实战 — 多 Agent 智能客服系统（成本优化版）

系统架构（3 个 Agent）：
  用户输入 → 护栏（关键词预过滤 → LLM 兜底）→ Triage（动态指令+FAQ 自处理）
  → 复杂问题交接给 Order/Refund 专家 → 专家调工具 → 返回结果

成本优化：
  - 护栏加关键词预过滤，90%+ 不相关输入无需调 LLM
  - FAQ 合并到 Triage，不再需要独立 FAQ Agent

运行方式：
    python 09_complete_example/customer_service.py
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
    input_guardrail, GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    output_guardrail, OutputGuardrailTripwireTriggered,
    SQLiteSession, RunContextWrapper, trace,
    ModelBehaviorError,  # 模型行为异常（如调了不存在的工具）
)


# ==================== 数据模型 ====================

@dataclass
class UserContext:
    """配合 6.3 节「动态指令」使用：运行时传入用户信息，Agent 据此生成不同的系统提示词"""
    user_id: str    # 用户唯一标识
    name: str       # 用户称呼
    is_vip: bool    # 是否 VIP（决定 Triage 用什么语气）


class RelevanceCheck(BaseModel):
    """配合第 10 节「输入护栏」使用：护栏检查 Agent 返回的 JSON 格式"""
    is_relevant: bool   # True=与客服业务相关，False=无关
    reasoning: str      # 判断理由


# ==================== 工具定义（第 8 节：Tools）====================
# 这些是专家的"工具箱"，LLM 自动决定何时调用哪个

@function_tool
def lookup_order(order_id: str) -> str:
    """查询订单状态。LLM 看到这个 docstring，知道这个工具是干什么的。
    Args:
        order_id: 订单编号
    """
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


# ==================== 护栏定义（第 10 节：Guardrails）===================
# 成本优化：先关键词快速过滤（90%+ 的不相关输入都能命中），
# 关键词没命中才调 LLM 判断。这样护栏的 token 消耗降低 ~90%。

# 关键词黑名单：命中直接拦截，不需要调 LLM
GUARDRAIL_KEYWORDS = [
    "天气", "股票", "游戏", "吃饭", "电影",
    "新闻", "体育", "旅游", "星座", "算命",
]

# LLM 检查 Agent（仅在关键词没命中时调用）
relevance_checker = Agent(
    name="RelevanceCheck",
    instructions="""判断用户输入是否与客服相关（订单、退款、配送、产品等）。
严格按以下 JSON 格式返回（只返回 JSON，不要其他内容）：
{"is_relevant": true或false, "reasoning": "判断理由"}""",
    model="deepseek-v4-flash",
)

@input_guardrail
async def check_relevance(ctx, agent, input) -> GuardrailFunctionOutput:
    """输入护栏：先关键词过滤 → 命中直接拦截（省 LLM 调用）
                  → 未命中才调 LLM 判断"""
    # 第1步：关键词快速过滤（免费，毫秒级）
    for keyword in GUARDRAIL_KEYWORDS:
        if keyword in input:
            return GuardrailFunctionOutput(
                output_info={"reasoning": f"关键词过滤: {keyword}"},
                tripwire_triggered=True,
            )

    # 第2步：关键词没命中，调 LLM 判断（只在约 5%~10% 的情况发生）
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


# ==================== 输出护栏：检测 emoji（示例）====================
# 输出护栏可以检测输出内容。这里用 tripwire_triggered=False，
# 只记录不拦截，实际过滤在 simulate_conversation 中用正则做。

@output_guardrail
async def detect_emoji(ctx, agent, output) -> GuardrailFunctionOutput:
    """检测输出是否包含 emoji（仅记录，实际过滤见 simulate_conversation）"""
    import re
    has_emoji = bool(re.search(r"[\U0001F300-\U0001F9FF\U0001FA00-\U0001FAFF]", str(output)))
    return GuardrailFunctionOutput(
        output_info={"has_emoji": has_emoji},
        tripwire_triggered=False,  # 不拦截，只记录
    )


# ==================== Agent 定义（第 6 节 + 第 9 节：Handoffs）===================
# 成本优化：去掉独立的 FAQ 专家 Agent。把 get_faq 工具直接挂给 Triage，
# Triage 自己就能回答 FAQ（关键词匹配），不需要转给另一个 LLM 再处理一遍。

def create_agents():
    """单 Agent：Triage 持有全部工具，通过指令做内部路由"""

    triage_agent = Agent[UserContext](
        name="智能客服",
        instructions=lambda ctx, agent: (
            f"当前用户: {ctx.context.name}{'（VIP）' if ctx.context.is_vip else ''}。\n"
            "你的工具: lookup_order, get_logistics, process_refund, get_faq。\n"
            "必须: 订单/物流 → 调 lookup_order 或 get_logistics。\n"
            "必须: 退款/退货 → 调 process_refund。\n"
            "必须: FAQ(退货/配送/支付/VIP) → 调 get_faq。\n"
            "禁止: 说'无法查询''系统不支持''转接专员''联系人工'。\n"
            + ("语气: 恭敬、致谢。称呼'尊敬的xx'。" if ctx.context.is_vip
               else "语气: 友好、简洁。")
        ),
        tools=[lookup_order, get_logistics, process_refund, get_faq],
        input_guardrails=[check_relevance],   # 效果查看【场景4】
        output_guardrails=[detect_emoji],
        model="deepseek-v4-flash",
    )

    return triage_agent


# ==================== 运行入口 ====================

def simulate_conversation(agent, session, user_ctx, messages):
    """模拟多轮对话。输出前过滤 emoji 和特殊 Unicode 装饰符号。"""
    emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2702-\u27B0\uFE0F]")

    for msg in messages:
        print(f"\n[User] {user_ctx.name}: {msg}")
        try:
            result = Runner.run_sync(
                agent, msg,
                context=user_ctx,
                session=session,
            )
            # 输出前过滤 emoji
            clean = emoji_re.sub("", str(result.final_output))
            print(f"[客服] {clean}")
        except InputGuardrailTripwireTriggered:
            print("[系统] 输入不相关，已拦截")
        except ModelBehaviorError as e:
            print(f"[系统] 模型行为异常: {e}")


def main():
    print("\n" + "=" * 60)
    print(">> 完整实战：多 Agent 智能客服系统")
    print("=" * 60)

    triage_agent = create_agents()

    # ===== 场景1：普通用户查订单 → Triage → Order 专家 =====
    print("\n" + "=" * 60)
    print("【场景1】普通用户查询订单 → All in One（单 Agent）")
    print("=" * 60)
    with trace("场景1-普通用户"):
        simulate_conversation(
            triage_agent,
            SQLiteSession("chat_u001"),
            UserContext(user_id="u001", name="小明", is_vip=False),
            ["你好，我想查一下订单", "订单号是ORD001", "帮我看看物流到哪了"],
        )

    # ===== 场景2：VIP 用户退款 → Triage（VIP问候）→ Refund 专家 =====
    print("\n" + "=" * 60)
    print("【场景2】VIP 动态指令")
    print("=" * 60)
    with trace("场景2-VIP退款"):
        simulate_conversation(
            triage_agent,
            SQLiteSession("chat_u002"),
            UserContext(user_id="u002", name="王总", is_vip=True),
            ["我要退款", "订单ORD002，收到的东西有问题"],
        )

    # ===== 场景3：FAQ 咨询 → Triage 直接用 get_faq 工具回答，不转专家 =====
    print("\n" + "=" * 60)
    print("【场景3】常见问题咨询")
    print("=" * 60)
    with trace("场景3-FAQ"):
        simulate_conversation(
            triage_agent,
            SQLiteSession("chat_u003"),
            UserContext(user_id="u003", name="小红", is_vip=False),
            ["你们的退货政策是什么？", "VIP有什么特权吗？"],
        )

    # ===== 场景4：不相关问题 → 护栏拦截，Agent 不被调用 =====
    print("\n" + "=" * 60)
    print("【场景4】不相关问题 → 输入护栏拦截")
    print("=" * 60)
    with trace("场景4-护栏触发"):
        simulate_conversation(
            triage_agent,
            SQLiteSession("chat_u004"),
            UserContext(user_id="u004", name="路人", is_vip=False),
            ["今天天气怎么样？"],
        )

    # ===== 总结 =====
    print("\n\n" + "=" * 60)
    print("[OK] 完整实战演示完成！")
    print("=" * 60)
    print("""
  本示例涵盖的全部概念：

  Agent             — 单 Agent（Triage 持有全部 4 个工具）
  Tools             — lookup_order, get_logistics, process_refund, get_faq
  Guardrails        — @input_guardrail 关键词预过滤 + LLM 兜底
                     — @output_guardrail 检测 emoji + 正则过滤
  Sessions          — SQLiteSession 保持多轮对话记忆
  Tracing           — with trace(...) 包裹执行过程

  成本优化:
  - 护栏加关键词预过滤 → 护栏 LLM 调用减少 ~90%
  - 单 Agent 架构 → 无 Handoff LLM 开销
  - 全部用 deepseek-v4-flash，成本最低

  系统流程：
    用户输入 → 护栏（关键词→LLM）→ Triage（FAQ 自处理 / 转专家）
    → 专家调工具 → 返回结果。每个用户独立 Session。
""")

    # 清理每次测试产生的临时数据库文件
    for db_file in ["chat_u001.db", "chat_u002.db", "chat_u003.db", "chat_u004.db"]:
        if os.path.exists(db_file):
            os.remove(db_file)
    print("（已清理测试数据库文件）")


if __name__ == "__main__":
    main()
