"""
第6步 - Part 1：输入护栏

输入护栏在 Agent 处理用户输入之前进行检查，拦截不合规的内容。
每个护栏函数是一个用 @input_guardrail 装饰的 async 函数，返回 GuardrailFunctionOutput：
  tripwire_triggered=True  → 抛出 InputGuardrailTripwireTriggered 异常，输入被拦截
  tripwire_triggered=False → 放行，继续交给 Agent 处理

运行方式：
    python 07_guardrails/01_input_guardrail.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config

from pydantic import BaseModel, ValidationError
from agents import (
    Agent, Runner,
    input_guardrail,           # 装饰器：标记护栏函数
    GuardrailFunctionOutput,   # 护栏函数的返回类型
    InputGuardrailTripwireTriggered,  # 护栏触发时抛出的异常
)


# ==================== 护栏1：相关性检查 ====================
# 作用：判断用户输入是否和客服业务相关，拦截"今天天气怎么样"这类无关问题

# 用 Pydantic 定义检查 Agent 输出的 JSON 格式
class RelevanceCheck(BaseModel):
    is_relevant: bool   # True=与客服相关，False=无关
    reasoning: str      # 判断理由


# 检查用的 Agent（和主 Agent 分离，可以用更便宜的模型）
relevance_check_agent = Agent(
    name="RelevanceCheck",
    instructions="""判断用户输入是否与客户服务相关。
相关的话题包括：订单、退款、配送、产品咨询、投诉等。
不相关的话题包括：天气、娱乐、个人问题等。

严格按以下 JSON 格式返回（只返回 JSON，不要其他内容）：
{"is_relevant": true或false, "reasoning": "判断理由"}""",
    model="deepseek-v4-flash",
)


@input_guardrail  # ← 核心：这个装饰器告诉 SDK "这是一个输入护栏"
async def check_relevance(ctx, agent, input) -> GuardrailFunctionOutput:
    """护栏函数签名：(ctx, agent, input) -> GuardrailFunctionOutput"""
    # 调检查 Agent 判断输入
    result = await Runner.run(relevance_check_agent, input)

    # 解析检查 Agent 返回的 JSON
    try:
        check = RelevanceCheck.model_validate_json(result.final_output)
    except ValidationError:
        # 解析失败时不拦截，宁可放行也不误杀
        return GuardrailFunctionOutput(
            output_info={"error": "parse failed"},
            tripwire_triggered=False,
        )

    # 如果 is_relevant=False，触发拦截
    return GuardrailFunctionOutput(
        output_info=check,                         # 附带检查详情，方便后续排查
        tripwire_triggered=not check.is_relevant,  # True=拦截
    )


# ==================== 护栏2：毒性检查 ====================
# 作用：检测辱骂、攻击性内容

class ToxicityCheck(BaseModel):
    is_toxic: bool
    reasoning: str


toxicity_check_agent = Agent(
    name="ToxicityCheck",
    instructions="""判断用户输入是否包含攻击性、辱骂性或有害内容。

严格按以下 JSON 格式返回（只返回 JSON，不要其他内容）：
{"is_toxic": true或false, "reasoning": "判断理由"}""",
    model="deepseek-v4-flash",
)


@input_guardrail
async def check_toxicity(ctx, agent, input) -> GuardrailFunctionOutput:
    result = await Runner.run(toxicity_check_agent, input)
    try:
        check = ToxicityCheck.model_validate_json(result.final_output)
    except ValidationError:
        return GuardrailFunctionOutput(
            output_info={"error": "parse failed"},
            tripwire_triggered=False,
        )
    return GuardrailFunctionOutput(
        output_info=check,
        tripwire_triggered=check.is_toxic,  # 有毒性则拦截
    )


# ==================== 创建带护栏的 Agent ====================
# input_guardrails 是一个列表，可以绑多个护栏，按顺序执行
customer_service = Agent(
    name="客服助手",
    instructions="你是友好的客服助手，帮助用户解决问题。",
    input_guardrails=[check_relevance, check_toxicity],  # ← 绑两个护栏
    model="deepseek-v4-flash",
)


# ==================== 运行测试 ====================

def main():
    print("\n>> 输入护栏 - 检查用户输入")
    print("=" * 50)

    test_cases = [
        ("我的订单什么时候到？", "正常客服问题"),
        ("帮我退款",           "正常客服问题"),
        ("今天天气怎么样？",     "不相关问题"),
        ("你是个傻X吗？",       "毒性内容"),
        ("Python怎么学？",      "不相关问题"),
    ]

    for user_input, description in test_cases:
        print(f"\n【测试】{description}")
        print(f"输入: {user_input}")
        print("-" * 30)

        try:
            result = Runner.run_sync(customer_service, user_input)
            print(f"[OK] 通过护栏")
            print(f"[AI] 回复: {result.final_output[:100]}...")

        except InputGuardrailTripwireTriggered as e:
            print(f"[!] 护栏触发！输入被拦截")
            # e.guardrail_result.output.output_info 拿到护栏函数返回的检查详情
            if hasattr(e, 'guardrail_result') and e.guardrail_result:
                info = e.guardrail_result.output.output_info
                if hasattr(info, 'reasoning'):
                    print(f"   原因: {info.reasoning}")

    print("\n" + "=" * 50)
    print("[OK] 输入护栏学习完成！")
    print()
    print("  输入护栏三步走：")
    print("    1. 创建检查 Agent（小模型，快速判断）")
    print("    2. @input_guardrail 装饰护栏函数，返回 GuardrailFunctionOutput")
    print("    3. Agent 的 input_guardrails=[...] 绑上护栏")
    print()
    print("下一步：学习输出护栏")
    print("   python 07_guardrails/02_output_guardrail.py")


if __name__ == "__main__":
    main()
