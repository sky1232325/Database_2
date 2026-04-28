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
AI_MODEL=DeepSeek-V4-Flash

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

## 六、使用宝塔面板启动应用（推荐）

宝塔面板提供了三种简单的方式启动 Python 应用：

### 方式一：网站页面直接添加 Python 项目（⭐最简单推荐）

#### 6.1 一键添加 Python 项目

1. **宝塔面板 → 网站 → 添加站点**

2. **选择"Python项目"**（标签页切换到 Python 项目）

3. **填写项目配置**：
   - **域名**：`your-domain.com`（或服务器 IP 地址）
   - **项目名称**：`learning_partner`
   - **项目路径**：`/www/wwwroot/learning_partner`
   - **项目端口**：`8080`
   - **启动文件名**：`app.py`
   - **框架**：选择 `Flask`
   - **Python版本**：`3.8` 或更高（如未安装会提示安装）
   - **是否安装模块**：✅ 勾选（自动执行 `pip install -r requirements.txt`）
   - **备注**：智能学习伙伴系统

4. **点击"提交"**
   
   宝塔会自动完成：
   - ✅ 创建虚拟环境
   - ✅ 安装项目依赖
   - ✅ 配置 Gunicorn 启动
   - ✅ 设置 Nginx 反向代理
   - ✅ 自动启动项目

5. **等待部署完成**
   - 查看网站列表中项目状态
   - 显示"运行中"即成功 ✅

#### 6.2 管理 Python 项目

在网站列表中找到你的 Python 项目，可进行以下操作：

**查看项目详情**：
- 点击站点名称 → 设置 → Python
- 查看项目路径、端口、版本、框架等信息

**重启项目**：
- 方式1：网站列表 → 点击"重启"按钮
- 方式2：设置 → Python → 重启

**停止/启动项目**：
- 网站列表 → 点击"停止"或"启动"按钮

**查看日志**：
- 设置 → Python → 日志文件
- 可查看应用运行日志和错误信息
- 点击"查看日志"实时监控

**修改项目配置**：
- 设置 → Python → 项目配置
- 可修改：
  - 端口号
  - 进程数
  - Python 版本
  - 启动文件

**配置 SSL 证书**：
- 设置 → SSL
- 选择 Let's Encrypt 一键申请免费证书
- 勾选"强制 HTTPS"

**自定义 Nginx 配置**：
- 设置 → 配置文件
- 可修改反向代理、静态文件等配置

#### 6.3 使用此方式的优势

- ✅ **一键部署**：自动完成所有配置
- ✅ **集成管理**：网站、应用、SSL 统一管理
- ✅ **可视化操作**：无需手动编辑配置文件
- ✅ **自动重启**：异常退出自动重启
- ✅ **日志查看**：实时查看运行状态

---

### 方式二：使用 Python 项目管理器（独立插件）

#### 6.4 安装 Python 项目管理器

1. 宝塔面板 → 软件商店
2. 搜索 "Python项目管理器"
3. 点击安装

#### 6.5 添加项目

1. 宝塔面板 → 软件商店 → Python项目管理器 → 设置
2. 点击 "添加项目"
3. 填写项目信息：
   - **项目名称**：`learning_partner`
   - **项目路径**：`/www/wwwroot/learning_partner`
   - **启动文件**：`app.py`
   - **端口**：`8080`
   - **Python版本**：选择 Python 3.8 或更高
   - **运行方式**：Gunicorn
   - **进程数**：`4`（可根据CPU核心数调整）
   - **是否开机启动**：勾选

4. 点击 "提交"

#### 6.6 管理项目

在 Python 项目管理器中：
- **启动**：点击 "启动" 按钮
- **重启**：点击 "重启" 按钮
- **停止**：点击 "停止" 按钮
- **查看日志**：点击项目名称 → "日志" 标签

---

### 方式三：使用 Supervisor 管理器（传统方式）

#### 6.7 安装 Supervisor 管理器

1. 宝塔面板 → 软件商店
2. 搜索 "Supervisor 管理器"
3. 点击安装

#### 6.8 添加守护进程

1. 宝塔面板 → Supervisor 管理器 → 添加守护进程
2. 填写配置：

**基本配置**：
- **名称**：`learning_partner`
- **启动用户**：`www`
- **运行目录**：`/www/wwwroot/learning_partner`
- **启动命令**：
  ```
  /www/wwwroot/learning_partner/venv/bin/gunicorn -c /www/wwwroot/learning_partner/gunicorn_config.py app:app
  ```
