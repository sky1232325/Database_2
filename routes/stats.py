"""
缁熻鍒嗘瀽璺敱
"""
import json
import os
import re
import uuid

from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from collections import defaultdict
from werkzeug.utils import secure_filename
from services.study_tracker import get_study_tracker
from services.pomodoro_service import PomodoroService
from services.learning_path_service import LearningPathService
from services.ai_service import AIService
from .utils import get_db, is_admin

stats_bp = Blueprint('stats', __name__)

@stats_bp.route('/')
@login_required
def index():
    """缁熻姒傝"""
    db = get_db()
    cursor = db.cursor()
    
    # 鍩烘湰缁熻
    cursor.execute("SELECT COUNT(*) as count FROM videos WHERE user_id = %s AND status = 'active'", 
                  (current_user.id,))
    video_count = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM notes WHERE user_id = %s", 
                  (current_user.id,))
    note_count = cursor.fetchone()['count']
    
    cursor.execute("""
        SELECT COALESCE(SUM(duration), 0) as total
        FROM study_records
        WHERE user_id = %s
    """, (current_user.id,))
    total_study_minutes = cursor.fetchone()['total']
    total_study_time = round(total_study_minutes / 60, 1)
    
    # 鑾峰彇鐢ㄦ埛绛夌骇鍜岀粡楠?
    cursor.execute("SELECT level, exp AS experience FROM users WHERE id = %s", (current_user.id,))
    user_info = cursor.fetchone()
    
    # 鑾峰彇鏈€杩?0澶╁涔犺秼鍔?
    cursor.execute("""
        SELECT study_date, SUM(duration) as total_duration
        FROM study_records
        WHERE user_id = %s 
        AND study_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        GROUP BY study_date
        ORDER BY study_date
    """, (current_user.id,))
    trend_records = cursor.fetchall()
    
    # 鐢熸垚瓒嬪娍鏁版嵁
    trend_labels = []
    trend_data = []
    for i in range(30):
        date = datetime.now().date() - timedelta(days=29-i)
        trend_labels.append(date.strftime('%m-%d'))
        
        # 鏌ユ壘璇ユ棩鏈熺殑鏁版嵁
        duration = 0
        for record in trend_records:
            if record['study_date'] == date:
                duration = record['total_duration']
                break
        trend_data.append(duration)
    
    # 鑾峰彇骞冲彴鍒嗗竷
    cursor.execute("""
        SELECT v.platform, COUNT(*) as count
        FROM videos v
        WHERE v.user_id = %s AND v.status = 'active'
        GROUP BY v.platform
    """, (current_user.id,))
    platform_records = cursor.fetchall()
    
    platform_labels = [r['platform'] for r in platform_records]
    platform_data = [r['count'] for r in platform_records]
    
    # 鑾峰彇鏈€杩戝涔犺褰?
    cursor.execute("""
        SELECT sr.*, v.title as video_title
        FROM study_records sr
        JOIN videos v ON sr.video_id = v.id
        WHERE sr.user_id = %s
        ORDER BY sr.study_date DESC
        LIMIT 10
    """, (current_user.id,))
    recent_records = cursor.fetchall()
    
    cursor.close()
    
    stats = {
        'video_count': video_count,
        'note_count': note_count,
        'total_study_time': total_study_time,
        'level': user_info['level'] if user_info else 1,
        'experience': user_info['experience'] if user_info else 0
    }
    
    return render_template('stats/index.html',
                         stats=stats,
                         trend_labels=trend_labels,
                         trend_data=trend_data,
                         platform_labels=platform_labels,
                         platform_data=platform_data,
                         recent_records=recent_records)

@stats_bp.route('/study-time')
@login_required
def study_time():
    """瀛︿範鏃堕暱缁熻"""
    days = request.args.get('days', 30, type=int)
    
    db = get_db()
    cursor = db.cursor()
    
    # 鑾峰彇鏈€杩慛澶╃殑瀛︿範璁板綍
    cursor.execute("""
        SELECT study_date, SUM(duration) as total_duration
        FROM study_records
        WHERE user_id = %s 
        AND study_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
        GROUP BY study_date
        ORDER BY study_date
    """, (current_user.id, days))
    
    records = cursor.fetchall()
    
    # 濉厖缂哄け鐨勬棩鏈?
    data = {}
    for record in records:
        date_str = record['study_date'].strftime('%Y-%m-%d')
        data[date_str] = record['total_duration']
    
    # 鐢熸垚瀹屾暣鐨勬棩鏈熷簭鍒?
    result = []
    for i in range(days):
        date = datetime.now().date() - timedelta(days=days-1-i)
        date_str = date.strftime('%Y-%m-%d')
        result.append({
            'date': date_str,
            'duration': data.get(date_str, 0)
        })
    
    cursor.close()
    
    return jsonify({'success': True, 'data': result})

