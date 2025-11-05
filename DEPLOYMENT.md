# 宝塔面板部署指南

本文档详细说明如何将智能学习伙伴系统部署到安装了宝塔面板的服务器上。

## 前置要求

- 宝塔 Linux 面板 7.x 或更高版本
- Python 3.8+ 环境
- MySQL 5.7+ 或 MariaDB 10.3+
- Nginx（宝塔已内置）

---

## 一、环境准备

### 1.1 安装 Python 环境

在宝塔面板中：
1. 软件商店 → 搜索 "Python项目管理器"
2. 安装 Python 3.8 或更高版本
3. 或通过 SSH 手动安装：

```bash
# CentOS/RHEL
sudo yum install python3 python3-pip python3-devel

# Ubuntu/Debian
sudo apt-get update
sudo apt-get install python3 python3-pip python3-venv python3-dev

# 安装 MySQL 客户端开发库（mysqlclient 依赖）
# CentOS/RHEL
sudo yum install mysql-devel gcc

# Ubuntu/Debian
sudo apt-get install libmysqlclient-dev gcc
```

### 1.2 创建 MySQL 数据库

在宝塔面板中：
1. 数据库 → 添加数据库
2. 数据库名：`learning_partner`
3. 用户名：`learning_user`（或自定义）
4. 密码：设置强密码并记录
5. 访问权限：本地服务器（127.0.0.1）

---

## 二、上传项目文件

### 2.1 创建项目目录

```bash
# SSH 登录服务器后执行
cd /www/wwwroot
mkdir learning_partner
cd learning_partner
```

或通过宝塔面板：文件 → /www/wwwroot → 新建目录 `learning_partner`

### 2.2 上传项目

方式 1：使用宝塔文件管理器上传压缩包后解压

方式 2：使用 Git 拉取（推荐）
```bash
cd /www/wwwroot/learning_partner
git clone <你的仓库地址> .
```

方式 3：使用 SFTP 工具（如 FileZilla）上传全部文件

---

## 三、配置项目环境

### 3.1 创建虚拟环境

```bash
cd /www/wwwroot/learning_partner
python3 -m venv venv
source venv/bin/activate  # 激活虚拟环境
```

### 3.2 安装 Python 依赖

```bash
# 确保虚拟环境已激活（提示符前有 (venv)）
pip install --upgrade pip
pip install -r requirements.txt

# 如果 mysqlclient 安装失败，先安装系统依赖：
# CentOS: sudo yum install mysql-devel gcc
# Ubuntu: sudo apt-get install libmysqlclient-dev gcc
```

### 3.3 配置环境变量

在项目根目录创建 `.env` 文件：

```bash
cd /www/wwwroot/learning_partner
nano .env  # 或使用宝塔面板文件管理器编辑
```

填入以下内容（根据实际情况修改）：

```env
# Flask 配置
SECRET_KEY=your-secret-key-change-this-in-production-min-32-chars
FLASK_DEBUG=0

# MySQL 数据库配置
MYSQL_HOST=127.0.0.1
MYSQL_USER=learning_user
MYSQL_PASSWORD=your_database_password
MYSQL_DB=learning_partner

# AI API 配置（可选，如不使用 AI 功能可留空）
GITEE_AI_API_KEY=your_gitee_ai_api_key
GITEE_AI_BASE_URL=https://ai.gitee.com/v1
AI_MODEL=DeepSeek-V3_1

# 应用信息
APP_NAME=智能学习伙伴系统
APP_VERSION=1.0.0

# B站视频提取模式
BILIBILI_USE_FAST_MODE=1
```

**重要提示：**
- `SECRET_KEY` 必须修改为随机字符串（至少 32 位）
- 生成随机密钥：`python3 -c "import secrets; print(secrets.token_hex(32))"`
- 数据库密码与宝塔创建数据库时设置的一致

### 3.4 初始化数据库

```bash
# 激活虚拟环境
source /www/wwwroot/learning_partner/venv/bin/activate

# 运行应用进行数据库初始化（会自动创建所有表）
cd /www/wwwroot/learning_partner
python3 app.py
# 看到 "Database initialized successfully" 后按 Ctrl+C 停止

# 或手动执行 SQL 导入（如果有 schema.sql）
# mysql -u learning_user -p learning_partner < schema.sql
```

### 3.5 设置文件权限

```bash
cd /www/wwwroot/learning_partner
# 设置项目目录权限
chown -R www:www /www/wwwroot/learning_partner
chmod -R 755 /www/wwwroot/learning_partner

# 确保这些目录可写
chmod -R 775 uploads/
chmod -R 775 downloads/
chmod -R 775 static/uploads/
chmod -R 775 static/thumbnails/
```

