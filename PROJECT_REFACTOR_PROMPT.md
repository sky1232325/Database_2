# 智能学习伙伴系统 - Vue3 + Spring Boot 重构提示词

## 📋 项目概述

请帮我创建一个完整的全栈 Web 应用项目,将现有的 Flask + jQuery 架构的"智能学习伙伴系统"重构为 **Vue3 + Spring Boot** 现代化架构。

---

## 🎯 项目背景

这是一个智能学习管理平台,集成了视频资源管理、AI辅助学习、智能笔记、学习进度追踪和社区分享功能。原项目使用 Python Flask 后端 + Bootstrap/jQuery 前端,现需要重构为前后端分离的现代化架构。

---

## 💻 技术栈要求

### 后端技术栈 (Spring Boot)
- **框架**: Spring Boot 3.2.x
- **Java版本**: Java 17+
- **数据库**: MySQL 8.0+
- **ORM**: MyBatis-Plus 或 Spring Data JPA
- **安全**: Spring Security + JWT
- **API文档**: Swagger/Knife4j
- **工具类**: Hutool, Lombok
- **缓存**: Redis (可选)
- **构建工具**: Maven

### 前端技术栈 (Vue3)
- **框架**: Vue 3.4+ (Composition API)
- **构建工具**: Vite 5.x
- **UI框架**: Element Plus 或 Ant Design Vue
- **状态管理**: Pinia
- **路由**: Vue Router 4.x
- **HTTP客户端**: Axios
- **视频播放**: Video.js 或 DPlayer
- **Markdown编辑器**: V-md-editor 或 MavonEditor
- **图表**: ECharts 或 Chart.js
- **工具库**: dayjs, lodash-es
- **语言**: TypeScript (推荐)

---

## 📊 核心功能模块

### 1. 用户认证模块 🔐
**功能点**:
- 用户注册/登录 (JWT Token认证)
- 个人资料管理 (头像上传、昵称、简介)
- 密码修改
- 经验值和等级系统 (每分钟学习获得2点经验)
- 用户权限管理

**数据库表**: `users`
**字段**: id, username, password, email, nickname, avatar, bio, level, exp, created_at, updated_at

---

### 2. 视频资源管理模块 🎬
**功能点**:
- 视频上传和管理 (支持本地上传和URL链接)
- B站视频解析和导入 (自动获取标题、封面、描述)
- 多平台视频支持 (B站、YouTube等)
- 视频分类和标签管理
- 剧集管理 (添加分集、封面上传)
- 三线路播放器 (多个解析接口自动切换)
- 播放进度自动保存和恢复
- 视频收藏功能
- 视频搜索和筛选

**数据库表**: 
- `videos` - 视频主表
- `video_episodes` - 视频分集表
- `video_progress` - 播放进度表
- `video_tags` - 视频标签关联表
- `tags` - 标签表
- `favorites` - 收藏表

---

### 3. 智能笔记系统 📝
**功能点**:
- Markdown笔记编辑器 (支持富文本、代码高亮、表格)
- 笔记关联视频
- 笔记分类和标签
- 全文搜索功能
- 笔记公开/私有设置
- 社区笔记分享
- AI辅助工具集成:
  - 🎯 智能摘要 (一键提取核心要点)
  - 🔍 关键词提取 (AI识别重要概念)
  - ✨ 内容扩展 (补充相关知识)
  - 🖊️ 文字润色 (优化表达和语法)
  - 🌐 智能翻译 (中英文互译)
  - ❓ 概念解释 (详细解释专业术语)
  - 📝 生成测试题 (自动创建选择题)
  - 🗺️ 思维导图 (结构化展示)
  - 🗂️ 记忆卡片 (问答格式)
  - 📅 学习计划 (智能制定路径)

**数据库表**: `notes`
**字段**: id, user_id, video_id, title, content, is_public, like_count, comment_count, created_at, updated_at

---

### 4. AI智能助手模块 🤖
**功能点**:
- 多AI模型支持 (DeepSeek-V3.1, Qwen3系列, ERNIE-4.5等)
- 模型自由切换
- 基于视频内容的智能问答
- 多轮对话支持
- 对话历史记录
- 一键生成视频摘要
- 自动提取关键词
- 上下文理解和记忆

