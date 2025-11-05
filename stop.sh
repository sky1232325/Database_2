#!/bin/bash
# 停止脚本

PID_FILE="/www/wwwroot/learning_partner/logs/gunicorn.pid"

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    echo "正在停止 Gunicorn (PID: $PID)..."
    kill -TERM "$PID"
    
    # 等待进程结束
    sleep 2
    
    # 强制杀死残留进程
    if ps -p "$PID" > /dev/null 2>&1; then
        echo "强制停止..."
        kill -9 "$PID"
    fi
    
    rm -f "$PID_FILE"
    echo "已停止！"
else
    echo "PID 文件不存在，尝试查找进程..."
    pkill -f "gunicorn.*learning_partner"
    echo "已尝试停止所有相关进程"
fi
