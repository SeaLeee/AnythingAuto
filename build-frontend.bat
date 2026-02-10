@echo off
chcp 65001 >nul
title AnythingAuto - 构建前端

echo ========================================
echo    构建前端
echo ========================================
echo.

cd /d %~dp0\frontend

:: 检查Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Node.js，请先安装
    echo 下载地址: https://nodejs.org/
    pause
    exit /b 1
)

:: 安装依赖
if not exist "node_modules" (
    echo [信息] 安装前端依赖...
    npm install
)

:: 构建
echo [信息] 构建前端...
npm run build

echo.
echo [完成] 前端已构建到 frontend/dist 目录
echo [信息] 现在可以运行 start.bat 启动服务
pause
