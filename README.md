# 智能学习伙伴

面向 4C2025 软件应用与开发赛道的 Web 应用作品。系统围绕“学习资源整理、过程记录、计划执行、复盘改进”展开，帮助学生把分散的课程视频、笔记、错题和学习数据统一管理起来。

## 项目定位

在线学习常见的问题不是“没有资源”，而是资源分散、进度断裂、复盘困难。智能学习伙伴希望把学习中的几个关键动作连起来：

- 收集课程资源，支持手动课程和视频资源管理。
- 记录观看进度、学习时长和专注过程。
- 整理笔记、错题和复盘内容。
- 制定学习计划，并通过数据看板观察执行情况。
- 在需要时使用学习助手生成摘要、关键词和计划草稿。

系统不把自动生成内容作为唯一卖点，重点放在可运行、可记录、可复盘的学习管理流程。

## 主要功能

- 用户注册、登录、资料维护和密码修改。
- 课程资源管理，支持分类、标签、进度记录和封面展示。
- 学习工作台，集中展示今日任务、学习数据和最近活动。
- 学习计划、专注监督、学习统计和管理看板。
- 笔记管理，支持 Markdown 编辑、标签整理、检索和社区分享。
- 错题本与复盘记录，支持按状态跟踪处理进度。
- 学习助手，提供问答、摘要、关键词提取和计划草稿等辅助能力。
- Docker Compose 部署，便于评审环境复现。

## 技术栈

- 后端：Python 3.11、Flask、PyMySQL
- 数据库：MySQL 8.0
- 前端：Jinja2、Bootstrap 5、原生 JavaScript、Chart.js
- 部署：Docker、Docker Compose、Gunicorn

## 目录结构

```text
Database_2/
├─ app.py                    # Flask 应用入口
├─ config.py                 # 应用配置
├─ models.py                 # 数据模型辅助定义
├─ database_schema.sql       # 数据库初始化脚本
├─ routes/                   # 业务路由
├─ services/                 # 服务层代码
├─ templates/                # Jinja2 页面模板
├─ static/                   # 样式、脚本和图片
├─ docker/                   # 容器启动脚本
├─ docs/                     # 项目文档
└─ dist/                     # 参赛提交材料整理目录
```

## 本地运行

1. 安装 Python 3.11 和 MySQL 8.0。
2. 安装依赖：

```bash
pip install -r requirements.txt
```

3. 创建数据库并导入结构：

```sql
CREATE DATABASE learning_partner CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

然后导入 `database_schema.sql`。

4. 复制并修改环境变量：

```bash
cp .env.example .env
```

5. 启动服务：

```bash
python app.py
```

默认访问地址：`http://127.0.0.1:8080`

## Docker 运行

```bash
docker compose --env-file .env.docker up -d --build
```

启动后访问：`http://127.0.0.1:8080`

停止服务：

```bash
docker compose --env-file .env.docker down
```

## 直接打包镜像

本地构建镜像：

```bash
docker build -t smart-learning-partner:latest .
```

导出镜像包：

```bash
docker save -o smart-learning-partner.tar smart-learning-partner:latest
```

服务器导入镜像：

```bash
docker load -i smart-learning-partner.tar
```

如果不想在服务器重新构建镜像，可以直接使用：

```bash
docker compose -f docker-compose.image.yml --env-file .env.docker up -d
```

## Docker 文档

- [Docker 部署](docs/DOCKER_DEPLOY.md)
- [宝塔 Docker 部署](docs/BAOTA_DOCKER_DEPLOY.md)

## 参赛材料

提交材料建议统一放在：

```text
dist/作品编号-学习过程管理系统-提交材料/
```

目录下按比赛要求分为 4 类：

- `1.作品与答辩材料`
- `2.素材与源码`
- `3.设计与开发文档`
- `4.作品演示视频`

整理说明见 `docs/4C2025_SUBMISSION_GUIDE.md`。

## 说明

源码包不应包含 `.env`、`.env.docker`、虚拟环境、缓存、日志、上传文件和真实密钥。评审环境可以根据 `README.md`、`docs/4C2025_SUBMISSION_GUIDE.md` 与部署配置复现运行环境。
