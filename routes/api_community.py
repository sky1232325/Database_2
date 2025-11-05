"""
社区API路由 - 为移动端提供社区功能的JSON接口
"""
from flask import Blueprint, request, jsonify, g, current_app
from .utils import get_db, token_required
from services.favorite_service import toggle_note_favorite

api_community_bp = Blueprint('api_community', __name__)

@api_community_bp.route('/notes', methods=['GET'])
@token_required
def api_get_community_notes():
    """
    获取社区公开笔记列表
    查询参数: page, page_size
    响应: {"success": true, "data": {"notes": [...], "total": 100, "page": 1}}
    """
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        db = get_db()
        cursor = db.cursor()
        
        # 获取公开笔记
        offset = (page - 1) * page_size
        cursor.execute("""
            SELECT n.*, u.username, u.nickname,
                   COALESCE(n.view_count, 0) as view_count,
                   COALESCE(n.like_count, 0) as like_count,
                   (SELECT COUNT(*) FROM comments WHERE note_id = n.id) as comment_count
            FROM notes n
            JOIN users u ON n.user_id = u.id
            WHERE n.is_public = TRUE
            ORDER BY n.created_at DESC
            LIMIT %s OFFSET %s
        """, (page_size, offset))
        
        notes = cursor.fetchall()
        
        # 获取总数
        cursor.execute("SELECT COUNT(*) as total FROM notes WHERE is_public = TRUE")
        total = cursor.fetchone()['total']
        
        cursor.close()
        
        # 转换日期格式
        for note in notes:
            if note.get('created_at'):
                note['created_at'] = note['created_at'].isoformat()
            if note.get('updated_at'):
                note['updated_at'] = note['updated_at'].isoformat()
        
        return jsonify({
            'success': True,
            'data': {
                'notes': notes,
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
            'message': f'获取社区笔记失败: {str(e)}'
        }), 500

@api_community_bp.route('/notes/<int:note_id>', methods=['GET'])
@token_required
def api_get_community_note_detail(note_id):
    """
    获取社区笔记详情
    响应: {"success": true, "data": {"note": {...}, "comments": [...]}}
    """
    try:
        user = g.current_user
        
        db = get_db()
        cursor = db.cursor()
        
        # 获取笔记
        cursor.execute("""
            SELECT n.*, u.username, u.nickname, u.avatar,
                   (SELECT COUNT(*) FROM favorites WHERE note_id = n.id AND type = 'note') as favorite_count,
                   (SELECT COUNT(*) FROM comments WHERE note_id = n.id) as comment_count
            FROM notes n
            JOIN users u ON n.user_id = u.id
            WHERE n.id = %s AND n.is_public = TRUE
        """, (note_id,))
        
        note = cursor.fetchone()
        
        if not note:
            cursor.close()
            return jsonify({
                'success': False,
                'message': '笔记不存在或未公开'
            }), 404
        
        # 获取评论
        cursor.execute("""
            SELECT c.*, u.username, u.nickname, u.avatar
            FROM comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.note_id = %s AND c.parent_id IS NULL
            ORDER BY c.created_at DESC
        """, (note_id,))
        
        comments = cursor.fetchall()
        
        # 检查是否已点赞
        cursor.execute("""
            SELECT id FROM favorites
            WHERE user_id = %s AND note_id = %s AND type = 'note'
        """, (user['id'], note_id))
        
        is_liked = cursor.fetchone() is not None
        
        # 增加浏览次数
        cursor.execute("UPDATE notes SET view_count = view_count + 1 WHERE id = %s", (note_id,))
        db.commit()
        
        cursor.close()
        
        # 转换日期格式
        if note.get('created_at'):
            note['created_at'] = note['created_at'].isoformat()
        if note.get('updated_at'):
            note['updated_at'] = note['updated_at'].isoformat()
        
        for comment in comments:
            if comment.get('created_at'):
                comment['created_at'] = comment['created_at'].isoformat()
        
        return jsonify({
            'success': True,
            'data': {
                'note': note,
                'comments': comments,
                'is_liked': is_liked
            },
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取笔记详情失败: {str(e)}'
        }), 500

@api_community_bp.route('/notes/<int:note_id>/comment', methods=['POST'])
@token_required
def api_add_comment(note_id):
    """
    添加评论
    请求体: {"content": "评论内容", "parent_id": 1}
    响应: {"success": true, "data": {"comment_id": 1}}
    """
    try:
        user = g.current_user
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '请求体不能为空'
            }), 400
        
        content = data.get('content', '').strip()
        parent_id = data.get('parent_id')
        
        if not content:
            return jsonify({
                'success': False,
                'message': '评论内容不能为空'
            }), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 检查笔记是否存在
        cursor.execute("SELECT id FROM notes WHERE id = %s AND is_public = TRUE", (note_id,))
        if not cursor.fetchone():
            cursor.close()
            return jsonify({
                'success': False,
                'message': '笔记不存在或未公开'
            }), 404
        
        # 添加评论
        cursor.execute("""
            INSERT INTO comments (user_id, note_id, parent_id, content, created_at)
            VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
        """, (user['id'], note_id, parent_id, content))
        
        db.commit()
        comment_id = cursor.lastrowid
        cursor.close()
        
        return jsonify({
            'success': True,
            'data': {
                'comment_id': comment_id
            },
            'message': '评论添加成功'
        }), 201
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'添加评论失败: {str(e)}'
        }), 500

