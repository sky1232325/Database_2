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
from werkzeug.security import generate_password_hash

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
    if user_data and user_data.get('account_status', 'active') == 'active':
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
from routes.api_ai import api_ai_bp  # API assistant routes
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
    
    # 获取公开课程用于首页展示
    db = get_db()
    cursor = db.cursor()
    
    # 获取最新公开课程作为展示
    cursor.execute("""
        SELECT v.id, v.title, v.description, v.thumbnail, v.platform, v.created_at,
               v.is_manual_course, v.course_total_pages, v.course_completed_pages,
               COALESCE(NULLIF(u.nickname, ''), u.username) AS owner_name
        FROM videos v
        JOIN users u ON u.id = v.user_id
        WHERE v.status = 'active'
          AND v.is_public = TRUE
        ORDER BY v.updated_at DESC, v.created_at DESC
        LIMIT 6
    """)
    
    featured_videos = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS count FROM users WHERE COALESCE(account_status, 'active') = 'active'")
    total_users = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) AS count FROM videos WHERE status = 'active'")
    total_courses = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) AS count FROM notes WHERE is_public = TRUE")
    total_shared_notes = cursor.fetchone()['count']
    
    cursor.close()
    
    return render_template(
        'index.html',
        featured_videos=featured_videos,
        total_users=total_users,
        total_courses=total_courses,
        total_shared_notes=total_shared_notes
    )

@app.route('/test-study-tracking')
def test_study_tracking():
    """学习追踪功能测试页面"""
    return render_template('study_tracking_test.html')

@app.route('/test-note-ai')
def test_note_ai():
    """笔记辅助功能测试页面"""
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


