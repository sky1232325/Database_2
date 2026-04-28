"""
Flask应用主文件
"""
from dotenv import load_dotenv
import os

# 【关键】必须在导入 Config 之前加载环境变量 - 强制使用UTF-8编码
load_dotenv(encoding='utf-8')

from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, g
from flask_login import LoginManager, login_required, current_user
from config import Config
import MySQLdb.cursors
from services.pomodoro_service import PomodoroService

# 创建Flask应用
app = Flask(__name__)
app.config.from_object(Config)
Config.init_app(app)

# 数据库连接函数
def get_db():
    """获取数据库连接，自动保活并在断开时重连，减少(2006) MySQL server has gone away错误"""
    if 'db' not in g:
        g.db = MySQLdb.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB'],
            charset='utf8mb4',
            cursorclass=MySQLdb.cursors.DictCursor
        )
    else:
        try:
            # 尝试保活，必要时自动重连
            g.db.ping(True)
        except Exception:
            # 连接失效后重建
            g.db = MySQLdb.connect(
                host=app.config['MYSQL_HOST'],
                user=app.config['MYSQL_USER'],
                password=app.config['MYSQL_PASSWORD'],
                database=app.config['MYSQL_DB'],
                charset='utf8mb4',
                cursorclass=MySQLdb.cursors.DictCursor
            )
    return g.db

@app.teardown_appcontext
def close_db(error):
    """关闭数据库连接"""
    db = g.pop('db', None)
    if db is not None:
        db.close()

# 初始化Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录'

# 设置响应头,确保UTF-8编码
@app.after_request
def after_request(response):
    """设置响应头"""
    if response.content_type and 'text/html' in response.content_type:
        response.headers['Content-Type'] = 'text/html; charset=utf-8'
    return response

@login_manager.user_loader
def load_user(user_id):
    """加载用户"""
    from models import User
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
    user_data = cursor.fetchone()
    cursor.close()
    if user_data:
        return User(user_data)
    return None

# 注册蓝图
from routes.auth import auth_bp
from routes.video import video_bp
from routes.ai import ai_bp
from routes.note import note_bp
from routes.stats import stats_bp
from routes.community import community_bp
from routes.comment import comment_bp  # 评论路由
from routes.api_auth import api_auth_bp  # API认证路由
from routes.api_video import api_video_bp  # API视频路由
from routes.api_stats import api_stats_bp  # API统计路由
from routes.api_note import api_note_bp  # API笔记路由
from routes.api_ai import api_ai_bp  # API AI助手路由
from routes.api_community import api_community_bp  # API社区路由
# 新增功能模块
from routes.api_pomodoro import pomodoro_bp  # 番茄钟功能
from routes.api_gamification import gamification_bp  # 游戏化系统
from routes.api_export import export_bp  # 导出功能
from routes.api_learning_path import learning_path_bp  # 学习路径规划
from routes.api_group import group_bp  # 学习小组功能

# 注册Web路由
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(video_bp, url_prefix='/video')
app.register_blueprint(ai_bp, url_prefix='/ai')
app.register_blueprint(note_bp, url_prefix='/note')
app.register_blueprint(stats_bp, url_prefix='/stats')
app.register_blueprint(community_bp, url_prefix='/community')
app.register_blueprint(comment_bp, url_prefix='/comment')  # 评论路由

# 注册API路由 (为移动端提供)
app.register_blueprint(api_auth_bp, url_prefix='/api/auth')
app.register_blueprint(api_video_bp, url_prefix='/api/video')
app.register_blueprint(api_stats_bp, url_prefix='/api/stats')
app.register_blueprint(api_note_bp, url_prefix='/api/note')
app.register_blueprint(api_ai_bp, url_prefix='/api/ai')
app.register_blueprint(api_community_bp, url_prefix='/api/community')
# 新增功能API路由
app.register_blueprint(pomodoro_bp)  # /api/pomodoro
app.register_blueprint(gamification_bp)  # /api/gamification
app.register_blueprint(export_bp)  # /api/export
app.register_blueprint(learning_path_bp)  # /api/learning-path
app.register_blueprint(group_bp)  # /api/group

