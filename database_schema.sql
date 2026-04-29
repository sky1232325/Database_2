-- ============================================
-- 智能学习伙伴系统 - 数据库表结构
-- 版本: 3.1 增强版
-- 创建日期: 2025-01-15
-- 更新日期: 2025-11-13
-- 新增: 番茄钟、导出、游戏化、AI路径、学习小组
-- ============================================

-- 创建数据库(如果不存在)
CREATE DATABASE IF NOT EXISTS learning_partner 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE learning_partner;

-- ============================================
-- 1. 用户表
-- ============================================
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    password VARCHAR(255) NOT NULL COMMENT '密码(bcrypt加密)',
    email VARCHAR(100) NOT NULL UNIQUE COMMENT '邮箱',
    nickname VARCHAR(50) DEFAULT NULL COMMENT '昵称',
    avatar VARCHAR(500) DEFAULT NULL COMMENT '头像URL',
    bio TEXT DEFAULT NULL COMMENT '个人简介',
    account_status VARCHAR(20) NOT NULL DEFAULT 'active' COMMENT '账号状态(active/banned)',
    level INT NOT NULL DEFAULT 1 COMMENT '等级',
    exp INT NOT NULL DEFAULT 0 COMMENT '经验值',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ============================================
-- 2. 视频表
-- ============================================
CREATE TABLE IF NOT EXISTS videos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    title VARCHAR(255) NOT NULL COMMENT '视频标题',
    description TEXT DEFAULT NULL COMMENT '视频描述',
    url VARCHAR(1024) NOT NULL COMMENT '视频URL',
    thumbnail VARCHAR(1024) DEFAULT NULL COMMENT '缩略图URL',
    cover_image VARCHAR(1024) DEFAULT NULL COMMENT '封面图URL',
    platform VARCHAR(50) DEFAULT 'other' COMMENT '平台(bilibili/youtube/other)',
    duration INT DEFAULT NULL COMMENT '时长(秒)',
    is_series BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否为多集视频',
    total_episodes INT NOT NULL DEFAULT 1 COMMENT '总集数',
    is_downloaded BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否已下载',
    local_path VARCHAR(1024) DEFAULT NULL COMMENT '本地文件路径',
    is_manual_course BOOLEAN NOT NULL DEFAULT FALSE COMMENT '手动添加课程',
    course_total_pages INT NOT NULL DEFAULT 0 COMMENT '课程总页数',
    course_completed_pages INT NOT NULL DEFAULT 0 COMMENT '课程已完成页数',
    progress_updated_at DATETIME DEFAULT NULL COMMENT '页数进度更新时间',
    book_id INT DEFAULT NULL COMMENT '绑定书籍ID',
    is_public BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否公开到社区',
    source_video_id INT NULL COMMENT '来源课程ID(复制课程时记录)',
    status VARCHAR(20) DEFAULT 'active' COMMENT '状态(active/deleted)',
    view_count INT DEFAULT 0 COMMENT '观看次数',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_platform (platform),
    INDEX idx_status (status),
    INDEX idx_book_id (book_id),
    INDEX idx_source_video_id (source_video_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='视频表';

CREATE TABLE IF NOT EXISTS books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    title VARCHAR(255) NOT NULL COMMENT '书籍名称',
    author VARCHAR(120) DEFAULT NULL COMMENT '作者',
    total_pages INT NOT NULL DEFAULT 0 COMMENT '总页数',
    description TEXT DEFAULT NULL COMMENT '书籍说明',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='书籍表';

-- ============================================
-- 3. 笔记表
-- ============================================
CREATE TABLE IF NOT EXISTS notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT DEFAULT NULL COMMENT '关联视频ID',
    title VARCHAR(255) NOT NULL COMMENT '笔记标题',
    content MEDIUMTEXT NOT NULL COMMENT '笔记内容(Markdown)',
    summary TEXT DEFAULT NULL COMMENT 'AI摘要',
    keywords VARCHAR(255) DEFAULT NULL COMMENT '关键词',
    is_public BOOLEAN DEFAULT FALSE COMMENT '是否公开',
    view_count INT DEFAULT 0 COMMENT '浏览数',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    comment_count INT DEFAULT 0 COMMENT '评论数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_video_id (video_id),
    INDEX idx_is_public (is_public),
    FULLTEXT INDEX ft_title_content (title, content) WITH PARSER ngram,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='笔记表';

-- ============================================
-- 4. 评论表
-- ============================================
CREATE TABLE IF NOT EXISTS comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    note_id INT NULL COMMENT '笔记ID',
    video_id INT NULL COMMENT '课程ID',
    content TEXT NOT NULL COMMENT '评论内容',
    parent_id INT DEFAULT NULL COMMENT '父评论ID(用于回复)',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_comments_user (user_id),
    INDEX idx_comments_note (note_id),
    INDEX idx_comments_video (video_id),
    INDEX idx_comments_parent (parent_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES comments(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评论表';

-- ============================================
-- 5. 标签表
-- ============================================
CREATE TABLE IF NOT EXISTS tags (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(20) NOT NULL COMMENT '标签名称',
    user_id INT NOT NULL COMMENT '用户ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_name (name),
    UNIQUE KEY uk_user_tag (user_id, name) COMMENT '同一用户标签名称唯一',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='标签表';

-- ============================================
-- 6. 视频标签关联表
-- ============================================
CREATE TABLE IF NOT EXISTS video_tags (
    id INT PRIMARY KEY AUTO_INCREMENT,
    video_id INT NOT NULL COMMENT '视频ID',
    tag_id INT NOT NULL COMMENT '标签ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_video_tag (video_id, tag_id) COMMENT '视频和标签关联唯一',
    INDEX idx_video_id (video_id),
    INDEX idx_tag_id (tag_id),
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='视频标签关联表';

-- ============================================
-- 7. 评论点赞表
-- ============================================
CREATE TABLE IF NOT EXISTS comment_likes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    comment_id INT NOT NULL COMMENT '评论ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_comment (user_id, comment_id),
    INDEX idx_user_id (user_id),
    INDEX idx_comment_id (comment_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (comment_id) REFERENCES comments(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评论点赞表';

-- ============================================
-- 8. AI对话表
-- ============================================
CREATE TABLE IF NOT EXISTS ai_conversations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT NULL COMMENT '关联视频ID',
    note_id INT NULL COMMENT '关联笔记ID',
    title VARCHAR(255) NULL COMMENT '对话标题',
    question MEDIUMTEXT NULL COMMENT '用户问题',
    answer MEDIUMTEXT NULL COMMENT 'AI回答',
    context MEDIUMTEXT NULL COMMENT '上下文信息',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user (user_id),
    INDEX idx_video (video_id),
    INDEX idx_note (note_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE SET NULL,
    FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AI对话表';

-- ============================================
-- 9. 收藏表
-- ============================================
CREATE TABLE IF NOT EXISTS favorites (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT NULL COMMENT '视频ID',
    note_id INT NULL COMMENT '笔记ID',
    type VARCHAR(20) NOT NULL DEFAULT 'video' COMMENT '类型(video/note)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_video_type (user_id, video_id, type),
    UNIQUE KEY uk_user_note_type (user_id, note_id, type),
    INDEX idx_user (user_id),
    INDEX idx_video (video_id),
    INDEX idx_note (note_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
    FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='收藏表';

-- ============================================
-- 10. 视频分集表
-- ============================================
CREATE TABLE IF NOT EXISTS video_episodes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    video_id INT NOT NULL COMMENT '视频ID',
    episode_number INT NOT NULL COMMENT '集数',
    title VARCHAR(255) NULL COMMENT '集标题',
    url VARCHAR(1024) NOT NULL COMMENT '播放URL',
    duration INT NULL COMMENT '时长(秒)',
    thumbnail VARCHAR(1024) NULL COMMENT '缩略图',
    description TEXT NULL COMMENT '描述',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_video_episode (video_id, episode_number),
    INDEX idx_video (video_id),
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='视频分集表';

-- ============================================
-- 11. 视频观看进度表
-- ============================================
CREATE TABLE IF NOT EXISTS video_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT NOT NULL COMMENT '视频ID',
    episode_id INT NULL COMMENT '分集ID',
    current_position INT NOT NULL DEFAULT 0 COMMENT '当前播放位置(秒)',
    total_duration INT NULL COMMENT '总时长(秒)',
    progress_percent DECIMAL(5,2) NULL COMMENT '进度百分比',
    is_completed BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否完成',
    watch_count INT NOT NULL DEFAULT 0 COMMENT '观看次数',
    last_watch_time TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_video_episode (user_id, video_id, episode_id),
    INDEX idx_user (user_id),
    INDEX idx_video (video_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
    FOREIGN KEY (episode_id) REFERENCES video_episodes(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='视频观看进度表';

-- ============================================
-- 12. 学习计划表
-- 错题本
CREATE TABLE IF NOT EXISTS wrong_book_entries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    title VARCHAR(255) NOT NULL COMMENT '错题标题',
    course_id INT DEFAULT NULL COMMENT '关联课程ID',
    course_name VARCHAR(255) DEFAULT NULL COMMENT '所属课程',
    question_text MEDIUMTEXT DEFAULT NULL COMMENT '题目内容',
    wrong_answer MEDIUMTEXT DEFAULT NULL COMMENT '错误答案',
    correct_answer MEDIUMTEXT DEFAULT NULL COMMENT '正确答案',
    knowledge_point VARCHAR(255) DEFAULT NULL COMMENT '知识点',
    error_reason VARCHAR(255) DEFAULT NULL COMMENT '错误原因',
    mastery_level INT NOT NULL DEFAULT 40 COMMENT '掌握度',
    review_count INT NOT NULL DEFAULT 0 COMMENT '复盘次数',
    next_review_date DATE DEFAULT NULL COMMENT '下次复盘时间',
    status VARCHAR(20) NOT NULL DEFAULT 'active' COMMENT '状态',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_next_review_date (next_review_date),
    INDEX idx_course_id (course_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='错题本表';

-- ============================================
CREATE TABLE IF NOT EXISTS study_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    title VARCHAR(255) NOT NULL COMMENT '计划标题',
    description TEXT DEFAULT NULL COMMENT '计划描述',
    start_date DATE NOT NULL COMMENT '开始日期',
    end_date DATE NOT NULL COMMENT '结束日期',
    target_hours DECIMAL(8,2) NOT NULL DEFAULT 0 COMMENT '目标学时',
    completed_hours DECIMAL(8,2) NOT NULL DEFAULT 0 COMMENT '已完成学时',
    progress DECIMAL(5,2) NOT NULL DEFAULT 0 COMMENT '进度百分比',
    status VARCHAR(20) NOT NULL DEFAULT 'active' COMMENT '状态(active/paused/completed)',
    completed_at TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
    course_id INT NULL COMMENT '关联课程ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    INDEX idx_course_id (course_id),
    INDEX idx_dates (start_date, end_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习计划表';

-- ============================================
-- 13. 学习记录表
-- ============================================
CREATE TABLE IF NOT EXISTS study_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT NOT NULL COMMENT '视频ID',
    plan_id INT DEFAULT NULL COMMENT '关联学习计划ID',
    study_date DATE NOT NULL COMMENT '学习日期',
    duration INT NOT NULL DEFAULT 0 COMMENT '学习时长(秒)',
    progress INT NOT NULL DEFAULT 0 COMMENT '学习进度(%)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_video_date_plan (user_id, video_id, study_date, plan_id),
    INDEX idx_user (user_id),
    INDEX idx_video (video_id),
    INDEX idx_plan_id (plan_id),
    INDEX idx_study_date (study_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
    FOREIGN KEY (plan_id) REFERENCES study_plans(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习记录表';

-- ============================================
-- 14. 学习会话表(真实时间追踪)
-- ============================================
CREATE TABLE IF NOT EXISTS study_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    video_id INT NOT NULL COMMENT '视频ID',
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '开始时间',
    end_time TIMESTAMP NULL COMMENT '结束时间',
    duration INT DEFAULT 0 COMMENT '实际学习时长(秒)',
    last_heartbeat TIMESTAMP NULL COMMENT '最后心跳时间',
    status VARCHAR(20) DEFAULT 'active' COMMENT '状态(active/paused/ended)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user (user_id),
    INDEX idx_video (video_id),
    INDEX idx_status (status),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习会话表';

-- ============================================
-- 15. 番茄钟会话表 🍅
-- ============================================
CREATE TABLE IF NOT EXISTS pomodoro_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    task_name VARCHAR(255) COMMENT '任务名称',
    task_type VARCHAR(50) COMMENT '任务类型(video/note/question/custom)',
    task_id INT COMMENT '关联任务ID',
    duration INT DEFAULT 25 COMMENT '时长(分钟)',
    status VARCHAR(20) NOT NULL COMMENT 'working/break/completed/interrupted',
    started_at TIMESTAMP NULL DEFAULT NULL COMMENT '开始时间',
    completed_at TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
    interruption_count INT DEFAULT 0 COMMENT '中断次数',
    white_noise VARCHAR(50) COMMENT '白噪音类型',
    timer_mode VARCHAR(20) NOT NULL DEFAULT 'countdown' COMMENT '计时模式(countdown/stopwatch)',
    goal_type VARCHAR(20) NOT NULL DEFAULT 'normal' COMMENT '目标类型(normal/daily/total)',
    goal_target_hours DECIMAL(8,2) NULL COMMENT '目标时长(小时)',
    goal_deadline DATE NULL COMMENT '目标截止日期',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    INDEX idx_started_at (started_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='番茄钟会话表';

-- ============================================
-- 16. 番茄钟统计表
-- ============================================
CREATE TABLE IF NOT EXISTS pomodoro_statistics (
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

-- ============================================
-- 17. 导出任务表 📤
-- ============================================
CREATE TABLE IF NOT EXISTS export_tasks (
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
    completed_at TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='导出任务表';

-- ============================================
-- 18. 导出模板表
-- ============================================
CREATE TABLE IF NOT EXISTS export_templates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '模板名称',
    type VARCHAR(50) NOT NULL COMMENT '适用类型(note/report/questions)',
    preview_url VARCHAR(1024) COMMENT '预览图URL',
    style_config JSON COMMENT '样式配置',
    is_default BOOLEAN DEFAULT FALSE COMMENT '是否默认模板',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='导出模板表';

-- ============================================
-- 19. 签到记录表 🎮
-- ============================================
CREATE TABLE IF NOT EXISTS check_in_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    check_in_date DATE NOT NULL COMMENT '签到日期',
    continuous_days INT DEFAULT 1 COMMENT '连续签到天数',
    reward_exp INT DEFAULT 0 COMMENT '奖励经验值',
    reward_coins INT DEFAULT 0 COMMENT '奖励金币',
    is_makeup BOOLEAN DEFAULT FALSE COMMENT '是否补签',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_date (user_id, check_in_date),
    INDEX idx_user_id (user_id),
    INDEX idx_check_in_date (check_in_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='签到记录表';

-- ============================================
-- 20. 每日任务表
-- ============================================
CREATE TABLE IF NOT EXISTS daily_tasks (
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

-- ============================================
-- 21. 用户任务进度表
-- ============================================
CREATE TABLE IF NOT EXISTS user_daily_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    task_id INT NOT NULL COMMENT '任务ID',
    progress INT DEFAULT 0 COMMENT '当前进度',
    target INT NOT NULL COMMENT '目标值',
    is_completed BOOLEAN DEFAULT FALSE COMMENT '是否完成',
    completed_at TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_task_id (task_id),
    INDEX idx_is_completed (is_completed),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES daily_tasks(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户任务进度表';

-- ============================================
-- 21. 用户钱包表 💰
-- ============================================
CREATE TABLE IF NOT EXISTS user_wallet (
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

-- ============================================
-- 22. 钱包交易记录表
-- ============================================
CREATE TABLE IF NOT EXISTS wallet_transactions (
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

-- ============================================
-- 23. 排行榜表
-- ============================================
CREATE TABLE IF NOT EXISTS leaderboards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    board_type VARCHAR(50) NOT NULL COMMENT '排行榜类型',
    period VARCHAR(20) NOT NULL COMMENT '周期(daily/weekly/monthly/all)',
    score BIGINT NOT NULL COMMENT '分数',
    rank_position INT COMMENT '排名',
    period_date DATE COMMENT '周期日期',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_board_period (user_id, board_type, period, period_date),
    INDEX idx_board_rank (board_type, period, period_date, rank_position),
    INDEX idx_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='排行榜表';

-- ============================================
-- 24. 学习路径表 🤖
-- ============================================
CREATE TABLE IF NOT EXISTS learning_paths (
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

-- ============================================
-- 25. 路径节点表
-- ============================================
CREATE TABLE IF NOT EXISTS path_nodes (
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

-- ============================================
-- 26. 用户路径进度表
-- ============================================
CREATE TABLE IF NOT EXISTS user_path_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    path_id INT NOT NULL COMMENT '路径ID',
    current_node_id INT COMMENT '当前节点ID',
    completed_nodes JSON COMMENT '已完成节点ID列表',
    progress_percentage INT DEFAULT 0 COMMENT '完成百分比',
    started_at TIMESTAMP NULL DEFAULT NULL COMMENT '开始时间',
    last_study_at TIMESTAMP NULL DEFAULT NULL COMMENT '最后学习时间',
    completed_at TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
    total_study_time INT DEFAULT 0 COMMENT '总学习时长(分钟)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_path (user_id, path_id),
    INDEX idx_user_id (user_id),
    INDEX idx_path_id (path_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (path_id) REFERENCES learning_paths(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户路径进度表';

-- ============================================
-- 27. 知识图谱表
-- ============================================
CREATE TABLE IF NOT EXISTS knowledge_graph (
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

-- ============================================
-- 28. 用户知识掌握度表
-- ============================================
CREATE TABLE IF NOT EXISTS user_knowledge_mastery (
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

-- ============================================
-- 29. 学习小组表 👨‍👩‍👧‍👦
-- ============================================
CREATE TABLE IF NOT EXISTS study_groups (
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

-- ============================================
-- 30. 小组成员表
-- ============================================
CREATE TABLE IF NOT EXISTS group_members (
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

-- ============================================
-- 31. 小组资源表
-- ============================================
CREATE TABLE IF NOT EXISTS group_resources (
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

-- ============================================
-- 32. 小组讨论表
-- ============================================
CREATE TABLE IF NOT EXISTS group_discussions (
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

-- ============================================
-- 33. 讨论回复表
-- ============================================
CREATE TABLE IF NOT EXISTS group_discussion_replies (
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

-- ============================================
-- 34. 小组作业表
-- ============================================
CREATE TABLE IF NOT EXISTS group_assignments (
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

-- ============================================
-- 35. 作业提交表
-- ============================================
CREATE TABLE IF NOT EXISTS assignment_submissions (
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

-- ============================================
-- 插入默认管理员账号
-- 用户名: admin
-- 密码: admin123
-- ============================================
INSERT INTO users (username, password, email, nickname, account_status, level, exp)
VALUES (
    'admin',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyVpLJ8xqPK2',  -- admin123
    'admin@example.com',
    '管理员',
    'active',
    1,
    0
) ON DUPLICATE KEY UPDATE username=username;

-- ============================================
-- 完成提示
-- ============================================
SELECT '✅ 数据库表创建完成! (v3.1 增强版)' AS message;
SELECT '📊 新增功能: 番茄钟、导出、游戏化、AI路径、学习小组' AS features;
SELECT COUNT(*) AS table_count FROM information_schema.tables 
WHERE table_schema = 'learning_partner';
SELECT CONCAT('总表数: ', COUNT(*), ' 个 (新增 22 个表)') AS summary
FROM information_schema.tables 
WHERE table_schema = 'learning_partner';
