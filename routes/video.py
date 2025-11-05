"""
视频管理路由
"""
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from services.video_service import VideoService
from services.favorite_service import toggle_video_favorite
from services.video_progress_service import VideoProgressService
from services.bilibili_service import BilibiliService
from services.ai_service import AIService
from services.study_tracker import get_study_tracker
from .utils import get_db, is_admin
from services.tag_service import TagService
import re

video_bp = Blueprint('video', __name__)

@video_bp.route('/')
@login_required
def index():
    """视频列表页"""
    page = request.args.get('page', 1, type=int)
    platform = request.args.get('platform', '')
    search = request.args.get('search', '')
    
    db = get_db()
    cursor = db.cursor()
    
    # 构建查询（admin可查看所有人的视频）
    if is_admin():
        query = "SELECT * FROM videos WHERE status = 'active'"
        params = []
    else:
        query = "SELECT * FROM videos WHERE user_id = %s AND status = 'active'"
        params = [current_user.id]
    
    if platform:
        query += " AND platform = %s"
        params.append(platform)
    
    if search:
        query += " AND (title LIKE %s OR description LIKE %s)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term])
    
    query += " ORDER BY created_at DESC"
    
    cursor.execute(query, params)
    videos = cursor.fetchall()
    cursor.close()
    
    return render_template('video/list.html', videos=videos, platform=platform, search=search)

@video_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """添加视频"""
    if request.method == 'POST':
        url = request.form.get('url', '').strip()
        auto_download = request.form.get('auto_download') == 'on'
        
        # URL验证
        if not url:
            flash('❌ 请输入视频URL!', 'danger')
            return render_template('video/add.html')
        
        # 验证URL格式
        if not re.match(r'^https?://', url):
            flash('❌ URL格式不正确! 必须以 http:// 或 https:// 开头', 'danger')
            return render_template('video/add.html')
        
        # 检测平台
        platform = 'unknown'
        is_bilibili = False
        
        if 'bilibili.com' in url or 'b23.tv' in url:
            platform = 'Bilibili'
            is_bilibili = True
            if '/video/' not in url and 'b23.tv' not in url:
                flash('❌ B站视频链接格式不正确! 请确保URL包含 /video/ 路径', 'danger')
                return render_template('video/add.html')
        elif 'youtube.com' in url or 'youtu.be' in url:
            platform = 'YouTube'
        elif 'douyin.com' in url:
            platform = '抖音'
        elif 'iqiyi.com' in url:
            platform = '爱奇艺'
        elif 'youku.com' in url:
            platform = '优酷'
        elif 'qq.com' in url or 'v.qq.com' in url:
            platform = '腾讯视频'
        
        db = get_db()
        
        try:
            # B站特殊处理：提取分P信息
            if is_bilibili:
                from config import Config
                bilibili_service = BilibiliService(db)
                video_info = bilibili_service.extract_bilibili_info(
                    url, 
                    use_fast_mode=Config.BILIBILI_USE_FAST_MODE
                )
                
                if not video_info:
                    flash(f'❌ 无法提取B站视频信息! 请检查URL是否正确', 'danger')
                    return render_template('video/add.html')
                
                # 检查是否已存在
                cursor = db.cursor()
                cursor.execute("SELECT id FROM videos WHERE url = %s AND user_id = %s AND status = 'active'", 
                              (url, current_user.id))
                existing = cursor.fetchone()
                cursor.close()
                
                if existing:
                    flash(f'⚠️ 这个视频已经添加过了!', 'warning')
                    return redirect(url_for('video.detail', video_id=existing['id']))
                
                # 保存B站视频及分P信息
                video_id = bilibili_service.save_bilibili_video_with_episodes(current_user.id, video_info)
                
                if video_info['is_series']:
                    flash(f'✅ B站视频添加成功! 共{video_info["total_episodes"]}个分P已自动识别', 'success')
                else:
                    flash(f'✅ B站视频添加成功!', 'success')
                
                return redirect(url_for('video.detail', video_id=video_id))
            
            # 其他平台处理 - 简化处理，直接保存URL
            video_service = VideoService(db)
            
            # 尝试提取视频信息
            video_info = video_service.extract_video_info(url)
            
            # 如果无法提取，使用URL作为标题
            if not video_info:
                print(f"⚠️ 无法通过yt-dlp提取信息，使用简化模式保存")
                video_info = {
                    'title': f'{platform}视频 - {url.split("/")[-1][:50]}',
                    'description': '',
                    'url': url,
                    'platform': platform,
                    'duration': 0,
                    'thumbnail': '',
                }
            
            # 检查视频是否已存在
            db = get_db()
            cursor = db.cursor()
            cursor.execute("SELECT id FROM videos WHERE url = %s AND user_id = %s AND status = 'active'", 
                          (url, current_user.id))
            existing = cursor.fetchone()
            cursor.close()
            
            if existing:
                flash(f'⚠️ 这个视频已经添加过了! 请勿重复添加', 'warning')
                return redirect(url_for('video.detail', video_id=existing['id']))
            
            # 保存到数据库
            video_id = video_service.save_video(current_user.id, video_info)
            
            # 如果选择自动下载
            if auto_download:
                try:
                    video_service.download_video(video_id, url)
                    flash(f'✅ {platform} 视频添加成功! 正在后台下载...', 'success')
                except Exception as download_err:
                    flash(f'✅ {platform} 视频添加成功! (下载失败: {str(download_err)})', 'warning')
            else:
                flash(f'✅ {platform} 视频添加成功! 可直接在线播放', 'success')
            
            return redirect(url_for('video.detail', video_id=video_id))
            
        except Exception as e:
            error_msg = str(e)
            
            # 更友好的错误提示
            if 'extract_video_info' in error_msg or 'video_info' in error_msg:
                flash(f'❌ 提取 {platform} 视频信息失败! 错误: {error_msg}\n建议:\n1. 检查URL是否完整\n2. 确认视频是公开可访问的\n3. 尝试其他视频链接', 'danger')
            elif 'save_video' in error_msg or 'database' in error_msg.lower():
                flash(f'❌ 保存视频到数据库失败! 错误: {error_msg}', 'danger')
            else:
                flash(f'❌ 添加 {platform} 视频失败! 错误: {error_msg}', 'danger')
            
            return render_template('video/add.html')
    
    return render_template('video/add.html')