# 主页路由
@app.route('/')
def index():
    """首页"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    # 获取一些公开的精选视频(如果有的话)
    db = get_db()
    cursor = db.cursor()
    
    # 获取最新的8个视频作为展示
    cursor.execute("""
        SELECT id, title, description, thumbnail, platform, created_at
        FROM videos 
        WHERE status = 'active'
        ORDER BY created_at DESC 
        LIMIT 8
    """)
    
    featured_videos = cursor.fetchall()
    
    cursor.close()
    
    return render_template('index.html', featured_videos=featured_videos)

@app.route('/test-study-tracking')
def test_study_tracking():
    """学习追踪功能测试页面"""
    return render_template('study_tracking_test.html')

@app.route('/test-note-ai')
def test_note_ai():
    """笔记AI功能测试页面"""
    return render_template('test_note_ai.html')

@app.route('/dashboard')
@login_required
def dashboard():
    """用户仪表板"""
    db = get_db()
    cursor = db.cursor()
    
    # 获取统计数据
    # 视频数量
    cursor.execute("SELECT COUNT(*) as count FROM videos WHERE user_id = %s AND status = 'active'", 
                  (current_user.id,))
    video_count = cursor.fetchone()['count']
    
    # 笔记数量
    cursor.execute("SELECT COUNT(*) as count FROM notes WHERE user_id = %s", 
                  (current_user.id,))
    note_count = cursor.fetchone()['count']
    
    # 学习计划数量
    cursor.execute("SELECT COUNT(*) as count FROM study_plans WHERE user_id = %s AND status = 'active'", 
                  (current_user.id,))
    plan_count = cursor.fetchone()['count']
    
    # 最近的视频(直接使用字典)
    cursor.execute("""
        SELECT id, title, description, url, platform, thumbnail, duration, created_at
        FROM videos 
        WHERE user_id = %s AND status = 'active'
        ORDER BY created_at DESC 
        LIMIT 6
    """, (current_user.id,))
    
    recent_videos = cursor.fetchall()
    
    # 最近的笔记
    cursor.execute("""
        SELECT id, title, updated_at
        FROM notes 
        WHERE user_id = %s
        ORDER BY updated_at DESC 
        LIMIT 5
    """, (current_user.id,))
    
    recent_notes = cursor.fetchall()
    
    # 活跃的学习计划
    cursor.execute("""
        SELECT * FROM study_plans
        WHERE user_id = %s AND status = 'active'
        ORDER BY end_date ASC
        LIMIT 3
    """, (current_user.id,))
    
    active_plans = cursor.fetchall()
    
    # 计算每个计划的进度
    for plan in active_plans:
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) as total_minutes
            FROM study_records
            WHERE user_id = %s AND plan_id = %s
        """, (current_user.id, plan['id']))
        
        result = cursor.fetchone()
        completed_minutes = result['total_minutes']
        plan['completed_hours'] = round(completed_minutes / 60, 1)
        
        if plan['target_hours'] > 0:
            plan['progress'] = min(100, round((plan['completed_hours'] / plan['target_hours']) * 100, 1))
        else:
            plan['progress'] = 0

    active_plans = PomodoroService.hydrate_plans(db, current_user.id, active_plans)
    
    # 本周学习时长
    cursor.execute("""
        SELECT COALESCE(SUM(duration), 0) as total
        FROM study_records 
        WHERE user_id = %s 
        AND study_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
    """, (current_user.id,))
    week_study_time = cursor.fetchone()['total']
    
    cursor.close()
    
    return render_template('dashboard.html',
                         video_count=video_count,
                         note_count=note_count,
                         plan_count=plan_count,
                         recent_videos=recent_videos,
                         recent_notes=recent_notes,
                         active_plans=active_plans,
                         week_study_time=week_study_time)

@app.route('/profile')
@login_required
def profile():
    """个人中心"""
    return render_template('profile.html')

# 错误处理
@app.errorhandler(404)
def not_found(e):
    """404错误处理"""
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    """500错误处理"""
    return render_template('500.html'), 500

# 上下文处理器
@app.context_processor
def inject_config():
    """注入全局配置"""
    return {
        'app_name': Config.APP_NAME,
        'app_version': Config.APP_VERSION
    }

