"""
Gunicorn 配置文件
用于生产环境部署
"""
import multiprocessing
import os

# 工作进程数（建议：CPU核心数 * 2 + 1）
workers = multiprocessing.cpu_count() * 2 + 1

# 工作进程类型（sync 同步 / gevent 异步）
worker_class = 'sync'

# 每个工作进程的线程数
threads = 2

# 绑定地址和端口
bind = '127.0.0.1:8080'

# 进程名称
proc_name = 'learning_partner'

# 守护进程（后台运行）
daemon = False

# PID 文件路径
pidfile = '/www/wwwroot/learning_partner/logs/gunicorn.pid'

# 日志配置
accesslog = '/www/wwwroot/learning_partner/logs/gunicorn_access.log'
errorlog = '/www/wwwroot/learning_partner/logs/gunicorn_error.log'
loglevel = 'info'

# 访问日志格式
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# 工作目录
chdir = '/www/wwwroot/learning_partner'

# 最大请求数（处理后自动重启worker，防止内存泄漏）
max_requests = 1000
max_requests_jitter = 50

# 超时时间（秒）
timeout = 120
graceful_timeout = 30
keepalive = 5

# 预加载应用（节省内存，但重启时需要reload）
preload_app = True

# 工作进程临时目录
worker_tmp_dir = '/dev/shm'

# SSL（如果需要直接由 Gunicorn 处理 HTTPS）
# keyfile = '/path/to/ssl/key.pem'
# certfile = '/path/to/ssl/cert.pem'

# 环境变量
raw_env = [
    'LANG=zh_CN.UTF-8',
    'LC_ALL=zh_CN.UTF-8',
]

# 回调函数
def on_starting(server):
    """服务启动时"""
    print("Gunicorn 正在启动...")

def on_reload(server):
    """配置重载时"""
    print("Gunicorn 配置已重载")

def worker_int(worker):
    """工作进程接收到 INT 信号时"""
    print(f"Worker {worker.pid} 收到中断信号")

def post_fork(server, worker):
    """工作进程 fork 后"""
    print(f"Worker {worker.pid} 已启动")

def pre_exec(server):
    """服务重启前"""
    print("Gunicorn 准备重启...")

def when_ready(server):
    """服务就绪时"""
    print(f"Gunicorn 已就绪，监听: {bind}")
    print(f"工作进程数: {workers}")
    print(f"PID 文件: {pidfile}")
