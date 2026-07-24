"""
Agent 调用 12306 MCP Server 查询火车票

================================================================
什么是 MCP？
================================================================

MCP（Model Context Protocol，模型上下文协议）是 Anthropic 提出的开放协议，
让 AI Agent 可以调用外部服务提供的工具——不需要自己写函数，直接"借用"别人写好的。

类比：@function_tool 是你自己写工具，MCP 是你去 App Store 下载别人写好的工具。

SDK 内置 MCP 支持，通过 Agent(mcp_servers=[...]) 一行配置即可使用。

================================================================
前置准备
================================================================

【安装 12306 MCP Server】
    pip install 12306-mcp

12306-mcp 是魔搭社区提供的火车票查询 MCP Server，
底层调用 12306 官方 API，提供 search_tickets 工具。

参数说明：
    search_tickets(date, from_city, to_city)
    - date       : 日期，格式 YYYY-MM-DD，如 2026-07-21
    - from_city  : 出发城市，如 "北京"
    - to_city    : 到达城市，如 "上海"

【其他可用的 MCP Server】
    github.com/modelcontextprotocol/servers  -- 官方列表
    modelscope.cn（搜索 mcp）                 -- 魔搭社区

================================================================
运行方式
================================================================

    python 05_tools/04_mcp_demo.py
"""

import os
import sys
import asyncio
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # DeepSeek 模型配置

from agents import Agent, Runner
from agents.mcp import MCPServerStdio  # SDK 内置的 MCP stdio 客户端


async def main():
    print("\n>> 12306 MCP 火车票查询")
    print("=" * 50)

    # ---- 第1步：准备查询参数 ----
    # 模型不知道"今天"、"明天"是哪天，需要提前算好告诉它
    today = date.today()
    tomorrow = (today + timedelta(days=1)).isoformat()

    # ---- 第2步：连接 MCP Server ----
    # async with 自动管理连接生命周期：
    #   - 进入时启动 mcp_12306 子进程，完成协议握手
    #   - 退出时自动关闭子进程，释放资源
    #
    # MCPServerStdio 参数说明：
    #   name             : 给这个 Server 取个名字（日志/追踪里会用到）
    #   params           : 子进程启动参数
    #     command        : 用什么命令启动（sys.executable = 当前 Python）
    #     args           : 命令行参数（"-m mcp_12306" = 以模块方式运行）
    #   cache_tools_list : 缓存工具列表（Server 不变时可开启，减少延迟）
    async with MCPServerStdio(
        name="12306",
        params={"command": sys.executable, "args": ["-m", "mcp_12306"]},
        cache_tools_list=True,
    ) as server:

        # ---- 第3步：创建 Agent，绑定 MCP Server ----
        # mcp_servers=[server] 告诉 Agent："这个 Server 提供的工具你都能用"
        # Agent 会自动调用 server.list_tools() 发现有哪些工具可用
        agent = Agent(
            name="出行助手",
            instructions=(
                f"今天日期: {today.isoformat()}。用 search_tickets 查票。"
                "from_city/to_city 只传城市名如 北京、上海。必须调用工具。"
            ),
            mcp_servers=[server],          # <-- 核心：绑定 MCP Server
            model="deepseek-v4-flash",
        )

        # ---- 第4步：运行查询 ----
        print("\n【查询】明天北京到上海的高铁")
        print("-" * 30)
        # Runner.run 内部会自动：
        #   1. 列出 MCP Server 的所有工具
        #   2. 把工具列表 + 用户问题发给 LLM
        #   3. LLM 决定调用哪个工具 → Runner 通过 MCP 协议转发给 Server
        #   4. Server 返回结果 → Runner 送回 LLM → LLM 生成自然语言回复
        result = await Runner.run(agent, "帮我查一下明天北京到上海的高铁")
        print(f"[AI] {result.final_output}")

    # async with 退出，Server 子进程自动关闭

    print("\n" + "=" * 50)
    print("[OK] 12306 MCP 调用演示完成")
    print()
    print("MCP vs @function_tool:")
    print("  @function_tool  → 自己写函数，零延迟，适合简单工具")
    print("  MCP Server      → 引用外部服务，有通信开销，适合第三方工具")
    print("  Agent 不关心工具来源 → 两者用法完全一样")


if __name__ == "__main__":
    # MCP 需要异步环境（连接握手/协议通信都是异步的）
    asyncio.run(main())
