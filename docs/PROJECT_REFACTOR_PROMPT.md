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

> **共19个功能模块** (14个基础模块 + 5个增强模块)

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
- 评论系统 (支持多级回复、@提醒)
- 点赞和收藏功能
- 笔记搜索和推荐
- 热门笔记排行
- 用户主页和关注系统
- 话题标签系统
- 内容审核机制
- 举报功能
- 分享到社交平台

**数据库表**:
- `comments` - 评论表
- `comment_likes` - 评论点赞表
- `user_follows` - 用户关注表
- `topics` - 话题表
- `note_reports` - 举报表

---

### 8. 文档导入模块 📄
**功能点**:
- **多格式支持**:
  - PDF文件导入和解析 (文字提取、OCR识别)
  - Word文档导入 (.docx, .doc)
  - PPT/PPTX演示文稿导入
  - Markdown文件导入
  - TXT文本文件导入
  - Excel表格导入
- **网页文章抓取**:
  - 知乎文章一键导入
  - 微信公众号文章导入
  - 掘金/CSDN等技术博客导入
  - 自定义网页内容抓取
  - 保留原文格式和图片
- **文档管理**:
  - 文档预览功能
  - 文档分类和标签
  - 全文检索
  - 文档笔记关联
  - 文档版本管理
- **智能处理**:
  - AI自动生成文档摘要
  - 提取文档关键词
  - 生成思维导图
  - 智能问答(基于文档内容)

**数据库表**:
- `documents` - 文档表
- `document_tags` - 文档标签关联表
- `document_versions` - 文档版本表

---

### 9. 全局搜索模块 🔍
**功能点**:
- **全站搜索**:
  - 视频搜索 (标题、描述、标签)
  - 笔记搜索 (标题、内容)
  - 文档搜索 (全文检索)
  - 用户搜索 (用户名、昵称)
  - 评论搜索
- **智能搜索**:
  - 搜索建议和自动补全
  - 拼音搜索支持
  - 模糊搜索
  - 搜索历史记录
  - 热门搜索关键词
- **高级筛选**:
  - 时间范围筛选
  - 分类筛选
  - 排序方式 (相关度、时间、热度)
  - 多条件组合搜索
- **搜索统计**:
  - 搜索热度统计
  - 用户搜索行为分析

**数据库表**:
- `search_history` - 搜索历史表
- `search_keywords` - 热门关键词表

---

### 10. 成就系统模块 🏆
**功能点**:
- **成就类型**:
  - 学习时长成就 (累计学习X小时)
  - 连续学习成就 (连续X天学习)
  - 笔记数量成就 (创建X条笔记)
  - 视频观看成就 (完成X个视频)
  - 社区互动成就 (获得X个点赞)
  - 文档收集成就 (导入X个文档)
  - 等级成就 (达到X级)
  - 错题掌握成就 (解决X道错题)
  - 特殊成就 (节日活动、首次操作等)
- **成就展示**:
  - 成就勋章墙
  - 成就进度追踪
  - 成就分享功能
  - 稀有度标识
  - 成就统计
- **奖励机制**:
  - 经验值奖励
  - 头衔称号
  - 虚拟徽章
  - 特殊权限解锁

**数据库表**:
- `achievements` - 成就表
- `user_achievements` - 用户成就表
- `achievement_progress` - 成就进度表

---

### 11. 智能错题本模块 📚
**功能点**:
- **错题收集**:
  - 手动添加错题
  - AI自动识别题目 (拍照/OCR)
  - 从文档/笔记中提取题目
  - 题目分类和标签
- **题目管理**:
  - 多种题型支持 (选择题、填空题、简答题、编程题)
  - 知识点关联
  - 难度标记
  - 题目收藏和分组
- **智能复习**:
  - 艾宾浩斯遗忘曲线复习提醒
  - 智能推荐复习题目
  - 薄弱知识点分析
  - 错题统计和分析
- **AI辅助**:
  - 题目解析生成
  - 相似题目推荐
  - 知识点讲解
  - 解题思路提示
- **练习模式**:
  - 随机练习
  - 专项练习
  - 模拟考试
  - 计时答题

**数据库表**:
- `questions` - 题目表
- `question_records` - 答题记录表
- `question_tags` - 题目标签表
- `review_schedule` - 复习计划表

---

### 12. 音视频播放模块 🎵
**功能点**:
- **视频播放器增强**:
  - 多种视频格式支持 (MP4, WebM, M3U8等)
  - 播放速度调节 (0.5x-2.0x)
  - 字幕支持 (SRT, VTT格式)
  - 画质切换
  - 播放列表
  - 小窗播放
  - 画中画模式
  - 断点续播
  - 播放历史记录
- **音频播放器**:
  - 音频文件播放 (MP3, WAV, M4A等)
  - 播放控制 (播放、暂停、快进、后退)
  - 播放模式 (顺序、随机、单曲循环)
  - 歌词显示 (LRC格式)
  - 音频可视化
  - 后台播放
  - 播放列表管理
  - 音频笔记关联
- **播放进度管理**:
  - 自动保存播放位置
  - 跨设备同步进度
  - 播放历史统计
  - 观看时长统计

**数据库表**:
- `media_files` - 媒体文件表
- `audio_playlist` - 音频播放列表表
- `media_subtitles` - 字幕表

---

### 13. 移动端适配模块 📱
**功能点**:
- **响应式设计**:
  - 自适应布局 (手机、平板、PC)
  - 触摸手势支持
  - 移动端优化的UI组件
  - 底部导航栏
- **PWA支持**:
  - 离线访问
  - 添加到主屏幕
  - 推送通知
  - 后台同步
- **移动端特性**:
  - 下拉刷新
  - 上拉加载更多
  - 图片懒加载
  - 无限滚动
  - 侧滑菜单
- **性能优化**:
  - 图片压缩和CDN
  - 资源按需加载
  - 虚拟滚动
  - 骨架屏

---

### 14. 移动端API模块 📲
**功能点**:
- **统一API接口**:
  - RESTful API设计
  - 版本控制 (v1, v2)
  - 统一的返回格式
  - 完整的错误码体系
- **移动端专用接口**:
  - 精简数据返回
  - 批量接口支持
  - 分页优化
  - 图片裁剪和压缩
- **认证和安全**:
  - JWT Token认证
  - 设备指纹识别
  - 接口签名验证
  - 防重放攻击
  - 接口限流
- **推送服务**:
  - 学习提醒推送
  - 评论回复通知
  - 系统消息推送
  - 自定义推送计划
- **文件上传优化**:
  - 分片上传
  - 断点续传
  - 压缩上传
  - 多文件批量上传

**支持平台**:
- iOS App (Swift/SwiftUI)
- Android App (Kotlin/Jetpack Compose)
- 微信小程序
- 支付宝小程序
- H5移动网页

---

### 15. 番茄钟专注模块 🍅
**功能点**:
- **番茄工作法**:
  - 25分钟工作+5分钟休息的经典番茄钟
  - 自定义工作和休息时长
  - 番茄钟任务关联 (关联视频、笔记、题目)
  - 番茄钟计时器 (倒计时显示)
  - 声音和桌面通知提醒
- **专注模式**:
  - 专注模式自动屏蔽通知
  - 网站过滤 (可选,浏览器扩展)
  - 全屏专注界面
  - 专注期间禁止离开页面