- **进程数量**：`1`

**高级配置**（可选）：
- **自动启动**：勾选
- **自动重启**：勾选
- **日志文件**：
  - 输出日志：`/www/wwwroot/learning_partner/logs/supervisor_stdout.log`
  - 错误日志：`/www/wwwroot/learning_partner/logs/supervisor_stderr.log`

3. 点击 "确定" 保存

#### 6.9 管理进程

在 Supervisor 管理器界面：
- **启动**：点击 "启动" 按钮
- **停止**：点击 "停止" 按钮
- **重启**：点击 "重启" 按钮
- **查看日志**：点击 "日志" 查看运行状态

**注意**：使用 Supervisor 需要先手动创建虚拟环境：
```bash
cd /www/wwwroot/learning_partner
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

### 三种方式对比

| 特性 | 网站页面 Python 项目 | Python 项目管理器 | Supervisor 管理器 |
|------|---------------------|------------------|------------------|
| 易用性 | ⭐⭐⭐⭐⭐ 一键部署 | ⭐⭐⭐⭐ 图形化 | ⭐⭐⭐ 需填写命令 |
| 集成度 | ✅ 网站+应用一体 | 独立管理 | 独立管理 |
| Nginx | ✅ 自动配置 | ❌ 需手动配置 | ❌ 需手动配置 |
| SSL | ✅ 一键申请 | ❌ 需单独配置 | ❌ 需单独配置 |
| 虚拟环境 | ✅ 自动创建 | ✅ 自动创建 | ❌ 需手动创建 |
| 依赖安装 | ✅ 自动安装 | ✅ 自动安装 | ❌ 需手动安装 |
| 适用场景 | ✅ **首选推荐** | 多项目管理 | 有经验用户 |

**建议**：
- 🥇 **首选**：方式一（网站页面 Python 项目）- 最简单快捷
- 🥈 **备选**：方式二（Python 项目管理器）- 功能强大
- 🥉 **可选**：方式三（Supervisor）- 自定义程度高

---

### 两种方式对比

| 特性 | Python 项目管理器 | Supervisor 管理器 |
|------|------------------|------------------|
| 易用性 | ⭐⭐⭐⭐⭐ 图形化配置 | ⭐⭐⭐ 需填写命令 |
| 功能 | 集成项目管理、日志查看 | 通用进程管理 |
| 适用场景 | Python 项目专用 | 所有类型进程 |
| 推荐度 | ✅ 推荐新手使用 | 适合有经验用户 |

**建议**：优先使用 **Python 项目管理器**，更简单直观

---

---

## 七、验证应用启动

### 7.1 检查进程状态

**使用 Python 项目管理器**：
- 宝塔面板 → Python 项目管理器
- 查看项目状态是否为 "运行中"
- 如果显示错误，点击 "日志" 查看详情

**使用 Supervisor 管理器**：
- 宝塔面板 → Supervisor 管理器
- 查看 `learning_partner` 状态
- 应显示为 "RUNNING"

### 7.2 查看日志

**Python 项目管理器**：
- 项目列表 → 点击项目名 → "日志" 标签
- 查看实时输出和错误信息

**Supervisor 管理器**：
- 点击项目 → "日志" 按钮
- 或查看文件：
  ```bash
  tail -f /www/wwwroot/learning_partner/logs/supervisor_stdout.log
  tail -f /www/wwwroot/learning_partner/logs/supervisor_stderr.log
  ```

### 7.3 测试端口监听

SSH 登录服务器后执行：
```bash
# 检查端口 8080 是否被监听
netstat -tlnp | grep 8080

# 或使用 ss 命令
ss -tlnp | grep 8080

# 查看 Gunicorn 进程
ps aux | grep gunicorn
```

应该看到类似输出：
```
tcp    0    0 127.0.0.1:8080    0.0.0.0:*    LISTEN    12345/gunicorn
```

---

## 八、访问应用并验证功能

### 8.1 访问网站

在浏览器中访问：
- **通过域名**：`http://your-domain.com`
- **通过 IP**：`http://your-server-ip`

应该看到登录/注册页面。

### 8.2 创建管理员账号

**首次注册自动成为管理员**：
1. 点击 "注册" 或访问 `/auth/register`
2. 填写用户名、密码等信息
3. 提交后第一个注册的用户自动获得管理员权限

