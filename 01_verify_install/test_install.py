"""
第0步：验证 SDK 安装

运行方式：
    python test_install.py

预期输出：
    [OK] SDK 安装成功！
    Agent 回复: Hello! (或类似回复)

如果报错：
    - 确认已安装 openai-agents: pip install openai-agents
    - 确认 .env 文件中有有效的 OPENAI_API_KEY
"""

import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # 导入 DeepSeek 配置

def main():
    print("=" * 50)
    print("OpenAI Agents SDK 安装验证")
    print("=" * 50)
    print()

    # 检查1: 导入模块
    print("[1] 检查模块导入...")
    try:
        from agents import Agent, Runner, function_tool
        print("   [OK] agents 模块导入成功")
    except ImportError as e:
        print(f"   [ERROR] 导入失败: {e}")
        print("   [Tip] 请运行: pip install openai-agents")
        return False

    # 检查2: 检查 API Key
    print("\n[2] 检查 API Key...")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("   [ERROR] 未找到 OPENAI_API_KEY")
        print("   [Tip] 请在 .env 文件中配置你的 API Key")
        return False
    if api_key == "sk-your-deepseek-api-key-here":
        print("   [ERROR] API Key 还是默认值")
        print("   [Tip] 请编辑 .env 文件，填入真实的 API Key")
        return False
    # 只显示 key 的前8位
    masked_key = api_key[:8] + "..." + api_key[-4:]
    print(f"   [OK] API Key 已配置: {masked_key}")

    # 检查3: 测试 API 调用
    print("\n[AI] 测试 API 调用...")
    try:
        agent = Agent(
            name="测试助手",
            instructions="用一句话回复'你好'",
        )
        result = Runner.run_sync(agent, "你好")
        print(f"   [OK] Agent 回复: {result.final_output[:50]}...")
    except Exception as e:
        print(f"   [ERROR] API 调用失败: {e}")
        print("   [Tip] 请检查:")
        print("      - 网络连接是否正常")
        print("      - API Key 是否有效")
        print("      - OpenAI 账户是否有余额")
        return False

    print()
    print("=" * 50)
    print("[OK] 所有检查通过！环境已准备就绪")
    print("=" * 50)
    print()
    print("下一步：运行第一个示例")
    print("   python 01_hello_world/hello_world.py")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
