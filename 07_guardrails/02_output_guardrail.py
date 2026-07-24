"""
第6步 - Part 2：输出护栏

输出护栏在 Agent 生成回复后检查输出内容，拦截不合规的回复。
和输入护栏的区别：
  输入护栏：检查用户输入，通常用另一个 Agent 做判断
  输出护栏：检查 Agent 回复，通常用纯 Python 逻辑（不用调 LLM，零成本）

每个护栏函数是 @output_guardrail 装饰的 async 函数，返回 GuardrailFunctionOutput：
  tripwire_triggered=True  → 抛出 OutputGuardrailTripwireTriggered，输出被拦截
  tripwire_triggered=False → 放行，返回给用户

运行方式：
    python 07_guardrails/02_output_guardrail.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from agents import (
    Agent, Runner,
    output_guardrail,            # 装饰器：标记输出护栏函数
    GuardrailFunctionOutput,     # 护栏返回类型
    OutputGuardrailTripwireTriggered,  # 拦截时抛出的异常
)


# ==================== 护栏1：敏感信息检查 ====================
# 作用：检查 Agent 输出是否包含敏感词，防止泄露

SENSITIVE_KEYWORDS = [
    "密码", "password", "身份证号", "银行卡号",
    "信用卡", "cvv", "ssn", "secret",
]


@output_guardrail  # ← 核心：告诉 SDK "这是输出护栏"
async def check_sensitive_info(ctx, agent, output) -> GuardrailFunctionOutput:
    """护栏函数签名：(ctx, agent, output: str) -> GuardrailFunctionOutput
    output 就是 Agent 本轮生成的文本内容
    """
    # 统一转小写比较，不区分大小写
    output_lower = output.lower() if isinstance(output, str) else str(output).lower()

    found_keywords = []
    for keyword in SENSITIVE_KEYWORDS:
        if keyword.lower() in output_lower:
            found_keywords.append(keyword)

    if found_keywords:
        return GuardrailFunctionOutput(
            output_info={"issue": "包含敏感信息", "keywords": found_keywords},
            tripwire_triggered=True,  # 拦截
        )

    return GuardrailFunctionOutput(
        output_info={"issue": None},
        tripwire_triggered=False,  # 放行
    )


# ==================== 护栏2：长度检查 ====================
# 作用：防止 Agent 生成过长回复（既浪费 token 又影响体验）

@output_guardrail
async def check_output_length(ctx, agent, output) -> GuardrailFunctionOutput:
    max_length = 500  # 最大字符数

    if len(output) > max_length:
        return GuardrailFunctionOutput(
            output_info={
                "issue": "输出过长",
                "length": len(output),
                "max_length": max_length,
            },
            tripwire_triggered=True,
        )

    return GuardrailFunctionOutput(
        output_info={"length": len(output)},
        tripwire_triggered=False,
    )


# ==================== 护栏3：格式检查 ====================
# 作用：确保 Agent 不用 Markdown 格式（某些渠道不支持 Markdown）

@output_guardrail
async def check_no_markdown(ctx, agent, output) -> GuardrailFunctionOutput:
    markdown_indicators = ["#", "**", "__", "```", "- "]  # Markdown 特征字符

    found = [m for m in markdown_indicators if m in output]

    if found:
        return GuardrailFunctionOutput(
            output_info={"issue": "包含 Markdown 格式", "found": found},
            tripwire_triggered=True,
        )

    return GuardrailFunctionOutput(
        output_info={"issue": None},
        tripwire_triggered=False,
    )


# ==================== 创建带输出护栏的 Agent ====================
# 绑定三个输出护栏，SDK 会依次执行：敏感信息 → 长度 → Markdown 格式
safe_agent = Agent(
    name="智能助手",
    instructions="你是智能客服助手。不要提密码和密钥。",
    output_guardrails=[check_sensitive_info, check_no_markdown, check_output_length],
    model="deepseek-v4-flash",
)


# ==================== 运行测试 ====================

def main():
    print("\n>> 输出护栏 - 检查 Agent 输出")
    print("=" * 50)

    test_cases = [
        ("你好", "正常输出"),
        ("请用Markdown格式介绍Python", "可能包含Markdown"),
        ("请详细介绍人工智能的历史，越详细越好", "可能过长"),
    ]

    for user_input, description in test_cases:
        print(f"\n【测试】{description}")
        print(f"输入: {user_input}")
        print("-" * 30)

        try:
            result = Runner.run_sync(safe_agent, user_input)
            print(f"[OK] 通过输出护栏")
            print(f"[AI] 回复: {result.final_output[:150]}...")

        except OutputGuardrailTripwireTriggered as e:
            print(f"[!] 输出被拦截！")
            # e.guardrail_result.output.output_info 拿到护栏函数返回的详情
            info = e.guardrail_result.output.output_info
            print(f"   问题: {info}")

    print("\n" + "=" * 50)
    print("[OK] 输出护栏学习完成！")
    print()
    print("  输出护栏三步走：")
    print("    1. @output_guardrail 装饰函数，参数是 (ctx, agent, output)")
    print("    2. 在函数中写检查逻辑（纯 Python，不用调 LLM）")
    print("    3. Agent 的 output_guardrails=[...] 绑上护栏")
    print()
    print("  输入护栏 vs 输出护栏：")
    print("    输入护栏 → 检查用户输入，通常用另一个 Agent")
    print("    输出护栏 → 检查 Agent 回复，用纯 Python 逻辑")
    print()
    print("下一步：学习对话记忆")
    print("   python 08_session/session_demo.py")


if __name__ == "__main__":
    main()
