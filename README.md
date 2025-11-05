# 智能学习伙伴系统# 智能学习伙伴系统# 智能学习伙伴系统# 智能学习伙伴系统# 智能学习伙伴系统



> 🎓 基于 Flask 的智能学习管理系统  

> 武汉科技大学计算机科学与技术学院 - 数据库系统课程设计项目  

> Version: 2.1 | Last Updated: 2025-01-15> 武汉科技大学计算机科学与技术学院  



---> 数据库系统课程设计项目  



## 📋 项目简介> 2025年10月> 🎓 基于 Flask 的智能学习管理系统  



一个集视频资源管理、智能笔记记录、AI辅助学习、进度跟踪和社区分享于一体的综合性在线学习平台。



### ✨ 核心特性一个集视频资源管理、智能笔记记录、AI辅助学习、进度跟踪和社区分享于一体的综合性在线学习平台。> Version: 2.1 | Last Updated: 2025-01-15



- ✅ 实时学习时间追踪，自动记录学习进度

- ✅ AI智能助手，支持多模型切换（DeepSeek、Qwen3、ERNIE）

- ✅ B站视频一键解析，快速收藏学习资源---## 📋 项目简介> 🎓 基于 Flask 的智能学习管理系统  

- ✅ Markdown笔记编辑，支持社区分享

- ✅ 学习数据可视化，多维度统计分析

- ✅ 经验值和等级系统，激励持续学习

## 📋 目录一个结合AI技术的智能学习管理平台,支持视频管理、AI助手、笔记系统和真实学习时间追踪。

---



## 💻 技术栈