**支持的AI模型**:
1. DeepSeek-V3.1 (先进对话模型)
2. DeepSeek-R1 (推理专用)
3. Qwen3-235B (超大参数)
4. Qwen3-110B/72B/8B (不同规模)
5. ERNIE-4.5 (文心一言)

**数据库表**: `ai_conversations`
**字段**: id, user_id, video_id, model, messages (JSON), created_at, updated_at

---

### 5. 学习时间追踪模块 ⏱️
**功能点**:
- 真实学习时间自动记录
- 智能心跳机制 (每30秒更新)
- 自动开始/暂停/结束会话
- 切换标签页自动暂停计时
- 防作弊机制 (超过4小时自动截断)
- 经验值系统 (每分钟2点经验)
- 等级自动计算和升级 (level = floor(sqrt(exp/100)) + 1)
- 连续学习天数统计
- 实时数据展示 (30秒刷新)

**数据库表**: 
- `study_records` - 学习记录表
- `study_sessions` - 学习会话表

**API接口**:
- POST /api/video/{id}/start-study - 开始学习
- POST /api/video/{id}/update-study - 更新心跳
- POST /api/video/{id}/end-study - 结束学习
- GET /api/stats/realtime - 实时统计

---

### 6. 数据统计分析模块 📊
**功能点**:
- 今日/本周/本月学习时长统计
- 学习趋势图表 (折线图、柱状图)
- 视频观看完成度统计
- 学习日历展示
- 连续学习天数记录
- 等级和经验值可视化
- 活跃会话数统计
- 学习计划制定和追踪
- 成就系统

**数据库表**:
- `study_plans` - 学习计划表
- `achievements` - 成就表

---

### 7. 社区分享模块 👥
**功能点**:
- 公开笔记浏览
- 评论系统 (支持多级回复)
- 点赞功能
- 笔记搜索
- 热门笔记排行
- 用户主页

**数据库表**:
- `comments` - 评论表
- `comment_likes` - 评论点赞表

---

## 🗄️ 数据库设计

### 核心数据表结构

```sql
-- 用户表
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    password VARCHAR(255) NOT NULL COMMENT '密码(bcrypt加密)',
    email VARCHAR(100) NOT NULL UNIQUE COMMENT '邮箱',
    nickname VARCHAR(50) DEFAULT NULL COMMENT '昵称',
    avatar VARCHAR(500) DEFAULT NULL COMMENT '头像URL',
    bio TEXT DEFAULT NULL COMMENT '个人简介',
    level INT NOT NULL DEFAULT 1 COMMENT '等级',
    exp INT NOT NULL DEFAULT 0 COMMENT '经验值',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 视频表
CREATE TABLE videos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    title VARCHAR(255) NOT NULL COMMENT '视频标题',
    description TEXT DEFAULT NULL COMMENT '视频描述',
    url VARCHAR(1024) NOT NULL COMMENT '视频URL',
    thumbnail VARCHAR(1024) DEFAULT NULL COMMENT '缩略图URL',
    platform VARCHAR(50) DEFAULT 'other' COMMENT '平台',
    duration INT DEFAULT NULL COMMENT '时长(秒)',
    status VARCHAR(20) DEFAULT 'active' COMMENT '状态',
    view_count INT DEFAULT 0 COMMENT '观看次数',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_platform (platform),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='视频表';

-- 笔记表
CREATE TABLE notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT DEFAULT NULL COMMENT '关联视频ID',
    title VARCHAR(255) NOT NULL COMMENT '笔记标题',
    content MEDIUMTEXT NOT NULL COMMENT '笔记内容(Markdown)',
    is_public BOOLEAN DEFAULT FALSE COMMENT '是否公开',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    comment_count INT DEFAULT 0 COMMENT '评论数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_video_id (video_id),
    FULLTEXT INDEX ft_title_content (title, content) WITH PARSER ngram,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='笔记表';

-- 学习记录表
CREATE TABLE study_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT NOT NULL COMMENT '视频ID',
    study_date DATE NOT NULL COMMENT '学习日期',
    duration INT NOT NULL DEFAULT 0 COMMENT '学习时长(秒)',
    exp_gained INT NOT NULL DEFAULT 0 COMMENT '获得经验值',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_date (user_id, study_date),
    INDEX idx_video_id (video_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习记录表';

-- AI对话表
CREATE TABLE ai_conversations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT DEFAULT NULL COMMENT '关联视频ID',
    model VARCHAR(50) NOT NULL COMMENT 'AI模型名称',
    messages JSON NOT NULL COMMENT '对话消息(JSON格式)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_video_id (video_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AI对话表';

-- 评论表
CREATE TABLE comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    note_id INT NOT NULL COMMENT '笔记ID',
    content TEXT NOT NULL COMMENT '评论内容',
    parent_id INT DEFAULT NULL COMMENT '父评论ID(多级回复)',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_note_id (note_id),
    INDEX idx_parent_id (parent_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES comments(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评论表';
```

