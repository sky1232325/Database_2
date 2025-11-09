# 宝塔面板部署快速指南

> 这是一份精简的快速部署步骤，详细说明请查看 [DEPLOYMENT.md](DEPLOYMENT.md)

## 一、准备工作（5分钟）

### 1. 安装必要软件（宝塔面板）

软件商店 → 搜索并安装：
- ✅ **MySQL 5.7+** 或 **MariaDB 10.3+**
- ✅ **Python 项目管理器**
- ✅ **Nginx**（通常已安装）

### 2. 创建数据库

数据库 → 添加数据库：
- 数据库名：`learning_partner`
- 用户名：`learning_user`
- 密码：设置强密码并**记录**
- 访问权限：本地服务器（127.0.0.1）

---

## 二、上传项目（5分钟）

### 方式1：Git 拉取（推荐）

终端（SSH）：
```bash
cd /www/wwwroot
git clone https://github.com/sky1232325/Database_2.git learning_partner
cd learning_partner
```

### 方式2：文件管理器上传

文件 → /www/wwwroot → 新建目录 `learning_partner` → 上传项目文件（或压缩包后解压）

---

## 三、配置环境（10分钟）

### 1. 创建虚拟环境

```bash
cd /www/wwwroot/learning_partner
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

**如果 mysqlclient 安装失败**：
```bash
# CentOS
sudo yum install mysql-devel gcc python3-devel

# Ubuntu/Debian
sudo apt-get install libmysqlclient-dev gcc python3-dev
```

### 2. 配置环境变量

复制模板并编辑：
```bash
cp .env.example .env
nano .env  # 或使用宝塔文件管理器编辑
```

**必须修改的配置**：
```env
# 生成随机密钥：python3 -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=your-generated-secret-key-here

# 数据库配置（与宝塔创建的数据库一致）
MYSQL_HOST=127.0.0.1
MYSQL_USER=learning_user
MYSQL_PASSWORD=your_database_password
MYSQL_DB=learning_partner

# 调试模式（生产环境必须为 0）
FLASK_DEBUG=0

# AI API Key（可选，不使用AI功能可留空）
GITEE_AI_API_KEY=
```

### 3. 初始化数据库

```bash
source venv/bin/activate
python3 app.py
# 看到 "Database initialized successfully" 后按 Ctrl+C 停止
```

### 4. 设置权限

```bash
chown -R www:www /www/wwwroot/learning_partner
chmod -R 755 /www/wwwroot/learning_partner
chmod -R 775 uploads/ downloads/ static/uploads/ static/thumbnails/
mkdir -p logs
chmod -R 775 logs/
```

---

## 四、启动项目（2分钟）

### 🥇 方式一：网站页面添加 Python 项目（最简单）

1. **宝塔面板 → 网站 → 添加站点**

2. **选择"Python项目"标签页**

3. **填写配置**：
   - 域名：`your-domain.com`（或服务器IP）
   - 项目名称：`learning_partner`
   - 项目路径：`/www/wwwroot/learning_partner`
   - 项目端口：`8080`
   - 启动文件名：`app.py`
   - 框架：`Flask`
   - Python版本：`3.8+`
   - 是否安装模块：✅ 勾选

4. **点击"提交"** - 宝塔自动完成：
   - ✅ 创建虚拟环境
   - ✅ 安装依赖
   - ✅ 配置 Nginx
   - ✅ 启动项目

5. **完成！** 网站列表显示"运行中"

---

### 🥈 方式二：Python 项目管理器（备选）

1. **软件商店 → Python 项目管理器 → 安装**

### 🥈 方式二：Python 项目管理器（备选）

1. **软件商店 → Python 项目管理器 → 安装**

2. **添加项目**，填写：
   - 项目名称：`learning_partner`
   - 项目路径：`/www/wwwroot/learning_partner`
   - 启动文件：`app.py`
   - 端口：`8080`
   - Python版本：Python 3.8+
   - 运行方式：**Gunicorn**
   - 进程数：`4`
   - 开机启动：✅ 勾选

3. **点击"提交"后，点击"启动"**

---

**推荐**：优先使用方式一（网站页面），更简单且自动配置 Nginx！

---

## 五、配置反向代理（如使用方式一可跳过）

> **注意**：如果使用方式一（网站页面 Python 项目），Nginx 已自动配置，可跳过此步骤！

### 如使用方式二，需要手动配置 Nginx

网站 → 添加站点：
- 域名：`your-domain.com`（或服务器IP）
- 根目录：`/www/wwwroot/learning_partner`（占位即可）
- PHP版本：纯静态

### 2. 配置反向代理

点击站点名 → 设置 → 配置文件，**替换为**：

```nginx
server {
    listen 80;
    server_name your-domain.com;  # 修改为你的域名或IP
    
    root /www/wwwroot/learning_partner;
    
    access_log /www/wwwlogs/learning_partner_access.log;
    error_log /www/wwwlogs/learning_partner_error.log;
    
    client_max_body_size 20M;
    
    # 静态文件
    location /static/ {
        alias /www/wwwroot/learning_partner/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    location /uploads/ {
        alias /www/wwwroot/learning_partner/uploads/;
        expires 7d;
    }
    
    # 反向代理到 Gunicorn
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }
    
    # 安全防护
    location ~ /\. {
        deny all;
    }
    
    location ~ \.(env|git|py|sh|md|conf)$ {
        deny all;
    }
    
    # Gzip 压缩
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml;
}
```

3. **保存并重载配置**

---

## 六、验证部署（2分钟）

### 1. 检查项目状态

Python 项目管理器 → 查看状态：应显示"运行中"

### 2. 访问网站

浏览器打开：`http://your-domain.com` 或 `http://your-server-ip`