@stats_bp.route('/category-distribution')
@login_required
def category_distribution():
    """瀛︿範鍒嗙被鍒嗗竷"""
    db = get_db()
    cursor = db.cursor()
    
    # 鎸夋爣绛剧粺璁¤棰戞暟閲?
    cursor.execute("""
        SELECT t.name, COUNT(DISTINCT vt.video_id) as count
        FROM tags t
        JOIN video_tags vt ON t.id = vt.tag_id
        JOIN videos v ON vt.video_id = v.id
        WHERE v.user_id = %s AND v.status = 'active'
        GROUP BY t.id, t.name
        ORDER BY count DESC
        LIMIT 10
    """, (current_user.id,))
    
    data = cursor.fetchall()
    cursor.close()
    
    return jsonify({'success': True, 'data': data})

@stats_bp.route('/progress')
@login_required
def progress():
    """??????"""
    return redirect(url_for('stats.plan_list'))


@stats_bp.route('/heatmap')
@login_required
def heatmap():
    """学习热力图数据"""
    db = get_db()
    cursor = db.cursor()
    
    # 鑾峰彇杩囧幓涓€骞寸殑瀛︿範璁板綍
    cursor.execute("""
        SELECT study_date, SUM(duration) as total_duration
        FROM study_records
        WHERE user_id = %s 
        AND study_date >= DATE_SUB(CURDATE(), INTERVAL 365 DAY)
        GROUP BY study_date
    """, (current_user.id,))
    
    records = cursor.fetchall()
    cursor.close()
    
    # 杞崲涓虹儹鍔涘浘鏁版嵁鏍煎紡
    data = []
    for record in records:
        data.append({
            'date': record['study_date'].strftime('%Y-%m-%d'),
            'count': record['total_duration']
        })
    
    return jsonify({'success': True, 'data': data})

@stats_bp.route('/ranking')
@login_required
def ranking():
    """学习排行榜"""
    db = get_db()
    cursor = db.cursor()
    
    # 鑾峰彇瀛︿範鏃堕暱鎺掕(鏈懆)
    cursor.execute("""
        SELECT u.id, u.username, u.nickname, u.avatar,
               COALESCE(SUM(sr.duration), 0) as total_duration
        FROM users u
        LEFT JOIN study_records sr ON u.id = sr.user_id 
            AND sr.study_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        WHERE 1=1
        GROUP BY u.id
        ORDER BY total_duration DESC
        LIMIT 20
    """)
    
    rankings = cursor.fetchall()
    cursor.close()
    
    return render_template('stats/ranking.html', rankings=rankings)


@stats_bp.route('/realtime')
@login_required
def realtime():
    """瀹炴椂瀛︿範鏁版嵁"""
    tracker = get_study_tracker(get_db)
    
    # 鑾峰彇浠婃棩瀛︿範鏃堕暱
    today_time = tracker.get_today_study_time(current_user.id)
    
    # 鑾峰彇鏈懆瀛︿範鏃堕暱
    week_time = tracker.get_week_study_time(current_user.id)
    
    # 鑾峰彇杩炵画瀛︿範澶╂暟
    streak = tracker.get_study_streak(current_user.id)
    
    # 鑾峰彇娲昏穬浼氳瘽
    active_sessions = tracker.get_active_sessions(current_user.id)
    
    # 娓呯悊瓒呮椂浼氳瘽
    tracker.cleanup_stale_sessions()
    
    return jsonify({
        'success': True,
        'data': {
            'today_minutes': today_time,
            'today_hours': round(today_time / 60, 1),
            'week_minutes': week_time,
            'week_hours': round(week_time / 60, 1),
            'streak_days': streak,
            'active_sessions': len(active_sessions)
        }
    })