- **白噪音背景音**:
  - 多种白噪音选择 (雨声、咖啡厅、森林、海浪、钢琴)
  - 音量调节
  - 自定义音频上传
  - 混音功能 (同时播放多种声音)
- **统计和成就**:
  - 每日/每周/每月番茄钟完成数统计
  - 专注时长排行榜
  - 番茄钟相关成就 (完成N个番茄钟)
  - 连续专注天数记录
  - 中断次数统计和分析

**数据库表**:
```sql
CREATE TABLE pomodoro_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    task_name VARCHAR(255) COMMENT '任务名称',
    task_type VARCHAR(50) COMMENT '任务类型(video/note/question/custom)',
    task_id INT COMMENT '关联任务ID',
    duration INT DEFAULT 25 COMMENT '时长(分钟)',
    status VARCHAR(20) NOT NULL COMMENT 'working/break/completed/interrupted',
    started_at TIMESTAMP COMMENT '开始时间',
    completed_at TIMESTAMP COMMENT '完成时间',
    interruption_count INT DEFAULT 0 COMMENT '中断次数',
    white_noise VARCHAR(50) COMMENT '白噪音类型',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    INDEX idx_started_at (started_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='番茄钟会话表';

CREATE TABLE pomodoro_statistics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    stat_date DATE NOT NULL COMMENT '统计日期',
    completed_count INT DEFAULT 0 COMMENT '完成的番茄钟数',
    interrupted_count INT DEFAULT 0 COMMENT '中断的番茄钟数',
    total_focus_time INT DEFAULT 0 COMMENT '总专注时长(分钟)',
    continuous_days INT DEFAULT 0 COMMENT '连续使用天数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_date (user_id, stat_date),
    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='番茄钟统计表';
```

**新增API**:
- POST /api/pomodoro/start - 开始番茄钟
- POST /api/pomodoro/{id}/pause - 暂停番茄钟
- POST /api/pomodoro/{id}/resume - 恢复番茄钟
- POST /api/pomodoro/{id}/complete - 完成番茄钟
- POST /api/pomodoro/{id}/interrupt - 中断番茄钟
- GET /api/pomodoro/current - 获取当前进行中的番茄钟
- GET /api/pomodoro/history - 获取历史记录
- GET /api/pomodoro/statistics - 获取统计数据
- GET /api/pomodoro/ranking - 获取排行榜
- GET /api/pomodoro/white-noises - 获取白噪音列表

---

### 16. 导出功能模块 📤
**功能点**:
- **笔记导出**:
  - 导出为PDF (保留Markdown格式和样式)
  - 导出为Word文档 (.docx)
  - 导出为Markdown原文件 (.md)
  - 导出为HTML (可在浏览器查看)
  - 导出为纯文本 (.txt)
  - 支持图片内嵌或外链
  - 自定义导出封面和水印
- **学习报告导出**:
  - 生成学习报告PDF (包含图表和数据分析)
  - 自定义报告时间范围 (日/周/月/年/自定义)
  - 包含学习时长、视频观看、笔记数量等统计
  - ECharts图表转为高清图片嵌入
  - 学习趋势分析和建议
  - 成就展示
- **错题集导出**:
  - 导出错题集为PDF (适合打印)
  - 按知识点分类导出
  - 按难度分类导出
  - 包含题目、答案、解析
  - 自定义题目顺序和排版
  - 错题统计图表
- **批量导出**:
  - 批量导出多篇笔记
  - 批量导出视频列表
  - 打包导出为ZIP文件
  - 支持选择导出格式
- **自定义模板**:
  - 提供多种导出模板 (学术、简约、彩色等)
  - 自定义模板样式 (字体、颜色、布局)
  - 模板预览功能
  - 保存常用模板

**数据库表**:
```sql
CREATE TABLE export_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    export_type VARCHAR(50) NOT NULL COMMENT '导出类型(note/report/questions/batch)',
    export_format VARCHAR(20) NOT NULL COMMENT '导出格式(pdf/word/md/html/txt)',
    content_ids JSON COMMENT '导出内容ID列表',
    template_id INT COMMENT '模板ID',
    status VARCHAR(20) DEFAULT 'pending' COMMENT '状态(pending/processing/completed/failed)',
    file_path VARCHAR(1024) COMMENT '导出文件路径',
    file_size INT COMMENT '文件大小(字节)',
    error_message TEXT COMMENT '错误信息',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP COMMENT '完成时间',
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='导出任务表';

CREATE TABLE export_templates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '模板名称',
    type VARCHAR(50) NOT NULL COMMENT '适用类型(note/report/questions)',
    preview_url VARCHAR(1024) COMMENT '预览图URL',
    style_config JSON COMMENT '样式配置',
    is_default BOOLEAN DEFAULT FALSE COMMENT '是否默认模板',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='导出模板表';
```

**新增API**:
- POST /api/export/note/{id} - 导出单个笔记
- POST /api/export/notes/batch - 批量导出笔记
- POST /api/export/report - 导出学习报告
- POST /api/export/questions - 导出错题集
- GET /api/export/tasks - 获取导出任务列表
- GET /api/export/tasks/{id} - 获取任务详情
- GET /api/export/tasks/{id}/download - 下载导出文件
- DELETE /api/export/tasks/{id} - 删除导出任务
- GET /api/export/templates - 获取模板列表
- GET /api/export/templates/{id} - 获取模板详情

---

### 17. 游戏化增强模块 🎮
**功能点**:
- **每日签到系统**:
  - 每日签到奖励 (经验值+虚拟货币)
  - 连续签到额外奖励 (7天、30天、100天)
  - 补签功能 (消耗虚拟货币)
  - 签到日历展示
  - 签到排行榜
- **每日任务系统**:
  - 每日刷新的任务列表
  - 任务类型多样化:
    - 学习X分钟
    - 观看X个视频
    - 创建X条笔记
    - 完成X个番茄钟
    - 练习X道题目
    - 分享X次内容
  - 任务进度实时更新
  - 任务完成奖励
  - 每周挑战任务 (高额奖励)
- **虚拟货币系统**:
  - 金币 (通过任务、签到、学习获得)
  - 学分 (通过成就、排名获得)
  - 货币用途:
    - 补签
    - 购买模板
    - 解锁特殊功能
    - 兑换实物奖品 (可选)
- **排行榜系统**:
  - 学习时长排行榜 (日/周/月/总)
  - 经验值排行榜
  - 番茄钟排行榜
  - 笔记数量排行榜
  - 答题正确率排行榜
  - 连续学习天数排行榜
  - 实时更新
  - 排名变化提醒
- **学习宠物养成** (可选):
  - 虚拟宠物系统
  - 学习时间可喂养宠物
  - 宠物成长和进化
  - 宠物互动 (喂食、玩耍)
  - 宠物商店 (购买装饰、食物)
- **好友PK系统**:
  - 添加学习好友
  - 发起学习PK挑战
  - 实时PK进度展示
  - PK结果奖励
  - PK历史记录