**或通过数据库手动设置**：

1. 宝塔面板 → 数据库 → learning_partner → 管理
2. 执行 SQL：
   ```sql
   UPDATE users SET role = 'admin' WHERE username = 'your_username';
   ```

### 8.3 功能测试

登录后测试以下功能：
- ✅ 添加视频（支持 B站/YouTube 等）
- ✅ 创建笔记
- ✅ AI 助手（需配置 API Key）
- ✅ 学习统计
- ✅ 社区互动

---

## 九、常见问题排查

### 9.1 项目启动失败

**Python 项目管理器中项目显示已停止**：

1. 点击项目 → "日志" 查看错误信息
2. 常见原因：
   - 端口 8080 被占用
   - 虚拟环境未正确创建
   - 依赖包未安装完整
   - .env 配置错误

**解决步骤**：

```bash
# SSH 登录服务器
cd /www/wwwroot/learning_partner

# 检查虚拟环境
ls -la venv/

# 如未创建，手动创建虚拟环境
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 检查端口占用
netstat -tlnp | grep 8080
# 如被占用，修改 gunicorn_config.py 中的端口号

# 测试手动启动
source venv/bin/activate
python3 app.py
# 观察是否有错误提示
```

### 9.2 数据库连接失败

**错误信息**：`(2002) Can't connect to MySQL server` 或 `Access denied`

**宝塔面板排查**：
1. 数据库 → 查看 MySQL 是否运行中
2. 点击 `learning_partner` 数据库 → 权限
3. 确认访问权限包含 `127.0.0.1`

**检查 .env 配置**：
```bash
cat /www/wwwroot/learning_partner/.env | grep MYSQL
```

确认：
- `MYSQL_HOST=127.0.0.1`（不要用 localhost）
- `MYSQL_USER` 与宝塔数据库用户名一致
- `MYSQL_PASSWORD` 正确
- `MYSQL_DB=learning_partner`

**测试数据库连接**：
```bash
mysql -h 127.0.0.1 -u learning_user -p learning_partner
# 输入密码后应能进入数据库
```

### 9.3 静态文件 404

**现象**：网页样式丢失，图片无法显示

**宝塔面板检查 Nginx 配置**：
1. 网站 → 你的站点 → 设置 → 配置文件
2. 确认 `/static/` 路径配置正确：
   ```nginx
   location /static/ {
       alias /www/wwwroot/learning_partner/static/;
       expires 30d;
   }
   ```
3. 保存后点击 "重载配置"

**检查文件权限**：
```bash
ls -la /www/wwwroot/learning_partner/static/
# 应显示 www:www 权限

# 如权限不对，执行：
chown -R www:www /www/wwwroot/learning_partner/static/
chmod -R 755 /www/wwwroot/learning_partner/static/
```

### 9.4 上传文件失败

**错误**：`Permission denied` 或 `Failed to upload`

**设置目录权限**：
```bash
cd /www/wwwroot/learning_partner
chown -R www:www uploads/ downloads/ static/uploads/ static/thumbnails/
chmod -R 775 uploads/ downloads/ static/uploads/ static/thumbnails/
```

**检查 Nginx 上传大小限制**：

宝塔面板 → 网站 → 设置 → 配置文件，确认：
```nginx
client_max_body_size 20M;
```

### 9.5 项目自动停止

**Supervisor 进程异常退出**：

宝塔面板 → Supervisor 管理器 → 查看日志

常见原因：
- 内存不足（检查 `free -h`）
- Python 进程崩溃（查看错误日志）
- 数据库连接池耗尽

**Python 项目管理器自动重启**：
- 已配置自动重启，无需担心
- 如频繁重启，查看日志找出根本原因

### 9.6 AI 功能不可用

**检查 API Key 配置**：
```bash
cat /www/wwwroot/learning_partner/.env | grep AI
```

确认 `GITEE_AI_API_KEY` 已正确填写。

**测试 API 连通性**：
```bash
curl -X POST https://ai.gitee.com/v1/chat/completions \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"DeepSeek-V4-Flash","messages":[{"role":"user","content":"你好"}]}'
```

**在应用中测试**：
- 登录后访问 AI 助手页面
- 发送测试问题
- 查看应用日志是否有 API 错误信息

---

## 十、日常管理与维护

### 10.1 查看应用日志

