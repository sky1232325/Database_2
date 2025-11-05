"""
API统计路由 - 为移动端提供JSON格式的统计接口
"""
from flask import Blueprint, request, jsonify, g, current_app
from .utils import get_db, token_required
from datetime import datetime, timedelta

api_stats_bp = Blueprint('api_stats', __name__)

@api_stats_bp.route('/overview', methods=['GET'])
@token_required
def api_stats_overview():
    """
    获取学习统计概览
    包括: 学习天数、完成视频数、笔记数量、继续学习的课程
    """
    try:
        user = g.current_user
        db = get_db()
        cursor = db.cursor()
        
        # 1. 统计视频数量
        cursor.execute("""
            SELECT COUNT(*) as count 
            FROM videos 
            WHERE user_id = %s AND status = 'active'
        """, (user['id'],))
        video_count = cursor.fetchone()['count']
        
        # 2. 统计笔记数量
        cursor.execute("""
            SELECT COUNT(*) as count 
            FROM notes 
            WHERE user_id = %s
        """, (user['id'],))
        note_count = cursor.fetchone()['count']
        
        # 3. 统计学习天数 (有学习记录的天数)
        cursor.execute("""
            SELECT COUNT(DISTINCT DATE(created_at)) as count
            FROM video_progress
            WHERE user_id = %s
        """, (user['id'],))
        study_days = cursor.fetchone()['count']
        
        # 4. 获取继续学习的课程 (最近观看的3个未完成课程)
        cursor.execute("""
            SELECT v.*, vp.episode_id, vp.current_position, vp.updated_at as last_watched
            FROM videos v
            INNER JOIN video_progress vp ON v.id = vp.video_id
            WHERE v.user_id = %s 
            AND v.status = 'active'
            AND vp.is_completed = FALSE
            ORDER BY vp.updated_at DESC
            LIMIT 3
        """, (user['id'],))
        
        continue_learning = []
        for video in cursor.fetchall():
            continue_learning.append({
                'id': video['id'],
                'title': video['title'],
                'cover_url': video.get('cover_url', ''),
                'current_episode': video.get('episode_id', 1),
                'last_position': video['current_position'],
                'last_watched': video['last_watched'].isoformat() if video.get('last_watched') else None
            })
        
        # 5. 获取推荐课程 (最新添加的5个课程)
        cursor.execute("""
            SELECT * FROM videos 
            WHERE user_id = %s AND status = 'active'
            ORDER BY created_at DESC
            LIMIT 5
        """, (user['id'],))
        
        recommended_videos = []
        for video in cursor.fetchall():
            recommended_videos.append({
                'id': video['id'],
                'title': video['title'],
                'description': video.get('description', ''),
                'cover_url': video.get('cover_url', ''),
                'author': video.get('author', ''),
                'platform': video.get('platform', ''),
                'created_at': video['created_at'].isoformat() if video.get('created_at') else None
            })
        
        cursor.close()
        
        return jsonify({
            'success': True,
            'data': {
                'stats': {
                    'study_days': study_days,
                    'video_count': video_count,
                    'note_count': note_count
                },
                'continue_learning': continue_learning,
                'recommended_videos': recommended_videos
            },
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取统计数据失败: {str(e)}'
        }), 500

@api_stats_bp.route('/learning-trend', methods=['GET'])
@token_required
def api_learning_trend():
    """
    获取学习趋势 (最近30天)
    """
    try:
        user = g.current_user
        db = get_db()
        cursor = db.cursor()
        
        # 获取最近30天的学习数据
        cursor.execute("""
            SELECT 
                DATE(updated_at) as date,
                COUNT(*) as study_count
            FROM video_progress
            WHERE user_id = %s 
            AND updated_at >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            GROUP BY DATE(updated_at)
            ORDER BY date
        """, (user['id'],))
        
        trend_data = []
        for row in cursor.fetchall():
            trend_data.append({
                'date': row['date'].isoformat() if row.get('date') else None,
                'count': row['study_count']
            })
        
        cursor.close()
        
        return jsonify({
            'success': True,
            'data': trend_data,
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取学习趋势失败: {str(e)}'
        }), 500
