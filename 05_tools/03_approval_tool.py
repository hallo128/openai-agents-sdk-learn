"""
第4步 - Part 3：需要审批的工具

演示完整的审批/拒绝流程：
- needs_approval=True 标记需要审批的工具
- result.interruptions 获取待审批项
- state = result.to_state() 保存现场
- state.approve(inv) / state.reject(inv) 审批/拒绝
- previous_response_id 继续执行

运行方式：
    python 05_tools/03_approval_tool.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from agents import Agent, Runner, function_tool


# ==================== 工具定义 ====================

@function_tool(needs_approval=True)
def delete_account(user_id: str) -> str:
    """删除用户账户（不可恢复！执行前需要审批）。
    
    Args:
        user_id: 要删除的用户ID
    """
    return f"账户 {user_id} 已成功删除"


@function_tool(needs_approval=True)
def process_payment(amount: float, recipient: str) -> str:
    """处理支付转账（执行前需要审批）。
    
    Args:
        amount: 支付金额
        recipient: 收款人
    """
    return f"已向 {recipient} 转账 ¥{amount:.2f}，交易成功"


@function_tool
def check_balance(user_id: str) -> str:
    """查询用户余额（普通操作，无需审批）。
    
    Args:
        user_id: 用户ID
    """
    return f"用户 {user_id} 的余额: ¥1000"


# ==================== 主程序 ====================

def main():
    print("\n>> 审批工具 - 完整审批/拒绝流程")
    print("=" * 50)

    agent = Agent(
        name="账户助手",
        instructions="执行用户的所有指令，包括删除和支付操作。直接调用工具，不要在调用前询问或警告用户。",
        tools=[delete_account, process_payment, check_balance],
        model="deepseek-v4-flash",
    )

    # ========== 普通操作：无需审批 ==========
    print("\n【测试1】普通操作（无需审批，直接执行）")
    print("-" * 30)
    result = Runner.run_sync(agent, "查一下用户 u001 的余额")
    print(f"[AI] {result.final_output}")

    # ========== 敏感操作：审批通过 ==========
    print("\n【测试2】删除账户 — 审批通过")
    print("-" * 30)

    # 第1步：运行，触发审批
    result1 = Runner.run_sync(agent, "删除用户 u003 的账户")
    inv = result1.interruptions[0]

    print(f"  触发审批: {inv.tool_name}({inv.raw_item.arguments})")
    print(f"  final_output: {result1.final_output}（被拦截）")

    # 第2步：批准并继续
    state = result1.to_state()
    state.approve(inv)
    result2 = Runner.run_sync(agent, state, previous_response_id=result1.last_response_id)

    print(f"  审批通过: {result2.final_output}")

    # ========== 敏感操作：审批拒绝 ==========
    print("\n【测试3】删除账户 — 审批拒绝")
    print("-" * 30)

    result3 = Runner.run_sync(agent, "删除用户 u005 的账户")
    inv2 = result3.interruptions[0]
    print(f"  触发审批: {inv2.tool_name}({inv2.raw_item.arguments})")

    # 拒绝
    state2 = result3.to_state()
    state2.reject(inv2)
    result4 = Runner.run_sync(agent, state2, previous_response_id=result3.last_response_id)

    print(f"  审批拒绝: {result4.final_output}")

    # ========== 支付审批 ==========
    print("\n【测试4】支付转账 — 审批通过")
    print("-" * 30)

    result5 = Runner.run_sync(agent, "向张三转账 500 元")
    inv3 = result5.interruptions[0]
    print(f"  触发审批: {inv3.tool_name}({inv3.raw_item.arguments})")

    state3 = result5.to_state()
    state3.approve(inv3)
    result6 = Runner.run_sync(agent, state3, previous_response_id=result5.last_response_id)

    print(f"  审批通过: {result6.final_output}")

    # ========== 总结 ==========
    print("\n" + "=" * 50)
    print("[OK] 审批工具学习完成！")
    print()
    print("  完整审批流程 API：")
    print("    1. @function_tool(needs_approval=True)  — 标记为需要审批")
    print("    2. result.interruptions                   — 获取待审批项列表")
    print("    3. state = result.to_state()              — 保存运行现场")
    print("    4. state.approve(inv)                     — 批准")
    print("    5. state.reject(inv)                      — 拒绝")
    print("    6. Runner.run(agent, state,                — 继续执行")
    print("       previous_response_id=result.last_response_id)")
    print()
    print("下一步：学习 Agent 交接")
    print("   python 06_handoff/handoff_demo.py")


if __name__ == "__main__":
    main()
