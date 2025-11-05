#!/bin/bash
# 启动脚本

PROJECT_DIR="/www/wwwroot/learning_partner"
VENV_DIR="$PROJECT_DIR/venv"
LOG_DIR="$PROJECT_DIR/logs"

# 确保日志目录存在
mkdir -p "$LOG_DIR"

# 激活虚拟环境
source "$VENV_DIR/bin/activate"

# 切换到项目目录
cd "$PROJECT_DIR"

# 启动 Gunicorn
echo "正在启动 Gunicorn..."
gunicorn -c gunicorn_config.py app:app

echo "启动完成！"
