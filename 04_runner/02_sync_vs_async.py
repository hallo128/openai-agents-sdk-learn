"""
第3步 - Part 2：同步运行

对比 sync（串行阻塞）和 async（并发非阻塞）两种运行方式。
通过实际计时来感受差异。

运行方式：
    python sync_run.py
"""

import os
import sys
import time
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from agents import Agent, Runner


def demo_sync():
    """同步方式：串行执行 3 个问题，一个完成才到下一个"""
    agent = Agent(
        name="同步助手",
        instructions="你是友好的助手，回复简洁。",
        model="deepseek-v4-flash",
    )

    questions = [
        "用一句话解释什么是Python",
        "Python的优点是什么",
        "Python适合做什么",
    ]

    print("=" * 50)
    print("方式1：同步 run_sync（串行）")
    print("=" * 50)

    start = time.time()
    for q in questions:
        t0 = time.time()
        result = Runner.run_sync(agent, q)
        elapsed = time.time() - t0
        print(f"  [{elapsed:.1f}s] {result.final_output[:40]}...")
    total = time.time() - start

    print(f"\n  总耗时: {total:.1f}s（= 每次请求时间之和）")
    return total


async def demo_async():
    """异步方式：三个问题同时发出，互不等待"""
    agent = Agent(
        name="异步助手",
        instructions="你是友好的助手，回复简洁。",
        model="deepseek-v4-flash",
    )

    questions = [
        "用一句话解释什么是Python",
        "Python的优点是什么",
        "Python适合做什么",
    ]

    print("\n" + "=" * 50)
    print("方式2：异步 await + asyncio.gather（并发）")
    print("=" * 50)

    start = time.time()

    results = await asyncio.gather(
        Runner.run(agent, questions[0]),
        Runner.run(agent, questions[1]),
        Runner.run(agent, questions[2]),
    )

    total = time.time() - start
    for i, r in enumerate(results):
        print(f"  [{total:.1f}s] {r.final_output[:40]}...")

    print(f"\n  总耗时: {total:.1f}s（≈ 最慢那一次的时间，而非三次之和）")
    return total


if __name__ == "__main__":
    print("\n>> Runner 同步 vs 异步性能对比")
    print("=" * 50)
    print()

    sync_time = demo_sync()
    async_time = asyncio.run(demo_async())

    print("\n" + "=" * 50)
    print("对比总结")
    print("-" * 30)
    print(f"  串行 run_sync:      {sync_time:.1f}s")
    print(f"  并发 await gather:  {async_time:.1f}s")
    print(f"  提速:               {sync_time / async_time:.1f}x")
    print()
    print("  关键区别:")
    print("    run_sync  = 同步阻塞，一次一个，总时间 = 每次时间之和")
    print("    await     = 异步非阻塞，多任务同时进行，总时间 ≈ 最慢的那个")
    print()
    print("  选择建议:")
    print("    - 简单脚本/顺序无关紧要 → run_sync")
    print("    - Web应用/需要同时处理多件事 → await + asyncio.gather")
    print()
    print("[OK] 同步运行学习完成！")
    print("\n下一步：学习流式运行")
    print("   python 04_runner/03_stream_run.py")