def init_database_tables():
    """初始化数据库表(自动创建标签表等)"""
    try:
        db = get_db()
        cursor = db.cursor()

        def table_exists(table_name):
            cursor.execute("""
                SELECT COUNT(*) AS count
                FROM information_schema.tables
                WHERE table_schema = DATABASE() AND table_name = %s
            """, (table_name,))
            return cursor.fetchone()['count'] > 0

        def column_exists(table_name, column_name):
            cursor.execute("""
                SELECT COUNT(*) AS count
                FROM information_schema.columns
                WHERE table_schema = DATABASE()
                  AND table_name = %s
                  AND column_name = %s
            """, (table_name, column_name))
            return cursor.fetchone()['count'] > 0

        def ensure_column(table_name, column_name, ddl):
            if table_exists(table_name) and not column_exists(table_name, column_name):
                cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {ddl}")
                db.commit()

        def ensure_index(table_name, index_name, ddl):
            cursor.execute("""
                SELECT COUNT(*) AS count
                FROM information_schema.statistics
                WHERE table_schema = DATABASE()
                  AND table_name = %s
                  AND index_name = %s
            """, (table_name, index_name))
            if cursor.fetchone()['count'] == 0:
                cursor.execute(f"ALTER TABLE {table_name} ADD INDEX {index_name} {ddl}")
                db.commit()
        
        # 创建标签表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tags (
                id INT PRIMARY KEY AUTO_INCREMENT,
                name VARCHAR(20) NOT NULL COMMENT '标签名称',
                user_id INT NOT NULL COMMENT '用户ID',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_name (name),
                UNIQUE KEY uk_user_tag (user_id, name) COMMENT '同一用户标签名称唯一',
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='标签表'
        """)
        
        # 创建视频标签关联表
        cursor.execute("""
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
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='视频标签关联表'
        """)
        
        db.commit()

        # 创建评论点赞表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS comment_likes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                comment_id INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (comment_id) REFERENCES comments(id) ON DELETE CASCADE,
                UNIQUE KEY unique_user_comment (user_id, comment_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        # 创建 AI 对话表（供 Web 与 API 共用）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_conversations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                video_id INT NULL,
                note_id INT NULL,
                title VARCHAR(255) NULL,
                question MEDIUMTEXT NULL,
                answer MEDIUMTEXT NULL,
                context MEDIUMTEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user (user_id),
                INDEX idx_video (video_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE SET NULL,
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        # 创建收藏表（支持视频与笔记收藏/点赞）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                video_id INT NULL,
                note_id INT NULL,
                type VARCHAR(20) NOT NULL DEFAULT 'video',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                -- 分别对视频与笔记的收藏做唯一约束（允许其一为空）
                UNIQUE KEY uk_user_video_type (user_id, video_id, type),
                UNIQUE KEY uk_user_note_type (user_id, note_id, type),
                INDEX idx_user (user_id),
                INDEX idx_video (video_id),
                INDEX idx_note (note_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        # 创建视频分集表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS video_episodes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                video_id INT NOT NULL,
                episode_number INT NOT NULL,
                title VARCHAR(255) NULL,
                url VARCHAR(1024) NOT NULL,
                duration INT NULL,
                thumbnail VARCHAR(1024) NULL,
                description TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uk_video_episode (video_id, episode_number),
                INDEX idx_video (video_id),
                FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        # 创建视频观看进度表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS video_progress (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                video_id INT NOT NULL,
                episode_id INT NULL,
                current_position INT NOT NULL DEFAULT 0,
                total_duration INT NULL,
                progress_percent DECIMAL(5,2) NULL,
                is_completed BOOLEAN NOT NULL DEFAULT FALSE,
                watch_count INT NOT NULL DEFAULT 0,
                last_watch_time TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uk_user_video_episode (user_id, video_id, episode_id),
                INDEX idx_user (user_id),
                INDEX idx_video (video_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE,
                FOREIGN KEY (episode_id) REFERENCES video_episodes(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        # 创建学习记录表（如不存在）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS study_records (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                video_id INT NOT NULL,
                study_date DATE NOT NULL,
                duration INT NOT NULL DEFAULT 0,
                progress INT NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uk_user_video_date (user_id, video_id, study_date),
                INDEX idx_user (user_id),
                INDEX idx_video (video_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                title VARCHAR(255) NOT NULL,
                author VARCHAR(120) NULL,
                total_pages INT NOT NULL DEFAULT 0,
                description TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        # 兼容旧数据库结构，补齐当前代码依赖的字段
        ensure_column('videos', 'cover_image', "VARCHAR(1024) NULL")
        ensure_column('videos', 'is_series', "BOOLEAN NOT NULL DEFAULT FALSE")
        ensure_column('videos', 'total_episodes', "INT NOT NULL DEFAULT 1")
        ensure_column('videos', 'is_downloaded', "BOOLEAN NOT NULL DEFAULT FALSE")
        ensure_column('videos', 'local_path', "VARCHAR(1024) NULL")
        ensure_column('videos', 'is_manual_course', "BOOLEAN NOT NULL DEFAULT FALSE")
        ensure_column('videos', 'course_total_pages', "INT NOT NULL DEFAULT 0")
        ensure_column('videos', 'course_completed_pages', "INT NOT NULL DEFAULT 0")
        ensure_column('videos', 'progress_updated_at', "DATETIME NULL")
        ensure_column('videos', 'book_id', "INT NULL")
        ensure_index('videos', 'idx_book_id', "(book_id)")

        ensure_column('notes', 'summary', "TEXT NULL")
        ensure_column('notes', 'keywords', "VARCHAR(255) NULL")
        ensure_column('notes', 'view_count', "INT NOT NULL DEFAULT 0")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS study_plans (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                title VARCHAR(255) NOT NULL,
                description TEXT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                target_hours DECIMAL(8,2) NOT NULL DEFAULT 0,
                completed_hours DECIMAL(8,2) NOT NULL DEFAULT 0,
                progress DECIMAL(5,2) NOT NULL DEFAULT 0,
                status VARCHAR(20) NOT NULL DEFAULT 'active',
                completed_at TIMESTAMP NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_status (status),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        ensure_column('study_plans', 'description', "TEXT NULL")
        ensure_column('study_plans', 'target_hours', "DECIMAL(8,2) NOT NULL DEFAULT 0")
        ensure_column('study_plans', 'completed_hours', "DECIMAL(8,2) NOT NULL DEFAULT 0")
        ensure_column('study_plans', 'progress', "DECIMAL(5,2) NOT NULL DEFAULT 0")
        ensure_column('study_plans', 'status', "VARCHAR(20) NOT NULL DEFAULT 'active'")
        ensure_column('study_plans', 'completed_at', "TIMESTAMP NULL")

        ensure_column('study_records', 'plan_id', "INT NULL")
        ensure_index('study_records', 'idx_plan_id', "(plan_id)")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pomodoro_sessions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                task_name VARCHAR(255) NULL,
                task_type VARCHAR(50) NULL,
                task_id INT NULL,
                duration INT DEFAULT 25,
                status VARCHAR(20) NOT NULL,
                started_at TIMESTAMP NULL,
                completed_at TIMESTAMP NULL,
                interruption_count INT DEFAULT 0,
                white_noise VARCHAR(50) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_status (status),
                INDEX idx_started_at (started_at),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pomodoro_statistics (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                stat_date DATE NOT NULL,
                completed_count INT DEFAULT 0,
                interrupted_count INT DEFAULT 0,
                total_focus_time INT DEFAULT 0,
                continuous_days INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uk_user_date (user_id, stat_date),
                INDEX idx_user_id (user_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        db.commit()

        cursor.close()
        print("数据库表检查完成")
        
    except Exception as e:
        print(f"数据库表初始化警告: {e}")

if __name__ == '__main__':
    import sys
    # 只在主进程显示启动信息（避免reloader重复显示）
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        print("=" * 50)
        print("智能学习伙伴系统启动中...")
        print(f"访问地址: http://127.0.0.1:8080")
        print("=" * 50)
        
        # 初始化数据库表
        with app.app_context():
            init_database_tables()
    
    try:
        # 生产运行建议关闭调试与自动重载，提升稳定性
        app.run(debug=False, host='127.0.0.1', port=8080, use_reloader=False, threaded=True)
    except Exception as e:
        print(f"启动失败: {e}")
        import traceback
        traceback.print_exc()
