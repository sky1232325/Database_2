"""
瑙嗛绠＄悊璺敱
"""
import json
from flask import Blueprint, Response, render_template, request, jsonify, flash, redirect, url_for, stream_with_context
from flask_login import login_required, current_user
from config import Config
from services.video_service import VideoService
from services.favorite_service import toggle_video_favorite
from services.video_progress_service import VideoProgressService
from services.bilibili_service import BilibiliService
from services.ai_service import AIService
from services.study_tracker import get_study_tracker
from .utils import get_db, is_admin
from services.tag_service import TagService
import uuid
import re
import requests

video_bp = Blueprint('video', __name__)


def _build_stream_proxy_response(stream_info):
    if not stream_info or not stream_info.get('source_url'):
        return jsonify({'success': False, 'error': '无法获取可播放的视频流'}), 500

    upstream_headers = dict(stream_info.get('headers') or {})
    range_header = request.headers.get('Range')
    if range_header:
        upstream_headers['Range'] = range_header

    upstream = requests.get(
        stream_info['source_url'],
        headers=upstream_headers,
        stream=True,
        timeout=20
    )

    response_headers = {}
    for key in ('Content-Type', 'Content-Length', 'Content-Range', 'Accept-Ranges', 'Cache-Control', 'ETag', 'Last-Modified'):
        value = upstream.headers.get(key)
        if value:
            response_headers[key] = value

    response_headers.setdefault('Content-Type', stream_info.get('content_type') or 'video/mp4')
    response_headers.setdefault('Accept-Ranges', 'bytes')

    def generate():
        try:
            for chunk in upstream.iter_content(chunk_size=1024 * 256):
                if chunk:
                    yield chunk
        finally:
            upstream.close()

    return Response(
        stream_with_context(generate()),
        status=upstream.status_code,
        headers=response_headers,
        direct_passthrough=True
    )


