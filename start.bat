@echo off
chcp 65001 >nul
title AnythingAuto - 启动服务

echo ========================================
echo    AnythingAuto 自动化工作流平台
echo ========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python 3.9+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

:: 检查Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [警告] 未找到Node.js，前端将无法构建
    echo 下载地址: https://nodejs.org/
)

cd /d %~dp0

:: 检查虚拟环境
if not exist "backend\venv" (
    echo [信息] 创建Python虚拟环境...
    cd backend
    python -m venv venv
    cd ..
)

:: 激活虚拟环境并安装依赖
echo [信息] 安装后端依赖...
call backend\venv\Scripts\activate.bat
pip install -r backend\requirements.txt -q

:: 检查.env文件
if not exist "backend\.env" (
    echo [信息] 创建配置文件...
    copy backend\.env.example backend\.env
    echo.
    echo ========================================
    echo  请编辑 backend\.env 配置文件
    echo  至少需要设置 DISCORD_WEBHOOK_URL
    echo ========================================
    echo.
    notepad backend\.env
)

:: 启动后端
echo.
echo [信息] 启动AnythingAuto服务...
echo [信息] 访问地址: http://localhost:8000
echo [信息] 按 Ctrl+C 停止服务
echo.
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

pause
