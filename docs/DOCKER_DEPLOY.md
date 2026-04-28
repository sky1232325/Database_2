# Docker 部署指南

## 1. 准备 Docker 环境变量

PowerShell:

```powershell
Copy-Item .env.docker.example .env.docker
```

或 Bash:

```bash
cp .env.docker.example .env.docker
```

至少修改这些值：

- `DOCKER_SECRET_KEY`
- `DOCKER_MYSQL_ROOT_PASSWORD`
- `DOCKER_MYSQL_PASSWORD`

## 2. 启动服务

```bash
docker compose --env-file .env.docker up -d --build
```

首次启动时：

- `db` 容器会初始化 MySQL 8
- `database_schema.sql` 会自动导入
- `web` 容器会等待数据库可连接后再启动 Gunicorn

## 3. 查看状态

```bash
docker compose --env-file .env.docker ps
docker compose --env-file .env.docker logs -f web
```

默认访问地址：

- 应用: `http://127.0.0.1:8080`
- MySQL: 仅在 Docker 网络内提供给 Web 容器使用，默认不暴露到宿主机。

## 4. 停止服务

```bash
docker compose --env-file .env.docker down
```

如果要连数据库数据一起删除：

```bash
docker compose --env-file .env.docker down -v
```

## 5. 持久化目录

以下数据保存在 Docker volume 中：

- `mysql_data`: MySQL 数据
- `uploads_data`: 用户上传文件
- `downloads_data`: 下载缓存文件
- `thumbnails_data`: 视频缩略图
