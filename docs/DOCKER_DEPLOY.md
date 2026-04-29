# Docker 部署

## 1. 准备环境变量

```bash
cp .env.docker.example .env.docker
```

至少修改这些值：

- `DOCKER_SECRET_KEY`
- `DOCKER_MYSQL_ROOT_PASSWORD`
- `DOCKER_MYSQL_PASSWORD`

## 2. 从源码构建并启动

```bash
docker compose --env-file .env.docker up -d --build
```

首次启动时：

- `db` 容器会初始化 MySQL 8
- `database_schema.sql` 会自动导入
- `web` 容器会等待 MySQL 就绪后再启动 Gunicorn

## 3. 查看状态

```bash
docker compose --env-file .env.docker ps
docker compose --env-file .env.docker logs -f web
docker compose --env-file .env.docker logs -f db
```

默认访问地址：

```text
http://127.0.0.1:8080
```

## 4. 停止服务

```bash
docker compose --env-file .env.docker down
```

如果需要连数据卷一起删除：

```bash
docker compose --env-file .env.docker down -v
```

## 5. 直接打包镜像

本地构建镜像：

```bash
docker build -t smart-learning-partner:latest .
```

导出镜像：

```bash
docker save -o smart-learning-partner.tar smart-learning-partner:latest
```

服务器导入镜像：

```bash
docker load -i smart-learning-partner.tar
```

然后用预构建镜像启动：

```bash
docker compose -f docker-compose.image.yml --env-file .env.docker up -d
```

## 6. 持久化数据

以下数据保存在 Docker volume 中：

- `mysql_data`
- `uploads_data`
- `downloads_data`
- `thumbnails_data`

## 7. 宝塔面板

如果你要在宝塔面板里用 Docker 上线，直接看：

- [宝塔 Docker 部署](BAOTA_DOCKER_DEPLOY.md)
