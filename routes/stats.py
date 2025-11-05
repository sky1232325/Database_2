"""
统计分析路由
"""
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from collections import defaultdict
from services.study_tracker import get_study_tracker
from .utils import get_db

stats_bp = Blueprint('stats', __name__)

@stats_bp.route('/')
@login_required
def index():
    """统计概览"""
    db = get_db()
    cursor = db.cursor()
    
    # 基本统计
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
    
    # 获取用户等级和经验
    cursor.execute("SELECT level, experience FROM users WHERE id = %s", (current_user.id,))
    user_info = cursor.fetchone()
    
    # 获取最近30天学习趋势
    cursor.execute("""
        SELECT study_date, SUM(duration) as total_duration
        FROM study_records
        WHERE user_id = %s 
        AND study_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        GROUP BY study_date
        ORDER BY study_date
    """, (current_user.id,))
    trend_records = cursor.fetchall()
    
    # 生成趋势数据
    trend_labels = []
    trend_data = []
    for i in range(30):
        date = datetime.now().date() - timedelta(days=29-i)
        trend_labels.append(date.strftime('%m-%d'))
        
        # 查找该日期的数据
        duration = 0
        for record in trend_records:
            if record['study_date'] == date:
                duration = record['total_duration']
                break
        trend_data.append(duration)
    
    # 获取平台分布
    cursor.execute("""
        SELECT v.platform, COUNT(*) as count
        FROM videos v
        WHERE v.user_id = %s AND v.status = 'active'
        GROUP BY v.platform
    """, (current_user.id,))
    platform_records = cursor.fetchall()
    
    platform_labels = [r['platform'] for r in platform_records]
    platform_data = [r['count'] for r in platform_records]
    
    # 获取最近学习记录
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
    """学习时长统计"""
    days = request.args.get('days', 30, type=int)
    
    db = get_db()
    cursor = db.cursor()
    
    # 获取最近N天的学习记录
    cursor.execute("""
        SELECT study_date, SUM(duration) as total_duration
        FROM study_records
        WHERE user_id = %s 
        AND study_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
        GROUP BY study_date
        ORDER BY study_date
    """, (current_user.id, days))
    
    records = cursor.fetchall()
    
    # 填充缺失的日期
    data = {}
    for record in records:
        date_str = record['study_date'].strftime('%Y-%m-%d')
        data[date_str] = record['total_duration']
    
    # 生成完整的日期序列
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
    """学习分类分布"""
    db = get_db()
    cursor = db.cursor()
    
    # 按标签统计视频数量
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
    """学习进度"""
    db = get_db()
    cursor = db.cursor()
    
    # 获取活跃的学习计划
    cursor.execute("""
        SELECT * FROM study_plans
        WHERE user_id = %s AND status = 'active'
        ORDER BY start_date DESC
    """, (current_user.id,))
    
    plans = cursor.fetchall()
    
    # 计算每个计划的进度
    for plan in plans:
        # 获取该计划的学习记录
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) as total_minutes
            FROM study_records
            WHERE user_id = %s AND plan_id = %s
        """, (current_user.id, plan['id']))
        
        result = cursor.fetchone()
        completed_hours = result['total_minutes'] / 60
        
        # 计算进度
        if plan['target_hours'] > 0:
            progress = min(100, (completed_hours / plan['target_hours']) * 100)
        else:
            progress = 0
        
        # 更新计划
        cursor.execute("""
            UPDATE study_plans
            SET completed_hours = %s, progress = %s
            WHERE id = %s
        """, (completed_hours, progress, plan['id']))
        
        plan['completed_hours'] = completed_hours
        plan['progress'] = round(progress, 1)
    
    db.commit()
    cursor.close()
    
    return render_template('stats/progress.html', plans=plans)

@stats_bp.route('/heatmap')
@login_required
def heatmap():
    """学习热力图数据"""
    db = get_db()
    cursor = db.cursor()
    
    # 获取过去一年的学习记录
    cursor.execute("""
        SELECT study_date, SUM(duration) as total_duration
        FROM study_records
        WHERE user_id = %s 
        AND study_date >= DATE_SUB(CURDATE(), INTERVAL 365 DAY)
        GROUP BY study_date
    """, (current_user.id,))
    
    records = cursor.fetchall()
    cursor.close()
    
    # 转换为热力图数据格式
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
    
    # 获取学习时长排行(本周)
    cursor.execute("""
        SELECT u.id, u.username, u.nickname, u.avatar,
               COALESCE(SUM(sr.duration), 0) as total_duration
        FROM users u
        LEFT JOIN study_records sr ON u.id = sr.user_id 
            AND sr.study_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        WHERE u.is_active = TRUE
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
    """实时学习数据"""
    tracker = get_study_tracker(get_db)
    
    # 获取今日学习时长
    today_time = tracker.get_today_study_time(current_user.id)
    
    # 获取本周学习时长
    week_time = tracker.get_week_study_time(current_user.id)
    
    # 获取连续学习天数
    streak = tracker.get_study_streak(current_user.id)
    
    # 获取活跃会话
    active_sessions = tracker.get_active_sessions(current_user.id)
    
    # 清理超时会话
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
    """学习总结"""
    db = get_db()
    cursor = db.cursor()
    tracker = get_study_tracker(get_db)
    
    # 基础统计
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
    
    # 学习时长统计
    cursor.execute("""
        SELECT 
            COALESCE(SUM(duration), 0) as total_minutes,
            COUNT(DISTINCT study_date) as study_days,
            COUNT(*) as study_sessions
        FROM study_records
        WHERE user_id = %s
    """, (current_user.id,))
    study_stats = cursor.fetchone()
    
    # 本月学习统计
    cursor.execute("""
        SELECT COALESCE(SUM(duration), 0) as month_minutes
        FROM study_records
        WHERE user_id = %s 
        AND YEAR(study_date) = YEAR(CURDATE())
        AND MONTH(study_date) = MONTH(CURDATE())
    """, (current_user.id,))
    month_stats = cursor.fetchone()
    
    # 获取用户信息
    cursor.execute("""
        SELECT level, experience, total_study_time
        FROM users WHERE id = %s
    """, (current_user.id,))
    user_info = cursor.fetchone()
    
    cursor.close()
    
    # 计算下一级所需经验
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


