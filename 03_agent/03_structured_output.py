"""
第2步 - Part 3：结构化输出

学习如何让 Agent 返回结构化的数据（JSON/对象），而不是纯文本。
这在需要从 Agent 输出中提取特定信息时非常有用。

运行方式：
    python structured_output.py
"""

import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # 导入 DeepSeek 配置

from pydantic import BaseModel, ValidationError
from agents import Agent, Runner


# ========== 定义输出结构 ==========
class MeetingInfo(BaseModel):
    """会议信息结构"""
    title: str           # 会议主题
    date: str            # 日期时间
    participants: list[str]  # 参与者列表
    location: str = "未指定"  # 地点（可选）


class ProductInfo(BaseModel):
    """产品信息结构"""
    name: str            # 产品名称
    price: float         # 价格
    features: list[str]  # 功能特点
    in_stock: bool       # 是否有货


class SentimentResult(BaseModel):
    """情感分析结果"""
    text: str            # 原文
    sentiment: str       # 情感：正面/负面/中性
    confidence: float    # 置信度 0-1
    keywords: list[str]  # 关键词


# ========== 示例1：会议信息提取 ==========
def extract_meeting():
    print("\n【示例1】提取会议信息")
    print("-" * 30)

    # 注意：这里没有用 Agent 的 output_type 参数，因为 DeepSeek 不支持 json_schema。
    # 理想写法（OpenAI 模型）：
    #   agent = Agent(output_type=MeetingInfo)  → result.final_output 直接是 MeetingInfo 对象
    # 
    # 当前写法（DeepSeek 兼容）：
    #   在 instructions 中描述 JSON 格式 → result.final_output 是 JSON 字符串
    #   → 用 model_validate_json() 手动转为 MeetingInfo 对象
    agent = Agent(
        name="会议提取器",
        instructions="""从文本中提取会议信息，严格按以下 JSON 格式返回（只返回 JSON，不要其他内容）：
{
  "title": "会议主题",
  "date": "日期和时间",
  "participants": ["参与者1", "参与者2"],
  "location": "地点"
}""",
        model="deepseek-v4-flash",
        #output_type = MeetingInfo
    )

    text = "明天下午3点和张三、李四在会议室A开产品评审会"
    result = Runner.run_sync(agent, text)

    # 手动解析 JSON 为 Pydantic 对象
    try:
        meeting = MeetingInfo.model_validate_json(result.final_output)
        print(f"原文: {text}")
        print(f"\n提取结果:")
        print(f"  主题: {meeting.title}")
        print(f"  日期: {meeting.date}")
        print(f"  参与者: {meeting.participants}")
        print(f"  地点: {meeting.location}")
    except ValidationError as e:
        print(f"[!] 解析失败: {e}")
        print(f"原始输出: {result.final_output}")


# ========== 示例2：产品信息提取 ==========
def extract_product():
    print("\n【示例2】提取产品信息")
    print("-" * 30)

    agent = Agent(
        name="产品分析器",
        instructions="""从产品描述中提取信息，严格按以下 JSON 格式返回（只返回 JSON，不要其他内容）：
{
  "name": "产品名称",
  "price": 价格数字,
  "features": ["特点1", "特点2"],
  "in_stock": true或false
}""",
        model="deepseek-v4-flash",
    )

    text = """
    iPhone 16 Pro 售价7999元起，主要特点包括：
    A18 Pro芯片、4800万像素相机系统、钛金属边框、
    支持WiFi 7和蓝牙5.3。目前有货。
    """

    result = Runner.run_sync(agent, text)
    try:
        product = ProductInfo.model_validate_json(result.final_output)
        print(f"原文: {text[:50]}...")
        print(f"\n提取结果:")
        print(f"  名称: {product.name}")
        print(f"  价格: ¥{product.price}")
        print(f"  特点: {', '.join(product.features[:3])}...")
        print(f"  有货: {'是' if product.in_stock else '否'}")
    except ValidationError as e:
        print(f"[!] 解析失败: {e}")
        print(f"原始输出: {result.final_output}")


# ========== 示例3：情感分析 ==========
def analyze_sentiment():
    print("\n【示例3】情感分析")
    print("-" * 30)

    agent = Agent(
        name="情感分析师",
        instructions="""分析文本情感，严格按以下 JSON 格式返回（只返回 JSON，不要其他内容）：
{
  "text": "原文",
  "sentiment": "正面/负面/中性",
  "confidence": 0.0到1.0之间的数字,
  "keywords": ["关键词1", "关键词2"]
}""",
        model="deepseek-v4-flash",
    )

    texts = [
        "这个产品太棒了，我非常喜欢！",
        "质量很差，完全不能用，退货！",
        "一般般吧，没什么特别的。",
    ]

    for text in texts:
        result = Runner.run_sync(agent, text)
        try:
            sentiment = SentimentResult.model_validate_json(result.final_output)

            emoji = {"正面": "😊", "负面": "😞", "中性": "😐"}.get(sentiment.sentiment, "🤔")
            print(f"\n  {emoji} 原文: {text}")
            print(f"     情感: {sentiment.sentiment} (置信度: {sentiment.confidence:.2f})")
        except ValidationError as e:
            print(f"\n  [!] 解析失败: {e}")
            print(f"     原始输出: {result.final_output}")


# ========== 主程序 ==========
def main():
    print("\n>> 结构化输出 - 让 Agent 返回结构化数据")
    print("=" * 50)

    extract_meeting()
    extract_product()
    analyze_sentiment()

    print("\n" + "=" * 50)
    print("[OK] 结构化输出学习完成！")
    print("[Tip] 要点：通过在 instructions 中描述 JSON 格式来获取结构化数据")
    print("[Tip] 注意：使用 output_type 需要模型支持 json_schema（DeepSeek 暂不支持）")
    print("\n下一步：学习 Runner 的不同运行方式")
    print("   python 04_runner/01_async_run.py")


if __name__ == "__main__":
    main()
