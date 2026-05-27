#!/bin/bash
# FastCull 一键启动脚本
# 使用方法: chmod +x run.sh && ./run.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXECUTABLE="$SCRIPT_DIR/dist/FastCull"

if [ ! -f "$EXECUTABLE" ]; then
    echo "错误: 找不到 FastCull 可执行文件"
    echo "请确保 dist/FastCull 存在"
    exit 1
fi

echo "启动 FastCull 极速选片助手..."
echo "服务将在 http://localhost:8000 启动"
echo "按 Ctrl+C 停止服务"
echo ""

"$EXECUTABLE"
