"""
第5步：Agent 交接 (Handoffs)

学习如何让多个 Agent 协作，通过交接（Handoff）将任务转给专家。
这是构建多 Agent 系统的核心机制。

运行方式：
    python handoff_demo.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # 导入 DeepSeek 配置

from agents import Agent, Runner, function_tool



# ========== 定义专家 Agent 的工具 ==========
@function_tool
def lookup_order(order_id: str) -> str:
    """查询订单状态。
    
    Args:
        order_id: 订单编号
    """
    orders = {
        "ORD001": {"status": "已发货", "tracking": "SF123456"},
        "ORD002": {"status": "待发货", "tracking": None},
        "ORD003": {"status": "已签收", "tracking": "YT789012"},
    }
    order = orders.get(order_id)
    if order:
        if order["tracking"]:
            return f"订单 {order_id}: {order['status']}，快递单号 {order['tracking']}"
        return f"订单 {order_id}: {order['status']}"
    return f"未找到订单 {order_id}"


@function_tool
def process_refund(order_id: str, reason: str) -> str:
    """处理退款申请。
    
    Args:
        order_id: 订单编号
        reason: 退款原因
    """
    return f"退款申请已提交：订单 {order_id}，原因：{reason}。预计3个工作日内处理。"


@function_tool
def get_faq(question: str) -> str:
    """查询常见问题。
    
    Args:
        question: 用户的问题
    """
    faqs = {
        "退货": "7天无理由退货，请在订单页面申请。",
        "配送": "标准配送3-5天，加急1-2天。",
        "支付": "支持支付宝、微信、银行卡。",
        "发票": "可在订单完成后申请电子发票。",
    }
    for key, answer in faqs.items():
        if key in question:
            return answer
    return "未找到相关FAQ，请转人工客服。"


# ========== 创建专家 Agent ==========
def create_agents():
    """创建所有 Agent"""
    
    # 账单专家
    billing_agent = Agent(
        name="Billing",
        instructions="""你是账单和订单专家。
        - 帮用户查询订单状态
        - 使用 lookup_order 工具查询订单
        - 回复要简洁专业""",
        tools=[lookup_order],
        handoff_description="处理账单和订单查询相关的问题",
        model="deepseek-v4-flash",
    )
    
    # 退款专家
    refund_agent = Agent(
        name="Refund",
        instructions="""你是退款处理专家。
        - 帮用户处理退款申请
        - 使用 process_refund 工具提交退款
        - 先确认订单信息和退款原因""",
        tools=[process_refund],
        handoff_description="处理退款申请和相关问题",
        model="deepseek-v4-flash",
    )
    
    # FAQ 专家
    faq_agent = Agent(
        name="FAQ",
        instructions="""你是常见问题专家。
        - 回答关于退货、配送、支付、发票等问题
        - 使用 get_faq 工具查询答案
        - 回复要清晰明了""",
        tools=[get_faq],
        handoff_description="回答常见问题（退货、配送、支付、发票等）",
        model="deepseek-v4-flash",
    )
    
    # 分诊 Agent（入口）
    triage_agent = Agent(
        name="Triage",
        instructions="""你是客服分诊员。根据用户问题类型交接给对应专家：

        1. 订单查询、账单问题 → 交接给"Billing"（账单专家）
        2. 退款、退货申请 → 交接给"Refund"（退款专家）  
        3. 常见问题（配送时间、支付方式等）→ 交接给"FAQ"（FAQ专家）
        
        交接时不需要额外解释，直接交接即可。
        如果不确定分类，直接回答用户。""",
        handoffs=[billing_agent, refund_agent, faq_agent],
        model="deepseek-v4-flash",
    )
    
    return triage_agent


# ========== 主程序 ==========
def main():
    print("\n>> Agent 交接 - 多 Agent 协作")
    print("=" * 50)
    
    triage_agent = create_agents()
    
    # ========== 场景1：订单查询 ==========
    print("\n【场景1】订单查询 → 交接给账单专家")
    print("-" * 30)
    
    result = Runner.run_sync(triage_agent, "帮我查一下订单ORD001的状态")
    print(f"[User] 用户: 帮我查一下订单ORD001的状态")
    print(f"[AI] 回复: {result.final_output}")
    
    # ========== 场景2：退款申请 ==========
    print("\n【场景2】退款申请 → 交接给退款专家")
    print("-" * 30)
    
    result = Runner.run_sync(triage_agent, "我想退款，订单号是ORD002，不想要了")
    print(f"[User] 用户: 我想退款，订单号是ORD002，不想要了")
    print(f"[AI] 回复: {result.final_output}")
    
    # ========== 场景3：常见问题 ==========
    print("\n【场景3】常见问题 → 交接给FAQ专家")
    print("-" * 30)
    
    result = Runner.run_sync(triage_agent, "你们的配送时间是多久？")
    print(f"[User] 用户: 你们的配送时间是多久？")
    print(f"[AI] 回复: {result.final_output}")
    
    # ========== 场景4：模糊问题 ==========
    print("\n【场景4】模糊问题 → 由分诊助手直接回答")
    print("-" * 30)
    
    result = Runner.run_sync(triage_agent, "你好")
    print(f"[User] 用户: 你好")
    print(f"[AI] 回复: {result.final_output}")
    
    print("\n" + "=" * 50)
    print("[OK] Agent 交接学习完成！")
    print("""
[Tip] 要点：
   - handoff_description: 告诉分诊 Agent 这个专家擅长什么
   - handoffs: 分诊 Agent 可以交接的目标列表
   - 交接后，控制权完全转移给目标 Agent
   
[Tip] 两种交接模式：
   - Handoffs: 完全交接，控制权转移（本示例）
   - Agents as Tools: 作为工具调用，控制权不转移
""")
    print("\n下一步：学习安全护栏")
    print("   python 07_guardrails/01_input_guardrail.py")


if __name__ == "__main__":
    main()