**数据库表**:
```sql
CREATE TABLE check_in_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    check_in_date DATE NOT NULL COMMENT '签到日期',
    continuous_days INT DEFAULT 1 COMMENT '连续签到天数',
    reward_exp INT DEFAULT 0 COMMENT '奖励经验值',
    reward_coins INT DEFAULT 0 COMMENT '奖励金币',
    is_补签 BOOLEAN DEFAULT FALSE COMMENT '是否补签',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_date (user_id, check_in_date),
    INDEX idx_user_id (user_id),
    INDEX idx_check_in_date (check_in_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='签到记录表';

CREATE TABLE daily_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '任务名称',
    description TEXT COMMENT '任务描述',
    task_type VARCHAR(50) NOT NULL COMMENT '任务类型',
    requirement JSON NOT NULL COMMENT '完成条件(JSON格式)',
    reward_exp INT DEFAULT 0 COMMENT '奖励经验值',
    reward_coins INT DEFAULT 0 COMMENT '奖励金币',
    valid_date DATE COMMENT '有效日期(NULL表示每日任务)',
    is_weekly BOOLEAN DEFAULT FALSE COMMENT '是否周任务',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_valid_date (valid_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='每日任务表';

CREATE TABLE user_daily_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    task_id INT NOT NULL COMMENT '任务ID',
    progress INT DEFAULT 0 COMMENT '当前进度',
    target INT NOT NULL COMMENT '目标值',
    is_completed BOOLEAN DEFAULT FALSE COMMENT '是否完成',
    completed_at TIMESTAMP COMMENT '完成时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_task_id (task_id),
    INDEX idx_is_completed (is_completed),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES daily_tasks(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户任务进度表';

CREATE TABLE user_wallet (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE COMMENT '用户ID',
    coins INT DEFAULT 0 COMMENT '金币',
    points INT DEFAULT 0 COMMENT '学分',
    total_earned_coins INT DEFAULT 0 COMMENT '累计获得金币',
    total_spent_coins INT DEFAULT 0 COMMENT '累计消费金币',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户钱包表';

CREATE TABLE wallet_transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    transaction_type VARCHAR(50) NOT NULL COMMENT '交易类型',
    amount INT NOT NULL COMMENT '金额(正数为收入,负数为支出)',
    balance_after INT NOT NULL COMMENT '交易后余额',
    description VARCHAR(255) COMMENT '描述',
    related_id INT COMMENT '关联ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_transaction_type (transaction_type),
    INDEX idx_created_at (created_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='钱包交易记录表';

CREATE TABLE leaderboards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    board_type VARCHAR(50) NOT NULL COMMENT '排行榜类型',
    period VARCHAR(20) NOT NULL COMMENT '周期(daily/weekly/monthly/all)',
    score BIGINT NOT NULL COMMENT '分数',
    rank INT COMMENT '排名',
    period_date DATE COMMENT '周期日期',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_board_period (user_id, board_type, period, period_date),
    INDEX idx_board_rank (board_type, period, period_date, rank),
    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='排行榜表';
```

**新增API**:
- POST /api/checkin - 每日签到
- POST /api/checkin/补签 - 补签
- GET /api/checkin/calendar - 获取签到日历
- GET /api/tasks/daily - 获取每日任务
- GET /api/tasks/weekly - 获取每周任务
- POST /api/tasks/{id}/claim - 领取任务奖励
- GET /api/wallet/balance - 获取钱包余额
- GET /api/wallet/transactions - 获取交易记录
- GET /api/leaderboard/{type} - 获取排行榜
- GET /api/leaderboard/my-rank - 获取我的排名

---

### 18. AI学习路径规划模块 🤖
**功能点**:
- **智能路径生成**:
  - 根据用户学习目标自动生成学习路径
  - 基于用户学习历史推荐下一步内容
  - 考虑知识依赖关系 (前置知识)
  - 估算学习时长和完成时间
  - 难度梯度合理分布
- **个性化推荐**:
  - 基于协同过滤推荐视频
  - 基于内容推荐相关笔记
  - 基于学习进度推荐题目
  - 推荐理由说明
  - 推荐置信度显示
- **知识图谱**:
  - 构建知识点关联图
  - 可视化知识点依赖关系
  - 知识点掌握度评估
  - 薄弱知识点识别
  - 知识体系完整性分析
- **学习路径管理**:
  - 创建自定义学习路径
  - 路径模板 (考研、编程、语言学习等)
  - 路径节点 (视频、笔记、文档、题目)
  - 路径进度追踪
  - 路径完成度可视化
  - 路径调整和优化
  - 路径分享和复制
- **智能建议**:
  - 每日学习建议
  - 最佳学习时间推荐
  - 学习方法指导
  - 复习提醒
  - 学习瓶颈分析

**数据库表**:
```sql
CREATE TABLE learning_paths (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT COMMENT '用户ID(NULL表示公共模板)',
    name VARCHAR(200) NOT NULL COMMENT '路径名称',
    description TEXT COMMENT '路径描述',
    category VARCHAR(50) COMMENT '分类',
    difficulty INT DEFAULT 1 COMMENT '难度(1-5)',
    estimated_hours INT COMMENT '预计学时',
    is_template BOOLEAN DEFAULT FALSE COMMENT '是否模板',
    is_public BOOLEAN DEFAULT FALSE COMMENT '是否公开',
    fork_count INT DEFAULT 0 COMMENT '复制次数',
    completion_count INT DEFAULT 0 COMMENT '完成人数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_category (category),
    INDEX idx_is_template (is_template),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习路径表';

CREATE TABLE path_nodes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    path_id INT NOT NULL COMMENT '路径ID',
    node_type VARCHAR(50) NOT NULL COMMENT '节点类型(video/note/document/question/custom)',
    node_id INT COMMENT '关联内容ID',
    title VARCHAR(255) NOT NULL COMMENT '节点标题',
    description TEXT COMMENT '节点描述',
    sequence INT NOT NULL COMMENT '顺序',
    estimated_minutes INT COMMENT '预计学习时长(分钟)',
    prerequisites JSON COMMENT '前置节点ID列表',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_path_id (path_id),
    INDEX idx_sequence (sequence),
    FOREIGN KEY (path_id) REFERENCES learning_paths(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='路径节点表';

CREATE TABLE user_path_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    path_id INT NOT NULL COMMENT '路径ID',
    current_node_id INT COMMENT '当前节点ID',
    completed_nodes JSON COMMENT '已完成节点ID列表',
    progress_percentage INT DEFAULT 0 COMMENT '完成百分比',
    started_at TIMESTAMP COMMENT '开始时间',
    last_study_at TIMESTAMP COMMENT '最后学习时间',
    completed_at TIMESTAMP COMMENT '完成时间',
    total_study_time INT DEFAULT 0 COMMENT '总学习时长(分钟)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_path (user_id, path_id),
    INDEX idx_user_id (user_id),
    INDEX idx_path_id (path_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (path_id) REFERENCES learning_paths(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户路径进度表';

CREATE TABLE knowledge_graph (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL COMMENT '知识点名称',
    category VARCHAR(50) COMMENT '分类',
    description TEXT COMMENT '描述',
    difficulty INT DEFAULT 1 COMMENT '难度',
    prerequisites JSON COMMENT '前置知识点ID列表',
    related_resources JSON COMMENT '关联资源(视频、笔记等)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_name (name),
    INDEX idx_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识图谱表';

CREATE TABLE user_knowledge_mastery (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    knowledge_id INT NOT NULL COMMENT '知识点ID',
    mastery_level INT DEFAULT 0 COMMENT '掌握程度(0-100)',
    study_count INT DEFAULT 0 COMMENT '学习次数',
    last_study_at TIMESTAMP COMMENT '最后学习时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_knowledge (user_id, knowledge_id),
    INDEX idx_user_id (user_id),
    INDEX idx_knowledge_id (knowledge_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (knowledge_id) REFERENCES knowledge_graph(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户知识掌握度表';
```

