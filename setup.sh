#!/bin/bash
# OpenAI Agents SDK 学习项目 - 一键搭建脚本（DeepSeek 版）
# 使用方法: bash setup.sh

set -e  # 遇到错误立即退出

echo "🚀 开始搭建 OpenAI Agents SDK 学习环境（DeepSeek 版）..."
echo ""

# 检查 Python 版本
echo "📋 检查 Python 版本..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python 版本: $PYTHON_VERSION"

# 检查版本是否 >= 3.10
MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
if [ "$MAJOR" -lt 3 ] || ([ "$MAJOR" -eq 3 ] && [ "$MINOR" -lt 10 ]); then
    echo "❌ Python 版本需要 3.10 或更高，当前版本: $PYTHON_VERSION"
    exit 1
fi
echo "   ✅ Python 版本符合要求"
echo ""

# 创建虚拟环境
echo "📦 创建虚拟环境..."
if [ -d "venv" ]; then
    echo "   ⚠️  venv 目录已存在，跳过创建"
else
    python3 -m venv venv
    echo "   ✅ 虚拟环境创建成功"
fi
echo ""

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate
echo "   ✅ 虚拟环境已激活: $(which python)"
echo ""

# 安装依赖
echo "📥 安装依赖..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "   ✅ 依赖安装完成"
echo ""

# 创建 .env 文件
if [ ! -f ".env" ]; then
    echo "📝 创建 .env 配置文件..."
    cp .env.example .env
    echo "   ✅ .env 文件已创建"
    echo ""
    echo "   ⚠️  重要：请编辑 .env 文件，填入你的 DeepSeek API Key"
    echo "   📍 获取地址: https://platform.deepseek.com/api_keys"
    echo "   📍 文件位置: $(pwd)/.env"
else
    echo "📝 .env 文件已存在，跳过创建"
fi
echo ""

# 验证安装
echo "🔍 验证安装..."
python -c "from agents import Agent; print('   ✅ openai-agents 导入成功')" 2>/dev/null || {
    echo "   ❌ openai-agents 导入失败"
    exit 1
}
python -c "from dotenv import load_dotenv; print('   ✅ python-dotenv 导入成功')" 2>/dev/null || {
    echo "   ❌ python-dotenv 导入失败"
    exit 1
}
python -c "from openai import AsyncOpenAI; print('   ✅ openai 导入成功')" 2>/dev/null || {
    echo "   ❌ openai 导入失败"
    exit 1
}
echo ""

echo "========================================"
echo "✅ 环境搭建完成！"
echo "========================================"
echo ""
echo "下一步："
echo "1. 编辑 .env 文件，填入你的 DeepSeek API Key"
echo "   nano .env  # 或用你喜欢的编辑器"
echo "   📍 获取地址: https://platform.deepseek.com/api_keys"
echo ""
echo "2. 激活虚拟环境（如果还没激活）"
echo "   source venv/bin/activate"
echo ""
echo "3. 验证环境"
echo "   python 00_verify_install/test_install.py"
echo ""
echo "4. 开始学习！"
echo "   python 01_hello_world/hello_world.py"
echo ""
