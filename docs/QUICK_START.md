# 快速启动指南

本文档用于帮助评审或开发者在本地快速启动“学习过程管理系统”。

## 1. 环境要求

- Python 3.11+
- MySQL 8.0+
- pip

如果使用 Docker 方式运行，只需要安装 Docker Desktop 或 Docker Engine。

## 2. 本地启动

安装依赖：

```bash
pip install -r requirements.txt
```

创建数据库：

```sql
CREATE DATABASE learning_partner CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

导入数据库结构：

```bash
mysql -u root -p learning_partner < database_schema.sql
```

复制环境变量示例并按本机数据库配置修改：

```bash
cp .env.example .env
```

启动应用：

```bash
python app.py
```

访问地址：

```text
http://127.0.0.1:8080
```

## 3. Docker 启动

复制 Docker 环境变量：

```bash
cp .env.docker.example .env.docker
```

启动服务：

```bash
docker compose --env-file .env.docker up -d --build
```

查看状态：

```bash
docker compose --env-file .env.docker ps
```

停止服务：

```bash
docker compose --env-file .env.docker down
```

## 4. 核心页面

- 首页：`/`
- 登录：`/auth/login`
- 注册：`/auth/register`
- 工作台：`/dashboard`
- 课程资源：`/video/list`
- 笔记：`/note/list`
- 统计看板：`/stats`

## 5. 参赛材料

比赛提交目录位于：

```text
dist/作品编号-学习过程管理系统-提交材料/
```

详细整理规则见：

```text
docs/4C2025_SUBMISSION_GUIDE.md
```
