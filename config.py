"""
DeepSeek 配置文件

本文件配置 OpenAI Agents SDK 使用 DeepSeek 模型。
所有示例文件都会导入此配置。

配置方式：
1. 在 .env 文件中设置 OPENAI_API_KEY 为你的 DeepSeek API Key
2. 在 .env 文件中设置 OPENAI_BASE_URL=https://api.deepseek.com/v1
3. 本文件会自动读取环境变量并配置 SDK
"""

import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents import set_default_openai_client, set_default_openai_api

# 加载环境变量
load_dotenv()

# 将默认模型设为 deepseek-v4-flash，避免 GPT-5 默认模型自动添加 reasoning_effort 参数
# （DeepSeek 不支持 reasoning_effort 参数）
os.environ.setdefault("OPENAI_DEFAULT_MODEL", "deepseek-v4-flash")

# ========== Monkey-patch: 修复 DeepSeek 与新版 openai SDK 的兼容性 ==========
# openai SDK >=2.45.0 在 InputTokensDetails 中新增了 cache_write_tokens 必填字段，
# 但 DeepSeek API 返回的 usage 数据不包含此字段，导致 Pydantic 验证失败。
# 这里将 cache_write_tokens 改为可选，默认值为 0。
from openai.types.responses import response_usage as _response_usage

# 保存原始 __init__
_original_init = _response_usage.InputTokensDetails.__init__


def _patched_init(self, **data):
    data.setdefault("cache_write_tokens", 0)
    _original_init(self, **data)


_response_usage.InputTokensDetails.__init__ = _patched_init

# 同时修复 model_construct 路径
_original_model_construct = _response_usage.InputTokensDetails.model_construct


@classmethod
def _patched_model_construct(cls, **data):
    data.setdefault("cache_write_tokens", 0)
    return _original_model_construct(**data)


# model_construct 可能不存在于某些版本
if hasattr(_response_usage.InputTokensDetails, "model_construct"):
    _response_usage.InputTokensDetails.model_construct = _patched_model_construct

# ========== Monkey-patch 2: 修复 DeepSeek 不支持 json_schema response_format ==========
# DeepSeek 仅支持 response_format={"type": "json_object"}，不支持 json_schema 类型。
# 当 Agent 使用 output_type 时，SDK 会生成 json_schema 格式，需要转换为 json_object。
from agents.models.chatcmpl_converter import Converter

_original_convert = Converter.convert_response_format


@staticmethod
def _patched_convert_response_format(output_schema):
    result = _original_convert(output_schema)
    if isinstance(result, dict) and result.get("type") == "json_schema":
        return {"type": "json_object"}
    return result


Converter.convert_response_format = _patched_convert_response_format

# ========== 配置 DeepSeek API ==========

# 配置使用 DeepSeek API
# DeepSeek 兼容 OpenAI 的 Chat Completions API
# 需要设置 base_url 为 DeepSeek 的 API 地址
api_key = os.getenv("OPENAI_API_KEY")
base_url = os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1")

# 创建自定义的 OpenAI 客户端
client = AsyncOpenAI(
    api_key=api_key,
    base_url=base_url,
)

# 设置 SDK 使用 Chat Completions API（DeepSeek 兼容）
# 默认是 Responses API，DeepSeek 不支持
set_default_openai_api("chat_completions")

# 设置 SDK 使用自定义客户端
set_default_openai_client(client, use_for_tracing=False)

print("[OK] 已配置使用 DeepSeek 模型")
