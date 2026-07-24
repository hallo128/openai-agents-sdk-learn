"""
第1步：Hello World - 你的第一个 Agent

运行方式：
    python hello_world.py
"""

import os
import sys
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from agents import Agent, Runner


async def async_example():
    agent = Agent(
        name="我的第一个助手",
        instructions="你是一个友好的助手，用简洁的中文回复。",
    )
    print("=" * 50)
    print("方式1：异步运行 - await Runner.run()")
    print("=" * 50)

    # await 不会阻塞事件循环，可以同时运行多个 Agent
    result = await Runner.run(agent, "用一句话介绍你自己")

    print(f"[User] 用一句话介绍你自己")
    print(f"[AI]   {result.final_output}")
    print()


def sync_example():
    agent = Agent(
        name="同步助手",
        instructions="你是友好的助手。",
    )
    print("=" * 50)
    print("方式2：同步运行 - Runner.run_sync()")
    print("=" * 50)

    # run_sync 会阻塞当前线程直到拿到结果，适合简单脚本
    # 注意：不能在已有事件循环的代码中调用 run_sync
    result = Runner.run_sync(agent, "你好！")

    print(f"[User] 你好！")
    print(f"[AI]   {result.final_output}")
    print()


if __name__ == "__main__":
    # 异步方式：需要 asyncio.run 启动事件循环
    asyncio.run(async_example())
    
    # 同步方式：直接调用，无需 asyncio.run
    sync_example()

    