---

## 四、配置 Gunicorn 启动

### 4.1 创建 Gunicorn 配置文件

在项目根目录创建 `gunicorn_config.py`：

```bash
nano /www/wwwroot/learning_partner/gunicorn_config.py
```

内容已自动创建，见项目根目录的 `gunicorn_config.py` 文件。

### 4.2 创建启动脚本

创建 `start.sh`：

```bash
nano /www/wwwroot/learning_partner/start.sh
```

内容已自动创建，见项目根目录的 `start.sh` 文件。

设置执行权限：
```bash
chmod +x /www/wwwroot/learning_partner/start.sh
```

### 4.3 创建停止脚本

创建 `stop.sh`：

```bash
nano /www/wwwroot/learning_partner/stop.sh
```

内容已自动创建，见项目根目录的 `stop.sh` 文件。

设置执行权限：
```bash
chmod +x /www/wwwroot/learning_partner/stop.sh
```

---

## 五、配置 Nginx 反向代理

### 5.1 通过宝塔面板配置（推荐）

1. 宝塔面板 → 网站 → 添加站点
   - 域名：`your-domain.com`（或服务器 IP）
   - 根目录：`/www/wwwroot/learning_partner`（仅占位，不实际使用）
   - PHP 版本：纯静态
   - 创建 FTP：否
   - 创建数据库：否（已创建）

2. 点击站点名 → 设置 → 配置文件
3. 替换为以下 Nginx 配置（见下方 5.2）

### 5.2 Nginx 配置示例

```nginx
server {
    listen 80;
    server_name your-domain.com;  # 修改为你的域名或服务器 IP
    
    # 项目根目录
    root /www/wwwroot/learning_partner;
    
    # 访问日志
    access_log /www/wwwlogs/learning_partner_access.log;
    error_log /www/wwwlogs/learning_partner_error.log;
    
    # 客户端最大上传大小
    client_max_body_size 20M;
    
    # 静态文件直接由 Nginx 处理
    location /static/ {
        alias /www/wwwroot/learning_partner/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    location /uploads/ {
        alias /www/wwwroot/learning_partner/uploads/;
        expires 7d;
    }
    
    location /downloads/ {
        alias /www/wwwroot/learning_partner/downloads/;
        internal;  # 仅内部访问，防止直接下载
    }
    
    # 动态请求代理到 Gunicorn
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket 支持（如果需要）
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        # 超时设置
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }
    
    # 禁止访问敏感文件
    location ~ /\. {
        deny all;
    }
    
    location ~ \.(env|git|py|sh|md|txt)$ {
        deny all;
    }
}
```

### 5.3 启用 HTTPS（可选但推荐）

1. 宝塔面板 → 网站 → 你的站点 → SSL
2. 选择 Let's Encrypt 免费证书或上传自有证书
3. 勾选"强制 HTTPS"

---

## 六、使用 Supervisor 管理进程（推荐）

### 6.1 安装 Supervisor

```bash
# 通过宝塔安装
宝塔面板 → 软件商店 → 搜索 "Supervisor" → 安装

# 或通过命令行
pip3 install supervisor
```

### 6.2 添加 Supervisor 配置

宝塔面板 → Supervisor → 添加守护进程：

- 名称：`learning_partner`
- 启动用户：`www`
- 运行目录：`/www/wwwroot/learning_partner`
- 启动命令：`/www/wwwroot/learning_partner/start.sh`
- 进程数量：1

或手动创建配置文件 `/etc/supervisor/conf.d/learning_partner.conf`：

内容已自动创建，见项目根目录的 `supervisor.conf` 文件。

重载 Supervisor：
```bash
supervisorctl reread
supervisorctl update
supervisorctl start learning_partner
```

---

## 七、启动应用

### 7.1 使用 Supervisor 启动（推荐）

```bash
supervisorctl start learning_partner
supervisorctl status learning_partner  # 查看状态
```

### 7.2 手动启动（测试）

```bash
cd /www/wwwroot/learning_partner
./start.sh
```

查看日志：
```bash
tail -f logs/gunicorn_access.log
tail -f logs/gunicorn_error.log
```

停止应用：
```bash
./stop.sh
```

---

## 八、验证部署

### 8.1 检查服务状态

```bash
# 检查 Gunicorn 进程
ps aux | grep gunicorn

# 检查端口监听
netstat -tlnp | grep 8080

# 查看 Supervisor 状态
supervisorctl status learning_partner
```

### 8.2 访问应用

