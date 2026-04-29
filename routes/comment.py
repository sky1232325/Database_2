"""
评论系统路由
支持评论、回复、点赞、删除、编辑等功能
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from .utils import get_db
from datetime import datetime
import MySQLdb.cursors

comment_bp = Blueprint('comment', __name__, url_prefix='/comment')


def _is_authenticated_user():
    auth_attr = getattr(current_user, 'is_authenticated', False)
    return bool(auth_attr() if callable(auth_attr) else auth_attr)


COMMENT_TARGETS = {
    'note': {
        'column': 'note_id',
        'label': '笔记',
        'public_query': "SELECT id FROM notes WHERE id = %s AND is_public = TRUE",
    },
    'video': {
        'column': 'video_id',
        'label': '课程',
        'public_query': "SELECT id FROM videos WHERE id = %s AND is_public = TRUE AND status = 'active'",
    },
}


def _get_target_type_and_id():
    target_type = (request.form.get('target_type') or request.args.get('target_type') or '').strip().lower()
    target_id = request.form.get('target_id', type=int) or request.args.get('target_id', type=int)

    if not target_type:
        legacy_note_id = request.form.get('note_id', type=int) or request.args.get('note_id', type=int)
        legacy_video_id = request.form.get('video_id', type=int) or request.args.get('video_id', type=int)
        if legacy_note_id:
            return 'note', legacy_note_id
        if legacy_video_id:
            return 'video', legacy_video_id
    return target_type, target_id


def _get_target_config(target_type):
    return COMMENT_TARGETS.get(target_type)


def _validate_public_target(cursor, target_type, target_id):
    config = _get_target_config(target_type)
    if not config:
        return False, '不支持的评论目标'
    if not target_id:
        return False, f'{config["label"]}ID不能为空'

    cursor.execute(config['public_query'], (target_id,))
    if not cursor.fetchone():
        return False, f'{config["label"]}不存在或未公开'
    return True, ''


def _serialize_comment_timestamps(comment):
    if comment.get('created_at') and hasattr(comment['created_at'], 'strftime'):
        comment['created_at'] = comment['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    elif comment.get('created_at') is not None:
        comment['created_at'] = str(comment['created_at'])

    if comment.get('updated_at') and hasattr(comment['updated_at'], 'strftime'):
        comment['updated_at'] = comment['updated_at'].strftime('%Y-%m-%d %H:%M:%S')
    elif comment.get('updated_at') is not None:
        comment['updated_at'] = str(comment['updated_at'])
    return comment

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
        target_type, target_id = _get_target_type_and_id()
        content = request.form.get('content', '').strip()
        parent_id = request.form.get('parent_id', type=int)

        if not content:
            return jsonify({'success': False, 'message': '评论内容不能为空'})

        if len(content) > 500:
            return jsonify({'success': False, 'message': '评论内容不能超过500字'})

        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)

        valid, message = _validate_public_target(cursor, target_type, target_id)
        if not valid:
            cursor.close()
            return jsonify({'success': False, 'message': message})

        config = _get_target_config(target_type)
        target_column = config['column']

        if parent_id:
            cursor.execute(
                f"SELECT id FROM comments WHERE id = %s AND {target_column} = %s",
                (parent_id, target_id)
            )
            if not cursor.fetchone():
                cursor.close()
                return jsonify({'success': False, 'message': '父评论不存在'})

        note_id = target_id if target_type == 'note' else None
        video_id = target_id if target_type == 'video' else None
        cursor.execute("""
            INSERT INTO comments (user_id, note_id, video_id, parent_id, content, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (current_user.id, note_id, video_id, parent_id, content, datetime.now()))

        comment_id = cursor.lastrowid
        db.commit()

        cursor.execute("""
            SELECT c.*, u.username, u.nickname, u.avatar
            FROM comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.id = %s
        """, (comment_id,))
        
        new_comment = cursor.fetchone()
        cursor.close()
        new_comment = _serialize_comment_timestamps(new_comment)

        return jsonify({
            'success': True,
            'message': '评论成功' if not parent_id else '回复成功',
            'comment': {
                'id': new_comment['id'],
                'content': new_comment['content'],
                'username': new_comment['username'],
                'nickname': new_comment['nickname'],
                'avatar': new_comment['avatar'],
                'created_at': new_comment['created_at'],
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

def _list_comments_by_target(target_type, target_id):
    """
    获取目标的所有评论(树形结构)
    支持分页
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        offset = (page - 1) * per_page

        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)

        valid, message = _validate_public_target(cursor, target_type, target_id)
        if not valid:
            cursor.close()
            return jsonify({'success': False, 'message': message})

        is_authenticated = _is_authenticated_user()
        current_user_id = current_user.id if is_authenticated else None
        config = _get_target_config(target_type)
        target_column = config['column']

        cursor.execute("""
            SELECT c.*, u.username, u.nickname, u.avatar,
                   (SELECT COUNT(*) FROM comments WHERE parent_id = c.id) as reply_count
            FROM comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.{target_column} = %s AND c.parent_id IS NULL
            ORDER BY c.created_at DESC
            LIMIT %s OFFSET %s
        """.format(target_column=target_column), (target_id, per_page, offset))

        top_comments = cursor.fetchall()

        comments_with_replies = []
        for comment in top_comments:
            _serialize_comment_timestamps(comment)
            cursor.execute("""
                SELECT c.*, u.username, u.nickname, u.avatar
                FROM comments c
                JOIN users u ON c.user_id = u.id
                WHERE c.parent_id = %s
                ORDER BY c.created_at ASC
            """, (comment['id'],))
            
            replies = cursor.fetchall()
            
            comment['liked_by_user'] = False
            if is_authenticated:
                cursor.execute("""
                    SELECT id FROM comment_likes
                    WHERE user_id = %s AND comment_id = %s
                """, (current_user_id, comment['id']))
                comment['liked_by_user'] = cursor.fetchone() is not None
            comment['replies'] = []

            for reply in replies:
                _serialize_comment_timestamps(reply)
                reply['liked_by_user'] = False
                if is_authenticated:
                    cursor.execute("""
                        SELECT id FROM comment_likes
                        WHERE user_id = %s AND comment_id = %s
                    """, (current_user_id, reply['id']))
                    reply['liked_by_user'] = cursor.fetchone() is not None
                comment['replies'].append(reply)

            comments_with_replies.append(comment)

        cursor.execute(
            f"SELECT COUNT(*) as total FROM comments WHERE {target_column} = %s AND parent_id IS NULL",
            (target_id,)
        )
        total = cursor.fetchone()['total']

        cursor.execute(
            f"SELECT COUNT(*) as total_comments FROM comments WHERE {target_column} = %s",
            (target_id,)
        )
        total_comments = cursor.fetchone()['total_comments']

        cursor.close()

        return jsonify({
            'success': True,
            'comments': comments_with_replies,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'total_comments': total_comments,
                'target_type': target_type,
                'target_id': target_id,
                'has_more': page * per_page < total
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'message': f'获取评论失败: {str(e)}'})


@comment_bp.route('/list/<int:note_id>')
def list_comments(note_id):
    return _list_comments_by_target('note', note_id)


@comment_bp.route('/list/<target_type>/<int:target_id>')
def list_comments_by_type(target_type, target_id):
    return _list_comments_by_target(target_type.strip().lower(), target_id)
