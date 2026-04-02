#!/bin/bash
# AI Voice Input - 环境设置脚本

set -e

echo "🤖 AI Voice Input 环境配置"
echo "============================"

# 检测Python版本
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "检测到Python版本: $PYTHON_VERSION"

# 检查是否有Python 3.9
if /usr/local/bin/python3.9 --version >/dev/null 2>&1; then
    PYTHON_CMD="/usr/local/bin/python3.9"
    echo "✓ 使用 Python 3.9"
elif [[ "$PYTHON_VERSION" == "3.9"* ]]; then
    PYTHON_CMD="python3"
    echo "✓ 使用系统Python 3.9"
else
    echo "⚠️  警告: Whisper需要Python 3.9，你的版本是 $PYTHON_VERSION"
    echo "  建议安装Python 3.9: brew install python@3.9"
    PYTHON_CMD="python3"
fi

# 创建虚拟环境
echo ""
echo "📦 创建虚拟环境..."
$PYTHON_CMD -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 升级pip
echo ""
echo "⬆️  升级pip..."
pip install --upgrade pip

# 安装依赖
echo ""
echo "📥 安装依赖 (这可能需要几分钟)..."
pip install -r requirements.txt

# 下载Whisper模型
echo ""
echo "📥 下载Whisper base模型..."
python -c "import whisper; whisper.load_model('base')"

echo ""
echo "============================"
echo "✅ 环境配置完成!"
echo ""
echo "激活环境: source venv/bin/activate"
echo "运行程序: python main.py"