@stats_bp.route('/summary')
@login_required
def summary():
    """瀛︿範鎬荤粨"""
    db = get_db()
    cursor = db.cursor()
    tracker = get_study_tracker(get_db)
    
    # 鍩虹缁熻
    cursor.execute("""
        SELECT 
            COUNT(*) as total_videos,
            COUNT(CASE WHEN status = 'active' THEN 1 END) as active_videos
        FROM videos WHERE user_id = %s
    """, (current_user.id,))
    video_stats = cursor.fetchone()
    
    cursor.execute("""
        SELECT COUNT(*) as total_notes FROM notes WHERE user_id = %s
    """, (current_user.id,))
    note_stats = cursor.fetchone()
    
    # 瀛︿範鏃堕暱缁熻
    cursor.execute("""
        SELECT 
            COALESCE(SUM(duration), 0) as total_minutes,
            COUNT(DISTINCT study_date) as study_days,
            COUNT(*) as study_sessions
        FROM study_records
        WHERE user_id = %s
    """, (current_user.id,))
    study_stats = cursor.fetchone()
    
    # 鏈湀瀛︿範缁熻
    cursor.execute("""
        SELECT COALESCE(SUM(duration), 0) as month_minutes
        FROM study_records
        WHERE user_id = %s 
        AND YEAR(study_date) = YEAR(CURDATE())
        AND MONTH(study_date) = MONTH(CURDATE())
    """, (current_user.id,))
    month_stats = cursor.fetchone()
    
    # 鑾峰彇鐢ㄦ埛淇℃伅
    cursor.execute("""
        SELECT level, exp AS experience
        FROM users WHERE id = %s
    """, (current_user.id,))
    user_info = cursor.fetchone()
    
    cursor.close()
    
    # 璁＄畻涓嬩竴绾ф墍闇€缁忛獙
    next_level_exp = ((user_info['level']) ** 2) * 100
    current_level_exp = ((user_info['level'] - 1) ** 2) * 100
    level_progress = ((user_info['experience'] - current_level_exp) / (next_level_exp - current_level_exp)) * 100
    
    return jsonify({
        'success': True,
        'data': {
            'videos': {
                'total': video_stats['total_videos'],
                'active': video_stats['active_videos']
            },
            'notes': {
                'total': note_stats['total_notes']
            },
            'study': {
                'total_hours': round(study_stats['total_minutes'] / 60, 1),
                'study_days': study_stats['study_days'],
                'study_sessions': study_stats['study_sessions'],
                'month_hours': round(month_stats['month_minutes'] / 60, 1),
                'today_hours': round(tracker.get_today_study_time(current_user.id) / 60, 1),
                'week_hours': round(tracker.get_week_study_time(current_user.id) / 60, 1),
                'streak_days': tracker.get_study_streak(current_user.id)
            },
            'user': {
                'level': user_info['level'],
                'experience': user_info['experience'],
                'next_level_exp': next_level_exp,
                'level_progress': round(level_progress, 1)
            }
        }
    })


# ================ 瀛︿範璁″垝绠＄悊璺敱 ================

@stats_bp.route('/plans')
@login_required
def plan_list():
    """瀛︿範璁″垝鍒楄〃"""
    db = get_db()
    cursor = db.cursor()
    
    # 鑾峰彇鎵€鏈夊涔犺鍒?
    cursor.execute("""
        SELECT * FROM study_plans
        WHERE user_id = %s
        ORDER BY 
            CASE status 
                WHEN 'active' THEN 1
                WHEN 'paused' THEN 2
                WHEN 'completed' THEN 3
                ELSE 4
            END,
            start_date DESC
    """, (current_user.id,))
    
    plans = cursor.fetchall()
    
    # 璁＄畻姣忎釜璁″垝鐨勮繘搴?
    for plan in plans:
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
    
    cursor.close()
    
    return render_template('stats/plan_list.html', plans=plans)


@stats_bp.route('/plans/create', methods=['GET', 'POST'])
@login_required
def plan_create():
    """创建学习计划"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        target_hours = request.form.get('target_hours', type=float)
        
        if not title:
            flash('请输入计划标题', 'danger')
            return redirect(url_for('stats.plan_create'))
        
        if not start_date or not end_date:
            flash('请选择开始和结束日期', 'danger')
            return redirect(url_for('stats.plan_create'))
        
        if not target_hours or target_hours <= 0:
            flash('请输入有效的目标学时', 'danger')
            return redirect(url_for('stats.plan_create'))
        
        db = get_db()
        cursor = db.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO study_plans 
                (user_id, title, description, start_date, end_date, target_hours, status)
                VALUES (%s, %s, %s, %s, %s, %s, 'active')
            """, (current_user.id, title, description, start_date, end_date, target_hours))
            
            db.commit()
            flash('学习计划创建成功', 'success')
            return redirect(url_for('stats.plan_list'))
            
        except Exception as e:
            db.rollback()
            flash(f'创建失败: {str(e)}', 'danger')
        finally:
            cursor.close()
    
    return render_template('stats/plan_form.html', plan=None)


