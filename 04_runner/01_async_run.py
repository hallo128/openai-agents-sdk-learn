"""
第3步 - Part 1：异步运行

学习使用 Runner.run() 异步方式运行 Agent。
这是推荐的方式，适合生产环境。

运行方式：
    python async_run.py
"""

import os
import sys
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # 导入 DeepSeek 配置

from agents import Agent, Runner


async def main():
    print("\n>> Runner 异步运行")
    print("=" * 50)
    
    # 创建 Agent
    agent = Agent(
        name="异步助手",
        instructions="你是友好的助手，用简洁的中文回复。",
        model="deepseek-v4-flash",
    )
    
    # ========== 基本用法 ==========
    result1 = await Runner.run(agent, "什么是Python？")
    
    # ========== 带参数的运行 ==========
    result2 = await Runner.run(
        agent,
        input="用三个词形容AI",  # 用户输入
        max_turns=5,              # 最大轮次
    )
    
    # ========== 并发运行多个 Agent ==========
    agent1 = Agent(name="翻译官", instructions="翻译成英文", model="deepseek-v4-flash")
    agent2 = Agent(name="总结官", instructions="用一句话总结", model="deepseek-v4-flash")
    
    # 使用 asyncio.gather 并发运行
    results = await asyncio.gather(
        Runner.run(agent1, "今天天气真好"),
        Runner.run(agent2, "人工智能正在改变世界，从医疗到教育，从交通到娱乐，AI技术的应用无处不在。"),
    )
    
    # ========== 查看结果属性 ==========
    result3 = await Runner.run(agent, "你好")

    #===========打印============
    print("\n【基本用法】await Runner.run(agent, input)")
    print("-" * 30)
    print(f"[AI] {result1.final_output}")

    print("\n【带参数运行】")
    print("-" * 30)
    print(f"[AI] {result2.final_output}")

    print("\n【并发运行】同时运行多个 Agent")
    print("-" * 30)
    print(f"翻译: {results[0].final_output}")
    print(f"总结: {results[1].final_output}")

    print("\n【结果属性】了解 result 对象")
    print("-" * 30)
    print(f"final_output: {result3.final_output}")
    print(f"input: {result3.input}")
    print(f"last_agent: {result3.last_agent.name}")

    
    print("\n" + "=" * 50)
    print("[OK] 异步运行学习完成！")
    print("[Tip] 要点：async/await 是非阻塞的，适合并发场景")
    print("\n下一步：学习同步 vs 异步性能对比")
    print("   python 04_runner/02_sync_vs_async.py")


if __name__ == "__main__":
    asyncio.run(main())