@api_community_bp.route('/notes/<int:note_id>/like', methods=['POST'])
@token_required
def api_like_note(note_id):
    """
    点赞/取消点赞笔记
    响应: {"success": true, "data": {"liked": true, "like_count": 10}}
    """
    try:
        user = g.current_user
        
        db = get_db()
        try:
            liked, like_count = toggle_note_favorite(db, user['id'], note_id)
            return jsonify({
                'success': True,
                'data': {
                    'liked': liked,
                    'like_count': like_count
                },
                'message': '操作成功'
            }), 200
        except ValueError as e:
            return jsonify({'success': False, 'message': str(e)}), 404
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'点赞操作失败: {str(e)}'
        }), 500

@api_community_bp.route('/search', methods=['GET'])
@token_required
def api_search_community():
    """
    搜索社区笔记
    查询参数: q (关键词), page, page_size
    响应: {"success": true, "data": {"notes": [...], "total": 10}}
    """
    try:
        keyword = request.args.get('q', '').strip()
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        if not keyword:
            return jsonify({
                'success': False,
                'message': '请输入搜索关键词'
            }), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 搜索公开笔记
        offset = (page - 1) * page_size
        search_pattern = f'%{keyword}%'
        cursor.execute("""
            SELECT n.*, u.username, u.nickname, u.avatar,
                   COALESCE(n.view_count, 0) as view_count,
                   COALESCE(n.like_count, 0) as like_count
            FROM notes n
            JOIN users u ON n.user_id = u.id
            WHERE n.is_public = TRUE 
            AND (n.title LIKE %s OR n.content LIKE %s OR n.keywords LIKE %s)
            ORDER BY n.created_at DESC
            LIMIT %s OFFSET %s
        """, (search_pattern, search_pattern, search_pattern, page_size, offset))
        
        notes = cursor.fetchall()
        
        # 获取总数
        cursor.execute("""
            SELECT COUNT(*) as total
            FROM notes
            WHERE is_public = TRUE 
            AND (title LIKE %s OR content LIKE %s OR keywords LIKE %s)
        """, (search_pattern, search_pattern, search_pattern))
        
        total = cursor.fetchone()['total']
        
        cursor.close()
        
        # 转换日期格式
        for note in notes:
            if note.get('created_at'):
                note['created_at'] = note['created_at'].isoformat()
            if note.get('updated_at'):
                note['updated_at'] = note['updated_at'].isoformat()
        
        return jsonify({
            'success': True,
            'data': {
                'notes': notes,
                'total': total,
                'page': page,
                'page_size': page_size,
                'keyword': keyword
            },
            'message': '搜索成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'搜索失败: {str(e)}'
        }), 500