在浏览器访问：
- `http://your-domain.com` 或 `http://your-server-ip`
- 应看到登录/注册页面

### 8.3 创建管理员账号

首次访问时注册账号，第一个注册用户默认为管理员。

或通过数据库手动设置：
```sql
USE learning_partner;
UPDATE users SET role = 'admin' WHERE username = 'your_username';
```

---

## 九、常见问题排查

### 9.1 数据库连接失败

- 检查 `.env` 中数据库配置是否正确
- 确认 MySQL 服务运行中：`systemctl status mysqld`
- 测试连接：`mysql -u learning_user -p learning_partner`

### 9.2 静态文件 404

- 检查 Nginx 配置中 `/static/` 路径是否正确
- 确认文件权限：`ls -la /www/wwwroot/learning_partner/static/`
- 重载 Nginx：`nginx -s reload`

### 9.3 Gunicorn 启动失败

查看错误日志：
```bash
tail -f /www/wwwroot/learning_partner/logs/gunicorn_error.log
```

常见原因：
- 虚拟环境未激活
- 端口 8080 被占用：`lsof -i :8080`
- Python 依赖未完整安装：`pip install -r requirements.txt`

### 9.4 权限问题

```bash
# 重置项目权限
chown -R www:www /www/wwwroot/learning_partner
chmod -R 755 /www/wwwroot/learning_partner
chmod -R 775 uploads/ downloads/ static/uploads/ static/thumbnails/
```

### 9.5 AI 功能不可用

- 检查 `.env` 中 `GITEE_AI_API_KEY` 是否配置
- 测试 API 连通性：
```bash
curl -X POST https://ai.gitee.com/v1/chat/completions \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"DeepSeek-V3_1","messages":[{"role":"user","content":"测试"}]}'
```

---

## 十、日常维护

### 10.1 查看日志

```bash
# 应用日志
tail -f /www/wwwroot/learning_partner/logs/gunicorn_error.log

# Nginx 日志
tail -f /www/wwwlogs/learning_partner_access.log
tail -f /www/wwwlogs/learning_partner_error.log

# Supervisor 日志（如使用）
tail -f /var/log/supervisor/learning_partner_stderr.log
```

### 10.2 重启应用

```bash
# 使用 Supervisor
supervisorctl restart learning_partner

# 手动重启
./stop.sh && ./start.sh
```

### 10.3 更新代码

```bash
cd /www/wwwroot/learning_partner

# Git 拉取最新代码
git pull

# 重新安装依赖（如有更新）
source venv/bin/activate
pip install -r requirements.txt

# 重启应用
supervisorctl restart learning_partner
```

### 10.4 数据库备份

宝塔面板 → 数据库 → 选择 `learning_partner` → 备份

或命令行：
```bash
mysqldump -u learning_user -p learning_partner > backup_$(date +%Y%m%d).sql
```

---

## 十一、性能优化建议

### 11.1 Gunicorn 工作进程数调优

编辑 `gunicorn_config.py`：
```python
# 建议：workers = (CPU核心数 * 2) + 1
# 例如 4 核 CPU：workers = 9
workers = 9
```

### 11.2 启用 Nginx 缓存

在 Nginx 配置中添加：
```nginx
# 静态文件缓存
location ~* \.(jpg|jpeg|png|gif|ico|css|js|woff|woff2|ttf)$ {
    expires 30d;
    add_header Cache-Control "public, immutable";
}
```

### 11.3 MySQL 连接池优化

已在 `app.py` 中实现自动重连，无需额外配置。

### 11.4 启用 gzip 压缩

宝塔面板 → 网站 → 你的站点 → 配置文件，添加：
```nginx
gzip on;
gzip_types text/plain text/css application/json application/javascript text/xml application/xml;
gzip_min_length 1000;
```

---

## 十二、安全加固

### 12.1 防火墙配置

```bash
# 仅开放必要端口（宝塔已配置）
# HTTP: 80, HTTPS: 443, SSH: 22, 宝塔面板: 8888
```

### 12.2 修改默认端口

建议修改 SSH 和宝塔面板默认端口。

### 12.3 定期更新

```bash
# 更新系统
yum update -y  # CentOS
apt-get update && apt-get upgrade -y  # Ubuntu

# 更新 Python 依赖
pip install --upgrade -r requirements.txt
```

### 12.4 启用 fail2ban

防止暴力破解（宝塔已集成）。

---

## 联系与支持

如遇到部署问题，请检查：
1. 日志文件（见 10.1）
2. 宝塔面板错误提示
3. 项目 GitHub Issues

祝部署顺利！🎉
