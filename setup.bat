@echo off
REM 一键安装脚本 (Windows)

echo ========================================
echo 量化研究 Agent 环境安装
echo ========================================

REM 创建虚拟环境
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
echo 激活虚拟环境...
call venv\Scripts\activate.bat

REM 升级 pip
pip install --upgrade pip -q

REM 安装依赖 (使用清华源)
echo 安装依赖...
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple -q

echo.
echo ========================================
echo 安装完成!
echo ========================================
echo.
echo 使用方法:
echo   1. 激活环境: venv\Scripts\activate
echo   2. 启动Agent: python run_agent.py
echo.
pause