**其他表**: tags, video_tags, video_episodes, video_progress, favorites, comment_likes, study_sessions, study_plans, achievements

完整的数据库Schema请参考项目中的 `database_schema.sql` 文件。

---

## 📁 项目结构要求

### 后端 Spring Boot 项目结构
```
learning-partner-backend/
├── src/main/java/com/learningpartner/
│   ├── LearningPartnerApplication.java
│   ├── config/                    # 配置类
│   │   ├── SecurityConfig.java
│   │   ├── SwaggerConfig.java
│   │   ├── RedisConfig.java
│   │   └── CorsConfig.java
│   ├── controller/                # 控制器层
│   │   ├── AuthController.java
│   │   ├── VideoController.java
│   │   ├── NoteController.java
│   │   ├── AIController.java
│   │   ├── StudyController.java
│   │   ├── StatsController.java
│   │   └── CommunityController.java
│   ├── service/                   # 服务层
│   │   ├── UserService.java
│   │   ├── VideoService.java
│   │   ├── NoteService.java
│   │   ├── AIService.java
│   │   ├── StudyTrackerService.java
│   │   ├── BilibiliService.java
│   │   └── StatsService.java
│   ├── mapper/                    # 数据访问层
│   │   ├── UserMapper.java
│   │   ├── VideoMapper.java
│   │   ├── NoteMapper.java
│   │   └── ...
│   ├── entity/                    # 实体类
│   │   ├── User.java
│   │   ├── Video.java
│   │   ├── Note.java
│   │   └── ...
│   ├── dto/                       # 数据传输对象
│   │   ├── request/
│   │   └── response/
│   ├── common/                    # 公共类
│   │   ├── Result.java           # 统一返回结果
│   │   ├── ResultCode.java       # 状态码
│   │   └── PageResult.java       # 分页结果
│   ├── security/                  # 安全相关
│   │   ├── JwtUtil.java
│   │   ├── JwtFilter.java
│   │   └── UserDetailsServiceImpl.java
│   ├── exception/                 # 异常处理
│   │   ├── GlobalExceptionHandler.java
│   │   └── BusinessException.java
│   └── utils/                     # 工具类
│       ├── PasswordUtil.java
│       ├── FileUtil.java
│       └── DateUtil.java
├── src/main/resources/
│   ├── application.yml            # 配置文件
│   ├── application-dev.yml
│   ├── application-prod.yml
│   └── mapper/                    # MyBatis XML
│       └── *.xml
├── pom.xml
└── README.md
```