def _clone_video_to_user(db, source_video_id: int, target_user_id: int):
    cursor = db.cursor()
    try:
        cursor.execute("""
            SELECT *
            FROM videos
            WHERE id = %s AND status = 'active' AND is_public = TRUE
        """, (source_video_id,))
        source_video = cursor.fetchone()
        if not source_video:
            return None, '课程不存在或未公开'

        origin_id = source_video.get('source_video_id') or source_video['id']
        cursor.execute("""
            SELECT id
            FROM videos
            WHERE user_id = %s
              AND status = 'active'
              AND (id = %s OR source_video_id = %s)
            LIMIT 1
        """, (target_user_id, origin_id, origin_id))
        existing = cursor.fetchone()
        if existing:
            return existing['id'], '该课程已在你的课程列表中'

        cursor.execute("""
            INSERT INTO videos
            (user_id, title, description, url, thumbnail, cover_image, platform, duration,
             is_series, total_episodes, is_downloaded, local_path, is_manual_course,
             course_total_pages, course_completed_pages, progress_updated_at, book_id,
             status, view_count, like_count, is_public, source_video_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    NOW(), NULL, 'active', 0, 0, FALSE, %s)
        """, (
            target_user_id,
            source_video['title'],
            source_video.get('description'),
            source_video['url'],
            source_video.get('thumbnail'),
            source_video.get('cover_image'),
            source_video.get('platform'),
            source_video.get('duration'),
            bool(source_video.get('is_series')),
            int(source_video.get('total_episodes') or 1),
            False,
            None,
            bool(source_video.get('is_manual_course')),
            int(source_video.get('course_total_pages') or 0),
            0,
            origin_id
        ))
        new_video_id = cursor.lastrowid

        cursor.execute("""
            SELECT episode_number, title, url, duration, thumbnail, description
            FROM video_episodes
            WHERE video_id = %s
            ORDER BY episode_number ASC
        """, (source_video['id'],))
        episodes = cursor.fetchall()
        for episode in episodes:
            cursor.execute("""
                INSERT INTO video_episodes
                (video_id, episode_number, title, url, duration, thumbnail, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                new_video_id,
                episode['episode_number'],
                episode.get('title'),
                episode['url'],
                episode.get('duration'),
                episode.get('thumbnail'),
                episode.get('description')
            ))

        db.commit()
        return new_video_id, '课程已添加到你的课程列表'
    except Exception as exc:
        db.rollback()
        return None, str(exc)
    finally:
        cursor.close()

@video_bp.route('/')
@login_required
def index():
    """视频列表页"""
    page = request.args.get('page', 1, type=int)
    platform = request.args.get('platform', '')
    search = request.args.get('search', '')
    per_page = Config.ITEMS_PER_PAGE
    offset = max(page - 1, 0) * per_page
    
    db = get_db()
    cursor = db.cursor()
    
    # 鏋勫缓鏌ヨ锛坅dmin鍙煡鐪嬫墍鏈変汉鐨勮棰戯級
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
    
    count_query = query.replace("SELECT *", "SELECT COUNT(*) AS count", 1)
    cursor.execute(count_query, params)
    total_count = cursor.fetchone()['count']

    query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
    paged_params = [*params, per_page, offset]

    cursor.execute(query, paged_params)
    videos = cursor.fetchall()
    cursor.close()

    total_pages = max((total_count + per_page - 1) // per_page, 1)

    return render_template(
        'video/list.html',
        videos=videos,
        platform=platform,
        search=search,
        page=page,
        total_pages=total_pages,
        total_count=total_count
    )

@video_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """娣诲姞瑙嗛"""
    if request.method == 'POST':
        url = request.form.get('url', '').strip()
        auto_download = request.form.get('auto_download') == 'on'
        
        # URL楠岃瘉
        if not url:
            flash('请输入视频 URL', 'danger')
            return render_template('video/add.html')
        
        # 楠岃瘉URL鏍煎紡
        if not re.match(r'^https?://', url):
            flash('URL 格式不正确，必须以 http:// 或 https:// 开头', 'danger')
            return render_template('video/add.html')
        
        # 妫€娴嬪钩鍙?
        platform = 'unknown'
        is_bilibili = False
        
        if 'bilibili.com' in url or 'b23.tv' in url:
            platform = 'Bilibili'
            is_bilibili = True
            if '/video/' not in url and 'b23.tv' not in url:
                flash('B 站链接格式不正确，请确认链接包含 /video/ 路径', 'danger')
                return render_template('video/add.html')
        elif 'youtube.com' in url or 'youtu.be' in url:
            platform = 'YouTube'
        elif 'douyin.com' in url:
            platform = '鎶栭煶'
        elif 'iqiyi.com' in url:
            platform = '爱奇艺'
        elif 'youku.com' in url:
            platform = '浼橀叿'
        elif 'qq.com' in url or 'v.qq.com' in url:
            platform = '鑵捐瑙嗛'
        
        db = get_db()
        
        try:
            # B绔欑壒娈婂鐞嗭細鎻愬彇鍒哖淇℃伅
            if is_bilibili:
                from config import Config
                bilibili_service = BilibiliService(db)
                video_info = bilibili_service.extract_bilibili_info(
                    url, 
                    use_fast_mode=Config.BILIBILI_USE_FAST_MODE
                )
                
                if not video_info:
                    flash('无法提取 B 站视频信息，请检查链接是否有效', 'danger')
                    return render_template('video/add.html')
                
                # 妫€鏌ユ槸鍚﹀凡瀛樺湪
                cursor = db.cursor()
                cursor.execute("SELECT id FROM videos WHERE url = %s AND user_id = %s AND status = 'active'", 
                              (url, current_user.id))
                existing = cursor.fetchone()
                cursor.close()
                
                if existing:
                    flash('这个视频已经添加过了', 'warning')
                    return redirect(url_for('video.detail', video_id=existing['id']))
                
                # 淇濆瓨B绔欒棰戝強鍒哖淇℃伅
                video_id = bilibili_service.save_bilibili_video_with_episodes(current_user.id, video_info)
                
                if video_info['is_series']:
                    flash(f'B 站视频添加成功，已识别 {video_info["total_episodes"]} 个分集', 'success')
                else:
                    flash('B 站视频添加成功', 'success')
                
                return redirect(url_for('video.detail', video_id=video_id))
            
            # 鍏朵粬骞冲彴澶勭悊 - 绠€鍖栧鐞嗭紝鐩存帴淇濆瓨URL
            video_service = VideoService(db)
            
            # 灏濊瘯鎻愬彇瑙嗛淇℃伅
            video_info = video_service.extract_video_info(url)
            
            # 濡傛灉鏃犳硶鎻愬彇锛屼娇鐢║RL浣滀负鏍囬
            if not video_info:
                print("无法通过 yt-dlp 提取信息，改用简化模式保存")
                video_info = {
                    'title': f'{platform}瑙嗛 - {url.split("/")[-1][:50]}',
                    'description': '',
                    'url': url,
                    'platform': platform,
                    'duration': 0,
                    'thumbnail': '',
                }
            
            # 妫€鏌ヨ棰戞槸鍚﹀凡瀛樺湪
            db = get_db()
            cursor = db.cursor()
            cursor.execute("SELECT id FROM videos WHERE url = %s AND user_id = %s AND status = 'active'", 
                          (url, current_user.id))
            existing = cursor.fetchone()
            cursor.close()
            
            if existing:
                flash('这个视频已经添加过了，请勿重复添加', 'warning')
                return redirect(url_for('video.detail', video_id=existing['id']))
            
            # 淇濆瓨鍒版暟鎹簱
            video_id = video_service.save_video(current_user.id, video_info)
            
            # 濡傛灉閫夋嫨鑷姩涓嬭浇
            if auto_download:
                try:
                    video_service.download_video(video_id, url)
                    flash(f'{platform} 视频添加成功，正在后台下载', 'success')
                except Exception as download_err:
                    flash(f'{platform} 视频添加成功，但下载失败: {download_err}', 'warning')
            else:
                flash(f'{platform} 视频添加成功，可直接在线播放', 'success')
            
            return redirect(url_for('video.detail', video_id=video_id))
            
        except Exception as e:
            error_msg = str(e)
            
            # 鏇村弸濂界殑閿欒鎻愮ず
            if 'extract_video_info' in error_msg or 'video_info' in error_msg:
                flash(f'鉂?鎻愬彇 {platform} 瑙嗛淇℃伅澶辫触! 閿欒: {error_msg}\n寤鸿:\n1. 妫€鏌RL鏄惁瀹屾暣\n2. 纭瑙嗛鏄叕寮€鍙闂殑\n3. 灏濊瘯鍏朵粬瑙嗛閾炬帴', 'danger')
            elif 'save_video' in error_msg or 'database' in error_msg.lower():
                flash(f'鉂?淇濆瓨瑙嗛鍒版暟鎹簱澶辫触! 閿欒: {error_msg}', 'danger')
            else:
                flash(f'鉂?娣诲姞 {platform} 瑙嗛澶辫触! 閿欒: {error_msg}', 'danger')
            
            return render_template('video/add.html')
    
    return render_template('video/add.html')


@video_bp.route('/manual-course', methods=['GET', 'POST'])
@login_required
def manual_course():
    """手动添加课程"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        total_pages = request.form.get('total_pages', 0)
        completed_pages = request.form.get('completed_pages', 0)

        try:
            total_pages = max(0, int(total_pages or 0))
            completed_pages = max(0, int(completed_pages or 0))
        except ValueError:
            flash('页数必须是数字', 'danger')
            return render_template('video/manual_course.html')

        if not title:
            flash('请输入课程名称', 'danger')
            return render_template('video/manual_course.html')

        if total_pages > 0:
            completed_pages = min(completed_pages, total_pages)

        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute("""
                INSERT INTO videos
                (user_id, title, description, url, platform, duration, status,
                 is_manual_course, course_total_pages, course_completed_pages, progress_updated_at)
                VALUES (%s, %s, %s, %s, %s, 0, 'active', %s, %s, %s, NOW())
            """, (
                current_user.id,
                title,
                description,
                f"manual://course/{uuid.uuid4().hex}",
                'manual',
                True,
                total_pages,
                completed_pages
            ))
            db.commit()
            flash('课程已添加', 'success')
            return redirect(url_for('video.detail', video_id=cursor.lastrowid))
        except Exception as e:
            db.rollback()
            flash(f'娣诲姞璇剧▼澶辫触: {e}', 'danger')
        finally:
            cursor.close()

    return render_template('video/manual_course.html')

@video_bp.route('/play/<int:video_id>')
@login_required
def get_play_url(video_id):
    """鑾峰彇瑙嗛鐪熷疄鎾斁鍦板潃(鐢ㄤ簬鏈湴鎾斁鍣?"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 鑾峰彇瑙嗛淇℃伅
        if is_admin():
            cursor.execute("""
                SELECT url, platform
                FROM videos
                WHERE id = %s AND status = 'active'
            """, (video_id,))
        else:
            cursor.execute("""
                SELECT url, platform
                FROM videos
                WHERE id = %s AND user_id = %s AND status = 'active'
            """, (video_id, current_user.id))
        video = cursor.fetchone()
        cursor.close()
        
        if not video:
            return jsonify({'success': False, 'error': '视频不存在'}), 404
        
        # B绔欒棰戜娇鐢ㄤ笓鐢ㄦ湇鍔¤幏鍙栫湡瀹炴挱鏀惧湴鍧€
        platform = (video.get('platform') or '').lower()
        if platform and ('bilibili' in platform):
            bilibili_service = BilibiliService(db)
            stream_info = bilibili_service.get_bilibili_stream_info(video['url'])

            if stream_info:
                return jsonify({
                    'success': True,
                    'url': url_for('video.stream_video_proxy', video_id=video_id),
                    'platform': 'bilibili',
                    'type': 'local',
                    'player': 'html5',
                    'ext': stream_info.get('ext'),
                    'quality': stream_info.get('quality')
                })
            else:
                return jsonify({'success': False, 'error': '无法获取 B 站播放地址'}), 500
        
        # 鍏朵粬骞冲彴杩斿洖鍘熷URL(浣跨敤瑙ｆ瀽鎺ュ彛)
        return jsonify({
            'success': True,
            'url': video['url'],
            'platform': video['platform'],
            'type': 'parser'  # 瑙ｆ瀽鎺ュ彛
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@video_bp.route('/episode/<int:episode_id>/play')
@login_required
def get_episode_play_url(episode_id):
    """鑾峰彇鍓ч泦鐪熷疄鎾斁鍦板潃"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 鑾峰彇鍓ч泦淇℃伅
        if is_admin():
            cursor.execute("""
                SELECT e.url, e.episode_number, v.platform 
                FROM video_episodes e
                JOIN videos v ON e.video_id = v.id
                WHERE e.id = %s AND v.status = 'active'
            """, (episode_id,))
        else:
            cursor.execute("""
                SELECT e.url, e.episode_number, v.platform 
                FROM video_episodes e
                JOIN videos v ON e.video_id = v.id
                WHERE e.id = %s AND v.user_id = %s AND v.status = 'active'
            """, (episode_id, current_user.id))
        episode = cursor.fetchone()
        cursor.close()
        
        if not episode:
            return jsonify({'success': False, 'error': '分集不存在'}), 404
        
        # B绔欏墽闆嗕娇鐢ㄤ笓鐢ㄦ湇鍔¤幏鍙栫湡瀹炴挱鏀惧湴鍧€
        platform = (episode.get('platform') or '').lower()
        if platform and ('bilibili' in platform):
            bilibili_service = BilibiliService(db)
            stream_info = bilibili_service.get_bilibili_stream_info(episode['url'])

            if stream_info:
                return jsonify({
                    'success': True,
                    'url': url_for('video.stream_episode_proxy', episode_id=episode_id),
                    'episode_number': episode['episode_number'],
                    'platform': 'bilibili',
                    'type': 'local',
                    'player': 'html5',
                    'ext': stream_info.get('ext'),
                    'quality': stream_info.get('quality')
                })
            else:
                return jsonify({'success': False, 'error': f'无法获取第 {episode["episode_number"]} 集播放地址'}), 500
        
        # 鍏朵粬骞冲彴杩斿洖鍘熷URL
        return jsonify({
            'success': True,
            'url': episode['url'],
            'episode_number': episode['episode_number'],
            'platform': episode['platform'],
            'type': 'parser'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@video_bp.route('/stream/<int:video_id>')
@login_required
def stream_video_proxy(video_id):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("""
            SELECT url, platform, user_id
            FROM videos
            WHERE id = %s AND status = 'active'
        """, (video_id,))
        video = cursor.fetchone()
    finally:
        cursor.close()

    if not video or (video['user_id'] != current_user.id and not is_admin()):
        return jsonify({'success': False, 'error': '视频不存在'}), 404

    platform = (video.get('platform') or '').lower()
    if not (platform and ('bilibili' in platform)):
        return jsonify({'success': False, 'error': '当前仅支持 B 站本地代理播放'}), 400

    stream_info = BilibiliService(db).get_bilibili_stream_info(video['url'])
    return _build_stream_proxy_response(stream_info)


@video_bp.route('/episode/<int:episode_id>/stream')
@login_required
def stream_episode_proxy(episode_id):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("""
            SELECT e.url, v.platform, v.user_id
            FROM video_episodes e
            JOIN videos v ON e.video_id = v.id
            WHERE e.id = %s AND v.status = 'active'
        """, (episode_id,))
        episode = cursor.fetchone()
    finally:
        cursor.close()

    if not episode or (episode['user_id'] != current_user.id and not is_admin()):
        return jsonify({'success': False, 'error': '分集不存在'}), 404

    platform = (episode.get('platform') or '').lower()
    if not (platform and ('bilibili' in platform)):
        return jsonify({'success': False, 'error': '当前仅支持 B 站本地代理播放'}), 400

    stream_info = BilibiliService(db).get_bilibili_stream_info(episode['url'])
    return _build_stream_proxy_response(stream_info)

@video_bp.route('/<int:video_id>', methods=['GET'])
@login_required
def detail(video_id):
    """视频详情页"""
    db = get_db()
    cursor = db.cursor()
    progress_service = VideoProgressService(db)
    
    # 鑾峰彇瑙嗛淇℃伅
    # 绠＄悊鍛樺彲鏌ョ湅浠绘剰瑙嗛锛屾櫘閫氱敤鎴蜂粎鍙煡鐪嬭嚜宸辩殑
    if is_admin():
        cursor.execute("""
            SELECT v.*, u.username, u.nickname,
                   b.title AS book_title, b.author AS book_author,
                   b.total_pages AS book_total_pages, b.description AS book_description
            FROM videos v
            JOIN users u ON v.user_id = u.id
            LEFT JOIN books b ON v.book_id = b.id
            WHERE v.id = %s AND v.status = 'active'
        """, (video_id,))
    else:
        cursor.execute("""
            SELECT v.*, u.username, u.nickname,
                   b.title AS book_title, b.author AS book_author,
                   b.total_pages AS book_total_pages, b.description AS book_description
            FROM videos v
            JOIN users u ON v.user_id = u.id
            LEFT JOIN books b ON v.book_id = b.id
            WHERE v.id = %s AND v.user_id = %s AND v.status = 'active'
        """, (video_id, current_user.id))
    
    video = cursor.fetchone()
    
    if not video:
        flash('视频不存在', 'danger')
        return redirect(url_for('video.index'))
    
    # 鑾峰彇瑙嗛鏍囩
    cursor.execute("""
        SELECT t.* FROM tags t
        JOIN video_tags vt ON t.id = vt.tag_id
        WHERE vt.video_id = %s
    """, (video_id,))
    tags = cursor.fetchall()

    cursor.execute("""
        SELECT id, title, author, total_pages
        FROM books
        WHERE user_id = %s
        ORDER BY updated_at DESC, created_at DESC
        LIMIT 20
    """, (current_user.id,))
    books = cursor.fetchall()
    
    # 鑾峰彇鐩稿叧绗旇
    # 绠＄悊鍛樻煡鐪嬭鎯呮椂锛岀瑪璁颁粎鏄剧ず鍏舵湰浜虹瑪璁帮紝閬垮厤瓒婃潈
    cursor.execute("""
        SELECT * FROM notes
        WHERE video_id = %s AND user_id = %s
        ORDER BY created_at DESC
    """, (video_id, current_user.id))
    notes = cursor.fetchall()
    
    # 鑾峰彇鎾斁杩涘害
    progress = progress_service.get_progress(current_user.id, video_id)

    # 鑾峰彇鍓ч泦鍒楄〃(濡傛灉鏄郴鍒楄棰?
    episodes = []
    active_episode_id = None
    if video.get('is_series'):
        episodes = progress_service.get_episode_list(current_user.id, video_id)
        watched_episodes = [ep for ep in episodes if ep.get('last_watch_time')]
        if watched_episodes:
            watched_episodes.sort(key=lambda ep: ep.get('last_watch_time'), reverse=True)
            active_episode_id = watched_episodes[0]['id']
        elif episodes:
            active_episode_id = episodes[0]['id']

        if active_episode_id:
            episode_progress = progress_service.get_progress(current_user.id, video_id, active_episode_id)
            if episode_progress:
                progress = episode_progress
    
    # 澧炲姞娴忚娆℃暟
    if video['user_id'] != current_user.id:
        cursor.execute("""
            UPDATE videos 
            SET view_count = view_count + 1
            WHERE id = %s
        """, (video_id,))
        db.commit()
    
    cursor.close()
    
    # 杈呭姪鍑芥暟
    def format_duration(seconds):
        return progress_service.format_duration(seconds) if seconds else "鏈煡"
    
    template_name = 'video/manual_detail.html' if video.get('is_manual_course') else 'video/detail.html'
    return render_template(template_name,
                         video=video,
                         tags=tags,
                         notes=notes,
                         progress=progress,
                         episodes=episodes,
                         active_episode_id=active_episode_id,
                         books=books,
                         format_duration=format_duration)


@video_bp.route('/<int:video_id>/toggle-public', methods=['POST'])
@login_required
def toggle_public(video_id):
    """公开或取消公开课程"""
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("""
            SELECT id, title, is_public
            FROM videos
            WHERE id = %s AND user_id = %s AND status = 'active'
        """, (video_id, current_user.id))
        video = cursor.fetchone()
        if not video:
            return jsonify({'success': False, 'message': '课程不存在'}), 404

        new_value = 0 if video.get('is_public') else 1
        cursor.execute("""
            UPDATE videos
            SET is_public = %s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """, (new_value, video_id))
        db.commit()
        return jsonify({
            'success': True,
            'message': '课程已公开到社区' if new_value else '课程已取消公开',
            'is_public': bool(new_value)
        })
    except Exception as exc:
        db.rollback()
        return jsonify({'success': False, 'message': str(exc)}), 500
    finally:
        cursor.close()


@video_bp.route('/<int:video_id>/clone', methods=['POST'])
@login_required
def clone_public_course(video_id):
    """复制公开课程到当前用户"""
    new_video_id, message = _clone_video_to_user(get_db(), video_id, current_user.id)
    if not new_video_id:
        return jsonify({'success': False, 'message': message}), 400
    return jsonify({
        'success': True,
        'message': message,
        'video_id': new_video_id,
        'redirect_url': url_for('video.detail', video_id=new_video_id)
    })


@video_bp.route('/<int:video_id>/course-progress', methods=['POST'])
@login_required
def update_course_progress(video_id):
    """手动更新课程页数进度"""
    data = request.get_json() or {}
    total_pages = data.get('total_pages')
    completed_pages = data.get('completed_pages')

    try:
        total_pages = max(0, int(total_pages or 0))
        completed_pages = max(0, int(completed_pages or 0))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': '页数必须是数字'}), 400

    if total_pages > 0:
        completed_pages = min(completed_pages, total_pages)

    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("""
            SELECT id, title
            FROM videos
            WHERE id = %s AND user_id = %s AND status = 'active'
        """, (video_id, current_user.id))
        video = cursor.fetchone()

        if not video:
            return jsonify({'success': False, 'message': '课程不存在'}), 404

        cursor.execute("""
            UPDATE videos
            SET course_total_pages = %s,
                course_completed_pages = %s,
                progress_updated_at = NOW()
            WHERE id = %s
        """, (total_pages, completed_pages, video_id))
        db.commit()

        progress_percent = round((completed_pages / total_pages) * 100, 1) if total_pages > 0 else 0
        return jsonify({
            'success': True,
            'message': f"《{video['title']}》进度已更新",
            'total_pages': total_pages,
            'completed_pages': completed_pages,
            'progress_percent': progress_percent
        })
    except Exception as e:
        db.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        cursor.close()


@video_bp.route('/<int:video_id>/bind-book', methods=['POST'])
@login_required
def bind_book(video_id):
    """为视频绑定已有书籍，或创建新书籍后绑定"""
    data = request.get_json() or {}
    bind_mode = data.get('mode', 'existing')
    book_id = data.get('book_id')
    title = (data.get('title') or '').strip()
    author = (data.get('author') or '').strip()
    description = (data.get('description') or '').strip()

    try:
        total_pages = max(0, int(data.get('total_pages') or 0))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': '书籍总页数必须是数字'}), 400

    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("""
            SELECT id, title
            FROM videos
            WHERE id = %s AND user_id = %s AND status = 'active'
        """, (video_id, current_user.id))
        video = cursor.fetchone()

        if not video:
            return jsonify({'success': False, 'message': '视频不存在'}), 404

        if bind_mode == 'new':
            if not title:
                return jsonify({'success': False, 'message': '请输入书籍名称'}), 400

            cursor.execute("""
                INSERT INTO books (user_id, title, author, total_pages, description)
                VALUES (%s, %s, %s, %s, %s)
            """, (current_user.id, title, author or None, total_pages, description or None))
            book_id = cursor.lastrowid
        else:
            try:
                book_id = int(book_id)
            except (TypeError, ValueError):
                return jsonify({'success': False, 'message': '请选择有效的书籍'}), 400

            cursor.execute("""
                SELECT id, title, author, total_pages
                FROM books
                WHERE id = %s AND user_id = %s
            """, (book_id, current_user.id))
            book = cursor.fetchone()
            if not book:
                return jsonify({'success': False, 'message': '书籍不存在'}), 404

        cursor.execute("""
            UPDATE videos
            SET book_id = %s
            WHERE id = %s
        """, (book_id, video_id))

        cursor.execute("""
            SELECT id, title, author, total_pages
            FROM books
            WHERE id = %s
        """, (book_id,))
        bound_book = cursor.fetchone()

        db.commit()
        return jsonify({
            'success': True,
            'message': f'已为《{video["title"]}》绑定书籍《{bound_book["title"]}》',
            'book': bound_book
        })
    except Exception as e:
        db.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        cursor.close()

@video_bp.route('/<int:video_id>/delete', methods=['POST'])
@login_required
def delete(video_id):
    """鍒犻櫎瑙嗛"""
    db = get_db()
    cursor = db.cursor()
    
    # 妫€鏌ユ潈闄?
    cursor.execute("SELECT user_id FROM videos WHERE id = %s", (video_id,))
    video = cursor.fetchone()
    
    if not video or (video['user_id'] != current_user.id and not is_admin()):
        cursor.close()
        return jsonify({'success': False, 'message': '无权删除此视频'}), 403
    
    # 杞垹闄?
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
    """鏀惰棌/鍙栨秷鏀惰棌瑙嗛"""
    db = get_db()
    favorited = toggle_video_favorite(db, current_user.id, video_id)
    return jsonify({'success': True, 'favorited': favorited})


def _build_video_ai_context(video_id, user_id):
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        SELECT v.title, v.description, v.platform, v.url, v.duration,
               GROUP_CONCAT(DISTINCT t.name SEPARATOR ', ') AS tags,
               COUNT(DISTINCT ve.id) AS episode_count
        FROM videos v
        LEFT JOIN video_tags vt ON v.id = vt.video_id
        LEFT JOIN tags t ON vt.tag_id = t.id
        LEFT JOIN video_episodes ve ON v.id = ve.video_id
        WHERE v.id = %s AND v.user_id = %s AND v.status = 'active'
        GROUP BY v.id
    """, (video_id, user_id))
    video = cursor.fetchone()

    cursor.execute("""
        SELECT title, content
        FROM notes
        WHERE video_id = %s AND user_id = %s
        ORDER BY created_at DESC
        LIMIT 3
    """, (video_id, user_id))
    notes = cursor.fetchall()
    cursor.close()

    if not video:
        return None, None

    context = f"【视频信息】\n标题: {video['title']}\n平台: {video['platform'] or '未知'}\n链接: {video['url']}\n"
    if video.get('duration'):
        context += f"时长: {int(video['duration'] / 60)} 分钟\n"
    if video.get('episode_count') and video['episode_count'] > 1:
        context += f"分集数: {video['episode_count']} 集\n"
    if video.get('tags'):
        context += f"标签: {video['tags']}\n"
    if video.get('description'):
        context += f"\n【视频简介】\n{video['description'][:1000]}\n"

    if notes:
        context += "\n【我的笔记摘要】\n"
        for index, note in enumerate(notes, 1):
            context += f"{index}. {note['title']}\n"
            if note.get('content'):
                note_preview = note['content'][:200].replace('\n', ' ')
                context += f"   {note_preview}...\n"

    return video, context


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
    """璁板綍瀛︿範鏃堕暱(鏃ф帴鍙?淇濇寔鍏煎)"""
    data = request.get_json()
    duration = data.get('duration', 0)  # 鍒嗛挓
    progress = data.get('progress', 0)  # 鐧惧垎姣?
    
    if duration <= 0:
        return jsonify({'success': False, 'message': '无效的学习时长'})
    
    tracker = get_study_tracker(get_db)
    
    # 浣跨敤鏂扮殑杩借釜鍣ㄨ褰?
    # 妯℃嫙浼氳瘽:绔嬪嵆寮€濮嬪拰缁撴潫
    tracker.start_session(current_user.id, video_id)
    
    # 鎵嬪姩璁剧疆鎸佺画鏃堕棿(閫氳繃淇敼寮€濮嬫椂闂?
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
    data = request.get_json(silent=True) or {}
    tracker = get_study_tracker(get_db)
    
    success = tracker.start_session(
        current_user.id,
        video_id,
        episode_id=data.get('episode_id')
    )
    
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
    """鏇存柊瀛︿範浼氳瘽(蹇冭烦)"""
    data = request.get_json(silent=True) or {}
    tracker = get_study_tracker(get_db)
    
    success = tracker.update_session(
        current_user.id,
        video_id,
        duration_seconds=data.get('duration_seconds'),
        episode_id=data.get('episode_id')
    )
    
    if success:
        return jsonify({'success': True})
    else:
        # 浼氳瘽涓嶅瓨鍦?閲嶆柊鍒涘缓
        tracker.start_session(
            current_user.id,
            video_id,
            episode_id=data.get('episode_id')
        )
        return jsonify({'success': True, 'restarted': True})


@video_bp.route('/<int:video_id>/end-study', methods=['POST'])
@login_required
def end_study(video_id):
    """缁撴潫瀛︿範浼氳瘽"""
    data = request.get_json() or {}
    progress = data.get('progress', 0)
    
    tracker = get_study_tracker(get_db)
    
    result = tracker.end_session(
        current_user.id,
        video_id,
        progress,
        duration_seconds=data.get('duration_seconds')
    )
    
    if result:
        return jsonify({
            'success': True,
            'message': '学习记录已更新',
            'duration': result['duration'],
            'added_minutes': result.get('added_minutes', 0),
            'session_seconds': result.get('session_seconds', 0),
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
        # 淇濆瓨鎾斁杩涘害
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
        # 鑾峰彇鎾斁杩涘害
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
    """鑾峰彇瑙嗛鍓ч泦鍒楄〃"""
    db = get_db()
    progress_service = VideoProgressService(db)
    
    episodes = progress_service.get_episode_list(current_user.id, video_id)
    
    # 鏍煎紡鍖栨暟鎹?
    result = []
    for ep in episodes:
        result.append({
            'id': ep['id'],
            'episode_number': ep['episode_number'],
            'title': ep['title'],
            'url': ep['url'],
            'duration': ep['duration'],
            'formatted_duration': progress_service.format_duration(ep['duration']) if ep['duration'] else '鏈煡',
            'thumbnail': ep['thumbnail'],
            'watch_progress': float(ep['watch_progress']) if ep['watch_progress'] else 0,
            'is_completed': bool(ep['is_completed']) if ep['is_completed'] else False,
            'last_watch_time': ep['last_watch_time'].isoformat() if ep.get('last_watch_time') else None
        })
    
    return jsonify({'success': True, 'episodes': result})

@video_bp.route('/<int:video_id>/tag', methods=['POST'])
@login_required
def add_tag(video_id):
    """娣诲姞瑙嗛鏍囩"""
    try:
        data = request.get_json()
        tag_name = data.get('tag_name', '').strip()
        
        if not tag_name:
            return jsonify({'success': False, 'message': '标签名称不能为空'}), 400
        
        if len(tag_name) > 20:
            return jsonify({'success': False, 'message': '标签名称不能超过 20 个字符'}), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 妫€鏌ヨ棰戞槸鍚﹀瓨鍦?
        cursor.execute("SELECT id FROM videos WHERE id = %s AND status = 'active'", 
                      (video_id,))
        if not cursor.fetchone():
            cursor.close()
            return jsonify({'success': False, 'message': '视频不存在'}), 404
        
        # 妫€鏌ユ爣绛炬槸鍚﹀凡瀛樺湪(鍚屼竴瑙嗛)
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
    """鍒犻櫎瑙嗛鏍囩"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 妫€鏌ヨ棰戞槸鍚﹀瓨鍦?
        cursor.execute("SELECT id FROM videos WHERE id = %s AND status = 'active'", 
                      (video_id,))
        if not cursor.fetchone():
            cursor.close()
            return jsonify({'success': False, 'message': '视频不存在'}), 404
        
        # 鍒犻櫎鍏宠仈(鍏佽浠讳綍鐧诲綍鐢ㄦ埛鍒犻櫎)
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
    """AI鍔╂墜 - 闂瓟鍔熻兘"""
    try:
        data = request.get_json() or {}
        question = data.get('question', '').strip()

        if not question:
            return jsonify({'success': False, 'message': '问题不能为空'}), 400

        video, context = _build_video_ai_context(video_id, current_user.id)
        if not video:
            return jsonify({'success': False, 'message': '视频不存在'}), 404

        answer = AIService().ask_question(question, context)
        return jsonify({'success': True, 'answer': answer})
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI鏈嶅姟閿欒: {str(e)}'}), 500


@video_bp.route('/<int:video_id>/ai/ask-stream', methods=['GET'])
@login_required
def ai_ask_question_stream(video_id):
    """AI assistant video Q&A stream."""
    question = request.args.get('question', '').strip()
    model_key = request.args.get('model')

    if not question:
        return jsonify({'success': False, 'message': '问题不能为空'}), 400

    video, context = _build_video_ai_context(video_id, current_user.id)
    if not video:
        return jsonify({'success': False, 'message': '视频不存在'}), 404

    ai_service = AIService(model_key=model_key)
    question_text = question
    stream_context = context

    def generate():
        try:
            full_answer = []
            yield f"data: {json.dumps({'status': 'started', 'done': False}, ensure_ascii=False)}\n\n"

            for chunk in ai_service.ask_question_stream(question_text, stream_context):
                if hasattr(chunk, 'choices') and chunk.choices:
                    delta = chunk.choices[0].delta
                    if hasattr(delta, 'content') and delta.content:
                        content = delta.content
                        full_answer.append(content)
                        yield f"data: {json.dumps({'content': content, 'done': False}, ensure_ascii=False)}\n\n"

            yield f"data: {json.dumps({'done': True, 'answer': ''.join(full_answer)}, ensure_ascii=False)}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': str(exc), 'done': True}, ensure_ascii=False)}\n\n"

    return Response(stream_with_context(generate()), mimetype='text/event-stream')


@video_bp.route('/<int:video_id>/ai/summary', methods=['POST'])
@login_required
def ai_generate_summary(video_id):
    """AI鍔╂墜 - 鐢熸垚瑙嗛鎽樿"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 鑾峰彇瑙嗛淇℃伅锛堝寮虹増锛?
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
        
        # 鑾峰彇鐢ㄦ埛绗旇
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
        
        # 鏋勫缓涓板瘜鐨勫唴瀹?
        content = f"銆愯棰戜俊鎭€慭n"
        content += f"鏍囬: {video['title']}\n"
        content += f"骞冲彴: {video['platform'] or '鏈煡'}\n"
        
        if video['tags']:
            content += f"鏍囩: {video['tags']}\n"
        
        if video['description']:
            content += f"\n銆愮畝浠嬨€慭n{video['description']}\n"
        
        # 娣诲姞绗旇鍐呭
        if notes:
            content += f"\n銆愬涔犵瑪璁般€慭n"
            for i, note in enumerate(notes, 1):
                content += f"\n{i}. {note['title']}\n"
                if note['content']:
                    content += f"{note['content'][:500]}\n"
        
        # 璋冪敤AI鏈嶅姟
        ai_service = AIService()
        summary = ai_service.summarize_text(content)
        
        return jsonify({
            'success': True,
            'summary': summary
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI鏈嶅姟閿欒: {str(e)}'}), 500


@video_bp.route('/<int:video_id>/ai/keywords', methods=['POST'])
@login_required
def ai_extract_keywords(video_id):
    """AI 助手 - 提取关键词"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        # 鑾峰彇瑙嗛淇℃伅锛堝寮虹増锛?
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
        
        # 鑾峰彇鐢ㄦ埛绗旇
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
        
        # 鏋勫缓鍐呭
        content = f"銆愯棰戜俊鎭€慭n"
        content += f"鏍囬: {video['title']}\n"
        content += f"骞冲彴: {video['platform'] or '鏈煡'}\n"
        
        if video['existing_tags']:
            content += f"宸叉湁鏍囩: {video['existing_tags']}\n"
        
        if video['description']:
            content += f"\n銆愮畝浠嬨€慭n{video['description'][:500]}\n"
        
        # 娣诲姞绗旇鏍囬
        if notes:
            content += f"\n銆愮瑪璁版爣棰樸€慭n"
            for note in notes:
                content += f"- {note['title']}\n"
        
        # 璋冪敤AI鏈嶅姟
        ai_service = AIService()
        keywords = ai_service.extract_keywords(content)
        
        return jsonify({
            'success': True,
            'keywords': keywords
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI鏈嶅姟閿欒: {str(e)}'}), 500