- [项目简介](#项目简介)> Version: 2.0 | Last Updated: 2025-10-13

**后端**: Python 3.11+ | Flask 3.0 | MySQL 8.0 | PyMySQL  

**前端**: Bootstrap 5.3 | Video.js 8.10 | jQuery 3.6 | Chart.js 4.0  - [核心功能](#核心功能)

**AI服务**: DeepSeek | Qwen | ERNIE

- [技术栈](#技术栈)---

---

- [快速开始](#快速开始)

## 🚀 快速开始

- [数据库设计](#数据库设计)完整的全栈学习管理平台，Web端 + Android移动端。

### 环境要求

- [项目结构](#项目结构)

- Python 3.11+

- MySQL 8.0+- [开发说明](#开发说明)## ✨ 核心特性

- pip



### 安装步骤

---# 智能学习伙伴系统

```bash

# 1. 安装依赖

cd Database_2

pip install -r requirements.txt## 🎯 项目简介### 🎬 视频管理



# 2. 配置数据库

# 创建数据库 learning_partner (UTF8MB4编码)

### 背景- **多平台支持**: B站、YouTube等主流平台- **完成度**: 98% (核心功能100%)# Learning Partner System

# 3. 配置环境变量

# 编辑 .env 文件，设置数据库和AI服务配置随着在线学习的普及和碎片化学习方式的流行，学习者面临着资源分散、笔记难以管理、学习进度难以跟踪等问题。



# 4. 启动应用- **剧集管理**: 添加剧集、上传封面、记录进度

python app.py

### 目标

# 访问: http://127.0.0.1:8080

```为学习者提供一个集成化的学习平台，帮助用户更高效地组织学习资源，提升学习效率。- **三线路播放**: 多个解析接口自动切换- **编译状态**: ✅ BUILD SUCCESSFUL



### 默认账号



- 用户名: `admin`### 特色- **智能进度**: 自动保存播放位置,下次继续观看

- 密码: `admin123`

- ✅ 实时学习时间追踪，自动记录学习进度

---

- ✅ AI智能助手，支持多模型切换- **服务器状态**: ✅ Running**应用包名**: `com.learningpartner.system`

## 📂 项目结构

- ✅ B站视频一键解析，快速收藏学习资源

```

Database_2/- ✅ Markdown笔记编辑，支持社区分享### 🤖 AI学习助手 (支持6个模型)

├── app.py                      # Flask主应用

├── config.py                   # 配置文件- ✅ 学习数据可视化，多维度统计分析

├── models.py                   # 数据模型

├── routes/                     # 路由模块- ✅ 经验值和等级系统，激励持续学习- **DeepSeek-V3.1**: 先进的对话模型

│   ├── auth.py                 # 用户认证

│   ├── video.py                # 视频管理

│   ├── note.py                 # 笔记管理

│   ├── stats.py                # 学习统计---- **Qwen3-235B**: 超大参数模型

│   └── ai.py                   # AI助手

├── services/                   # 服务层

│   ├── ai_service.py           # AI服务

│   └── study_tracker.py        # 学习时间追踪服务## 🚀 核心功能- **Qwen3-110B/72B/8B**: 不同规模选择---一个结合AI技术的智能学习管理平台,支持视频管理、AI助手、笔记系统和学习进度追踪。

├── templates/                  # Jinja2模板

└── static/                     # 静态资源

```

### 1. 用户认证系统 ✅- **DeepSeek-R1**: 推理专用模型

---

- 用户注册/登录

## 🎯 主要功能

- 个人资料管理- **ERNIE-4.5**: 文心一言最新版

### 🎬 视频管理

- 密码修改

- 多平台支持（B站、YouTube等）

- 剧集管理和封面上传- Session管理

- 三线路播放，自动切换

- 智能进度保存

- 标签分类管理

### 2. 视频资源管理 ✅功能:## 🚀 快速启动---

### 🤖 AI学习助手

- 视频上传

- 6个AI模型自由切换

- 智能问答（基于视频上下文）- B站视频解析- 智能问答(基于视频上下文)

- 一键生成视频摘要

- 自动提取关键词- 视频分类

- 支持多轮对话

- 播放进度保存- 一键生成视频摘要

### 📝 笔记系统



- Markdown富文本编辑

- 视频关联笔记### 3. 智能笔记系统 ✅ (AI增强版)

- AI辅助工具（摘要、关键词、翻译等）

- 标签分类- **Markdown编辑器**: 支持富文本、代码高亮、表格等

- 全文搜索- **视频关联**: 笔记可绑定到具体视频课程

- 社区分享- **AI辅助工具**:

  - 🎯 **智能摘要**: 一键提取核心要点

### 📊 学习追踪  - 🔍 **关键词提取**: AI自动识别重要概念

  - ✨ **内容扩展**: 补充相关知识和例子

- 真实时间自动记录  - 🖊️ **文字润色**: 优化表达和语法

- 智能心跳机制（每30秒）  - 🌐 **智能翻译**: 中英文自动互译

- 防作弊功能（超4小时自动截断）  - ❓ **概念解释**: 详细解释专业术语

- 经验值系统（每分钟2点经验）  - 📝 **生成测试题**: 自动创建选择题测验

- 等级自动升级  - 🗺️ **思维导图**: 结构化展示知识体系

- 连续学习天数统计  - 🗂️ **记忆卡片**: 问答格式便于复习

- 实时数据展示  - 📅 **学习计划**: 智能制定学习路径

- **笔记分享**: 公开到学习社区

---- **全文搜索**: 快速查找历史笔记



## 🔧 配置说明



### 数据库配置 (.env)### 4. AI智能助手 ✅### 📝 笔记系统```powershell



```env- 智能对话

MYSQL_HOST=localhost

MYSQL_PORT=3306- 学习答疑- **Markdown支持**: 富文本笔记编写

MYSQL_USER=root

MYSQL_PASSWORD=your_password- 多模型支持（DeepSeek、Qwen3、ERNIE）

MYSQL_DB=learning_partner

```- **视频关联**: 笔记绑定到具体视频cd C:\Users\liuch\Desktop\Database_2### 🎬 视频管理



### AI服务配置### 5. 学习时间追踪 ✅



```env- 实时追踪- **标签分类**: 多维度组织笔记内容

# DeepSeek

AI_API_KEY=sk-xxxxxx- 心跳机制

AI_API_BASE=https://api.deepseek.com

AI_MODEL=deepseek-chat- 经验值系统- **全文搜索**: 快速查找笔记内容python app.py- **多平台支持**: B站、YouTube等主流平台

AI_MAX_TOKENS=2000

```- 等级提升



更多模型配置详见 `config.py`



---### 6. 数据统计分析 ✅



## 📈 更新日志- 学习时长统计### 📊 学习追踪 (真实时间记录)# 访问: http://127.0.0.1:8080- **剧集管理**: 添加剧集、上传封面、记录进度



### v2.1 (2025-01-15) ✨重大更新- 学习趋势图表



- ✨ 真实学习时间追踪系统- 学习记录- **自动追踪**: 观看视频时自动记录学习时间

- ✨ 经验值和等级系统

- ✨ 连续学习天数统计- 数据可视化

- ✨ 实时数据更新（30秒刷新）

- **智能暂停**: 切换标签页自动暂停计时```- **三线路播放**: 多个解析接口自动切换

### v2.0 (2025-10-13)

### 7. 社区分享功能 ✅

- ✨ 新增6个AI模型支持

- ✨ 完整AI助手功能- 笔记分享- **防作弊**: 超过4小时自动截断

- ✨ 剧集管理和封面上传

- 🐛 修复多个关键Bug- 评论系统



### v1.0 (2025-10-12)- 点赞功能- **经验系统**: 每分钟学习获得2点经验- **智能进度**: 自动保存播放位置,下次继续观看



- 🎉 初始版本发布

- 基础视频管理功能

- 笔记和标签系统---- **等级计算**: 自动升级,可视化进度

- 用户认证系统



---

## 💻 技术栈- **连续统计**: 追踪连续学习天数### Android

## 📄 许可证



MIT License

### 后端技术- **实时展示**: 统计页面每30秒自动更新

---

- Python 3.8+

**Made with ❤️ by Learning Partner Team**  

**武汉科技大学计算机科学与技术学院**  - Flask 3.0.0```### 🤖 AI学习助手

**最后更新**: 2025年10月15日

- MySQL 5.7+

- Flask-Login---

- bcrypt

1. Android Studio打开: learningpartner/- **智能问答**: 关于视频内容的任何疑问

### 前端技术

- Bootstrap 5.3## 🚀 快速开始

- jQuery 3.6

- Chart.js 4.02. Gradle同步完成- **自动摘要**: 一键生成视频内容总结

- Video.js 8.0

### 环境要求

---

- Python 3.11+3. 运行 (Shift + F10)- **关键词提取**: 智能识别核心知识点

## 🎬 快速开始

- MySQL 8.0+

### 1. 安装依赖

```bash- pip```- **上下文理解**: 基于视频信息给出精准回答

cd Database_2

pip install -r requirements.txt

```

### 安装步骤

### 2. 配置数据库

```sql

CREATE DATABASE learning_partner 

CHARACTER SET utf8mb4 ```bash---### 📝 笔记系统

COLLATE utf8mb4_unicode_ci;

```# 1. 安装依赖



### 3. 配置环境变量pip install -r requirements.txt- **Markdown支持**: 富文本笔记编写

编辑 `.env` 文件:

```env

MYSQL_HOST=localhost

MYSQL_USER=root# 2. 配置环境(复制.env.example到.env并修改)## 📱 核心功能- **视频关联**: 笔记绑定到具体视频

MYSQL_PASSWORD=你的密码

MYSQL_DB=learning_partnercp .env.example .env

```

- **标签分类**: 多维度组织笔记内容

### 4. 启动应用

```bash# 3. 初始化数据库

python app.py

```python init_db.py### Web端- **全文搜索**: 快速查找笔记内容



访问: http://127.0.0.1:8080



---# 4. 升级学习追踪功能- ✅ 用户认证/视频播放/笔记管理



## 🗄️ 数据库设计python scripts/upgrade_study_tracking.py



### 核心数据表- ✅ AI助手/学习统计/社区分享### 📊 学习追踪



1. **users** - 用户表# 5. 创建管理员账户

2. **videos** - 视频表

3. **notes** - 笔记表python create_admin.py- **时长统计**: 自动记录学习时间

4. **study_records** - 学习记录表

5. **study_plans** - 学习计划表

6. **achievements** - 成就表

7. **comments** - 评论表# 6. 启动应用### Android端- **进度可视化**: 直观的进度条和图表

8. **comment_likes** - 评论点赞表

python app.py

---

```- ✅ **智能视频播放器** (ExoPlayer + WebView H5)- **完成度**: 视频观看完成百分比

## 📁 项目结构



```

Database_2/访问 http://127.0.0.1:8080  - 自动识别B站/YouTube → WebView- **学习日历**: 查看历史学习记录

├── app.py                 # 主程序入口

├── config.py              # 配置文件

├── models.py              # 数据模型

├── requirements.txt       # 依赖清单### 默认账号  - 直接链接 → ExoPlayer

├── .env                   # 环境变量

├── routes/                # 路由模块- 用户名: `admin`

│   ├── auth.py

│   ├── video.py- 密码: `admin123`- ✅ **完整社区功能** (浏览/评论/点赞/搜索)---

│   ├── note.py

│   ├── ai.py

│   ├── stats.py

│   ├── community.py---- ✅ 笔记管理/AI助手/个人中心

│   └── utils.py

├── services/              # 服务层

│   ├── study_tracker.py

│   ├── ai_service.py## 🛠️ 技术栈## 🚀 快速开始

│   └── bilibili_service.py

├── templates/             # HTML模板

└── static/                # 静态资源

```**后端**: Python 3.13 | Flask 3.0 | MySQL 8.0 | PyMySQL  ---



---**前端**: Bootstrap 5.3 | Video.js 8.10 | Bootstrap Icons  



## 🛠️ 开发说明**AI服务**: DeepSeek | Qwen | ERNIE### 环境要求



### 代码规范

- 使用4空格缩进

- 遵循PEP 8规范---## 🏗️ 技术栈

- 添加必要注释



### 安全性

- 密码bcrypt加密## 📂 项目结构- Python 3.11+

- Session安全配置

- SQL参数化查询



---```**后端**: Flask 3.0 + MySQL 8.0 + JWT  - MySQL 8.0+



## 📞 联系方式Database_2/



**项目信息**:├── app.py                      # Flask主应用**Android**: Kotlin + Jetpack Compose + Material 3 + MVVM- pip

- 项目名称: 智能学习伙伴系统

- 版本: v1.0.0├── config.py                   # 配置文件

- 开发时间: 2025年10月

├── models.py                   # 数据模型

**学校信息**:

- 学校: 武汉科技大学├── routes/                     # 路由模块

- 学院: 计算机科学与技术学院

- 课程: 数据库系统课程设计│   ├── auth.py                 # 用户认证---### 安装步骤



---│   ├── video.py                # 视频管理(含学习追踪API)



## 📄 许可证│   ├── note.py                 # 笔记管理



MIT License│   ├── stats.py                # 学习统计(含实时数据API)



---│   └── ai.py                   # AI助手## 📡 API端点 (23个)```bash



**最后更新**: 2025年10月15日  ├── services/                   # 服务层

**项目状态**: ✅ 开发完成

│   ├── ai_service.py           # AI服务(6个模型)# 1. 安装依赖

│   └── study_tracker.py        # 学习时间追踪服务

├── templates/                  # Jinja2模板- 认证: login, register, profile, passwordpip install -r requirements.txt

│   ├── video/detail.html       # 视频页面(集成自动追踪)

│   └── stats/index.html        # 统计页面(实时更新)- 视频: list, detail, progress

├── static/                     # 静态资源

├── scripts/                    # 工具脚本- 笔记: CRUD + search# 2. 配置环境(复制.env.example到.env并修改)

│   └── upgrade_study_tracking.py  # 数据库升级

└── docs/                       # 文档目录- AI: chat, conversations, messagescp .env.example .env

    └── STUDY_TRACKING.md       # 学习追踪完整文档

```- 社区: notes, comment, like, search



---- 统计: overview, trend# 3. 初始化数据库



## 🎯 主要功能python init_db.py



### 视频功能---

- [x] 多平台视频添加和管理

- [x] 剧集信息和封面上传# 4. 创建管理员

- [x] 三个解析接口切换

- [x] 播放进度自动保存## 🔧 配置python create_admin.py

- [x] 继续上次播放位置

- [x] 标签分类管理



### AI助手### 数据库 (config.py)# 5. 启动应用

- [x] 6个AI模型自由切换

- [x] 智能问答(基于视频上下文)```pythonpython app.py

- [x] 一键生成视频摘要

- [x] 自动提取关键词MYSQL_HOST = 'localhost'```

- [x] 支持多轮对话

- [x] 实时加载动画MYSQL_USER = 'root'



### 学习追踪 (v2.1新增)MYSQL_PASSWORD = 'admin'访问 http://127.0.0.1:8080

- [x] **真实时间记录** (解决"时间都是假的"问题)

- [x] 自动开始/暂停/结束会话MYSQL_DB = 'learning_partner'

- [x] 智能心跳机制(每30秒)

- [x] 防作弊机制```### 默认账号

- [x] 经验值和等级系统

- [x] 连续学习天数统计

- [x] 实时数据展示

### Android (Constants.kt)- 用户名: `admin`

---

```kotlin- 密码: `admin123`

## 🔧 配置说明

const val BASE_URL = "http://10.0.2.2:8080/"  // 模拟器

### 数据库配置 (.env)

```---

```env

MYSQL_HOST=localhost

MYSQL_PORT=3306

MYSQL_USER=root---## 📚 文档

MYSQL_PASSWORD=your_password

MYSQL_DB=learning_partner

```

## 📚 文档- 📖 [完整文档](docs/完整文档.md) - 详细功能说明和开发指南

### AI服务配置 (支持6个模型)

- 🤖 [AI助手说明](AI助手功能说明.md) - AI功能使用指南

```env

# DeepSeek-V3.1- **项目完成报告_H5播放器+社区功能.md** - 详细报告- 🔧 [修复记录](AI功能修复记录.md) - 问题修复历史

AI_API_KEY=sk-xxxxxx

AI_API_BASE=https://api.deepseek.com- **learningpartner/开发进度.md** - Android开发文档- 🎬 [剧集功能](剧集和封面修复说明.md) - 剧集管理说明

AI_MODEL=deepseek-chat

AI_MAX_TOKENS=2000

```

------

更多模型配置详见 `config.py`



---

## 🎯 完成度## 🛠️ 技术栈

## 📊 学习追踪功能详解



### 自动追踪流程

```| 模块 | 完成度 |**后端**: Python 3.13 | Flask 3.0 | MySQL 8.0 | PyMySQL  

打开视频页面 → 自动开始计时 → 每30秒更新心跳 → 

切换标签暂停 → 返回页面继续 → 关闭页面自动保存|------|--------|**前端**: Bootstrap 5.3 | Video.js 8.10 | Bootstrap Icons  

```

| 后端API | 100% ✅ |**AI服务**: OpenAI API | 通义千问 (Qwen)

### API接口

- `POST /video/<id>/start-study` - 开始学习| Web端 | 100% ✅ |

- `POST /video/<id>/update-study` - 更新心跳

- `POST /video/<id>/end-study` - 结束学习| Android | 100% ✅ |---

- `GET /stats/realtime` - 实时统计数据

- `GET /stats/summary` - 学习总结| 视频播放 | 100% ✅ |



### 数据统计| 社区功能 | 100% ✅ |## 📂 项目结构

- 今日学习时长

- 本周学习时长| **总体** | **98%** ✅ |

- 连续学习天数

- 当前等级和经验值```

- 活跃会话数

---Database_2/

### 经验系统

- 每分钟学习 = 2点经验├── app.py              # Flask主应用

- 等级计算: `level = floor(sqrt(experience/100)) + 1`

- 实时经验条显示进度**更新日期**: 2025年10月14日  ├── config.py           # 配置文件



详见 [学习追踪完整文档](docs/STUDY_TRACKING.md)**🎊 项目完成! 祝使用愉快! 🎊**├── models.py           # 数据模型



---├── routes/             # 路由模块

│   ├── auth.py         # 认证

## 📈 更新日志│   ├── video.py        # 视频管理

│   ├── note.py         # 笔记

### v2.1 (2025-01-15) ✨重大更新│   └── ...

- ✨ **真实学习时间追踪系统**├── services/           # 服务层

  - 自动追踪学习时间,无需手动操作│   ├── ai_service.py   # AI服务

  - 智能暂停机制│   └── ...

  - 防作弊功能├── templates/          # Jinja2模板

- ✨ 经验值和等级系统├── static/             # 静态资源

- ✨ 连续学习天数统计└── docs/               # 文档目录

- ✨ 实时数据更新(30秒刷新)```

- 📊 新增数据库表: study_records, study_plans, achievements

- 📚 完整技术文档---



### v2.0 (2025-10-13)## 🎯 主要功能

- ✨ 新增6个AI模型支持

- ✨ 完整AI助手功能### 视频功能

- ✨ 剧集管理和封面上传- [x] 多平台视频添加和管理

- 🐛 修复多个关键Bug- [x] 剧集信息和封面上传

- ⚡ 优化前端性能- [x] 三个解析接口切换

- [x] 播放进度自动保存

### v1.0 (2025-10-12)- [x] 继续上次播放位置

- 🎉 初始版本发布- [x] 标签分类管理

- 基础视频管理功能

- 笔记和标签系统### AI助手

- 用户认证系统- [x] 智能问答(基于视频上下文)

- [x] 一键生成视频摘要

---- [x] 自动提取关键词

- [x] 支持多轮对话

## 📚 文档- [x] 实时加载动画



- 📖 [学习追踪文档](docs/STUDY_TRACKING.md) - 详细功能说明### 学习管理

- 📊 测试页面: http://127.0.0.1:8080/test-study-tracking- [x] 学习时长统计

- 📈 统计页面: http://127.0.0.1:8080/stats- [x] 观看进度追踪

- [x] 学习日历展示

---- [x] 完成度统计

- [x] 数据可视化

## 📄 许可证

---

MIT License

## 🔧 配置说明

---

### 数据库配置 (.env)

**Made with ❤️ by Learning Partner Team**

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DB=learning_partner
```

### AI服务配置

```env
# 通义千问(推荐)
AI_API_KEY=sk-xxxxxx
AI_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1
AI_MODEL=qwen-plus
AI_MAX_TOKENS=2000

# 或使用OpenAI
# AI_API_BASE=https://api.openai.com/v1
# AI_MODEL=gpt-3.5-turbo
```

---

## 🐛 问题修复

### 最近修复 (v2.0)

- ✅ AI功能JavaScript作用域问题
- ✅ OpenAI SDK升级到1.0+
- ✅ 数据库cursor兼容性修复
- ✅ 视频解析接口更新
- ✅ 剧集切换功能优化

详见 [修复记录](AI功能修复记录.md)

---

## 📈 更新日志

### v2.0 (2025-10-13)
- ✨ 新增完整AI助手功能
- ✨ 新增剧集管理和封面上传
- 🐛 修复多个关键Bug
- ⚡ 优化前端性能
- 📚 完善文档系统

### v1.0 (2025-10-12)
- 🎉 初始版本发布
- 基础视频管理功能
- 笔记和标签系统
- 用户认证系统

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request!

### 开发流程
1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some feature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

MIT License

---

## 📞 支持

- 📖 [查看文档](docs/完整文档.md)
- 🐛 [报告问题](https://github.com/yourusername/Database_2/issues)
- 💬 [讨论交流](https://github.com/yourusername/Database_2/discussions)

---

## 🌟 Star History

如果这个项目对你有帮助,请给个Star ⭐️

---

**Made with ❤️ by Learning Partner Team**