### 前端 Vue3 项目结构
```
learning-partner-frontend/
├── src/
│   ├── api/                       # API接口
│   │   ├── auth.ts
│   │   ├── video.ts
│   │   ├── note.ts
│   │   ├── ai.ts
│   │   ├── study.ts
│   │   └── community.ts
│   ├── assets/                    # 静态资源
│   │   ├── images/
│   │   ├── styles/
│   │   └── icons/
│   ├── components/                # 公共组件
│   │   ├── VideoPlayer.vue       # 视频播放器
│   │   ├── MarkdownEditor.vue    # Markdown编辑器
│   │   ├── AIChat.vue            # AI聊天组件
│   │   ├── CommentList.vue       # 评论列表
│   │   └── UserCard.vue          # 用户卡片
│   ├── views/                     # 页面视图
│   │   ├── auth/
│   │   │   ├── Login.vue
│   │   │   └── Register.vue
│   │   ├── video/
│   │   │   ├── VideoList.vue
│   │   │   ├── VideoDetail.vue
│   │   │   └── VideoAdd.vue
│   │   ├── note/
│   │   │   ├── NoteList.vue
│   │   │   ├── NoteDetail.vue
│   │   │   └── NoteEdit.vue
│   │   ├── ai/
│   │   │   └── AIAssistant.vue
│   │   ├── stats/
│   │   │   └── Dashboard.vue
│   │   ├── community/
│   │   │   └── Community.vue
│   │   └── user/
│   │       ├── Profile.vue
│   │       └── Settings.vue
│   ├── store/                     # Pinia状态管理
│   │   ├── user.ts
│   │   ├── video.ts
│   │   ├── note.ts
│   │   └── ai.ts
│   ├── router/                    # 路由配置
│   │   └── index.ts
│   ├── utils/                     # 工具函数
│   │   ├── request.ts            # Axios封装
│   │   ├── auth.ts               # 认证工具
│   │   └── format.ts             # 格式化工具
│   ├── types/                     # TypeScript类型定义
│   │   ├── user.ts
│   │   ├── video.ts
│   │   └── note.ts
│   ├── App.vue
│   └── main.ts
├── public/
├── index.html
├── vite.config.ts
├── tsconfig.json
├── package.json
└── README.md
```

---

## 🔌 核心API接口设计

### 认证模块
- POST /api/auth/register - 用户注册
- POST /api/auth/login - 用户登录
- POST /api/auth/logout - 退出登录
- GET /api/auth/profile - 获取个人信息
- PUT /api/auth/profile - 更新个人信息
- POST /api/auth/password - 修改密码
- POST /api/auth/upload-avatar - 上传头像

### 视频模块
- GET /api/videos - 获取视频列表(分页、搜索、筛选)
- GET /api/videos/{id} - 获取视频详情
- POST /api/videos - 添加视频
- PUT /api/videos/{id} - 更新视频
- DELETE /api/videos/{id} - 删除视频
- POST /api/videos/parse-bilibili - 解析B站视频
- GET /api/videos/{id}/episodes - 获取视频分集
- POST /api/videos/{id}/episodes - 添加分集
- POST /api/videos/{id}/favorite - 收藏视频
- GET /api/videos/{id}/progress - 获取播放进度
- POST /api/videos/{id}/progress - 保存播放进度

### 笔记模块
- GET /api/notes - 获取笔记列表
- GET /api/notes/{id} - 获取笔记详情
- POST /api/notes - 创建笔记
- PUT /api/notes/{id} - 更新笔记
- DELETE /api/notes/{id} - 删除笔记
- GET /api/notes/search - 搜索笔记
- POST /api/notes/{id}/ai-assist - AI辅助工具(摘要、关键词等)

### AI助手模块
- GET /api/ai/models - 获取可用AI模型列表
- POST /api/ai/chat - 发送消息
- GET /api/ai/conversations - 获取对话历史
- GET /api/ai/conversations/{id} - 获取对话详情
- DELETE /api/ai/conversations/{id} - 删除对话
- POST /api/ai/summary - 生成视频摘要
- POST /api/ai/keywords - 提取关键词

### 学习追踪模块
- POST /api/study/{videoId}/start - 开始学习
- POST /api/study/{videoId}/update - 更新心跳
- POST /api/study/{videoId}/end - 结束学习
- GET /api/study/records - 获取学习记录
- GET /api/study/stats - 获取学习统计

### 统计模块
- GET /api/stats/overview - 统计总览
- GET /api/stats/realtime - 实时数据
- GET /api/stats/trend - 学习趋势
- GET /api/stats/calendar - 学习日历
- GET /api/stats/achievements - 成就列表

