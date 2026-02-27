#!/bin/bash
# 一键安装脚本

set -e

echo "========================================"
echo "量化研究 Agent 环境安装"
echo "========================================"

# 检查 Python 版本
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "Python 版本: $python_version"

# 创建虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate

# 升级 pip
pip install --upgrade pip -q

# 安装依赖 (使用清华源)
echo "安装依赖..."
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple -q

echo ""
echo "========================================"
echo "安装完成!"
echo "========================================"
echo ""
echo "使用方法:"
echo "  1. 激活环境: source venv/bin/activate"
echo "  2. 启动Agent: python run_agent.py"
echo ""
