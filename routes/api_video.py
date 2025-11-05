"""
API视频路由 - 为移动端提供JSON格式的视频接口
"""
from flask import Blueprint, request, jsonify, g, current_app
from .utils import get_db, token_required, is_admin

api_video_bp = Blueprint('api_video', __name__)

@api_video_bp.route('/list', methods=['GET'])
@token_required
def api_video_list():
    """
    获取视频列表
    查询参数: 
        - page: 页码 (默认1)
        - page_size: 每页数量 (默认20)
        - platform: 平台筛选 (可选)
        - search: 搜索关键词 (可选)
    """
    try:
        user = g.current_user
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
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
            params = [user['id']]
        
        if platform:
            query += " AND platform = %s"
            params.append(platform)
        
        if search:
            query += " AND (title LIKE %s OR description LIKE %s)"
            search_term = f"%{search}%"
            params.extend([search_term, search_term])
        
        query += " ORDER BY created_at DESC"
        
        # 添加分页
        offset = (page - 1) * page_size
        query += f" LIMIT {page_size} OFFSET {offset}"
        
        cursor.execute(query, params)
        videos = cursor.fetchall()
        
        # 获取总数
        if is_admin():
            count_query = "SELECT COUNT(*) as total FROM videos WHERE status = 'active'"
            count_params = []
        else:
            count_query = "SELECT COUNT(*) as total FROM videos WHERE user_id = %s AND status = 'active'"
            count_params = [user['id']]
        
        if platform:
            count_query += " AND platform = %s"
            count_params.append(platform)
        
        if search:
            count_query += " AND (title LIKE %s OR description LIKE %s)"
            count_params.extend([search_term, search_term])
        
        cursor.execute(count_query, count_params)
        total = cursor.fetchone()['total']
        
        cursor.close()
        
        # 格式化视频数据
        video_list = []
        for video in videos:
            video_list.append({
                'id': video['id'],
                'title': video['title'],
                'description': video.get('description', ''),
                'cover_url': video.get('cover_url', ''),
                'platform': video.get('platform', ''),
                'platform_video_id': video.get('platform_video_id', ''),
                'duration': video.get('duration', 0),
                'author': video.get('author', ''),
                'status': video.get('status', 'active'),
                'created_at': video['created_at'].isoformat() if video.get('created_at') else None
            })
        
        return jsonify({
            'success': True,
            'data': {
                'videos': video_list,
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size
            },
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取视频列表失败: {str(e)}'
        }), 500

@api_video_bp.route('/<int:video_id>', methods=['GET'])
@token_required
def api_video_detail(video_id):
    """
    获取视频详情
    """
    try:
        user = g.current_user
        db = get_db()
        cursor = db.cursor()
        
        # 获取视频信息（admin可查看任意视频）
        if is_admin():
            cursor.execute("""
                SELECT * FROM videos 
                WHERE id = %s AND status = 'active'
            """, (video_id,))
        else:
            cursor.execute("""
                SELECT * FROM videos 
                WHERE id = %s AND user_id = %s AND status = 'active'
            """, (video_id, user['id']))
        
        video = cursor.fetchone()
        
        if not video:
            cursor.close()
            return jsonify({
                'success': False,
                'message': '视频不存在'
            }), 404
        
        # 获取剧集列表
        cursor.execute("""
            SELECT * FROM video_episodes 
            WHERE video_id = %s 
            ORDER BY episode_number
        """, (video_id,))
        
        episodes = cursor.fetchall()
        
        # 获取观看进度
        cursor.execute("""
            SELECT * FROM video_progress 
            WHERE video_id = %s AND user_id = %s
        """, (video_id, user['id']))
        
        progress = cursor.fetchone()
        
        cursor.close()
        
        # 格式化剧集数据
        episode_list = []
        for ep in episodes:
            episode_list.append({
                'id': ep['id'],
                'episode_number': ep['episode_number'],
                'title': ep.get('title', f"第{ep['episode_number']}集"),
                'duration': ep.get('duration', 0),
                'video_url': ep.get('video_url', ''),
                'created_at': ep['created_at'].isoformat() if ep.get('created_at') else None
            })
        
        # 格式化视频详情
        video_detail = {
            'id': video['id'],
            'title': video['title'],
            'description': video.get('description', ''),
            'cover_url': video.get('cover_url', ''),
            'platform': video.get('platform', ''),
            'platform_video_id': video.get('platform_video_id', ''),
            'duration': video.get('duration', 0),
            'author': video.get('author', ''),
            'status': video.get('status', 'active'),
            'episodes': episode_list,
            'progress': {
                'current_episode': progress.get('episode_id', 1) if progress else 1,
                'last_position': progress.get('current_position', 0) if progress else 0,
                'total_watched': progress.get('watch_count', 0) if progress else 0,
                'completed': bool(progress.get('is_completed', 0)) if progress else False
            } if progress else None,
            'created_at': video['created_at'].isoformat() if video.get('created_at') else None
        }
        
        return jsonify({
            'success': True,
            'data': video_detail,
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取视频详情失败: {str(e)}'
        }), 500

@api_video_bp.route('/<int:video_id>/progress', methods=['POST'])
@token_required
def api_save_progress(video_id):
    """
    保存观看进度
    请求体: {
        "episode": 1,
        "position": 120,
        "duration": 600
    }
    """
    try:
        user = g.current_user
        data = request.get_json()
        
        episode = data.get('episode', 1)
        position = data.get('position', 0)
        duration = data.get('duration', 0)
        
        db = get_db()
        cursor = db.cursor()
        
        # 检查视频是否存在
        cursor.execute("""
            SELECT id FROM videos 
            WHERE id = %s AND user_id = %s AND status = 'active'
        """, (video_id, user['id']))
        
        if not cursor.fetchone():
            cursor.close()
            return jsonify({
                'success': False,
                'message': '视频不存在'
            }), 404
        
        # 计算是否完成 (观看超过90%)
        completed = False
        if duration > 0:
            completed = (position / duration) >= 0.9
        
        # 更新或插入进度
        cursor.execute("""
            INSERT INTO video_progress 
            (user_id, video_id, episode_id, current_position, watch_count, is_completed, total_duration, updated_at)
            VALUES (%s, %s, %s, %s, 1, %s, %s, CURRENT_TIMESTAMP)
            ON DUPLICATE KEY UPDATE
            episode_id = %s,
            current_position = %s,
            watch_count = watch_count + 1,
            is_completed = %s,
            total_duration = %s,
            updated_at = CURRENT_TIMESTAMP
        """, (user['id'], video_id, episode, position, completed, duration,
              episode, position, completed, duration))
        
        db.commit()
        cursor.close()
        
        return jsonify({
            'success': True,
            'message': '保存成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'保存进度失败: {str(e)}'
        }), 500
