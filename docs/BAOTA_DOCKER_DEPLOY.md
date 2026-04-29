# 宝塔面板 Docker 部署

这个项目可以直接打成 Docker 镜像运行，服务器不需要单独安装 Python、pip 包或系统级 Python 依赖。

## 方式一：宝塔直接从源码构建

适合把项目源码上传到服务器，再让宝塔 Docker 管理器构建镜像。

### 1. 服务器准备

- 宝塔面板已安装 `Docker 管理器`
- 服务器已开放业务端口，比如 `8080`
- 机器内存建议至少 `2GB`

### 2. 上传项目

建议项目目录：

```text
/www/wwwroot/smart-learning-partner
```

也可以直接拉代码：

```bash
cd /www/wwwroot
git clone <你的仓库地址> smart-learning-partner
cd smart-learning-partner
```

### 3. 准备环境变量

```bash
cp .env.docker.example .env.docker
```

至少修改这些值：

```env
DOCKER_SECRET_KEY=换成你自己的随机字符串
DOCKER_MYSQL_ROOT_PASSWORD=换成强密码
DOCKER_MYSQL_PASSWORD=换成强密码
DOCKER_APP_PORT=8080
DOCKER_APP_NAME=智能学习伙伴
```

### 4. 在宝塔里创建 Compose 项目

宝塔路径：

- `Docker`
- `Compose`
- `添加 Compose 项目`

项目目录选择：

```text
/www/wwwroot/smart-learning-partner
```

Compose 文件选择：

```text
docker-compose.yml
```

环境变量文件选择：

```text
.env.docker
```

然后执行：

- `编排`
- `构建`
- `启动`

### 5. 访问项目

如果 `DOCKER_APP_PORT=8080`，先访问：

```text
http://服务器IP:8080
```

如果要走域名，建议在宝塔网站里做反向代理到：

```text
http://127.0.0.1:8080
```

## 方式二：先打包成镜像，再上传到宝塔

适合不想把源码放到服务器，或者希望服务器只做 `docker load + 启动`。

### 1. 本地构建镜像

```bash
docker build -t smart-learning-partner:latest .
```

### 2. 导出镜像

```bash
docker save -o smart-learning-partner.tar smart-learning-partner:latest
```

### 3. 上传到服务器

把这些文件放到同一个目录，例如：

```text
/www/wwwroot/smart-learning-partner/
```

需要上传：

- `smart-learning-partner.tar`
- `docker-compose.image.yml`
- `.env.docker`
- `database_schema.sql`

### 4. 在服务器导入镜像

```bash
cd /www/wwwroot/smart-learning-partner
docker load -i smart-learning-partner.tar
```

### 5. 用预构建镜像启动

```bash
docker compose -f docker-compose.image.yml --env-file .env.docker up -d
```

这条路径不会在服务器重新构建镜像，也不需要单独安装依赖。

## 持久化数据

Compose 已经做好了数据持久化：

- `mysql_data`：MySQL 数据
- `uploads_data`：上传文件
- `downloads_data`：下载缓存
- `thumbnails_data`：课程缩略图

## 常用命令

查看状态：

```bash
docker compose --env-file .env.docker ps
```

查看日志：

```bash
docker compose --env-file .env.docker logs -f web
docker compose --env-file .env.docker logs -f db
```

源码方式重建：

```bash
docker compose --env-file .env.docker up -d --build
```

镜像方式启动：

```bash
docker compose -f docker-compose.image.yml --env-file .env.docker up -d
```

停止：

```bash
docker compose --env-file .env.docker down
```

删除容器和数据卷：

```bash
docker compose --env-file .env.docker down -v
```

## 说明

- 依赖已经写在 `Dockerfile` 里
- 服务器不需要手动执行 `pip install -r requirements.txt`
- 服务器不需要单独配置 Gunicorn
- 只要 Docker 能运行，就可以把项目和依赖一起跑起来
