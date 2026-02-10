#!/bin/bash

echo "========================================"
echo "   AnythingAuto 自动化工作流平台"
echo "========================================"
echo

cd "$(dirname "$0")"

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未找到Python3，请先安装"
    echo "Ubuntu: sudo apt install python3 python3-pip python3-venv"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "backend/venv" ]; then
    echo "[信息] 创建Python虚拟环境..."
    cd backend
    python3 -m venv venv
    cd ..
fi

# 激活虚拟环境并安装依赖
echo "[信息] 安装后端依赖..."
source backend/venv/bin/activate
pip install -r backend/requirements.txt -q

# 检查.env文件
if [ ! -f "backend/.env" ]; then
    echo "[信息] 创建配置文件..."
    cp backend/.env.example backend/.env
    echo
    echo "========================================"
    echo " 请编辑 backend/.env 配置文件"
    echo " 至少需要设置 DISCORD_WEBHOOK_URL"
    echo "========================================"
    echo
fi

# 启动后端
echo
echo "[信息] 启动AnythingAuto服务..."
echo "[信息] 访问地址: http://localhost:8000"
echo "[信息] 按 Ctrl+C 停止服务"
echo
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
