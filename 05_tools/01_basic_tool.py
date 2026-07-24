"""
第4步 - Part 1：基础工具

学习如何定义和使用工具（Tools）。
工具让 Agent 不只是聊天，还能执行实际操作。

运行方式：
    python 05_tools/01_basic_tool.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from agents import Agent, Runner, function_tool


# ==================== 工具定义 ====================

@function_tool
def get_weather(city: str) -> str:
    """查询指定城市的天气信息。
    
    Args:
        city: 城市名称，如"北京"、"上海"
    """
    weather_data = {
        "北京": "晴天，25°C，湿度 40%",
        "上海": "多云，22°C，湿度 65%",
        "广州": "小雨，28°C，湿度 80%",
        "深圳": "阴天，26°C，湿度 70%",
    }
    return weather_data.get(city, f"{city}：暂无天气数据")


@function_tool
def calculate(expression: str) -> str:
    """计算数学表达式。
    
    Args:
        expression: 数学表达式，如 "2 + 3 * 4"
    """
    try:
        result = eval(expression)
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算错误: {e}"


@function_tool
def search_knowledge(query: str) -> str:
    """搜索知识库。
    
    Args:
        query: 搜索关键词
    """
    knowledge = {
        "python": "Python 是一种高级编程语言，以简洁易读著称。",
        "agent": "AI Agent 是能自主决策和执行任务的智能系统。",
        "sdk": "SDK 是软件开发工具包，帮助开发者快速构建应用。",
    }

    results = []
    for key, value in knowledge.items():
        if key in query.lower():
            results.append(value)

    return "\n".join(results) if results else "未找到相关内容"


# ==================== 主程序 ====================

def main():
    print("\n>> 工具基础 - @function_tool 入门")
    print("=" * 50)

    # 一个 Agent 可以绑多个工具，LLM 根据用户问题自动选最合适的
    agent = Agent(
        name="助手",
        instructions="你是全能助手，根据用户问题自动选择工具：查天气、算数、搜知识。",
        tools=[get_weather, calculate, search_knowledge],
        model="deepseek-v4-flash",
    )

    print("\n【测试1】天气查询")
    print("-" * 30)
    result = Runner.run_sync(agent, "北京今天天气怎么样？")
    print(f"[AI] {result.final_output}")

    print("\n【测试2】数学计算")
    print("-" * 30)
    result = Runner.run_sync(agent, "帮我算一下 (15 + 27) * 3 等于多少")
    print(f"[AI] {result.final_output}")

    print("\n【测试3】知识搜索")
    print("-" * 30)
    result = Runner.run_sync(agent, "什么是AI Agent？")
    print(f"[AI] {result.final_output}")

    print("\n【测试4】组合使用（多工具协作）")
    print("-" * 30)
    result = Runner.run_sync(agent, "查一下上海天气，然后计算 100 * 1.2")
    print(f"[AI] {result.final_output}")

    print("\n" + "=" * 50)
    print("[OK] 基础工具学习完成！")
    print()
    print("  三个步骤：")
    print("    1. @function_tool 装饰函数 → LLM 通过 docstring 理解工具用途")
    print("    2. tools=[...] 绑到 Agent 上")
    print("    3. Runner.run() 运行 → LLM 自动决定何时调用哪个工具")
    print()
    print("下一步：学习工具的高级配置")
    print("   python 05_tools/02_tool_options.py")


if __name__ == "__main__":
    main()
