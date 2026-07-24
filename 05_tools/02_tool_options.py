"""
第4步 - Part 2：工具参数

学习工具的更多配置选项：
- 自定义工具名称和描述
- 异步工具
- 带上下文的工具

运行方式：
    python 05_tools/02_tool_options.py
"""

import os
import sys
import asyncio
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from agents import Agent, Runner, function_tool, RunContextWrapper


# ========== 示例1：自定义工具名称和描述 ==========
@function_tool(
    name_override="check_stock",
    description_override="检查商品库存数量",
)
def check_inventory(product_id: str, warehouse: str = "default") -> str:
    """这个 docstring 会被 description_override 覆盖"""
    stock = {"P001": 100, "P002": 50, "P003": 0}
    count = stock.get(product_id, 0)
    return f"商品 {product_id} 在 {warehouse} 仓库的库存: {count} 件"


# ========== 示例2：异步工具 ==========
@function_tool
async def fetch_data_async(source: str) -> str:
    """异步获取数据（模拟网络请求）。
    
    Args:
        source: 数据来源，如 "weather"、"news"、"stock"
    """
    await asyncio.sleep(0.5)  # 模拟网络延迟
    data = {
        "weather": '{"city": "北京", "temp": 25}',
        "news": '{"title": "AI 新突破", "date": "2026-07-16"}',
        "stock": '{"code": "AAPL", "price": 198.5}',
    }
    return data.get(source, f"未找到 {source} 的数据")


# ========== 示例3：带上下文的工具 ==========
@dataclass
class UserContext:
    user_id: str   # 用户ID
    is_admin: bool # 是否为管理员


@function_tool
def get_user_info(ctx: RunContextWrapper[UserContext], query_id: str) -> str:
    """获取用户信息（需要上下文权限检查）。
    
    Args:
        query_id: 要查询的用户ID
    """
    if not ctx.context.is_admin and ctx.context.user_id != query_id:
        return "权限不足：只能查看自己的信息"

    users = {
        "u001": {"name": "张三", "role": "用户", "email": "zhang@example.com"},
        "u002": {"name": "李四", "role": "管理员", "email": "li@example.com"},
    }
    user = users.get(query_id)
    if user:
        return f"用户信息: {user}"
    return f"未找到用户 {query_id}"


# ========== 主程序 ==========

async def main():
    print("\n>> 工具参数 - 高级配置")
    print("=" * 50)

    # ========== 测试1：自定义名称 ==========
    print("\n【测试1】自定义工具名称和描述")
    print("-" * 30)

    agent = Agent(
        name="库存助手",
        instructions="帮用户查询商品库存。",
        tools=[check_inventory],
        model="deepseek-v4-flash",
    )

    result = await Runner.run(agent, "查一下商品P001的库存")
    print(f"[AI] {result.final_output}")

    # ========== 测试2：异步工具（用 asyncio.gather 并发）==========
    print("\n【测试2】异步工具")
    print("-" * 30)

    agent = Agent(
        name="数据助手",
        instructions="帮用户用 fetch_data_async 获取数据。直接调工具，不要多问。",
        tools=[fetch_data_async],
        model="deepseek-v4-flash",
    )

    import time
    t0 = time.time()

    # 异步工具用 await + asyncio.gather 并发
    results = await asyncio.gather(
        Runner.run(agent, "获取 weather 的数据"),
        Runner.run(agent, "获取 news 的数据"),
        Runner.run(agent, "获取 stock 的数据"),
    )

    elapsed = time.time() - t0
    print(f"  并发获取 3 个数据源，总耗时 {elapsed:.1f}s（≈ 单次请求时间）")
    for i, r in enumerate(results):
        print(f"  [{i+1}] {r.final_output}")

    # ========== 测试3：带上下文的工具（权限控制）==========
    print("\n【测试3】带上下文的工具（权限控制）")
    print("-" * 30)

    agent = Agent[UserContext](
        name="用户查询助手",
        instructions="帮用户查询用户信息。",
        tools=[get_user_info],
        model="deepseek-v4-flash",
    )

    user_ctx = UserContext(user_id="u001", is_admin=False)
    result = await Runner.run(agent, "查一下用户u001的信息", context=user_ctx)
    print(f"普通用户查自己: {result.final_output}")

    result = await Runner.run(agent, "查一下用户u002的信息", context=user_ctx)
    print(f"普通用户查别人: {result.final_output}")

    admin_ctx = UserContext(user_id="u002", is_admin=True)
    result = await Runner.run(agent, "查一下用户u001的信息", context=admin_ctx)
    print(f"管理员查别人: {result.final_output}")

    print("\n" + "=" * 50)
    print("[OK] 工具参数学习完成！")
    print()
    print("  三个高级配置：")
    print("    name_override / description_override → 自定义 LLM 看到的工具名和描述")
    print("    async def + asyncio.gather            → 异步工具，支持并发调用")
    print("    context: RunContextWrapper             → 从上下文取用户信息做权限检查")
    print()
    print("下一步：学习需要审批的工具")
    print("   python 05_tools/03_approval_tool.py")


if __name__ == "__main__":
    asyncio.run(main())
