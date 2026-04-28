"""
学习社区路由
"""
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from .utils import get_db
from services.favorite_service import toggle_note_favorite
import MySQLdb.cursors
import markdown
import bleach

community_bp = Blueprint('community', __name__)

@community_bp.route('/')
@login_required
def index():
    """社区主页"""
    page = request.args.get('page', 1, type=int)
    per_page = 12
    
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
    # 获取公开笔记
    offset = (page - 1) * per_page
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
    """, (per_page, offset))
    
    shared_notes = cursor.fetchall()
    
    # 获取总数
    cursor.execute("SELECT COUNT(*) as total FROM notes WHERE is_public = TRUE")
    total = cursor.fetchone()['total']
    
    cursor.close()
    
    # 简单分页对象
    pagination = None
    if total > per_page:
        pagination = {
            'page': page,
            'per_page': per_page,
            'total': total,
            'has_prev': page > 1,
            'has_next': page * per_page < total,
            'prev_num': page - 1 if page > 1 else None,
            'next_num': page + 1 if page * per_page < total else None
        }
    
    return render_template('community/index.html',
                         shared_notes=shared_notes,
                         pagination=pagination)

@community_bp.route('/note/<int:note_id>')
@login_required
def note_detail(note_id):
    """笔记详情(社区版)"""
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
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
        flash('笔记不存在或未公开', 'danger')
        cursor.close()
        return redirect(url_for('community.index'))
    
    # 获取评论
    cursor.execute("""
        SELECT c.*, u.username, u.nickname, u.avatar
        FROM comments c
        JOIN users u ON c.user_id = u.id
        WHERE c.note_id = %s AND c.parent_id IS NULL
        ORDER BY c.created_at DESC
    """, (note_id,))
    
    comments = cursor.fetchall()
    
    # 检查是否已收藏
    cursor.execute("""
        SELECT id FROM favorites
        WHERE user_id = %s AND note_id = %s AND type = 'note'
    """, (current_user.id, note_id))
    
    is_favorited = cursor.fetchone() is not None
    
    # 增加浏览次数
    cursor.execute("UPDATE notes SET view_count = view_count + 1 WHERE id = %s", (note_id,))
    db.commit()
    
    cursor.close()
    content = markdown.markdown(
        note.get('content') or '',
        extensions=['fenced_code', 'tables', 'nl2br']
    )
    content = bleach.clean(
        content,
        tags=['p', 'br', 'strong', 'em', 'u', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
              'ul', 'ol', 'li', 'code', 'pre', 'blockquote', 'a', 'table', 'thead',
              'tbody', 'tr', 'th', 'td'],
        attributes={'a': ['href', 'title'], 'code': ['class']}
    )
    
    return render_template('community/note_detail.html',
                         note=note,
                         comments=comments,
                         content=content,
                         is_favorited=is_favorited)

@community_bp.route('/note/<int:note_id>/comment', methods=['POST'])
@login_required
def add_comment(note_id):
    """添加评论"""
    content = request.form.get('content', '').strip()
    parent_id = request.form.get('parent_id', type=int)
    
    if not content:
        return jsonify({'success': False, 'message': '评论内容不能为空'})
    
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
    # 检查笔记是否存在
    cursor.execute("SELECT id FROM notes WHERE id = %s AND is_public = TRUE", (note_id,))
    if not cursor.fetchone():
        cursor.close()
        return jsonify({'success': False, 'message': '笔记不存在'})
    
    # 添加评论
    cursor.execute("""
        INSERT INTO comments (user_id, note_id, parent_id, content)
        VALUES (%s, %s, %s, %s)
    """, (current_user.id, note_id, parent_id, content))
    
    db.commit()
    cursor.close()
    
    return jsonify({'success': True, 'message': '评论添加成功'})

@community_bp.route('/note/<int:note_id>/like', methods=['POST'])
@login_required
def like_note(note_id):
    """点赞笔记"""
    db = get_db()
    try:
        liked, like_count = toggle_note_favorite(db, current_user.id, note_id)
        return jsonify({'success': True, 'liked': liked, 'like_count': like_count})
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)})

@community_bp.route('/search')
@login_required
def search():
    """搜索社区内容"""
    keyword = request.args.get('q', '').strip()
    
    if not keyword:
        return redirect(url_for('community.index'))
    
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
    # 搜索公开笔记
    cursor.execute("""
        SELECT n.*, u.username, u.nickname, u.avatar
        FROM notes n
        JOIN users u ON n.user_id = u.id
        WHERE n.is_public = TRUE 
        AND (n.title LIKE %s OR n.content LIKE %s OR n.keywords LIKE %s)
        ORDER BY n.created_at DESC
        LIMIT 50
    """, (f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'))
    
    notes = cursor.fetchall()
    cursor.close()
    
    return render_template('community/search.html', notes=notes, keyword=keyword)