# ================ 学习计划管理路由 ================

@stats_bp.route('/plans')
@login_required
def plan_list():
    """学习计划列表"""
    db = get_db()
    cursor = db.cursor()
    
    # 获取所有学习计划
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
    
    # 计算每个计划的进度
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
            flash('学习计划创建成功!', 'success')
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
    
    # 获取计划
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
        
        if not title:
            flash('请输入计划标题', 'danger')
            return redirect(url_for('stats.plan_edit', plan_id=plan_id))
        
        try:
            cursor.execute("""
                UPDATE study_plans
                SET title = %s, description = %s, start_date = %s, 
                    end_date = %s, target_hours = %s, status = %s
                WHERE id = %s AND user_id = %s
            """, (title, description, start_date, end_date, target_hours, 
                  status, plan_id, current_user.id))
            
            db.commit()
            flash('学习计划更新成功!', 'success')
            return redirect(url_for('stats.plan_list'))
            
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
    
    return redirect(url_for('stats.plan_list'))


@stats_bp.route('/plans/<int:plan_id>/complete', methods=['POST'])
@login_required
def plan_complete(plan_id):
    """完成学习计划"""
    db = get_db()
    cursor = db.cursor()
    
    try:
        cursor.execute("""
            UPDATE study_plans
            SET status = 'completed', completed_at = NOW()
            WHERE id = %s AND user_id = %s
        """, (plan_id, current_user.id))
        
        db.commit()
        flash('恭喜完成学习计划!', 'success')
        
    except Exception as e:
        db.rollback()
        flash(f'操作失败: {str(e)}', 'danger')
    finally:
        cursor.close()
    
    return redirect(url_for('stats.plan_list'))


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
    
    return redirect(url_for('stats.plan_list'))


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
    
    return redirect(url_for('stats.plan_list'))