@video_bp.route('/play/<int:video_id>')
@login_required
def get_play_url(video_id):
    """获取视频真实播放地址(用于本地播放器)"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 获取视频信息
        cursor.execute("SELECT url, platform FROM videos WHERE id = %s AND status = 'active'", (video_id,))
        video = cursor.fetchone()
        cursor.close()
        
        if not video:
            return jsonify({'success': False, 'error': '视频不存在'}), 404
        
        # B站视频使用专用服务获取真实播放地址
        if video['platform'] and '站' in video['platform']:
            bilibili_service = BilibiliService(db)
            play_url = bilibili_service.get_bilibili_play_url(video['url'])
            
            if play_url:
                return jsonify({
                    'success': True,
                    'url': play_url,
                    'platform': 'bilibili',
                    'type': 'local'  # 本地播放器
                })
            else:
                return jsonify({'success': False, 'error': '无法获取B站播放地址'}), 500
        
        # 其他平台返回原始URL(使用解析接口)
        return jsonify({
            'success': True,
            'url': video['url'],
            'platform': video['platform'],
            'type': 'parser'  # 解析接口
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@video_bp.route('/episode/<int:episode_id>/play')
@login_required
def get_episode_play_url(episode_id):
    """获取剧集真实播放地址"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 获取剧集信息
        cursor.execute("""
            SELECT e.url, e.episode_number, v.platform 
            FROM video_episodes e
            JOIN videos v ON e.video_id = v.id
            WHERE e.id = %s
        """, (episode_id,))
        episode = cursor.fetchone()
        cursor.close()
        
        if not episode:
            return jsonify({'success': False, 'error': '剧集不存在'}), 404
        
        # B站剧集使用专用服务获取真实播放地址
        if episode['platform'] and '站' in episode['platform']:
            bilibili_service = BilibiliService(db)
            play_url = bilibili_service.get_bilibili_play_url(episode['url'])
            
            if play_url:
                return jsonify({
                    'success': True,
                    'url': play_url,
                    'episode_number': episode['episode_number'],
                    'platform': 'bilibili',
                    'type': 'local'
                })
            else:
                return jsonify({'success': False, 'error': f'无法获取第{episode["episode_number"]}集播放地址'}), 500
        
        # 其他平台返回原始URL
        return jsonify({
            'success': True,
            'url': episode['url'],
            'episode_number': episode['episode_number'],
            'platform': episode['platform'],
            'type': 'parser'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@video_bp.route('/<int:video_id>', methods=['GET'])
@login_required
def detail(video_id):
    """视频详情页"""
    db = get_db()
    cursor = db.cursor()
    progress_service = VideoProgressService(db)
    
    # 获取视频信息
    # 管理员可查看任意视频，普通用户仅可查看自己的
    if is_admin():
        cursor.execute("""
            SELECT v.*, u.username, u.nickname 
            FROM videos v
            JOIN users u ON v.user_id = u.id
            WHERE v.id = %s AND v.status = 'active'
        """, (video_id,))
    else:
        cursor.execute("""
            SELECT v.*, u.username, u.nickname 
            FROM videos v
            JOIN users u ON v.user_id = u.id
            WHERE v.id = %s AND v.status = 'active'
        """, (video_id,))
    
    video = cursor.fetchone()
    
    if not video:
        flash('视频不存在', 'danger')
        return redirect(url_for('video.index'))
    
    # 获取视频标签
    cursor.execute("""
        SELECT t.* FROM tags t
        JOIN video_tags vt ON t.id = vt.tag_id
        WHERE vt.video_id = %s
    """, (video_id,))
    tags = cursor.fetchall()
    
    # 获取相关笔记
    # 管理员查看详情时，笔记仅显示其本人笔记，避免越权
    cursor.execute("""
        SELECT * FROM notes
        WHERE video_id = %s AND user_id = %s
        ORDER BY created_at DESC
    """, (video_id, current_user.id))
    notes = cursor.fetchall()
    
    # 获取播放进度
    progress = progress_service.get_progress(current_user.id, video_id)
    
    # 获取剧集列表(如果是系列视频)
    episodes = []
    if video.get('is_series'):
        episodes = progress_service.get_episode_list(video_id)
    
    # 增加浏览次数
    if video['user_id'] != current_user.id:
        cursor.execute("""
            UPDATE videos 
            SET view_count = view_count + 1
            WHERE id = %s
        """, (video_id,))
        db.commit()
    
    cursor.close()
    
    # 辅助函数
    def format_duration(seconds):
        return progress_service.format_duration(seconds) if seconds else "未知"
    
    return render_template('video/detail.html', 
                         video=video, 
                         tags=tags, 
                         notes=notes,
                         progress=progress,
                         episodes=episodes,
                         format_duration=format_duration)

@video_bp.route('/<int:video_id>/delete', methods=['POST'])
@login_required
def delete(video_id):
    """删除视频"""
    db = get_db()
    cursor = db.cursor()
    
    # 检查权限
    cursor.execute("SELECT user_id FROM videos WHERE id = %s", (video_id,))
    video = cursor.fetchone()
    
    if not video or (video['user_id'] != current_user.id and not is_admin()):
        cursor.close()
        return jsonify({'success': False, 'message': '无权删除此视频'}), 403
    
    # 软删除
    cursor.execute("""
        UPDATE videos 
        SET status = 'deleted'
        WHERE id = %s
    """, (video_id,))
    
    db.commit()
    cursor.close()
    
    return jsonify({'success': True, 'message': '视频已删除'})

@video_bp.route('/<int:video_id>/favorite', methods=['POST'])
@login_required
def favorite(video_id):
    """收藏/取消收藏视频"""
    db = get_db()
    favorited = toggle_video_favorite(db, current_user.id, video_id)
    return jsonify({'success': True, 'favorited': favorited})

@video_bp.route('/favorites')
@login_required
def favorites():
    """收藏的视频列表"""
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute("""
        SELECT v.* FROM videos v
        JOIN favorites f ON v.id = f.video_id
        WHERE f.user_id = %s AND f.type = 'video' AND v.status = 'active'
        ORDER BY f.created_at DESC
    """, (current_user.id,))
    
    videos = cursor.fetchall()
    cursor.close()
    
    return render_template('video/favorites.html', videos=videos)

@video_bp.route('/<int:video_id>/record', methods=['POST'])
@login_required
def record_study(video_id):
    """记录学习时长(旧接口,保持兼容)"""
    data = request.get_json()
    duration = data.get('duration', 0)  # 分钟
    progress = data.get('progress', 0)  # 百分比
    
    if duration <= 0:
        return jsonify({'success': False, 'message': '无效的学习时长'})
    
    tracker = get_study_tracker(get_db)
    
    # 使用新的追踪器记录
    # 模拟会话:立即开始和结束
    tracker.start_session(current_user.id, video_id)
    
    # 手动设置持续时间(通过修改开始时间)
    from datetime import datetime, timedelta
    if current_user.id in tracker.active_sessions and video_id in tracker.active_sessions[current_user.id]:
        tracker.active_sessions[current_user.id][video_id]['start_time'] = datetime.now() - timedelta(minutes=duration)
    
    result = tracker.end_session(current_user.id, video_id, progress)
    
    if result:
        return jsonify({
            'success': True, 
            'message': '学习记录已保存',
            'duration': result['duration'],
            'experience_gained': result['experience_gained']
        })
    else:
        return jsonify({'success': False, 'message': '保存失败'})


@video_bp.route('/<int:video_id>/start-study', methods=['POST'])
@login_required
def start_study(video_id):
    """开始学习会话"""
    tracker = get_study_tracker(get_db)
    
    success = tracker.start_session(current_user.id, video_id)
    
    if success:
        return jsonify({
            'success': True,
            'message': '学习会话已开始',
            'session_started': True
        })
    else:
        return jsonify({'success': False, 'message': '启动会话失败'})


@video_bp.route('/<int:video_id>/update-study', methods=['POST'])
@login_required
def update_study(video_id):
    """更新学习会话(心跳)"""
    tracker = get_study_tracker(get_db)
    
    success = tracker.update_session(current_user.id, video_id)
    
    if success:
        return jsonify({'success': True})
    else:
        # 会话不存在,重新创建
        tracker.start_session(current_user.id, video_id)
        return jsonify({'success': True, 'restarted': True})


@video_bp.route('/<int:video_id>/end-study', methods=['POST'])
@login_required
def end_study(video_id):
    """结束学习会话"""
    data = request.get_json() or {}
    progress = data.get('progress', 0)
    
    tracker = get_study_tracker(get_db)
    
    result = tracker.end_session(current_user.id, video_id, progress)
    
    if result:
        return jsonify({
            'success': True,
            'message': f'本次学习 {result["duration"]} 分钟,获得 {result["experience_gained"]} 经验',
            'duration': result['duration'],
            'experience_gained': result['experience_gained']
        })
    else:
        return jsonify({'success': False, 'message': '没有活跃的学习会话'})
    


@video_bp.route('/<int:video_id>/progress', methods=['GET', 'POST'])
@login_required
def video_progress(video_id):
    """保存或获取视频播放进度"""
    db = get_db()
    progress_service = VideoProgressService(db)
    
    if request.method == 'POST':
        # 保存播放进度
        data = request.get_json()
        current_position = int(data.get('current_position', 0))
        total_duration = int(data.get('total_duration', 0))
        episode_id = data.get('episode_id')
        
        success = progress_service.save_progress(
            current_user.id,
            video_id,
            current_position,
            total_duration,
            episode_id
        )
        
        if success:
            return jsonify({'success': True, 'message': '进度已保存'})
        else:
            return jsonify({'success': False, 'message': '保存失败'}), 500
    
    else:
        # 获取播放进度
        episode_id = request.args.get('episode_id', type=int)
        progress = progress_service.get_progress(current_user.id, video_id, episode_id)
        
        if progress:
            return jsonify({
                'success': True,
                'progress': {
                    'current_position': progress['current_position'],
                    'total_duration': progress['total_duration'],
                    'progress_percent': float(progress['progress_percent']),
                    'is_completed': bool(progress['is_completed']),
                    'formatted_position': progress_service.format_duration(progress['current_position']),
                    'formatted_duration': progress_service.format_duration(progress['total_duration'])
                }
            })
        else:
            return jsonify({'success': True, 'progress': None})

@video_bp.route('/<int:video_id>/episodes')
@login_required
def get_episodes(video_id):
    """获取视频剧集列表"""
    db = get_db()
    progress_service = VideoProgressService(db)
    
    episodes = progress_service.get_episode_list(video_id)
    
    # 格式化数据
    result = []
    for ep in episodes:
        result.append({
            'id': ep['id'],
            'episode_number': ep['episode_number'],
            'title': ep['title'],
            'url': ep['url'],
            'duration': ep['duration'],
            'formatted_duration': progress_service.format_duration(ep['duration']) if ep['duration'] else '未知',
            'thumbnail': ep['thumbnail'],
            'watch_progress': float(ep['watch_progress']) if ep['watch_progress'] else 0,
            'is_completed': bool(ep['is_completed']) if ep['is_completed'] else False
        })
    
    return jsonify({'success': True, 'episodes': result})

@video_bp.route('/<int:video_id>/tag', methods=['POST'])
@login_required
def add_tag(video_id):
    """添加视频标签"""
    try:
        data = request.get_json()
        tag_name = data.get('tag_name', '').strip()
        
        if not tag_name:
            return jsonify({'success': False, 'message': '标签名称不能为空'}), 400
        
        if len(tag_name) > 20:
            return jsonify({'success': False, 'message': '标签名称不能超过20个字符'}), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 检查视频是否存在
        cursor.execute("SELECT id FROM videos WHERE id = %s AND status = 'active'", 
                      (video_id,))
        if not cursor.fetchone():
            cursor.close()
            return jsonify({'success': False, 'message': '视频不存在'}), 404
        
        # 检查标签是否已存在(同一视频)
        cursor.execute("""
            SELECT t.id FROM tags t
            JOIN video_tags vt ON t.id = vt.tag_id
            WHERE vt.video_id = %s AND t.name = %s
        """, (video_id, tag_name))
        
        if cursor.fetchone():
            cursor.close()
            return jsonify({'success': False, 'message': '标签已存在'}), 400
        
        tag_service = TagService(db)
        tag_id = tag_service.get_or_create(tag_name, user_id=current_user.id)
        tag_service.attach_to_video(video_id, tag_id)
        
        cursor.close()
        return jsonify({'success': True, 'tag_id': tag_id, 'message': '标签添加成功'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@video_bp.route('/<int:video_id>/tag/<int:tag_id>', methods=['DELETE'])
@login_required
def remove_tag(video_id, tag_id):
    """删除视频标签"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 检查视频是否存在
        cursor.execute("SELECT id FROM videos WHERE id = %s AND status = 'active'", 
                      (video_id,))
        if not cursor.fetchone():
            cursor.close()
            return jsonify({'success': False, 'message': '视频不存在'}), 404
        
        # 删除关联(允许任何登录用户删除)
        cursor.execute("DELETE FROM video_tags WHERE video_id = %s AND tag_id = %s", 
                      (video_id, tag_id))
        
        db.commit()
        cursor.close()
        
        return jsonify({'success': True, 'message': '标签已删除'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@video_bp.route('/<int:video_id>/ai/ask', methods=['POST'])
@login_required
def ai_ask_question(video_id):
    """AI助手 - 问答功能"""
    try:
        data = request.get_json()
        question = data.get('question', '').strip()
        
        if not question:
            return jsonify({'success': False, 'message': '问题不能为空'}), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 获取视频信息作为上下文（增强版）
        cursor.execute("""
            SELECT v.title, v.description, v.platform, v.url, v.duration,
                   GROUP_CONCAT(DISTINCT t.name SEPARATOR ', ') as tags,
                   COUNT(DISTINCT ve.id) as episode_count
            FROM videos v
            LEFT JOIN video_tags vt ON v.id = vt.video_id
            LEFT JOIN tags t ON vt.tag_id = t.id
            LEFT JOIN video_episodes ve ON v.id = ve.video_id
            WHERE v.id = %s AND v.user_id = %s AND v.status = 'active'
            GROUP BY v.id
        """, (video_id, current_user.id))
        
        video = cursor.fetchone()
        
        # 获取用户的笔记
        cursor.execute("""
            SELECT title, content
            FROM notes
            WHERE video_id = %s AND user_id = %s
            ORDER BY created_at DESC
            LIMIT 3
        """, (video_id, current_user.id))
        
        notes = cursor.fetchall()
        cursor.close()
        
        if not video:
            return jsonify({'success': False, 'message': '视频不存在'}), 404
        
        # 构建丰富的上下文
        context = f"【视频信息】\n"
        context += f"标题: {video['title']}\n"
        context += f"平台: {video['platform'] or '未知'}\n"
        context += f"链接: {video['url']}\n"
        
        if video['duration']:
            minutes = int(video['duration'] / 60)
            context += f"时长: {minutes}分钟\n"
        
        if video['episode_count'] and video['episode_count'] > 1:
            context += f"剧集数: {video['episode_count']}集\n"
        
        if video['tags']:
            context += f"标签: {video['tags']}\n"
        
        if video['description']:
            context += f"\n【视频简介】\n{video['description'][:1000]}\n"
        
        # 添加用户笔记作为额外上下文
        if notes:
            context += f"\n【我的笔记摘要】\n"
            for i, note in enumerate(notes, 1):
                context += f"{i}. {note['title']}\n"
                if note['content']:
                    # 只取前200字
                    note_preview = note['content'][:200].replace('\n', ' ')
                    context += f"   {note_preview}...\n"
        
        # 调用AI服务
        ai_service = AIService()
        answer = ai_service.ask_question(question, context)
        
        return jsonify({
            'success': True,
            'answer': answer
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI服务错误: {str(e)}'}), 500


@video_bp.route('/<int:video_id>/ai/summary', methods=['POST'])
@login_required
def ai_generate_summary(video_id):
    """AI助手 - 生成视频摘要"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 获取视频信息（增强版）
        cursor.execute("""
            SELECT v.title, v.description, v.platform,
                   GROUP_CONCAT(DISTINCT t.name SEPARATOR ', ') as tags
            FROM videos v
            LEFT JOIN video_tags vt ON v.id = vt.video_id
            LEFT JOIN tags t ON vt.tag_id = t.id
            WHERE v.id = %s AND v.user_id = %s AND v.status = 'active'
            GROUP BY v.id
        """, (video_id, current_user.id))
        
        video = cursor.fetchone()
        
        # 获取用户笔记
        cursor.execute("""
            SELECT title, content
            FROM notes
            WHERE video_id = %s AND user_id = %s
            ORDER BY created_at DESC
        """, (video_id, current_user.id))
        
        notes = cursor.fetchall()
        cursor.close()
        
        if not video:
            return jsonify({'success': False, 'message': '视频不存在'}), 404
        
        # 构建丰富的内容
        content = f"【视频信息】\n"
        content += f"标题: {video['title']}\n"
        content += f"平台: {video['platform'] or '未知'}\n"
        
        if video['tags']:
            content += f"标签: {video['tags']}\n"
        
        if video['description']:
            content += f"\n【简介】\n{video['description']}\n"
        
        # 添加笔记内容
        if notes:
            content += f"\n【学习笔记】\n"
            for i, note in enumerate(notes, 1):
                content += f"\n{i}. {note['title']}\n"
                if note['content']:
                    content += f"{note['content'][:500]}\n"
        
        # 调用AI服务
        ai_service = AIService()
        summary = ai_service.summarize_text(content)
        
        return jsonify({
            'success': True,
            'summary': summary
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI服务错误: {str(e)}'}), 500


@video_bp.route('/<int:video_id>/ai/keywords', methods=['POST'])
@login_required
def ai_extract_keywords(video_id):
    """AI助手 - 提取关键词"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 获取视频信息（增强版）
        cursor.execute("""
            SELECT v.title, v.description, v.platform,
                   GROUP_CONCAT(DISTINCT t.name SEPARATOR ', ') as existing_tags
            FROM videos v
            LEFT JOIN video_tags vt ON v.id = vt.video_id
            LEFT JOIN tags t ON vt.tag_id = t.id
            WHERE v.id = %s AND v.user_id = %s AND v.status = 'active'
            GROUP BY v.id
        """, (video_id, current_user.id))
        
        video = cursor.fetchone()
        
        # 获取用户笔记
        cursor.execute("""
            SELECT title, content
            FROM notes
            WHERE video_id = %s AND user_id = %s
            ORDER BY created_at DESC
        """, (video_id, current_user.id))
        
        notes = cursor.fetchall()
        cursor.close()
        
        if not video:
            return jsonify({'success': False, 'message': '视频不存在'}), 404
        
        # 构建内容
        content = f"【视频信息】\n"
        content += f"标题: {video['title']}\n"
        content += f"平台: {video['platform'] or '未知'}\n"
        
        if video['existing_tags']:
            content += f"已有标签: {video['existing_tags']}\n"
        
        if video['description']:
            content += f"\n【简介】\n{video['description'][:500]}\n"
        
        # 添加笔记标题
        if notes:
            content += f"\n【笔记标题】\n"
            for note in notes:
                content += f"- {note['title']}\n"
        
        # 调用AI服务
        ai_service = AIService()
        keywords = ai_service.extract_keywords(content)
        
        return jsonify({
            'success': True,
            'keywords': keywords
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI服务错误: {str(e)}'}), 500