### 社区模块
- GET /api/community/notes - 获取公开笔记
- GET /api/community/notes/{id} - 获取笔记详情
- POST /api/community/notes/{id}/like - 点赞笔记
- GET /api/community/notes/{id}/comments - 获取评论
- POST /api/community/notes/{id}/comments - 添加评论
- POST /api/community/comments/{id}/like - 点赞评论

---

## 🎨 UI/UX设计要求

### 整体风格
- 现代简洁的设计风格
- 响应式布局,支持移动端
- 深色/浅色主题切换
- 流畅的动画过渡效果

### 核心页面
1. **登录/注册页面** - 简洁的表单设计,支持记住密码
2. **首页/仪表盘** - 展示学习统计、最近视频、热门笔记
3. **视频列表页** - 卡片布局,支持搜索、筛选、排序
4. **视频详情页** - 视频播放器、剧集列表、相关笔记
5. **笔记列表页** - 列表或卡片布局,支持搜索
6. **笔记编辑页** - Markdown编辑器、实时预览、AI工具栏
7. **AI助手页面** - 聊天界面、模型切换、历史记录
8. **学习统计页** - 图表展示、日历视图、经验值进度条
9. **社区页面** - 笔记浏览、评论互动
10. **个人中心** - 用户信息、头像、等级、成就

### 组件要求
- 视频播放器支持倍速、字幕、全屏
- Markdown编辑器支持工具栏、快捷键
- AI聊天界面支持流式输出
- 图表支持交互和动画
- 评论支持多级回复和@提醒

---

## 🔧 配置文件示例

### 后端 application.yml
```yaml
spring:
  application:
    name: learning-partner
  datasource:
    driver-class-name: com.mysql.cj.jdbc.Driver
    url: jdbc:mysql://localhost:3306/learning_partner?useUnicode=true&characterEncoding=utf8&useSSL=false&serverTimezone=Asia/Shanghai
    username: root
    password: your_password
  redis:
    host: localhost
    port: 6379
    password: 
  servlet:
    multipart:
      max-file-size: 100MB
      max-request-size: 100MB

mybatis-plus:
  mapper-locations: classpath:mapper/*.xml
  type-aliases-package: com.learningpartner.entity
  configuration:
    map-underscore-to-camel-case: true
    log-impl: org.apache.ibatis.logging.stdout.StdOutImpl

jwt:
  secret: your-secret-key-here
  expiration: 604800000  # 7天

ai:
  api-key: sk-xxxxxx
  api-base: https://api.deepseek.com
  model: deepseek-chat
  max-tokens: 2000

file:
  upload-dir: ./uploads
  max-size: 100MB

server:
  port: 8080
```

### 前端 .env
```env
VITE_APP_TITLE=智能学习伙伴系统
VITE_API_BASE_URL=http://localhost:8080/api
VITE_UPLOAD_URL=http://localhost:8080/api/upload
```

---

## 🚀 开发要求

### 代码规范
- 后端遵循阿里巴巴Java开发规范
- 前端使用ESLint + Prettier
- 变量命名清晰、注释完整
- 统一的错误处理机制
- 统一的API返回格式

### 安全要求
- JWT Token认证
- 密码bcrypt加密
- XSS防护
- CSRF防护
- SQL注入防护
- 文件上传类型和大小限制

### 性能优化
- 数据库索引优化
- Redis缓存热点数据
- 前端路由懒加载
- 图片懒加载
- API请求防抖节流
- 分页查询优化

---

## 📝 实现步骤建议

### 第一阶段:基础框架搭建
1. 创建Spring Boot项目,配置Maven依赖
2. 创建Vue3项目,配置Vite和依赖
3. 设计并创建数据库表结构
4. 配置Spring Security + JWT
5. 实现统一的返回结果封装
6. 配置Axios请求拦截器

### 第二阶段:核心功能开发
1. 用户认证模块 (注册、登录、个人中心)
2. 视频管理模块 (列表、详情、添加)
3. 笔记系统模块 (创建、编辑、查看)
4. 视频播放器集成和进度保存