def dashboard_v2():
    """比赛展示版用户首页。"""
    from datetime import datetime, timedelta
    from services.study_tracker import get_study_tracker

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT COUNT(*) AS count FROM videos WHERE user_id = %s AND status = 'active'",
        (current_user.id,)
    )
    video_count = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) AS count FROM notes WHERE user_id = %s", (current_user.id,))
    note_count = cursor.fetchone()['count']

    cursor.execute(
        "SELECT COUNT(*) AS count FROM study_plans WHERE user_id = %s AND status = 'active'",
        (current_user.id,)
    )
    plan_count = cursor.fetchone()['count']

    cursor.execute("""
        SELECT id, title, description, url, platform, thumbnail, duration, created_at
        FROM videos
        WHERE user_id = %s AND status = 'active'
        ORDER BY created_at DESC
        LIMIT 6
    """, (current_user.id,))
    recent_videos = cursor.fetchall()

    cursor.execute("""
        SELECT id, title, updated_at
        FROM notes
        WHERE user_id = %s
        ORDER BY updated_at DESC
        LIMIT 5
    """, (current_user.id,))
    recent_notes = cursor.fetchall()

    cursor.execute("""
        SELECT *
        FROM study_plans
        WHERE user_id = %s AND status = 'active'
        ORDER BY end_date ASC
        LIMIT 6
    """, (current_user.id,))
    active_plans = cursor.fetchall()

    for plan in active_plans:
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) AS total_minutes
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

    cursor.execute("""
        SELECT COALESCE(SUM(duration), 0) AS total
        FROM study_records
        WHERE user_id = %s
          AND study_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
    """, (current_user.id,))
    week_study_time = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COALESCE(SUM(duration), 0) AS total
        FROM study_records
        WHERE user_id = %s AND study_date = CURDATE()
    """, (current_user.id,))
    today_study_minutes = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COALESCE(SUM(duration), 0) AS total
        FROM study_records
        WHERE user_id = %s
          AND study_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
    """, (current_user.id,))
    month_study_minutes = cursor.fetchone()['total']

    cursor.execute("SELECT level, exp FROM users WHERE id = %s", (current_user.id,))
    user_profile = cursor.fetchone() or {'level': 1, 'exp': 0}

    cursor.execute("""
        SELECT COUNT(*) AS count
        FROM ai_conversations
        WHERE user_id = %s
    """, (current_user.id,))
    ai_conversation_count = cursor.fetchone()['count']

    cursor.execute("""
        SELECT COUNT(*) AS count
        FROM wrong_book_entries
        WHERE user_id = %s AND status = 'active'
    """, (current_user.id,))
    wrong_book_count = cursor.fetchone()['count']

    cursor.execute("""
        SELECT COUNT(*) AS count
        FROM wrong_book_entries
        WHERE user_id = %s
          AND status = 'active'
          AND next_review_date IS NOT NULL
          AND next_review_date <= CURDATE()
    """, (current_user.id,))
    wrong_book_due_count = cursor.fetchone()['count']

    cursor.execute("""
        SELECT study_date, COALESCE(SUM(duration), 0) AS total_duration
        FROM study_records
        WHERE user_id = %s
          AND study_date >= DATE_SUB(CURDATE(), INTERVAL 14 DAY)
        GROUP BY study_date
        ORDER BY study_date ASC
    """, (current_user.id,))
    trend_rows = cursor.fetchall()
    trend_map = {row['study_date']: int(row['total_duration'] or 0) for row in trend_rows}
    growth_labels = []
    growth_data = []
    for i in range(14):
        current_day = datetime.now().date() - timedelta(days=13 - i)
        growth_labels.append(current_day.strftime('%m-%d'))
        growth_data.append(trend_map.get(current_day, 0))

    cursor.execute("""
        SELECT platform, COUNT(*) AS count
        FROM videos
        WHERE user_id = %s AND status = 'active'
        GROUP BY platform
        ORDER BY count DESC
        LIMIT 6
    """, (current_user.id,))
    platform_rows = cursor.fetchall()
    platform_labels = [row['platform'] or '未分类' for row in platform_rows]
    platform_data = [int(row['count'] or 0) for row in platform_rows]

    cursor.execute("""
        SELECT id, title, platform, is_manual_course,
               course_total_pages, course_completed_pages,
               progress_updated_at, updated_at
        FROM videos
        WHERE user_id = %s AND status = 'active'
        ORDER BY COALESCE(progress_updated_at, updated_at, created_at) DESC
        LIMIT 6
    """, (current_user.id,))
    recent_courses = cursor.fetchall()
    for course in recent_courses:
        total_pages = int(course.get('course_total_pages') or 0)
        completed_pages = int(course.get('course_completed_pages') or 0)
        course['progress_percent'] = round((completed_pages / total_pages) * 100, 1) if total_pages else 0

    cursor.execute("""
        SELECT u.id,
               COALESCE(NULLIF(u.nickname, ''), u.username) AS display_name,
               u.avatar,
               COALESCE(SUM(sr.duration), 0) AS total_minutes
        FROM users u
        LEFT JOIN study_records sr
          ON u.id = sr.user_id
         AND sr.study_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        GROUP BY u.id, display_name, u.avatar
        ORDER BY total_minutes DESC, u.id ASC
        LIMIT 5
    """)
    leaderboard = cursor.fetchall()

    tracker = get_study_tracker(get_db)
    streak_days = tracker.get_study_streak(current_user.id)
    pomodoro_stats = PomodoroService.get_statistics(db, current_user.id, 7)

    feature_overview = [
        {
            'title': '学习辅助工具',
            'desc': f'累计 {ai_conversation_count} 段整理记录，支持问答、摘要和文件解析。',
            'value': ai_conversation_count,
            'unit': '会话',
            'url': url_for('ai.index')
        },
        {
            'title': '学习规划',
            'desc': f'当前 {len(active_plans)} 条计划在推进，支持日历视图和甘特图。',
            'value': len(active_plans),
            'unit': '计划',
            'url': url_for('stats.planner_showcase')
        },
        {
            'title': '错题复盘',
            'desc': f'错题库 {wrong_book_count} 条，待复盘 {wrong_book_due_count} 条。',
            'value': wrong_book_due_count,
            'unit': '待复盘',
            'url': url_for('stats.wrong_book')
        },
        {
            'title': '专注监督',
            'desc': f"近 7 天完成 {pomodoro_stats.get('total_completed', 0)} 个番茄钟，完成率 {pomodoro_stats.get('completion_rate', 0)}%。",
            'value': pomodoro_stats.get('total_completed', 0),
            'unit': '番茄',
            'url': url_for('stats.supervision')
        },
        {
            'title': '数据运营',
            'desc': '从资源分布、活跃排行到后台大屏，一页看到学习运营闭环。',
            'value': len(leaderboard),
            'unit': '排行',
            'url': url_for('stats.admin_showcase')
        }
    ]

    recommendations = []
    for plan in active_plans[:3]:
        remaining_hours = max(float(plan.get('target_hours') or 0) - float(plan.get('completed_hours') or 0), 0)
        recommendations.append({
            'type': 'plan',
            'title': plan['title'],
            'hint': f"剩余 {remaining_hours:.1f} 小时，优先冲刺当前学习计划",
            'url': url_for('stats.planner_showcase')
        })

    incomplete_courses = [course for course in recent_courses if float(course.get('progress_percent') or 0) < 100]
    for course in incomplete_courses[:3]:
        progress_text = f"{course.get('course_completed_pages') or 0}/{course.get('course_total_pages') or 0}"
        recommendations.append({
            'type': 'course',
            'title': course['title'],
            'hint': f"课程进度 {progress_text}，建议加入今日重点任务",
            'url': url_for('video.detail', video_id=course['id'])
        })

    if not recommendations:
        recommendations.append({
            'type': 'action',
            'title': '创建第一条学习路线',
            'hint': '从一个 30 天冲刺目标开始，先生成一版每日任务草稿。',
            'url': url_for('stats.planner_showcase')
        })

    cursor.close()

    return render_template(
        'dashboard.html',
        video_count=video_count,
        note_count=note_count,
        plan_count=plan_count,
        recent_videos=recent_videos,
        recent_notes=recent_notes,
        active_plans=active_plans,
        recent_courses=recent_courses,
        week_study_time=week_study_time,
        today_study_minutes=today_study_minutes,
        month_study_minutes=month_study_minutes,
        growth_labels=growth_labels,
        growth_data=growth_data,
        platform_labels=platform_labels,
        platform_data=platform_data,
        leaderboard=leaderboard,
        recommendations=recommendations,
        streak_days=streak_days,
        user_profile=user_profile,
        ai_conversation_count=ai_conversation_count,
        wrong_book_count=wrong_book_count,
        wrong_book_due_count=wrong_book_due_count,
        pomodoro_stats=pomodoro_stats,
        feature_overview=feature_overview
    )


