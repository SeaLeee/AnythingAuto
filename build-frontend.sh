#!/bin/bash

echo "========================================"
echo "   构建前端"
echo "========================================"
echo

cd "$(dirname "$0")/frontend"

# 检查Node.js
if ! command -v node &> /dev/null; then
    echo "[错误] 未找到Node.js，请先安装"
    exit 1
fi

# 安装依赖
if [ ! -d "node_modules" ]; then
    echo "[信息] 安装前端依赖..."
    npm install
fi

# 构建
echo "[信息] 构建前端..."
npm run build

echo
echo "[完成] 前端已构建到 frontend/dist 目录"
echo "[信息] 现在可以运行 ./start.sh 启动服务"
