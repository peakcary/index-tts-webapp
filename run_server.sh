#!/bin/bash

echo "🎵 启动 Index-TTS Web 服务..."
echo "================================"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "❌ 虚拟环境不存在，请先运行: python3 -m venv venv"
    exit 1
fi

# 激活虚拟环境
echo "📦 激活虚拟环境..."
source venv/bin/activate

# 检查依赖
echo "🔍 检查依赖..."
python -c "import fastapi, uvicorn" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "⚠️  安装缺失的依赖..."
    pip install fastapi uvicorn python-multipart
fi

# 进入后端目录
cd backend

echo "🚀 启动服务器..."
echo "🌐 访问地址: http://localhost:8000"
echo "📋 按 Ctrl+C 停止服务"
echo "================================"

# 启动服务
python app_simple.py