@stats_bp.route('/plans/<int:plan_id>/edit', methods=['GET', 'POST'])
@login_required
def plan_edit(plan_id):
    """编辑学习计划"""
    db = get_db()
    cursor = db.cursor()
    
    # 鑾峰彇璁″垝
    cursor.execute("""
        SELECT * FROM study_plans
        WHERE id = %s AND user_id = %s
    """, (plan_id, current_user.id))
    
    plan = cursor.fetchone()
    
    if not plan:
        flash('学习计划不存在', 'danger')
        cursor.close()
        return redirect(url_for('stats.plan_list'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        target_hours = request.form.get('target_hours', type=float)
        status = request.form.get('status', 'active')
        course_id = request.form.get('course_id', type=int)
        
        if not title:
            flash('请输入计划标题', 'danger')
            return redirect(url_for('stats.plan_edit', plan_id=plan_id))
        
        try:
            cursor.execute("""
                UPDATE study_plans
                SET title = %s, description = %s, start_date = %s, 
                    end_date = %s, target_hours = %s, status = %s, course_id = %s
                WHERE id = %s AND user_id = %s
            """, (title, description, start_date, end_date, target_hours, 
                  status, course_id, plan_id, current_user.id))
            
            db.commit()
            flash('学习计划已更新', 'success')
            return redirect(request.form.get('next') or url_for('stats.plan_list'))
            
        except Exception as e:
            db.rollback()
            flash(f'更新失败: {str(e)}', 'danger')
        finally:
            cursor.close()
    
    cursor.close()
    return render_template('stats/plan_form.html', plan=plan)


@stats_bp.route('/plans/<int:plan_id>/delete', methods=['POST'])
@login_required
def plan_delete(plan_id):
    """删除学习计划"""
    db = get_db()
    cursor = db.cursor()
    
    try:
        cursor.execute("""
            DELETE FROM study_plans
            WHERE id = %s AND user_id = %s
        """, (plan_id, current_user.id))
        
        db.commit()
        flash('学习计划已删除', 'success')
        
    except Exception as e:
        db.rollback()
        flash(f'删除失败: {str(e)}', 'danger')
    finally:
        cursor.close()
    
    return redirect(request.form.get('next') or url_for('stats.plan_list'))


@stats_bp.route('/plans/<int:plan_id>/complete', methods=['POST'])
@login_required
def plan_complete(plan_id):
    """完成学习计划"""
    db = get_db()
    cursor = db.cursor()
    
    try:
        cursor.execute("""
            UPDATE study_plans
            SET status = 'completed',
                completed_at = NOW(),
                completed_hours = target_hours,
                progress = 100
            WHERE id = %s AND user_id = %s
        """, (plan_id, current_user.id))
        
        db.commit()
        flash('学习计划已标记完成', 'success')
        
    except Exception as e:
        db.rollback()
        flash(f'操作失败: {str(e)}', 'danger')
    finally:
        cursor.close()
    
    return redirect(request.form.get('next') or url_for('stats.plan_list'))


@stats_bp.route('/plans/<int:plan_id>/pause', methods=['POST'])
@login_required
def plan_pause(plan_id):
    """暂停学习计划"""
    db = get_db()
    cursor = db.cursor()
    
    try:
        cursor.execute("""
            UPDATE study_plans
            SET status = 'paused'
            WHERE id = %s AND user_id = %s
        """, (plan_id, current_user.id))
        
        db.commit()
        flash('学习计划已暂停', 'info')
        
    except Exception as e:
        db.rollback()
        flash(f'操作失败: {str(e)}', 'danger')
    finally:
        cursor.close()
    
    return redirect(request.form.get('next') or url_for('stats.plan_list'))


@stats_bp.route('/plans/<int:plan_id>/resume', methods=['POST'])
@login_required
def plan_resume(plan_id):
    """恢复学习计划"""
    db = get_db()
    cursor = db.cursor()
    
    try:
        cursor.execute("""
            UPDATE study_plans
            SET status = 'active'
            WHERE id = %s AND user_id = %s
        """, (plan_id, current_user.id))
        
        db.commit()
        flash('学习计划已恢复', 'success')
        
    except Exception as e:
        db.rollback()
        flash(f'操作失败: {str(e)}', 'danger')
    finally:
        cursor.close()
    
    return redirect(request.form.get('next') or url_for('stats.plan_list'))


def _build_showcase_plans(db, user_id):
    cursor = db.cursor()
    cursor.execute("""
        SELECT sp.*, v.title AS course_title
        FROM study_plans sp
        LEFT JOIN videos v ON sp.course_id = v.id AND v.user_id = sp.user_id
        WHERE sp.user_id = %s
        ORDER BY
            CASE sp.status
                WHEN 'active' THEN 1
                WHEN 'paused' THEN 2
                WHEN 'completed' THEN 3
                ELSE 4
            END,
            sp.start_date DESC
    """, (user_id,))
    plans = cursor.fetchall()

    for plan in plans:
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) AS total_minutes
            FROM study_records
            WHERE user_id = %s AND plan_id = %s
        """, (user_id, plan['id']))
        completed_minutes = (cursor.fetchone() or {}).get('total_minutes') or 0
        plan['completed_hours'] = round(completed_minutes / 60, 1)
        target_hours = float(plan.get('target_hours') or 0)
        plan['progress'] = min(100, round((plan['completed_hours'] / target_hours) * 100, 1)) if target_hours else 0
        if plan.get('status') == 'completed':
            plan['completed_hours'] = target_hours
            plan['progress'] = 100
        duration_days = max((plan['end_date'] - plan['start_date']).days + 1, 1)
        remaining_hours = max(target_hours - float(plan['completed_hours']), 0)
        plan['duration_days'] = duration_days
        plan['daily_target_hours'] = round(target_hours / duration_days, 1) if duration_days else target_hours
        plan['remaining_hours'] = round(remaining_hours, 1)

    cursor.close()
    return plans


def _build_showcase_courses(db, user_id, limit=8):
    cursor = db.cursor()
    cursor.execute("""
        SELECT id, title, platform, is_manual_course,
               course_total_pages, course_completed_pages, created_at, updated_at
        FROM videos
        WHERE user_id = %s AND status = 'active'
        ORDER BY updated_at DESC, created_at DESC
        LIMIT %s
    """, (user_id, limit))
    courses = cursor.fetchall()
    cursor.close()

    for course in courses:
        total_pages = int(course.get('course_total_pages') or 0)
        completed_pages = int(course.get('course_completed_pages') or 0)
        course['progress_percent'] = round((completed_pages / total_pages) * 100, 1) if total_pages else 0
    return courses


def _build_gantt_days(days=21):
    today = datetime.now().date()
    return [today + timedelta(days=i) for i in range(days)]


def _ensure_wrong_book_table(db):
    cursor = db.cursor()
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
            image_path VARCHAR(1024) NULL,
            ai_analysis MEDIUMTEXT NULL,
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

    cursor.execute("SHOW COLUMNS FROM wrong_book_entries LIKE 'course_id'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE wrong_book_entries ADD COLUMN course_id INT NULL AFTER title")

    cursor.execute("SHOW INDEX FROM wrong_book_entries WHERE Key_name = 'idx_course_id'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE wrong_book_entries ADD INDEX idx_course_id (course_id)")

    cursor.execute("SHOW COLUMNS FROM wrong_book_entries LIKE 'image_path'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE wrong_book_entries ADD COLUMN image_path VARCHAR(1024) NULL AFTER error_reason")

    cursor.execute("SHOW COLUMNS FROM wrong_book_entries LIKE 'ai_analysis'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE wrong_book_entries ADD COLUMN ai_analysis MEDIUMTEXT NULL AFTER image_path")

    db.commit()
    cursor.close()


def _save_wrong_book_image(file_storage):
    if not file_storage or not getattr(file_storage, 'filename', ''):
        return None

    upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'wrong_book')
    os.makedirs(upload_dir, exist_ok=True)

    filename = secure_filename(file_storage.filename) or 'wrong-book-image'
    extension = os.path.splitext(filename)[1].lower() or '.png'
    final_name = f"{uuid.uuid4().hex}{extension}"
    final_path = os.path.join(upload_dir, final_name)
    file_storage.save(final_path)
    return f"uploads/wrong_book/{final_name}"


def _extract_json_block(text):
    if not text:
        return {}

    cleaned = str(text).strip()
    cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s*```$', '', cleaned)
    match = re.search(r'\{.*\}', cleaned, re.DOTALL)
    if not match:
        return {}

    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}


@stats_bp.route('/planner-showcase')
@login_required
def planner_showcase():
    db = get_db()
    plans = _build_showcase_plans(db, current_user.id)
    courses = _build_showcase_courses(db, current_user.id)

    gantt_days = _build_gantt_days(21)
    calendar_days = []
    active_plan_count = len([plan for plan in plans if plan.get('status') == 'active'])
    base_daily_hours = 0
    for plan in plans:
        if plan.get('status') == 'active':
            base_daily_hours += float(plan.get('daily_target_hours') or 0)

    for offset in range(14):
        current_day = datetime.now().date() + timedelta(days=offset)
        label = current_day.strftime('%m-%d')
        intensity = min(100, int((base_daily_hours / max(active_plan_count, 1)) * 18)) if active_plan_count else 18
        tasks = []
        for plan in plans[:3]:
            if plan['start_date'] <= current_day <= plan['end_date'] and plan.get('status') == 'active':
                course_text = f" · {plan['course_title']}" if plan.get('course_title') else ''
                tasks.append(f"{plan['title']}{course_text} {plan.get('daily_target_hours', 0)}h")
        calendar_days.append({
            'date': current_day,
            'label': label,
            'intensity': intensity if tasks else 10,
            'tasks': tasks or ['自由复盘 / 问题整理']
        })

    return render_template(
        'stats/planner.html',
        plans=plans,
        courses=courses,
        gantt_days=gantt_days,
        calendar_days=calendar_days
    )


@stats_bp.route('/planner-showcase/create', methods=['POST'])
@login_required
def planner_showcase_create():
    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    description = (data.get('description') or '').strip()
    start_date = (data.get('start_date') or '').strip()
    end_date = (data.get('end_date') or '').strip()
    target_hours = data.get('target_hours')
    course_id = data.get('course_id')

    if not title:
        return jsonify({'success': False, 'message': '请填写计划名称'}), 400
    if not start_date or not end_date:
        return jsonify({'success': False, 'message': '请选择开始和结束日期'}), 400

    try:
        target_hours = float(target_hours)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': '目标学时需要是数字'}), 400

    if target_hours <= 0:
        return jsonify({'success': False, 'message': '目标学时需要大于 0'}), 400

    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("""
            INSERT INTO study_plans
            (user_id, title, description, start_date, end_date, target_hours, completed_hours, progress, status, course_id)
            VALUES (%s, %s, %s, %s, %s, %s, 0, 0, 'active', %s)
        """, (current_user.id, title, description, start_date, end_date, target_hours, course_id))
        db.commit()
        return jsonify({'success': True, 'message': '已加入学习计划'})
    except Exception as exc:
        db.rollback()
        return jsonify({'success': False, 'message': f'保存失败：{exc}'}), 500
    finally:
        cursor.close()


@stats_bp.route('/wrong-book', methods=['GET', 'POST'])
@login_required
def wrong_book():
    db = get_db()
    _ensure_wrong_book_table(db)
    cursor = db.cursor()

    cursor.execute("""
        SELECT id, title, platform
        FROM videos
        WHERE user_id = %s AND status = 'active'
        ORDER BY updated_at DESC, created_at DESC
        LIMIT 100
    """, (current_user.id,))
    courses = cursor.fetchall()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        knowledge_point = request.form.get('knowledge_point', '').strip()
        course_name = request.form.get('course_name', '').strip()
        course_id = request.form.get('course_id', type=int)
        question_text = request.form.get('question_text', '').strip()
        wrong_answer = request.form.get('wrong_answer', '').strip()
        correct_answer = request.form.get('correct_answer', '').strip()
        error_reason = request.form.get('error_reason', '').strip()
        ai_analysis = request.form.get('ai_analysis', '').strip()
        mastery_level = request.form.get('mastery_level', type=int) or 40
        image_path = _save_wrong_book_image(request.files.get('question_image'))

        if not title:
            flash('请先填写错题标题', 'danger')
            return redirect(url_for('stats.wrong_book'))

        bound_course_name = course_name or None
        if course_id:
            cursor.execute("""
                SELECT id, title
                FROM videos
                WHERE id = %s AND user_id = %s AND status = 'active'
            """, (course_id, current_user.id))
            course = cursor.fetchone()
            if not course:
                flash('所选课程不存在或无权限绑定', 'danger')
                return redirect(url_for('stats.wrong_book'))
            bound_course_name = course['title']

        next_review_date = datetime.now().date() + timedelta(days=1)
        cursor.execute("""
            INSERT INTO wrong_book_entries
            (user_id, title, course_id, course_name, question_text, wrong_answer, correct_answer,
             knowledge_point, error_reason, image_path, ai_analysis, mastery_level, next_review_date, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'active')
        """, (
            current_user.id, title, course_id, bound_course_name, question_text or None,
            wrong_answer or None, correct_answer or None, knowledge_point or None,
            error_reason or None, image_path, ai_analysis or None,
            max(0, min(mastery_level, 100)), next_review_date
        ))
        db.commit()
        cursor.close()
        flash('错题已加入复盘队列', 'success')
        return redirect(url_for('stats.wrong_book'))

    cursor.execute("""
        SELECT e.*, v.title AS bound_course_title
        FROM wrong_book_entries e
        LEFT JOIN videos v ON e.course_id = v.id AND v.user_id = e.user_id AND v.status = 'active'
        WHERE e.user_id = %s
        ORDER BY
            CASE WHEN e.next_review_date IS NULL THEN 1 ELSE 0 END,
            e.next_review_date ASC,
            e.updated_at DESC
    """, (current_user.id,))
    entries = cursor.fetchall()

    weak_points = []
    try:
        weak_points = LearningPathService.get_weak_points(db, current_user.id, 6)
    except Exception:
        weak_points = []

    due_count = 0
    for entry in entries:
        next_review = entry.get('next_review_date')
        if next_review and next_review <= datetime.now().date():
            due_count += 1
        mastery_level = int(entry.get('mastery_level') or 0)
        if mastery_level < 40:
            entry['review_tip'] = '建议 24 小时内再次复盘，并补一轮同类题。'
        elif mastery_level < 70:
            entry['review_tip'] = '建议结合知识点总结，再做一次迁移练习。'
        else:
            entry['review_tip'] = '可以延长复习间隔，转入周期性巩固。'

    cursor.close()
    return render_template(
        'stats/wrong_book.html',
        entries=entries,
        courses=courses,
        weak_points=weak_points,
        due_count=due_count
    )


@stats_bp.route('/wrong-book/analyze', methods=['POST'])
@login_required
def analyze_wrong_book():
    payload = request.get_json() or {}

    image_text = (payload.get('image_text') or '').strip()
    title = (payload.get('title') or '').strip()
    course_name = (payload.get('course_name') or '').strip()
    question_text = (payload.get('question_text') or '').strip()
    wrong_answer = (payload.get('wrong_answer') or '').strip()
    correct_answer = (payload.get('correct_answer') or '').strip()
    knowledge_point = (payload.get('knowledge_point') or '').strip()

    material = '\n'.join([
        f"Title: {title}" if title else '',
        f"Course: {course_name}" if course_name else '',
        f"Question: {question_text}" if question_text else '',
        f"Wrong answer: {wrong_answer}" if wrong_answer else '',
        f"Correct answer: {correct_answer}" if correct_answer else '',
        f"Knowledge point: {knowledge_point}" if knowledge_point else '',
        f"Image OCR: {image_text}" if image_text else ''
    ]).strip()

    if not material:
        return jsonify({'success': False, 'message': 'Please provide question text or upload an image first.'}), 400

    prompt = f"""
You are an assistant for a study app. Read the material and return JSON only:
{{
  \"title\": \"short title within 20 Chinese characters\",
  \"knowledge_point\": \"the core knowledge point\",
  \"question_text\": \"cleaned question text\",
  \"wrong_answer\": \"cleaned wrong answer or empty string\",
  \"correct_answer\": \"cleaned correct answer or empty string\",
  \"error_reason\": \"one sentence reason\",
  \"ai_analysis\": \"4-6 concise bullet points in Chinese about explanation, mistakes, review advice and next practice\"
}}

Material:
{material}
""".strip()

    try:
        raw = AIService().ask_question(prompt)
        parsed = _extract_json_block(raw)
        return jsonify({'success': True, 'parsed': parsed, 'raw': raw})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'AI analysis failed: {exc}'}), 500


@stats_bp.route('/wrong-book/<int:entry_id>/review', methods=['POST'])
@login_required
def review_wrong_book_entry(entry_id):
    db = get_db()
    _ensure_wrong_book_table(db)
    cursor = db.cursor()
    mastery_level = request.form.get('mastery_level', type=int) or request.get_json(silent=True, force=False, cache=False) or {}
    if isinstance(mastery_level, dict):
        mastery_level = mastery_level.get('mastery_level', 70)
    mastery_level = max(0, min(int(mastery_level), 100))

    interval_days = 1 if mastery_level < 50 else 3 if mastery_level < 80 else 7
    next_review_date = datetime.now().date() + timedelta(days=interval_days)
    cursor.execute("""
        UPDATE wrong_book_entries
        SET review_count = review_count + 1,
            mastery_level = %s,
            next_review_date = %s,
            updated_at = NOW()
        WHERE id = %s AND user_id = %s
    """, (mastery_level, next_review_date, entry_id, current_user.id))
    db.commit()
    cursor.close()

    if request.is_json:
        return jsonify({'success': True, 'next_review_date': str(next_review_date)})

    flash('已记录一次复盘', 'success')
    return redirect(url_for('stats.wrong_book'))


@stats_bp.route('/wrong-book/<int:entry_id>/bind-course', methods=['POST'])
@login_required
def bind_wrong_book_course(entry_id):
    db = get_db()
    _ensure_wrong_book_table(db)
    cursor = db.cursor()
    course_id = request.form.get('course_id', type=int)
    course_name = None

    if course_id:
        cursor.execute("""
            SELECT id, title
            FROM videos
            WHERE id = %s AND user_id = %s AND status = 'active'
        """, (course_id, current_user.id))
        course = cursor.fetchone()
        if not course:
            cursor.close()
            flash('所选课程不存在或无权限绑定', 'danger')
            return redirect(url_for('stats.wrong_book'))
        course_name = course['title']

    cursor.execute("""
        UPDATE wrong_book_entries
        SET course_id = %s,
            course_name = %s,
            updated_at = NOW()
        WHERE id = %s AND user_id = %s
    """, (course_id, course_name, entry_id, current_user.id))
    db.commit()
    cursor.close()

    flash('错题课程绑定已更新', 'success')
    return redirect(url_for('stats.wrong_book'))


@stats_bp.route('/supervision')
@login_required
def supervision():
    db = get_db()
    summary = PomodoroService.get_summary(db, current_user.id)

    return render_template(
        'stats/supervision.html',
        summary=summary,
        today_minutes=summary['today_minutes'],
        week_minutes=summary['week_minutes'],
        streak_days=summary['streak_days'],
        pomodoro_stats=summary['pomodoro_stats'],
        habit_grid=summary['habit_grid'],
        active_plans=summary['active_plans'],
        courses=summary['courses'],
        recent_sessions=summary['recent_sessions'],
        current_session=summary['current_session']
    )


@stats_bp.route('/admin-showcase')
@login_required
def admin_showcase():
    if not is_admin():
        flash('只有管理员可以访问管理后台', 'warning')
        return redirect(url_for('dashboard'))

    db = get_db()
    _ensure_wrong_book_table(db)
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) AS count FROM users")
    total_users = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) AS count FROM users WHERE COALESCE(account_status, 'active') = 'active'")
    active_users = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) AS count FROM videos WHERE status = 'active'")
    total_videos = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) AS count FROM notes")
    total_notes = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) AS count FROM study_plans WHERE status = 'active'")
    total_plans = cursor.fetchone()['count']

    cursor.execute("""
        SELECT COALESCE(SUM(duration), 0) AS total_minutes
        FROM study_records
        WHERE study_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
    """)
    monthly_minutes = cursor.fetchone()['total_minutes']

    cursor.execute("""
        SELECT study_date, COALESCE(SUM(duration), 0) AS total_minutes
        FROM study_records
        WHERE study_date >= DATE_SUB(CURDATE(), INTERVAL 14 DAY)
        GROUP BY study_date
        ORDER BY study_date ASC
    """)
    trend_rows = cursor.fetchall()

    trend_map = {row['study_date']: int(row['total_minutes'] or 0) for row in trend_rows}
    trend_labels = []
    trend_data = []
    for i in range(14):
        day = datetime.now().date() - timedelta(days=13 - i)
        trend_labels.append(day.strftime('%m-%d'))
        trend_data.append(trend_map.get(day, 0))

    cursor.execute("""
        SELECT platform, COUNT(*) AS count
        FROM videos
        WHERE status = 'active'
        GROUP BY platform
        ORDER BY count DESC
        LIMIT 6
    """)
    platform_rows = cursor.fetchall()
    platform_labels = [row['platform'] or '未分类' for row in platform_rows]
    platform_data = [int(row['count'] or 0) for row in platform_rows]

    cursor.execute("""
        SELECT COALESCE(NULLIF(nickname, ''), username) AS name, level, exp
        FROM users
        ORDER BY exp DESC, id ASC
        LIMIT 8
    """)
    top_users = cursor.fetchall()

    cursor.execute("""
        SELECT COALESCE(knowledge_point, '鏈垎绫荤煡璇嗙偣') AS knowledge_point, COUNT(*) AS count
        FROM wrong_book_entries
        GROUP BY COALESCE(knowledge_point, '鏈垎绫荤煡璇嗙偣')
        ORDER BY count DESC
        LIMIT 6
    """)
    weak_rows = cursor.fetchall()
    weak_labels = [row['knowledge_point'] for row in weak_rows]
    weak_data = [int(row['count'] or 0) for row in weak_rows]

    cursor.execute("""
        SELECT u.id, u.username, u.email, u.nickname, u.level, u.exp,
               COALESCE(u.account_status, 'active') AS account_status,
               COALESCE(video_stats.video_count, 0) AS video_count,
               COALESCE(note_stats.note_count, 0) AS note_count,
               COALESCE(study_stats.study_minutes, 0) AS study_minutes
        FROM users u
        LEFT JOIN (
            SELECT user_id, COUNT(*) AS video_count
            FROM videos
            WHERE status = 'active'
            GROUP BY user_id
        ) AS video_stats ON video_stats.user_id = u.id
        LEFT JOIN (
            SELECT user_id, COUNT(*) AS note_count
            FROM notes
            GROUP BY user_id
        ) AS note_stats ON note_stats.user_id = u.id
        LEFT JOIN (
            SELECT user_id, COALESCE(SUM(duration), 0) AS study_minutes
            FROM study_records
            GROUP BY user_id
        ) AS study_stats ON study_stats.user_id = u.id
        ORDER BY u.updated_at DESC, u.id DESC
        LIMIT 20
    """)
    user_rows = cursor.fetchall()

    cursor.close()

    return render_template(
        'stats/admin.html',
        total_users=total_users,
        active_users=active_users,
        total_videos=total_videos,
        total_notes=total_notes,
        total_plans=total_plans,
        monthly_hours=round((monthly_minutes or 0) / 60, 1),
        trend_labels=trend_labels,
        trend_data=trend_data,
        platform_labels=platform_labels,
        platform_data=platform_data,
        top_users=top_users,
        weak_labels=weak_labels,
        weak_data=weak_data,
        user_rows=user_rows,
        can_manage=is_admin()
    )


@stats_bp.route('/admin/users/<int:user_id>/action', methods=['POST'])
@login_required
def admin_user_action(user_id):
    if not is_admin():
        flash('只有管理员可以访问管理后台', 'warning')
        return redirect(url_for('dashboard'))

    action = (request.form.get('action') or '').strip()
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("""
            SELECT id, username, COALESCE(account_status, 'active') AS account_status
            FROM users
            WHERE id = %s
        """, (user_id,))
        user = cursor.fetchone()
        if not user:
            flash('用户不存在', 'danger')
            return redirect(url_for('stats.admin_showcase'))

        if user['username'].lower() == 'admin' and action in {'suspend', 'clear_public'}:
            flash('不能对管理员执行该操作', 'warning')
            return redirect(url_for('stats.admin_showcase'))

        if action == 'suspend':
            cursor.execute("UPDATE users SET account_status = 'suspended' WHERE id = %s", (user_id,))
            flash(f"已停用用户 {user['username']}", 'warning')
        elif action == 'activate':
            cursor.execute("UPDATE users SET account_status = 'active' WHERE id = %s", (user_id,))
            flash(f"已恢复用户 {user['username']}", 'success')
        elif action == 'reset_exp':
            cursor.execute("UPDATE users SET exp = 0, level = 1 WHERE id = %s", (user_id,))
            flash(f"已重置用户 {user['username']} 的等级和经验", 'info')
        elif action == 'clear_public':
            cursor.execute("UPDATE notes SET is_public = FALSE WHERE user_id = %s", (user_id,))
            cursor.execute("UPDATE videos SET is_public = FALSE WHERE user_id = %s", (user_id,))
            flash(f"已下线用户 {user['username']} 的公开内容", 'info')
        else:
            flash('不支持的操作', 'danger')
            return redirect(url_for('stats.admin_showcase'))

        db.commit()
    except Exception as exc:
        db.rollback()
        flash(f'操作失败：{exc}', 'danger')
    finally:
        cursor.close()

    return redirect(url_for('stats.admin_showcase'))