**新增API**:
- POST /api/learning-path/generate - AI生成学习路径
- GET /api/learning-path/templates - 获取路径模板
- GET /api/learning-path/{id} - 获取路径详情
- POST /api/learning-path - 创建学习路径
- PUT /api/learning-path/{id} - 更新路径
- DELETE /api/learning-path/{id} - 删除路径
- POST /api/learning-path/{id}/fork - 复制路径
- POST /api/learning-path/{id}/start - 开始学习路径
- PUT /api/learning-path/{id}/progress - 更新进度
- POST /api/learning-path/{id}/complete-node - 完成节点
- GET /api/learning-path/{id}/next-node - 获取下一个节点
- GET /api/recommend/videos - 推荐视频
- GET /api/recommend/notes - 推荐笔记
- GET /api/recommend/daily - 每日推荐
- GET /api/knowledge-graph - 获取知识图谱
- GET /api/knowledge-graph/mastery - 获取掌握度分析
- GET /api/ai/learning-advice - 获取AI学习建议

---

### 19. 学习小组模块 👨‍👩‍👧‍👦
**功能点**:
- **小组管理**:
  - 创建学习小组
  - 加入小组 (公开/邀请码/申请审核)
  - 小组信息编辑 (名称、描述、封面)
  - 成员管理 (邀请、移除、角色分配)
  - 角色权限 (管理员、老师、成员)
  - 小组解散
- **小组资源库**:
  - 共享视频资源
  - 共享笔记资源
  - 共享文档资源
  - 共享学习路径
  - 资源分类和标签
  - 资源搜索和筛选
  - 资源收藏
  - 资源下载统计
- **小组讨论区**:
  - 发布讨论话题
  - 话题分类 (问答、分享、讨论)
  - 回复和评论
  - @提醒成员
  - 话题置顶和加精
  - 话题搜索
  - 热门话题
- **小组作业/任务**:
  - 发布作业任务
  - 任务类型 (视频观看、笔记提交、题目练习)
  - 任务截止时间
  - 任务提交
  - 作业批改和评分
  - 作业统计
- **小组统计**:
  - 成员学习时长排行
  - 成员活跃度排行
  - 小组学习数据统计
  - 成员进度对比
  - 小组学习报告
- **小组活动**:
  - 创建小组活动
  - 活动报名
  - 活动签到
  - 活动提醒
  - 活动总结

**数据库表**:
```sql
CREATE TABLE study_groups (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '小组名称',
    description TEXT COMMENT '小组描述',
    cover_url VARCHAR(1024) COMMENT '封面URL',
    creator_id INT NOT NULL COMMENT '创建者ID',
    member_count INT DEFAULT 0 COMMENT '成员数量',
    max_members INT DEFAULT 100 COMMENT '最大成员数',
    is_public BOOLEAN DEFAULT TRUE COMMENT '是否公开',
    join_mode VARCHAR(20) DEFAULT 'free' COMMENT '加入方式(free/invite/approval)',
    invite_code VARCHAR(20) UNIQUE COMMENT '邀请码',
    category VARCHAR(50) COMMENT '分类',
    tags VARCHAR(500) COMMENT '标签',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_creator_id (creator_id),
    INDEX idx_category (category),
    INDEX idx_is_public (is_public),
    FOREIGN KEY (creator_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习小组表';

CREATE TABLE group_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL COMMENT '小组ID',
    user_id INT NOT NULL COMMENT '用户ID',
    role VARCHAR(20) DEFAULT 'member' COMMENT '角色(admin/teacher/member)',
    status VARCHAR(20) DEFAULT 'active' COMMENT '状态(active/pending/banned)',
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_group_user (group_id, user_id),
    INDEX idx_group_id (group_id),
    INDEX idx_user_id (user_id),
    INDEX idx_role (role),
    FOREIGN KEY (group_id) REFERENCES study_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='小组成员表';

CREATE TABLE group_resources (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL COMMENT '小组ID',
    user_id INT NOT NULL COMMENT '分享者ID',
    resource_type VARCHAR(50) NOT NULL COMMENT '资源类型(video/note/document/path)',
    resource_id INT NOT NULL COMMENT '资源ID',
    title VARCHAR(255) NOT NULL COMMENT '资源标题',
    description TEXT COMMENT '描述',
    tags VARCHAR(500) COMMENT '标签',
    download_count INT DEFAULT 0 COMMENT '下载次数',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_group_id (group_id),
    INDEX idx_user_id (user_id),
    INDEX idx_resource_type (resource_type),
    FOREIGN KEY (group_id) REFERENCES study_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='小组资源表';

CREATE TABLE group_discussions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL COMMENT '小组ID',
    user_id INT NOT NULL COMMENT '发布者ID',
    title VARCHAR(255) NOT NULL COMMENT '话题标题',
    content TEXT NOT NULL COMMENT '话题内容',
    topic_type VARCHAR(50) DEFAULT 'discussion' COMMENT '话题类型(question/share/discussion)',
    is_pinned BOOLEAN DEFAULT FALSE COMMENT '是否置顶',
    is_featured BOOLEAN DEFAULT FALSE COMMENT '是否加精',
    view_count INT DEFAULT 0 COMMENT '浏览次数',
    reply_count INT DEFAULT 0 COMMENT '回复数',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    last_reply_at TIMESTAMP COMMENT '最后回复时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_group_id (group_id),
    INDEX idx_user_id (user_id),
    INDEX idx_is_pinned (is_pinned),
    INDEX idx_last_reply_at (last_reply_at),
    FOREIGN KEY (group_id) REFERENCES study_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='小组讨论表';

CREATE TABLE group_discussion_replies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    discussion_id INT NOT NULL COMMENT '讨论ID',
    user_id INT NOT NULL COMMENT '回复者ID',
    content TEXT NOT NULL COMMENT '回复内容',
    parent_reply_id INT COMMENT '父回复ID',
    mentioned_user_ids JSON COMMENT '提及的用户ID列表',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_discussion_id (discussion_id),
    INDEX idx_user_id (user_id),
    INDEX idx_parent_reply_id (parent_reply_id),
    FOREIGN KEY (discussion_id) REFERENCES group_discussions(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_reply_id) REFERENCES group_discussion_replies(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='讨论回复表';

CREATE TABLE group_assignments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL COMMENT '小组ID',
    teacher_id INT NOT NULL COMMENT '发布者ID',
    title VARCHAR(255) NOT NULL COMMENT '作业标题',
    description TEXT COMMENT '作业描述',
    assignment_type VARCHAR(50) NOT NULL COMMENT '作业类型',
    requirements JSON COMMENT '要求(JSON格式)',
    deadline TIMESTAMP COMMENT '截止时间',
    total_score INT DEFAULT 100 COMMENT '总分',
    submission_count INT DEFAULT 0 COMMENT '提交人数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_group_id (group_id),
    INDEX idx_teacher_id (teacher_id),
    INDEX idx_deadline (deadline),
    FOREIGN KEY (group_id) REFERENCES study_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='小组作业表';

CREATE TABLE assignment_submissions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    assignment_id INT NOT NULL COMMENT '作业ID',
    user_id INT NOT NULL COMMENT '提交者ID',
    content TEXT COMMENT '作业内容',
    attachments JSON COMMENT '附件列表',
    score INT COMMENT '得分',
    feedback TEXT COMMENT '批改反馈',
    status VARCHAR(20) DEFAULT 'submitted' COMMENT '状态(submitted/graded)',
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    graded_at TIMESTAMP COMMENT '批改时间',
    UNIQUE KEY uk_assignment_user (assignment_id, user_id),
    INDEX idx_assignment_id (assignment_id),
    INDEX idx_user_id (user_id),
    FOREIGN KEY (assignment_id) REFERENCES group_assignments(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='作业提交表';
```