**通过宝塔面板（推荐）**：

**Python 项目管理器**：
- 软件商店 → Python 项目管理器 → 设置
- 找到项目 → 点击项目名 → "日志" 标签
- 实时查看运行日志和错误信息

**Supervisor 管理器**：
- Supervisor 管理器 → 找到 `learning_partner`
- 点击 "日志" 按钮

**通过 SSH 查看日志文件**：
```bash
# 应用日志
tail -f /www/wwwroot/learning_partner/logs/gunicorn_error.log
tail -f /www/wwwroot/learning_partner/logs/gunicorn_access.log

# Nginx 日志
tail -f /www/wwwlogs/learning_partner_access.log
tail -f /www/wwwlogs/learning_partner_error.log
```

### 10.2 重启应用

**通过宝塔面板（推荐）**：

**Python 项目管理器**：
- 找到项目 → 点击 "重启" 按钮
- 等待状态变为 "运行中"

**Supervisor 管理器**：
- 找到 `learning_partner` → 点击 "重启"

**通过 SSH**：
```bash
# 使用 Supervisor
supervisorctl restart learning_partner

# 或手动重启
cd /www/wwwroot/learning_partner
./stop.sh && ./start.sh
```

### 10.3 停止应用

**通过宝塔面板**：
- Python 项目管理器 / Supervisor 管理器
- 点击 "停止" 按钮

### 10.4 更新代码

**使用 Git 更新**：

```bash
# SSH 登录服务器
cd /www/wwwroot/learning_partner

# 备份当前代码（可选）
cp -r /www/wwwroot/learning_partner /www/backup/learning_partner_$(date +%Y%m%d)

# 拉取最新代码
git pull origin main

# 检查依赖更新
source venv/bin/activate
pip install -r requirements.txt

# 重启应用（宝塔面板操作或命令）
```

**通过宝塔面板重启**：
- Python 项目管理器 → 重启项目

### 10.5 数据库备份

**通过宝塔面板（推荐）**：
1. 数据库 → 找到 `learning_partner`
2. 点击 "备份" 按钮
3. 选择备份类型（完整备份）
4. 点击确定

**设置自动备份**：
1. 计划任务 → 添加任务
2. 任务类型：备份数据库
3. 执行周期：每天 / 每周
4. 数据库：`learning_partner`
5. 保存目录：默认或自定义

**通过 SSH 手动备份**：
```bash
# 创建备份目录
mkdir -p /www/backup/database

# 备份数据库
mysqldump -u learning_user -p learning_partner > /www/backup/database/learning_partner_$(date +%Y%m%d_%H%M%S).sql

# 压缩备份
gzip /www/backup/database/learning_partner_*.sql
```

### 10.6 监控应用状态

**宝塔面板监控**：
1. 首页 → 查看服务器状态
   - CPU 使用率
   - 内存占用
   - 磁盘空间

2. 进程管理
   - 查看 `gunicorn` 进程资源占用
   - 如占用过高，考虑优化或增加服务器配置

**设置异常告警**：
1. 宝塔面板 → 面板设置 → 监控报警
2. 配置邮件/微信/钉钉通知
3. 设置阈值（CPU > 80%、内存 > 90%）

---

## 十一、性能优化建议

### 11.1 Gunicorn 工作进程数调优

**通过 Python 项目管理器调整**：
1. Python 项目管理器 → 找到项目 → 编辑
2. 进程数：调整为 `(CPU核心数 × 2) + 1`
   - 例如 2 核 CPU：设置 5 个进程
   - 例如 4 核 CPU：设置 9 个进程
3. 保存并重启项目

**或修改配置文件**：
编辑 `gunicorn_config.py`：
```python
# 建议：workers = (CPU核心数 * 2) + 1
workers = 9  # 4核CPU示例
```

然后重启应用。

### 11.2 Nginx 静态文件缓存优化

**通过宝塔面板配置**：
1. 网站 → 你的站点 → 设置 → 配置文件
2. 在 `location /static/` 中确认已添加缓存：
   ```nginx
   location /static/ {
       alias /www/wwwroot/learning_partner/static/;
       expires 30d;
       add_header Cache-Control "public, immutable";
   }
   ```
3. 保存并重载配置

### 11.3 启用 Gzip 压缩