应看到登录/注册页面 ✅

### 3. 注册管理员

点击"注册"，创建第一个账号（自动成为管理员）

---

## 七、启用 HTTPS（可选，5分钟）

网站 → 你的站点 → SSL：
1. 选择 **Let's Encrypt**
2. 输入域名和邮箱
3. 点击"申请"
4. 申请成功后勾选 ✅ **强制 HTTPS**

---

## 常见问题

### ❌ 项目启动失败

**查看日志**：Python 项目管理器 → 点击项目 → "日志"

**常见原因**：
- 虚拟环境未创建 → 重新执行第三步
- 依赖未安装完整 → `pip install -r requirements.txt`
- 端口被占用 → 修改 `gunicorn_config.py` 端口号
- .env 配置错误 → 检查数据库密码、SECRET_KEY

### ❌ 数据库连接失败

- 检查 MySQL 是否运行：数据库 → MySQL 状态
- 确认 `.env` 中 `MYSQL_HOST=127.0.0.1`（不要用 localhost）
- 测试连接：`mysql -h 127.0.0.1 -u learning_user -p learning_partner`

### ❌ 静态文件 404

- 检查 Nginx 配置中 `/static/` 路径
- 确认权限：`chown -R www:www static/`
- 重载 Nginx：网站 → 设置 → 重载配置

### ❌ 无法上传文件

```bash
chmod -R 775 /www/wwwroot/learning_partner/uploads/
chown -R www:www /www/wwwroot/learning_partner/uploads/
```

---

## 日常管理

### 重启项目

Python 项目管理器 → 找到项目 → 点击"重启"

### 查看日志

Python 项目管理器 → 项目 → "日志"标签

### 备份数据库

数据库 → `learning_partner` → 备份

### 更新代码

```bash
cd /www/wwwroot/learning_partner
git pull
source venv/bin/activate
pip install -r requirements.txt
# 然后在宝塔面板重启项目
```

---

## 需要帮助？

详细文档：[DEPLOYMENT.md](DEPLOYMENT.md)

常见问题在文档第九章 ✅