**新增API**:
- POST /api/groups - 创建小组
- GET /api/groups - 获取小组列表
- GET /api/groups/{id} - 获取小组详情
- PUT /api/groups/{id} - 更新小组信息
- DELETE /api/groups/{id} - 解散小组
- POST /api/groups/{id}/join - 加入小组
- POST /api/groups/{id}/leave - 退出小组
- GET /api/groups/{id}/members - 获取成员列表
- PUT /api/groups/{id}/members/{userId}/role - 修改成员角色
- DELETE /api/groups/{id}/members/{userId} - 移除成员
- GET /api/groups/{id}/resources - 获取资源列表
- POST /api/groups/{id}/resources - 分享资源
- DELETE /api/groups/{id}/resources/{resourceId} - 删除资源
- GET /api/groups/{id}/discussions - 获取讨论列表
- POST /api/groups/{id}/discussions - 发布讨论
- GET /api/groups/{id}/discussions/{discussionId} - 获取讨论详情
- POST /api/groups/{id}/discussions/{discussionId}/reply - 回复讨论
- GET /api/groups/{id}/assignments - 获取作业列表
- POST /api/groups/{id}/assignments - 发布作业
- POST /api/groups/{id}/assignments/{assignmentId}/submit - 提交作业
- PUT /api/groups/{id}/assignments/{assignmentId}/submissions/{submissionId}/grade - 批改作业
- GET /api/groups/{id}/statistics - 获取小组统计

---

**支持平台**:
- iOS App (Swift/SwiftUI)
- Android App (Kotlin/Jetpack Compose)
- 微信小程序
- 支付宝小程序
- H5移动网页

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

-- 文档表
CREATE TABLE documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    title VARCHAR(255) NOT NULL COMMENT '文档标题',
    content MEDIUMTEXT COMMENT '文档内容',
    file_type VARCHAR(50) NOT NULL COMMENT '文件类型(pdf/word/txt/url)',
    file_path VARCHAR(1024) COMMENT '文件路径',
    source_url VARCHAR(1024) COMMENT '来源URL',
    file_size INT COMMENT '文件大小(字节)',
    page_count INT COMMENT '页数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_file_type (file_type),
    FULLTEXT INDEX ft_content (title, content) WITH PARSER ngram,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文档表';

