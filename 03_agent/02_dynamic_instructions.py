"""
第2步 - Part 2：动态指令

学习如何根据上下文动态生成 Agent 的指令。
这在需要根据用户身份、场景等调整 Agent 行为时非常有用。

运行方式：
    python dynamic_instructions.py
"""

import os
import sys
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # 导入 DeepSeek 配置

from agents import Agent, Runner, RunContextWrapper


# ========== 定义用户上下文 ==========
@dataclass
class UserContext:
    """用户上下文，包含用户信息"""
    name: str
    is_vip: bool
    language: str = "中文"


# ========== 动态指令函数 ==========
def make_instructions(
    context: RunContextWrapper[UserContext],
    agent: Agent[UserContext],
) -> str:
    """
    动态生成指令
    
    这个函数在每次 Agent 运行时被调用，
    根据上下文信息生成不同的指令。
    
    参数：
        context: 运行时上下文，包含用户信息
        agent: 当前 Agent 实例
    
    返回：
        系统指令字符串
    """
    user = context.context
    
    # 根据 VIP 状态调整语气
    if user.is_vip:
        greeting = f"尊敬的VIP用户{user.name}"
        tone = "请用最专业和礼貌的语气回复。"
    else:
        greeting = f"亲爱的用户{user.name}"
        tone = "请用友好的语气回复。"
    
    # 组合指令
    instructions = f"""
{greeting}，请问有什么可以帮您？
{tone}
使用{user.language}回复。
"""
    return instructions


# ========== 主程序 ==========
def main():
    print("\n>> 动态指令 - 根据用户信息调整 Agent 行为")
    print("=" * 50)
    
    # 创建使用动态指令的 Agent
    # 注意类型注解 [UserContext]
    agent = Agent[UserContext](
        name="智能客服",
        instructions=make_instructions,  # 传入函数，不是字符串
    )
    
    # ========== 场景1：普通用户 ==========
    print("\n【场景1】普通用户")
    print("-" * 30)
    
    normal_user = UserContext(
        name="小明",
        is_vip=False,
        language="中文",
    )
    
    result = Runner.run_sync(
        agent,
        "你好，我想咨询一下退货政策",
        context=normal_user,  # 传入上下文
    )
    print(f"[User] 用户: 小明 (普通用户)")
    print(f"[AI] 客服: {result.final_output}")
    
    # ========== 场景2：VIP 用户 ==========
    print("\n【场景2】VIP 用户")
    print("-" * 30)
    
    vip_user = UserContext(
        name="王总",
        is_vip=True,
        language="中文",
    )
    
    result = Runner.run_sync(
        agent,
        "我想知道VIP有什么特别服务",
        context=vip_user,  # 传入不同的上下文
    )
    print(f"[User] 用户: 王总 (VIP用户)")
    print(f"[AI] 客服: {result.final_output}")
    
    # ========== 场景3：英文用户 ==========
    print("\n【场景3】英文用户")
    print("-" * 30)
    
    english_user = UserContext(
        name="John",
        is_vip=False,
        language="English",
    )
    
    result = Runner.run_sync(
        agent,
        "Hello, I need help",
        context=english_user,
    )
    print(f"[User] User: John (English speaker)")
    print(f"[AI] 客服: {result.final_output}")
    
    print("\n" + "=" * 50)
    print("[OK] 动态指令学习完成！")
    print("[Tip] 要点：动态指令让 Agent 可以根据上下文调整行为")
    print("下一步：学习结构化输出")
    print("   python 03_agent/03_structured_output.py")


if __name__ == "__main__":
    main()