**宝塔面板配置**：
1. 网站 → 你的站点 → 设置 → 配置文件
2. 在 `server {}` 块中添加：
   ```nginx
   gzip on;
   gzip_types text/plain text/css application/json application/javascript text/xml application/xml;
   gzip_min_length 1000;
   gzip_comp_level 6;
   ```
3. 保存并重载

### 11.4 MySQL 查询优化

**宝塔面板查看慢查询**：
1. 数据库 → MySQL 管理 → 性能方案
2. 开启慢查询日志
3. 优化慢查询 SQL

**添加索引**（如需要）：
```sql
-- 示例：为常用查询字段添加索引
ALTER TABLE videos ADD INDEX idx_user_status (user_id, status);
ALTER TABLE notes ADD INDEX idx_user_video (user_id, video_id);
```

### 11.5 启用 PHP OpCache（如使用 PHP）

本项目为纯 Python，无需此项。

### 11.6 CDN 加速（可选）

**宝塔 CDN 插件**：
1. 软件商店 → 搜索 "CDN"
2. 安装并配置静态资源 CDN
3. 加速 `/static/` 目录下的资源

**或使用第三方 CDN**：
- 七牛云
- 阿里云 OSS
- 腾讯云 COS

---

## 十二、安全加固

### 12.1 防火墙设置

**宝塔面板配置**：
1. 安全 → 查看已开放端口
2. 确保仅开放必要端口：
   - `80`（HTTP）
   - `443`（HTTPS）
   - `22`（SSH，建议修改默认端口）
   - `8888`（宝塔面板，建议修改）

3. 删除或关闭不必要的端口

**修改 SSH 端口**：
1. 安全 → SSH 端口
2. 修改为非常用端口（如 `56789`）
3. 保存并记住新端口

### 12.2 SSL 证书配置（HTTPS）

**通过宝塔面板申请免费证书**：
1. 网站 → 你的站点 → SSL
2. 选择 "Let's Encrypt"
3. 输入域名和邮箱
4. 点击 "申请"
5. 申请成功后勾选 "强制 HTTPS"

**自动续期**：
- Let's Encrypt 证书有效期 90 天
- 宝塔会自动续期，无需手动操作

### 12.3 防暴力破解

**启用 fail2ban（宝塔已集成）**：
1. 软件商店 → 搜索 "Fail2ban"
2. 安装并启用
3. 配置规则：
   - SSH 登录失败 5 次封禁 1 小时
   - 网站 403/404 异常访问封禁

**宝塔登录安全**：
1. 面板设置 → 安全设置
2. 开启 "登录验证码"
3. 开启 "两步验证"（推荐）
4. 修改默认入口（`/admin` 改为随机路径）

### 12.4 定期更新系统与软件

**宝塔自动更新**：
1. 面板设置 → 自动更新
2. 勾选 "面板自动更新"

**系统更新**（SSH）：
```bash
# CentOS/RHEL
yum update -y

# Ubuntu/Debian
apt-get update && apt-get upgrade -y
```

**Python 依赖更新**：
```bash
cd /www/wwwroot/learning_partner
source venv/bin/activate
pip install --upgrade pip
pip install --upgrade -r requirements.txt
```

### 12.5 数据库安全

**修改 MySQL root 密码**：
1. 数据库 → root密码
2. 设置强密码（大小写+数字+符号，至少 12 位）

**禁止 root 远程登录**：
1. 数据库 → 选择 `root` 用户
2. 访问权限设置为 "本地服务器"

**定期备份数据库**（见 10.5）

### 12.6 应用层安全

**修改 SECRET_KEY**：
确保 `.env` 中的 `SECRET_KEY` 是随机生成的：
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

**禁用调试模式**：
确认 `.env` 中：
```env
FLASK_DEBUG=0
```

**限制文件上传**：
已在 `config.py` 中配置：
- 最大 16MB
- 仅允许安全文件类型

### 12.7 日志审计

**开启访问日志审计**：
1. 网站 → 你的站点 → 日志
2. 定期检查异常访问（大量 404、403）
3. 使用宝塔日志分析工具查找攻击迹象

**监控可疑进程**：
```bash
# 查看当前进程
ps aux | grep -E 'python|gunicorn|mysql'

# 查看网络连接
netstat -tunlp
```

---

## 联系与支持

如遇到部署问题，请检查：
1. 日志文件（见 10.1）
2. 宝塔面板错误提示
3. 项目 GitHub Issues

祝部署顺利！🎉
