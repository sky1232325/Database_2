"""
评论系统路由
支持评论、回复、点赞、删除、编辑等功能
"""
from flask import Blueprint, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from .utils import get_db
from datetime import datetime
import MySQLdb.cursors

comment_bp = Blueprint('comment', __name__, url_prefix='/comment')

@comment_bp.route('/add', methods=['POST'])
@login_required
def add():
    """
    添加评论或回复
    参数:
        - note_id: 笔记ID (必填)
        - content: 评论内容 (必填)
        - parent_id: 父评论ID (可选,用于回复)
    """
    try:
        note_id = request.form.get('note_id', type=int)
        content = request.form.get('content', '').strip()
        parent_id = request.form.get('parent_id', type=int)
        
        # 验证
        if not note_id:
            return jsonify({'success': False, 'message': '笔记ID不能为空'})
        
        if not content:
            return jsonify({'success': False, 'message': '评论内容不能为空'})
        
        if len(content) > 500:
            return jsonify({'success': False, 'message': '评论内容不能超过500字'})
        
        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)
        
        # 检查笔记是否存在且公开
        cursor.execute("SELECT id, is_public FROM notes WHERE id = %s", (note_id,))
        note = cursor.fetchone()
        
        if not note:
            cursor.close()
            return jsonify({'success': False, 'message': '笔记不存在'})
        
        if not note['is_public']:
            cursor.close()
            return jsonify({'success': False, 'message': '该笔记未公开,不能评论'})
        
        # 如果是回复,检查父评论是否存在
        if parent_id:
            cursor.execute("SELECT id FROM comments WHERE id = %s AND note_id = %s", 
                         (parent_id, note_id))
            if not cursor.fetchone():
                cursor.close()
                return jsonify({'success': False, 'message': '父评论不存在'})
        
        # 插入评论
        cursor.execute("""
            INSERT INTO comments (user_id, note_id, parent_id, content, created_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (current_user.id, note_id, parent_id, content, datetime.now()))
        
        comment_id = cursor.lastrowid
        db.commit()
        
        # 获取刚插入的评论信息
        cursor.execute("""
            SELECT c.*, u.username, u.nickname, u.avatar
            FROM comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.id = %s
        """, (comment_id,))
        
        new_comment = cursor.fetchone()
        cursor.close()
        
        return jsonify({
            'success': True,
            'message': '评论成功' if not parent_id else '回复成功',
            'comment': {
                'id': new_comment['id'],
                'content': new_comment['content'],
                'username': new_comment['username'],
                'nickname': new_comment['nickname'],
                'avatar': new_comment['avatar'],
                'created_at': new_comment['created_at'].strftime('%Y-%m-%d %H:%M:%S'),
                'like_count': new_comment['like_count']
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'评论失败: {str(e)}'})

@comment_bp.route('/<int:comment_id>/edit', methods=['POST'])
@login_required
def edit(comment_id):
    """
    编辑评论
    只有评论作者才能编辑
    """
    try:
        content = request.form.get('content', '').strip()
        
        if not content:
            return jsonify({'success': False, 'message': '评论内容不能为空'})
        
        if len(content) > 500:
            return jsonify({'success': False, 'message': '评论内容不能超过500字'})
        
        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)
        
        # 检查评论是否存在且属于当前用户
        cursor.execute(
            "SELECT id, user_id FROM comments WHERE id = %s",
            (comment_id,)
        )
        comment = cursor.fetchone()
        
        if not comment:
            cursor.close()
            return jsonify({'success': False, 'message': '评论不存在'})
        
        if comment['user_id'] != current_user.id:
            cursor.close()
            return jsonify({'success': False, 'message': '您没有权限编辑此评论'})
        
        # 更新评论
        cursor.execute(
            "UPDATE comments SET content = %s WHERE id = %s",
            (content, comment_id)
        )
        
        db.commit()
        cursor.close()
        
        return jsonify({'success': True, 'message': '评论编辑成功', 'content': content})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'编辑失败: {str(e)}'})

@comment_bp.route('/<int:comment_id>/delete', methods=['POST'])
@login_required
def delete(comment_id):
    """
    删除评论
    只有评论作者才能删除
    """
    try:
        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)
        
        # 检查评论是否存在且属于当前用户
        cursor.execute(
            "SELECT id, user_id FROM comments WHERE id = %s",
            (comment_id,)
        )
        comment = cursor.fetchone()
        
        if not comment:
            cursor.close()
            return jsonify({'success': False, 'message': '评论不存在'})
        
        if comment['user_id'] != current_user.id:
            cursor.close()
            return jsonify({'success': False, 'message': '您没有权限删除此评论'})
        
        # 删除评论(会级联删除子评论)
        cursor.execute("DELETE FROM comments WHERE id = %s", (comment_id,))
        
        db.commit()
        cursor.close()
        
        return jsonify({'success': True, 'message': '评论删除成功'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'})

@comment_bp.route('/<int:comment_id>/like', methods=['POST'])
@login_required
def like(comment_id):
    """
    点赞或取消点赞评论
    使用favorites表存储点赞记录,type设为'comment'
    """
    try:
        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)
        
        # 检查评论是否存在
        cursor.execute("SELECT id FROM comments WHERE id = %s", (comment_id,))
        if not cursor.fetchone():
            cursor.close()
            return jsonify({'success': False, 'message': '评论不存在'})
        
        # 检查是否已点赞(使用favorites表但检查comment_id)
        # 由于favorites表没有comment_id字段,我们需要创建一个新表或使用其他方式
        # 这里我们直接修改comments表的like_count(简化版)
        # 更完善的方式是创建 comment_likes 表
        
        # 简化实现:直接增加/减少like_count
        # 为了防止重复点赞,我们需要在客户端控制,或创建专门的comment_likes表
        
        # 检查是否已点赞
        cursor.execute("""
            SELECT id FROM comment_likes
            WHERE user_id = %s AND comment_id = %s
        """, (current_user.id, comment_id))
        
        existing = cursor.fetchone()
        
        if existing:
            # 取消点赞
            cursor.execute(
                "DELETE FROM comment_likes WHERE user_id = %s AND comment_id = %s",
                (current_user.id, comment_id)
            )
            cursor.execute(
                "UPDATE comments SET like_count = GREATEST(like_count - 1, 0) WHERE id = %s",
                (comment_id,)
            )
            liked = False
        else:
            # 添加点赞
            cursor.execute("""
                INSERT INTO comment_likes (user_id, comment_id)
                VALUES (%s, %s)
            """, (current_user.id, comment_id))
            cursor.execute(
                "UPDATE comments SET like_count = like_count + 1 WHERE id = %s",
                (comment_id,)
            )
            liked = True
        
        # 获取最新点赞数
        cursor.execute("SELECT like_count FROM comments WHERE id = %s", (comment_id,))
        result = cursor.fetchone()
        like_count = result['like_count']
        
        db.commit()
        cursor.close()
        
        return jsonify({
            'success': True,
            'liked': liked,
            'like_count': like_count,
            'message': '点赞成功' if liked else '取消点赞'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'操作失败: {str(e)}'})

@comment_bp.route('/list/<int:note_id>')
@login_required
def list_comments(note_id):
    """
    获取笔记的所有评论(树形结构)
    支持分页
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        offset = (page - 1) * per_page
        
        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)
        
        # 获取顶级评论(parent_id为NULL)
        cursor.execute("""
            SELECT c.*, u.username, u.nickname, u.avatar,
                   (SELECT COUNT(*) FROM comments WHERE parent_id = c.id) as reply_count
            FROM comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.note_id = %s AND c.parent_id IS NULL
            ORDER BY c.created_at DESC
            LIMIT %s OFFSET %s
        """, (note_id, per_page, offset))
        
        top_comments = cursor.fetchall()
        
        # 获取每个顶级评论的回复
        comments_with_replies = []
        for comment in top_comments:
            # 转换日期为字符串
            if comment.get('created_at'):
                comment['created_at'] = comment['created_at'].strftime('%Y-%m-%d %H:%M:%S') if hasattr(comment['created_at'], 'strftime') else str(comment['created_at'])
            
            # 获取该评论的所有回复
            cursor.execute("""
                SELECT c.*, u.username, u.nickname, u.avatar
                FROM comments c
                JOIN users u ON c.user_id = u.id
                WHERE c.parent_id = %s
                ORDER BY c.created_at ASC
            """, (comment['id'],))
            
            replies = cursor.fetchall()
            
            # 检查当前用户是否点赞了这条评论
            cursor.execute("""
                SELECT id FROM comment_likes
                WHERE user_id = %s AND comment_id = %s
            """, (current_user.id, comment['id']))
            
            comment['liked_by_user'] = cursor.fetchone() is not None
            comment['replies'] = []
            
            for reply in replies:
                # 转换回复的日期
                if reply.get('created_at'):
                    reply['created_at'] = reply['created_at'].strftime('%Y-%m-%d %H:%M:%S') if hasattr(reply['created_at'], 'strftime') else str(reply['created_at'])
                
                cursor.execute("""
                    SELECT id FROM comment_likes
                    WHERE user_id = %s AND comment_id = %s
                """, (current_user.id, reply['id']))
                reply['liked_by_user'] = cursor.fetchone() is not None
                comment['replies'].append(reply)
            
            comments_with_replies.append(comment)
        
        # 获取评论总数
        cursor.execute(
            "SELECT COUNT(*) as total FROM comments WHERE note_id = %s AND parent_id IS NULL",
            (note_id,)
        )
        total = cursor.fetchone()['total']
        
        cursor.close()
        
        return jsonify({
            'success': True,
            'comments': comments_with_replies,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'has_more': page * per_page < total
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'获取评论失败: {str(e)}'})