-- 题目表
CREATE TABLE questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    question_type VARCHAR(20) NOT NULL COMMENT '题型(choice/fill/essay/code)',
    title VARCHAR(500) NOT NULL COMMENT '题目内容',
    options JSON COMMENT '选项(JSON格式)',
    answer TEXT COMMENT '答案',
    explanation TEXT COMMENT '解析',
    difficulty INT DEFAULT 1 COMMENT '难度(1-5)',
    knowledge_point VARCHAR(200) COMMENT '知识点',
    tags VARCHAR(500) COMMENT '标签',
    error_count INT DEFAULT 0 COMMENT '错误次数',
    correct_count INT DEFAULT 0 COMMENT '正确次数',
    last_review_at TIMESTAMP NULL COMMENT '最后复习时间',
    next_review_at TIMESTAMP NULL COMMENT '下次复习时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_knowledge_point (knowledge_point),
    INDEX idx_next_review (next_review_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='题目表';

-- 答题记录表
CREATE TABLE question_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    question_id INT NOT NULL COMMENT '题目ID',
    user_answer TEXT COMMENT '用户答案',
    is_correct BOOLEAN NOT NULL COMMENT '是否正确',
    time_spent INT COMMENT '答题时长(秒)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_question_id (question_id),
    INDEX idx_created_at (created_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='答题记录表';

-- 成就表
CREATE TABLE achievements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '成就名称',
    description TEXT COMMENT '成就描述',
    icon VARCHAR(500) COMMENT '图标URL',
    category VARCHAR(50) NOT NULL COMMENT '分类',
    requirement JSON NOT NULL COMMENT '达成条件(JSON)',
    reward_exp INT DEFAULT 0 COMMENT '奖励经验值',
    rarity VARCHAR(20) DEFAULT 'common' COMMENT '稀有度(common/rare/epic/legendary)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='成就表';

-- 用户成就表
CREATE TABLE user_achievements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    achievement_id INT NOT NULL COMMENT '成就ID',
    progress INT DEFAULT 0 COMMENT '当前进度',
    is_completed BOOLEAN DEFAULT FALSE COMMENT '是否完成',
    completed_at TIMESTAMP NULL COMMENT '完成时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_achievement_id (achievement_id),
    UNIQUE KEY uk_user_achievement (user_id, achievement_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (achievement_id) REFERENCES achievements(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户成就表';

-- 音频文件表
CREATE TABLE audio_files (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    title VARCHAR(255) NOT NULL COMMENT '音频标题',
    artist VARCHAR(100) COMMENT '艺术家',
    album VARCHAR(100) COMMENT '专辑',
    duration INT COMMENT '时长(秒)',
    file_path VARCHAR(1024) NOT NULL COMMENT '文件路径',
    cover_url VARCHAR(1024) COMMENT '封面URL',
    lyrics TEXT COMMENT '歌词',
    file_size INT COMMENT '文件大小',
    play_count INT DEFAULT 0 COMMENT '播放次数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='音频文件表';

-- 搜索历史表
CREATE TABLE search_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    keyword VARCHAR(200) NOT NULL COMMENT '搜索关键词',
    search_type VARCHAR(50) COMMENT '搜索类型',
    result_count INT DEFAULT 0 COMMENT '结果数量',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_created_at (created_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='搜索历史表';

-- 用户关注表
CREATE TABLE user_follows (
    id INT AUTO_INCREMENT PRIMARY KEY,
    follower_id INT NOT NULL COMMENT '关注者ID',
    following_id INT NOT NULL COMMENT '被关注者ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_follower (follower_id),
    INDEX idx_following (following_id),
    UNIQUE KEY uk_follow (follower_id, following_id),
    FOREIGN KEY (follower_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (following_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户关注表';

-- 推送通知表
CREATE TABLE push_notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    title VARCHAR(200) NOT NULL COMMENT '通知标题',
    content TEXT COMMENT '通知内容',
    type VARCHAR(50) NOT NULL COMMENT '类型(comment/like/system/reminder)',
    link VARCHAR(500) COMMENT '跳转链接',
    is_read BOOLEAN DEFAULT FALSE COMMENT '是否已读',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_is_read (is_read),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='推送通知表';
```

**其他表**: tags, video_tags, video_episodes, video_progress, favorites, comment_likes, study_sessions, study_plans, topics, document_tags, review_schedule, media_subtitles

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
│   │   ├── CommunityController.java
│   │   ├── DocumentController.java
│   │   ├── SearchController.java
│   │   ├── QuestionController.java
│   │   ├── AchievementController.java
│   │   ├── AudioController.java
│   │   ├── NotificationController.java
│   │   ├── PomodoroController.java      # 番茄钟控制器
│   │   ├── ExportController.java        # 导出控制器
│   │   ├── GamificationController.java  # 游戏化控制器
│   │   ├── LearningPathController.java  # 学习路径控制器
│   │   └── GroupController.java         # 学习小组控制器
│   ├── service/                   # 服务层
│   │   ├── UserService.java
│   │   ├── VideoService.java
│   │   ├── NoteService.java
│   │   ├── AIService.java
│   │   ├── StudyTrackerService.java
│   │   ├── BilibiliService.java
│   │   ├── StatsService.java
│   │   ├── DocumentService.java
│   │   ├── DocumentParserService.java
│   │   ├── WebCrawlerService.java
│   │   ├── SearchService.java
│   │   ├── QuestionService.java
│   │   ├── ReviewScheduleService.java
│   │   ├── AchievementService.java
│   │   ├── AudioService.java
│   │   ├── PushNotificationService.java
│   │   ├── PomodoroService.java         # 番茄钟服务
│   │   ├── ExportService.java           # 导出服务
│   │   ├── CheckinService.java          # 签到服务
│   │   ├── TaskService.java             # 任务服务
│   │   ├── WalletService.java           # 钱包服务
│   │   ├── LeaderboardService.java      # 排行榜服务
│   │   ├── LearningPathService.java     # 学习路径服务
│   │   ├── RecommendService.java        # 推荐服务
│   │   ├── KnowledgeGraphService.java   # 知识图谱服务
│   │   └── GroupService.java            # 学习小组服务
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
│   │   ├── community.ts
│   │   ├── document.ts
│   │   ├── search.ts
│   │   ├── question.ts
│   │   ├── achievement.ts
│   │   ├── audio.ts
│   │   ├── notification.ts
│   │   ├── pomodoro.ts          # 番茄钟API
│   │   ├── export.ts            # 导出API
│   │   ├── gamification.ts      # 游戏化API
│   │   ├── learningPath.ts      # 学习路径API
│   │   └── group.ts             # 学习小组API
│   ├── assets/                    # 静态资源
│   │   ├── images/
│   │   ├── styles/
│   │   └── icons/
│   ├── components/                # 公共组件
│   │   ├── VideoPlayer.vue       # 视频播放器
│   │   ├── AudioPlayer.vue       # 音频播放器
│   │   ├── MarkdownEditor.vue    # Markdown编辑器
│   │   ├── AIChat.vue            # AI聊天组件
│   │   ├── CommentList.vue       # 评论列表
│   │   ├── UserCard.vue          # 用户卡片
│   │   ├── SearchBar.vue         # 搜索栏
│   │   ├── DocumentViewer.vue    # 文档预览器
│   │   ├── QuestionCard.vue      # 题目卡片
│   │   ├── AchievementBadge.vue  # 成就徽章
│   │   ├── ProgressBar.vue       # 进度条
│   │   ├── PomodoroTimer.vue     # 番茄钟计时器
│   │   ├── ExportDialog.vue      # 导出对话框
│   │   ├── TaskCard.vue          # 任务卡片
│   │   ├── LeaderboardTable.vue  # 排行榜表格
│   │   ├── PathTimeline.vue      # 学习路径时间线
│   │   └── KnowledgeGraph.vue    # 知识图谱组件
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
│   │   ├── document/
│   │   │   ├── DocumentList.vue
│   │   │   ├── DocumentImport.vue
│   │   │   └── DocumentViewer.vue
│   │   ├── question/
│   │   │   ├── QuestionList.vue
│   │   │   ├── QuestionPractice.vue
│   │   │   └── QuestionAnalysis.vue
│   │   ├── achievement/
│   │   │   └── AchievementCenter.vue
│   │   ├── audio/
│   │   │   ├── AudioList.vue
│   │   │   └── AudioPlayer.vue
│   │   ├── search/
│   │   │   └── SearchResult.vue
│   │   ├── pomodoro/
│   │   │   └── PomodoroTimer.vue
│   │   ├── gamification/
│   │   │   ├── Checkin.vue
│   │   │   ├── DailyTasks.vue
│   │   │   ├── Leaderboard.vue
│   │   │   └── Wallet.vue
│   │   ├── learning-path/
│   │   │   ├── PathList.vue
│   │   │   ├── PathDetail.vue
│   │   │   ├── PathEditor.vue
│   │   │   └── KnowledgeGraph.vue
│   │   ├── group/
│   │   │   ├── GroupList.vue
│   │   │   ├── GroupDetail.vue
│   │   │   ├── GroupDiscussion.vue
│   │   │   ├── GroupResources.vue
│   │   │   └── GroupAssignments.vue
│   │   └── user/
│   │       ├── Profile.vue
│   │       ├── Settings.vue
│   │       └── Achievements.vue
│   ├── store/                     # Pinia状态管理
│   │   ├── user.ts
│   │   ├── video.ts
│   │   ├── note.ts
│   │   ├── ai.ts
│   │   ├── document.ts
│   │   ├── question.ts
│   │   ├── achievement.ts
│   │   ├── audio.ts
│   │   ├── search.ts
│   │   ├── pomodoro.ts          # 番茄钟状态
│   │   ├── gamification.ts      # 游戏化状态
│   │   ├── learningPath.ts      # 学习路径状态
│   │   └── group.ts             # 学习小组状态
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
- POST /api/community/users/{id}/follow - 关注用户
- DELETE /api/community/users/{id}/follow - 取消关注
- GET /api/community/users/{id}/followers - 获取粉丝列表
- GET /api/community/users/{id}/following - 获取关注列表

### 文档模块
- POST /api/documents/upload - 上传文档文件
- POST /api/documents/import-url - 从URL导入文档
- POST /api/documents/parse-zhihu - 解析知乎文章
- POST /api/documents/parse-wechat - 解析微信文章
- GET /api/documents - 获取文档列表
- GET /api/documents/{id} - 获取文档详情
- PUT /api/documents/{id} - 更新文档
- DELETE /api/documents/{id} - 删除文档
- GET /api/documents/{id}/preview - 预览文档
- POST /api/documents/{id}/extract-text - 提取文档文字(OCR)

### 搜索模块
- GET /api/search - 全局搜索
- GET /api/search/suggest - 搜索建议
- GET /api/search/history - 搜索历史
- DELETE /api/search/history - 清空搜索历史
- GET /api/search/hot-keywords - 热门搜索词
- GET /api/search/videos - 搜索视频
- GET /api/search/notes - 搜索笔记
- GET /api/search/documents - 搜索文档
- GET /api/search/users - 搜索用户

### 错题本模块
- GET /api/questions - 获取题目列表
- GET /api/questions/{id} - 获取题目详情
- POST /api/questions - 添加题目
- POST /api/questions/ocr - OCR识别题目
- PUT /api/questions/{id} - 更新题目
- DELETE /api/questions/{id} - 删除题目
- POST /api/questions/{id}/answer - 提交答案
- GET /api/questions/review - 获取复习题目
- GET /api/questions/statistics - 错题统计
- POST /api/questions/{id}/generate-similar - 生成相似题目(AI)
- GET /api/questions/weak-points - 薄弱知识点分析

### 成就模块
- GET /api/achievements - 获取所有成就
- GET /api/achievements/user - 获取用户成就
- GET /api/achievements/{id}/progress - 获取成就进度
- POST /api/achievements/{id}/claim - 领取成就奖励
- GET /api/achievements/statistics - 成就统计

### 音频模块
- POST /api/audio/upload - 上传音频文件
- GET /api/audio - 获取音频列表
- GET /api/audio/{id} - 获取音频详情
- PUT /api/audio/{id} - 更新音频信息
- DELETE /api/audio/{id} - 删除音频
- GET /api/audio/{id}/lyrics - 获取歌词
- POST /api/audio/{id}/play - 记录播放
- GET /api/audio/playlists - 获取播放列表
- POST /api/audio/playlists - 创建播放列表
- PUT /api/audio/playlists/{id} - 更新播放列表

### 通知模块
- GET /api/notifications - 获取通知列表
- GET /api/notifications/unread-count - 获取未读数量
- PUT /api/notifications/{id}/read - 标记已读
- PUT /api/notifications/read-all - 全部标记已读
- DELETE /api/notifications/{id} - 删除通知
- POST /api/notifications/settings - 通知设置

### 移动端专用API
- POST /api/mobile/device/register - 注册设备(推送)
- POST /api/mobile/device/unregister - 注销设备
- GET /api/mobile/config - 获取移动端配置
- POST /api/mobile/feedback - 用户反馈
- GET /api/mobile/version - 检查版本更新
- POST /api/mobile/crash-report - 崩溃报告

---

## 🎨 UI/UX设计要求

### 整体风格
- 现代简洁的设计风格
- 响应式布局,支持移动端
- 深色/浅色主题切换
- 流畅的动画过渡效果

### 核心页面
1. **登录/注册页面** - 简洁的表单设计,支持记住密码
2. **首页/仪表盘** - 展示学习统计、最近视频、热门笔记、成就进度
3. **视频列表页** - 卡片布局,支持搜索、筛选、排序
4. **视频详情页** - 视频播放器、剧集列表、相关笔记、进度保存
5. **笔记列表页** - 列表或卡片布局,支持搜索和筛选
6. **笔记编辑页** - Markdown编辑器、实时预览、AI工具栏
7. **AI助手页面** - 聊天界面、模型切换、历史记录
8. **学习统计页** - 图表展示、日历视图、经验值进度条
9. **社区页面** - 笔记浏览、评论互动、用户关注
10. **个人中心** - 用户信息、头像、等级、成就墙
11. **文档中心** - 文档列表、导入功能、预览功能
12. **搜索页面** - 全局搜索、搜索历史、热门搜索
13. **错题本页面** - 题目列表、练习模式、统计分析
14. **成就中心** - 成就列表、进度展示、勋章墙
15. **音频播放页** - 播放器界面、播放列表、歌词显示
16. **番茄钟页面** - 计时器、专注模式、白噪音、统计
17. **任务中心** - 每日任务、签到、排行榜、钱包
18. **学习路径页** - 路径列表、进度追踪、知识图谱
19. **学习小组页** - 小组列表、讨论区、资源库、作业

### 组件要求
- 视频播放器支持倍速、字幕、全屏、画中画
- 音频播放器支持后台播放、播放列表、歌词显示
- Markdown编辑器支持工具栏、快捷键、实时预览
- AI聊天界面支持流式输出、代码高亮
- 图表支持交互和动画
- 评论支持多级回复和@提醒
- 文档预览器支持PDF、Word、PPT等格式
- 题目卡片支持多种题型展示
- 搜索组件支持自动补全和历史记录
- 成就徽章支持动画效果和稀有度标识
- 番茄钟计时器支持倒计时、声音提醒、暂停恢复
- 任务卡片支持进度显示、一键领取奖励
- 学习路径时间线支持拖拽排序、可视化进度
- 知识图谱支持交互式探索、缩放拖拽
- 小组讨论支持实时更新、富文本编辑

### 移动端特殊要求
- 底部Tab导航 (首页、视频、笔记、社区、我的)
- 手势操作 (滑动返回、下拉刷新、上拉加载)
- 触摸优化 (按钮大小、间距)
- 适配刘海屏和折叠屏
- 横竖屏切换适配
- 虚拟键盘适配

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
  allowed-types: jpg,jpeg,png,gif,pdf,doc,docx,ppt,pptx,txt,mp3,mp4,m4a,wav

document:
  ocr-enabled: true
  ocr-api-key: your-ocr-api-key

search:
  elasticsearch:
    host: localhost
    port: 9200
  # 或使用MySQL全文索引

notification:
  push:
    enabled: true
    ios-cert-path: ./certs/ios.p12
    android-key: your-fcm-key
  email:
    enabled: true
    smtp-host: smtp.gmail.com
    smtp-port: 587
    username: your-email@gmail.com
    password: your-password

review:
  intervals: 1,3,7,15,30  # 复习间隔(天)

server:
  port: 8080
```

### 前端 .env
```env
VITE_APP_TITLE=智能学习伙伴系统
VITE_API_BASE_URL=http://localhost:8080/api
VITE_UPLOAD_URL=http://localhost:8080/api/upload
VITE_WS_URL=ws://localhost:8080/ws

# 移动端专用
VITE_MOBILE_MODE=false
VITE_APP_VERSION=3.0.0

# 第三方服务
VITE_MAP_KEY=your-map-key
VITE_OSS_BUCKET=your-bucket
```

### 微信小程序配置
```json
{
  "appid": "your-appid",
  "projectname": "learning-partner-mini",
  "setting": {
    "urlCheck": false,
    "es6": true,
    "enhance": true
  },
  "pages": [
    "pages/index/index",
    "pages/video/video",
    "pages/note/note",
    "pages/community/community",
    "pages/profile/profile"
  ]
}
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
- ElasticSearch全文搜索
- 前端路由懒加载
- 图片懒加载和CDN
- API请求防抖节流
- 分页查询优化
- 虚拟滚动(长列表)
- 文件分片上传
- 图片压缩和裁剪
- 音视频流式传输

### 移动端优化
- 减少HTTP请求
- 启用gzip压缩
- 使用WebP格式图片
- 骨架屏加载
- 预加载关键资源
- Service Worker缓存
- 减少包体积
- 按需加载组件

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
5. 文档导入功能 (PDF、Word、网页抓取)
6. 全局搜索功能 (ElasticSearch或MySQL全文索引)
7. 音频播放器集成

### 第四阶段:数据统计和社区
1. 学习数据统计和可视化
2. 经验值和等级系统
3. 社区笔记分享和关注系统
4. 评论和点赞功能
5. 错题本功能 (艾宾浩斯复习)
6. 成就系统实现

### 第五阶段:移动端和优化
1. 移动端响应式适配
2. PWA功能实现
3. 推送通知系统
4. 移动端API优化
5. 微信小程序开发
6. 性能优化和安全加固
7. 单元测试和集成测试
8. 部署文档编写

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
- [x] WebSocket实时通知
- [x] 移动端适配和优化
- [x] 文档导入 (PDF、Word、网页)
- [x] 全局搜索功能
- [x] 错题本和智能复习
- [x] 成就系统
- [x] 音频播放器
- [x] 推送通知
- [ ] 邮箱验证
- [ ] 第三方登录(GitHub、Google、微信)
- [ ] 视频弹幕功能
- [ ] 笔记协同编辑
- [x] PWA支持
- [ ] 国际化(i18n)
- [x] 暗黑模式
- [ ] 语音识别(笔记语音输入)
- [ ] 视频字幕自动生成
- [ ] AI自动整理学习路径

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

### 文档解析配置
```java
// PDF解析 - Apache PDFBox
@Service
public class DocumentParserService {
    // 解析PDF文件
    public String parsePDF(MultipartFile file) throws IOException {
        PDDocument document = PDDocument.load(file.getInputStream());
        PDFTextStripper stripper = new PDFTextStripper();
        String text = stripper.getText(document);
        document.close();
        return text;
    }
    
    // 解析Word文件 - Apache POI
    public String parseWord(MultipartFile file) throws IOException {
        XWPFDocument document = new XWPFDocument(file.getInputStream());
        XWPFWordExtractor extractor = new XWPFWordExtractor(document);
        String text = extractor.getText();
        extractor.close();
        return text;
    }
    
    // 网页抓取 - Jsoup
    public String parseWebPage(String url) throws IOException {
        Document doc = Jsoup.connect(url).get();
        return doc.body().text();
    }
}
```

### 搜索配置 (ElasticSearch)
```java
@Configuration
public class ElasticSearchConfig {
    @Value("${search.elasticsearch.host}")
    private String host;
    
    @Value("${search.elasticsearch.port}")
    private int port;
    
    @Bean
    public RestHighLevelClient elasticsearchClient() {
        return new RestHighLevelClient(
            RestClient.builder(new HttpHost(host, port, "http"))
        );
    }
}
```

### 推送通知配置
```java
@Service
public class PushNotificationService {
    // iOS推送 - APNs
    public void sendIOSNotification(String deviceToken, String title, String body) {
        // 使用pushy库发送APNs推送
    }
    
    // Android推送 - FCM
    public void sendAndroidNotification(String deviceToken, String title, String body) {
        // 使用firebase-admin发送FCM推送
    }
    
    // 微信小程序推送
    public void sendWechatNotification(String openid, String templateId, Map<String, Object> data) {
        // 调用微信API发送模板消息
    }
}
```

### 错题复习算法
```java
@Service
public class ReviewScheduleService {
    // 艾宾浩斯遗忘曲线间隔(天)
    private static final int[] INTERVALS = {1, 3, 7, 15, 30};
    
    // 计算下次复习时间
    public LocalDateTime calculateNextReview(int reviewCount, boolean isCorrect) {
        if (!isCorrect) {
            return LocalDateTime.now().plusDays(1); // 答错重新开始
        }
        int intervalIndex = Math.min(reviewCount, INTERVALS.length - 1);
        return LocalDateTime.now().plusDays(INTERVALS[intervalIndex]);
    }
}
```

---

## ✅ 验收标准

项目完成后应满足:
1. ✅ 前后端能够成功启动和运行
2. ✅ 所有核心功能模块正常工作 (**19个模块**)
3. ✅ API接口文档完整 (**100+个接口**)
4. ✅ 代码结构清晰、注释完整
5. ✅ 数据库设计合理 (**30+个表**)
6. ✅ 安全机制完善 (JWT、加密、防护)
7. ✅ UI界面美观、交互流畅
8. ✅ 响应式设计支持移动端
9. ✅ 文档导入功能正常 (PDF、Word、网页)
10. ✅ 搜索功能准确快速
11. ✅ 错题本智能复习算法正确
12. ✅ 音视频播放流畅
13. ✅ 推送通知正常工作
14. ✅ 移动端API完整
15. ✅ **番茄钟专注功能完整** (计时、白噪音、统计)
16. ✅ **导出功能正常** (PDF、Word、Markdown)
17. ✅ **游戏化元素完整** (签到、任务、排行榜)
18. ✅ **AI学习路径推荐准确** (知识图谱、路径规划)
19. ✅ **学习小组功能完整** (讨论、资源、作业)
20. ✅ 提供完整的部署文档
21. ✅ 通过基本的功能测试

---

## 📞 参考信息

**原项目GitHub**: https://github.com/sky1232325/Database_2

**技术支持**:
- Spring Boot官方文档: https://spring.io/projects/spring-boot
- Vue3官方文档: https://vuejs.org/
- Element Plus: https://element-plus.org/
- MyBatis-Plus: https://baomidou.com/
- Apache PDFBox: https://pdfbox.apache.org/
- Apache POI: https://poi.apache.org/
- Jsoup: https://jsoup.org/
- ElasticSearch: https://www.elastic.co/
- Video.js: https://videojs.com/
- DPlayer: https://dplayer.js.org/

---

## 🎓 项目信息

- **项目名称**: 智能学习伙伴系统 (Learning Partner System)
- **学校**: 武汉科技大学
- **学院**: 计算机科学与技术学院
- **课程**: 数据库系统课程设计
- **版本**: v3.1 (Vue3 + Spring Boot 重构版 - 增强版)

---

**请基于以上完整的需求文档,创建一个现代化的、功能完整的、代码规范的 Vue3 + Spring Boot 全栈项目。项目应该具有良好的可扩展性和可维护性,代码质量要高,注释要详细。**

**期望交付物**:
1. 完整的后端Spring Boot项目代码
2. 完整的前端Vue3项目代码 (Web端 + 移动端适配)
3. 微信小程序完整代码 (可选)
4. 数据库建表SQL脚本 (**30+个表**)
5. 完整的README和部署文档
6. API接口文档 (Swagger, **100+个接口**)
7. 移动端部署指南
8. 核心功能演示视频或截图

**🎯 重点功能实现** (19个核心模块):
1. ✅ 文档导入 (PDF、Word、PPT、网页抓取)
2. ✅ 全局搜索 (ElasticSearch或MySQL全文索引)
3. ✅ 智能错题本 (艾宾浩斯复习算法)
4. ✅ 音频播放器 (支持歌词、播放列表)
5. ✅ 完善的成就系统 (多种成就类型、进度追踪)
6. ✅ 增强的社区功能 (关注、话题、举报)
7. ✅ 移动端优化 (PWA、推送通知)
8. ✅ 移动端API (支持App和小程序)
9. ✅ 视频进度完整记录 (断点续播、跨设备同步)
10. ✅ **番茄钟专注功能** (25分钟工作法、白噪音、专注统计)
11. ✅ **导出功能** (笔记/报告/错题集导出为PDF/Word/Markdown)
12. ✅ **每日签到系统** (连续签到奖励、补签功能)
13. ✅ **每日任务系统** (多样化任务、进度追踪)
14. ✅ **虚拟货币系统** (金币/学分、钱包管理)
15. ✅ **排行榜系统** (多维度排名、实时更新)
16. ✅ **AI学习路径规划** (智能推荐、知识图谱)
17. ✅ **个性化推荐** (视频/笔记/题目推荐)
18. ✅ **学习小组** (小组管理、资源共享、讨论区)
19. ✅ **小组作业系统** (作业发布、提交、批改)

**开始创建项目吧! 🚀**