app.view_functions['dashboard'] = login_required(dashboard_v2)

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
    """初始化数据库表 — 每个步骤独立执行，互不影响"""

    def _run_step(step_name, func):
        """执行一个初始化步骤，失败时打印错误但不中断后续步骤"""
        try:
            func()
        except Exception as e:
            print(f"[init] {step_name} 失败: {e}")

    def _get_cursor():
        db = get_db()
        return db, db.cursor()

    def table_exists(cursor, table_name):
        cursor.execute("""
            SELECT COUNT(*) AS count
            FROM information_schema.tables
            WHERE table_schema = DATABASE() AND table_name = %s
        """, (table_name,))
        return cursor.fetchone()['count'] > 0

    def column_exists(cursor, table_name, column_name):
        cursor.execute("""
            SELECT COUNT(*) AS count
            FROM information_schema.columns
            WHERE table_schema = DATABASE()
              AND table_name = %s
              AND column_name = %s
        """, (table_name, column_name))
        return cursor.fetchone()['count'] > 0

    def ensure_column(table_name, column_name, ddl):
        db, cursor = _get_cursor()
        try:
            if table_exists(cursor, table_name) and not column_exists(cursor, table_name, column_name):
                cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {ddl}")
                db.commit()
        finally:
            cursor.close()

    def ensure_index(table_name, index_name, ddl):
        db, cursor = _get_cursor()
        try:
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
        finally:
            cursor.close()

    def drop_index(table_name, index_name):
        db, cursor = _get_cursor()
        try:
            cursor.execute("""
                SELECT COUNT(*) AS count
                FROM information_schema.statistics
                WHERE table_schema = DATABASE()
                  AND table_name = %s
                  AND index_name = %s
            """, (table_name, index_name))
            if cursor.fetchone()['count'] > 0:
                cursor.execute(f"ALTER TABLE {table_name} DROP INDEX {index_name}")
                db.commit()
        finally:
            cursor.close()

    def ensure_unique_index(table_name, index_name, ddl):
        db, cursor = _get_cursor()
        try:
            cursor.execute("""
                SELECT COUNT(*) AS count
                FROM information_schema.statistics
                WHERE table_schema = DATABASE()
                  AND table_name = %s
                  AND index_name = %s
                  AND non_unique = 0
            """, (table_name, index_name))
            if cursor.fetchone()['count'] == 0:
                cursor.execute(f"ALTER TABLE {table_name} ADD UNIQUE KEY {index_name} {ddl}")
                db.commit()
        finally:
            cursor.close()

    # ---------- 每个步骤独立执行 ----------

    def step_tags():
        db, cursor = _get_cursor()
        try:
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
        finally:
            cursor.close()

    def step_comments():
        db, cursor = _get_cursor()
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS comments (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    note_id INT NULL,
                    video_id INT NULL,
                    content TEXT NOT NULL,
                    parent_id INT NULL,
                    like_count INT DEFAULT 0,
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
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            db.commit()
        finally:
            cursor.close()

        ensure_column('comments', 'video_id', "INT NULL")
        ensure_index('comments', 'idx_comments_user', "(user_id)")
        ensure_index('comments', 'idx_comments_note', "(note_id)")
        ensure_index('comments', 'idx_comments_video', "(video_id)")
        ensure_index('comments', 'idx_comments_parent', "(parent_id)")

        # 兼容旧 schema：note_id 从 NOT NULL 改为 NULL
        db, cursor = _get_cursor()
        try:
            if table_exists(cursor, 'comments') and column_exists(cursor, 'comments', 'note_id'):
                cursor.execute("""
                    SELECT IS_NULLABLE FROM information_schema.columns
                    WHERE table_schema = DATABASE() AND table_name = 'comments' AND column_name = 'note_id'
                """)
                row = cursor.fetchone()
                if row and row.get('IS_NULLABLE') != 'YES':
                    cursor.execute("ALTER TABLE comments MODIFY COLUMN note_id INT NULL")
                    db.commit()
        finally:
            cursor.close()

    def step_comment_likes():
        db, cursor = _get_cursor()
        try:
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
        finally:
            cursor.close()

    def step_ai_conversations():
        db, cursor = _get_cursor()
        try:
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
        finally:
            cursor.close()

    def step_favorites():
        db, cursor = _get_cursor()
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS favorites (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    video_id INT NULL,
                    note_id INT NULL,
                    type VARCHAR(20) NOT NULL DEFAULT 'video',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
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
        finally:
            cursor.close()

    def step_video_episodes():
        db, cursor = _get_cursor()
        try:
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
        finally:
            cursor.close()

    def step_video_progress():
        db, cursor = _get_cursor()
        try:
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
        finally:
            cursor.close()

    def step_study_records():
        db, cursor = _get_cursor()
        try:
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
                    INDEX idx_user (user_id),
                    INDEX idx_video (video_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            db.commit()
        finally:
            cursor.close()

    def step_books():
        db, cursor = _get_cursor()
        try:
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
        finally:
            cursor.close()

    def step_videos_columns():
        ensure_column('videos', 'is_public', "BOOLEAN NOT NULL DEFAULT FALSE")
        ensure_column('videos', 'source_video_id', "INT NULL")
        ensure_index('videos', 'idx_book_id', "(book_id)")
        ensure_index('videos', 'idx_source_video_id', "(source_video_id)")

    def step_users_columns():
        ensure_column('users', 'account_status', "VARCHAR(20) NOT NULL DEFAULT 'active'")

    def step_admin_user():
        db, cursor = _get_cursor()
        try:
            cursor.execute("SELECT id FROM users WHERE username = 'admin' LIMIT 1")
            if not cursor.fetchone():
                cursor.execute("""
                    INSERT INTO users (username, email, password, nickname, account_status)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    'admin',
                    'admin@example.com',
                    generate_password_hash('admin123'),
                    '管理员',
                    'active'
                ))
                db.commit()
        finally:
            cursor.close()

    def step_notes_columns():
        ensure_column('notes', 'summary', "TEXT NULL")
        ensure_column('notes', 'keywords', "VARCHAR(255) NULL")
        ensure_column('notes', 'view_count', "INT NOT NULL DEFAULT 0")

    def step_study_plans():
        db, cursor = _get_cursor()
        try:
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
                    course_id INT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_user_id (user_id),
                    INDEX idx_status (status),
                    INDEX idx_course_id (course_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            db.commit()
        finally:
            cursor.close()

        ensure_column('study_plans', 'course_id', "INT NULL")
        ensure_index('study_plans', 'idx_course_id', "(course_id)")
        ensure_column('study_records', 'plan_id', "INT NULL")
        ensure_index('study_records', 'idx_plan_id', "(plan_id)")
        drop_index('study_records', 'uk_user_video_date')
        ensure_unique_index('study_records', 'uk_user_video_date_plan', "(user_id, video_id, study_date, plan_id)")

    def step_pomodoro():
        db, cursor = _get_cursor()
        try:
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
                    timer_mode VARCHAR(20) NOT NULL DEFAULT 'countdown',
                    goal_type VARCHAR(20) NOT NULL DEFAULT 'normal',
                    goal_target_hours DECIMAL(8,2) NULL,
                    goal_deadline DATE NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_user_id (user_id),
                    INDEX idx_status (status),
                    INDEX idx_started_at (started_at),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            db.commit()
        finally:
            cursor.close()

        ensure_column('pomodoro_sessions', 'timer_mode', "VARCHAR(20) NOT NULL DEFAULT 'countdown'")
        ensure_column('pomodoro_sessions', 'goal_type', "VARCHAR(20) NOT NULL DEFAULT 'normal'")
        ensure_column('pomodoro_sessions', 'goal_target_hours', "DECIMAL(8,2) NULL")
        ensure_column('pomodoro_sessions', 'goal_deadline', "DATE NULL")

    def step_pomodoro_statistics():
        db, cursor = _get_cursor()
        try:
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
        finally:
            cursor.close()

    def step_wrong_book():
        db, cursor = _get_cursor()
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS wrong_book_entries (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    course_id INT NULL,
                    course_name VARCHAR(255) NULL,
                    question_text MEDIUMTEXT NULL,
                    wrong_answer MEDIUMTEXT NULL,
                    correct_answer MEDIUMTEXT NULL,
                    knowledge_point VARCHAR(255) NULL,
                    error_reason VARCHAR(255) NULL,
                    mastery_level INT NOT NULL DEFAULT 40,
                    review_count INT NOT NULL DEFAULT 0,
                    next_review_date DATE NULL,
                    status VARCHAR(20) NOT NULL DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_user_id (user_id),
                    INDEX idx_next_review_date (next_review_date),
                    INDEX idx_course_id (course_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            db.commit()
        finally:
            cursor.close()

        ensure_column('wrong_book_entries', 'course_id', "INT NULL")
        ensure_index('wrong_book_entries', 'idx_course_id', "(course_id)")

    # 依次执行所有步骤，任一步骤失败不影响其余步骤
    steps = [
        ("标签表", step_tags),
        ("评论表", step_comments),
        ("评论点赞表", step_comment_likes),
        ("AI对话表", step_ai_conversations),
        ("收藏表", step_favorites),
        ("视频分集表", step_video_episodes),
        ("视频进度表", step_video_progress),
        ("学习记录表", step_study_records),
        ("书籍表", step_books),
        ("videos表字段", step_videos_columns),
        ("users表字段", step_users_columns),
        ("管理员账号", step_admin_user),
        ("notes表字段", step_notes_columns),
        ("学习计划表", step_study_plans),
        ("番茄钟表", step_pomodoro),
        ("番茄钟统计表", step_pomodoro_statistics),
        ("错题本表", step_wrong_book),
    ]

    for name, func in steps:
        _run_step(name, func)

    print("[init] 数据库表检查完成")

if __name__ == '__main__':
    import sys
    # 只在主进程显示启动信息（避免reloader重复显示）
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        print("=" * 50)
        print("智能学习伙伴启动中...")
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