### 第三阶段:高级功能开发
1. AI助手集成 (多模型支持、对话管理)
2. 学习时间追踪 (自动追踪、心跳机制)
3. B站视频解析功能
4. 笔记AI辅助工具

### 第四阶段:数据统计和社区
1. 学习数据统计和可视化
2. 经验值和等级系统
3. 社区笔记分享
4. 评论和点赞功能

### 第五阶段:优化和测试
1. 性能优化
2. 安全加固
3. 单元测试和集成测试
4. 部署文档编写

---

## 📦 部署要求

### 开发环境
- 提供Docker Compose一键启动开发环境
- 包含MySQL、Redis容器

### 生产环境
- 支持Docker部署
- 提供nginx配置文件
- 前后端分离部署
- 支持HTTPS

---

## 📚 文档要求

请提供以下文档:
1. **README.md** - 项目介绍、快速开始
2. **API文档** - 接口说明(Swagger自动生成)
3. **数据库设计文档** - ER图和表结构说明
4. **部署文档** - 开发和生产环境部署指南
5. **开发规范** - 代码规范和最佳实践

---

## 🎯 额外要求

### 可选的高级功能
- [ ] WebSocket实时通知
- [ ] 邮箱验证
- [ ] 第三方登录(GitHub、Google)
- [ ] 视频弹幕功能
- [ ] 笔记协同编辑
- [ ] PWA支持
- [ ] 国际化(i18n)
- [ ] 暗黑模式

### AI集成配置
```java
// AI服务配置示例
@Configuration
public class AIConfig {
    @Value("${ai.api-key}")
    private String apiKey;
    
    @Value("${ai.api-base}")
    private String apiBase;
    
    // 支持的模型列表
    private static final List<AIModel> MODELS = Arrays.asList(
        new AIModel("deepseek-chat", "DeepSeek-V3.1", "先进的对话模型"),
        new AIModel("deepseek-reasoner", "DeepSeek-R1", "推理专用模型"),
        new AIModel("qwen-max", "Qwen3-235B", "超大参数模型"),
        new AIModel("qwen-plus", "Qwen3-110B", "高性能模型"),
        new AIModel("qwen-turbo", "Qwen3-72B", "快速响应模型"),
        new AIModel("ERNIE-4.5-8K", "ERNIE-4.5", "文心一言最新版")
    );
}
```

---

## ✅ 验收标准

项目完成后应满足:
1. ✅ 前后端能够成功启动和运行
2. ✅ 所有核心功能模块正常工作
3. ✅ API接口文档完整
4. ✅ 代码结构清晰、注释完整
5. ✅ 数据库设计合理
6. ✅ 安全机制完善
7. ✅ UI界面美观、交互流畅
8. ✅ 响应式设计支持移动端
9. ✅ 提供完整的部署文档
10. ✅ 通过基本的功能测试

---

## 📞 参考信息

**原项目GitHub**: https://github.com/sky1232325/Database_2

**技术支持**:
- Spring Boot官方文档: https://spring.io/projects/spring-boot
- Vue3官方文档: https://vuejs.org/
- Element Plus: https://element-plus.org/
- MyBatis-Plus: https://baomidou.com/

---

## 🎓 项目信息

- **项目名称**: 智能学习伙伴系统 (Learning Partner System)
- **学校**: 武汉科技大学
- **学院**: 计算机科学与技术学院
- **课程**: 数据库系统课程设计
- **版本**: v3.0 (Vue3 + Spring Boot 重构版)

---

**请基于以上完整的需求文档,创建一个现代化的、功能完整的、代码规范的 Vue3 + Spring Boot 全栈项目。项目应该具有良好的可扩展性和可维护性,代码质量要高,注释要详细。**

**期望交付物**:
1. 完整的后端Spring Boot项目代码
2. 完整的前端Vue3项目代码
3. 数据库建表SQL脚本
4. 完整的README和部署文档
5. API接口文档(Swagger)

**开始创建项目吧! 🚀**
