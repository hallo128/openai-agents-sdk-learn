"""
第3步 - Part 3：流式运行

学习使用 Runner.run_streamed() 流式方式运行 Agent。
适合需要实时显示生成内容的场景（如 ChatGPT 的打字效果）。

运行方式：
    python stream_run.py
"""

import os
import sys
import asyncio

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from agents import Agent, Runner


async def main():
    print("\n>> Runner 流式运行")
    print("=" * 50)

    agent = Agent(
        name="流式助手",
        instructions="你是友好的助手，回复要详细一些。",
        model="deepseek-v4-flash",
    )

    # ========== 示例1：实时逐字输出（打字机效果）==========
    print("\n【示例1】实时逐字输出")
    print("-" * 30)
    print("[User] 请写一首关于编程的小诗：\n")
    print("[AI] ", end="", flush=True)

    # run_streamed 返回流对象，不等待 LLM 全部生成完，立即返回
    stream = Runner.run_streamed(agent, "写一首关于编程的小诗，4行以内")

    # stream_events() 是一个异步迭代器，LLM 每生成一点内容就 yield 一个事件
    async for event in stream.stream_events():
        # DeepSeek 的流式事件类型是 raw_response_event（OpenAI 是 raw_model_stream）
        if event.type == "raw_response_event":
            # 文本在 data.delta 中（OpenAI 路径是 data.choices[0].delta.content）
            if hasattr(event.data, "delta") and event.data.delta:
                print(event.data.delta, end="", flush=True)

    print("\n")

    # ========== 示例2：收集完整结果后使用 ==========
    print("\n【示例2】收集完整结果后使用")
    print("-" * 30)

    stream = Runner.run_streamed(agent, "用一句话介绍Python")

    full_text = ""
    async for event in stream.stream_events():
        if event.type == "raw_response_event":
            if hasattr(event.data, "delta") and event.data.delta:
                full_text += event.data.delta  # 不打印，默默攒到 full_text 里

    print(f"完整文本: {full_text}")

    # ========== 三种运行方式对比 ==========
    print("\n\n【对比】三种运行方式")
    print("-" * 30)
    print("""
    run()            → await 等待拿到完整结果，适合 Web 服务
    run_sync()       → 同步阻塞等结果，适合简单脚本
    run_streamed()   → 边生成边返回，适合聊天界面的打字机效果

    流式运行注意：
    - 必须在异步上下文中用 async for，不能用 run_sync()
    - 不同模型的 streaming 事件结构不同：
      OpenAI:  event.type == "raw_model_stream"
              文本路径: event.data.choices[0].delta.content
      DeepSeek: event.type == "raw_response_event"
              文本路径: event.data.delta
    """)

    print("\n" + "=" * 50)
    print("[OK] 流式运行学习完成！")
    print("[Tip] 要点：流式运行可以实时显示生成内容，提升用户体验")
    print("\n下一步：学习工具使用")
    print("   python 05_tools/01_basic_tool.py")


if __name__ == "__main__":
    asyncio.run(main())
