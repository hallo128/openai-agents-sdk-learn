"""
第2步 - Part 1：创建简单 Agent

学习如何创建不同配置的 Agent：
- 基础 Agent
- 指定模型
- 自定义指令

运行方式：
    python simple_agent.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # 导入 DeepSeek 配置

from agents import Agent, Runner


def main():
    print("\n>> Agent 基础 - 创建不同配置的 Agent")
    print("=" * 50)
    
    # ========== 示例1：最简单的 Agent ==========
    print("\n【示例1】最简单的 Agent")
    print("-" * 30)
    
    simple_agent = Agent(
        name="简单助手",
        # instructions 是可选的，但建议总是提供
    )
    
    result = Runner.run_sync(simple_agent, "你好")
    print(f"[AI] {simple_agent.name}: {result.final_output}")
    
    # ========== 示例2：带指令的 Agent ==========
    print("\n【示例2】带指令的 Agent")
    print("-" * 30)
    
    pirate_agent = Agent(
        name="海盗助手",
        instructions="你是一个海盗，说话要带海盗风格，用'啊哈'开头。",
    )
    
    result = Runner.run_sync(pirate_agent, "你好，介绍一下自己")
    print(f"[AI] {pirate_agent.name}: {result.final_output}")
    
    # ========== 示例3：指定模型 ==========
    print("\n【示例3】指定模型")
    print("-" * 30)
    
    # 使用更便宜快速的模型
    fast_agent = Agent(
        name="快速助手",
        instructions="简洁回复，不超过20字。",
        model="deepseek-v4-flash",  # 更便宜的模型
    )
    
    result = Runner.run_sync(fast_agent, "Python是什么？")
    print(f"[AI] {fast_agent.name} (deepseek-v4-flash): {result.final_output}")
    
    # ========== 示例4：克隆 Agent ==========
    print("\n【示例4】克隆 Agent")
    print("-" * 30)
    
    # 基于现有 Agent 创建新的
    original = Agent(
        name="原始助手",
        instructions="你是友好的助手。",
        model="deepseek-v4-flash",
    )
    
    # 克隆并修改
    modified = original.clone(
        name="修改后的助手",
        instructions="你是专业的技术助手。",
    )
    
    print(f"原始 Agent 名字: {original.name}")
    print(f"克隆 Agent 名字: {modified.name}")
    
    result = Runner.run_sync(modified, "Python的GIL是什么？")
    print(f"[AI] {modified.name}: {result.final_output}")
    
    print("\n" + "=" * 50)
    print("[OK] Agent 基础学习完成！")
    print("下一步：学习动态指令")
    print("   python 03_agent/02_dynamic_instructions.py")


if __name__ == "__main__":
    main()
