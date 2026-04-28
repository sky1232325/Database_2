"""
笔记管理路由
"""
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from services.ai_service import AIService
from .utils import get_db
from services.tag_service import TagService
import markdown
import bleach
import MySQLdb.cursors

note_bp = Blueprint('note', __name__)

@note_bp.route('/')
@login_required
def index():
    """笔记列表"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)  # 使用字典游标
    
    query = "SELECT * FROM notes WHERE user_id = %s"
    params = [current_user.id]
    
    if search:
        query += " AND (title LIKE %s OR content LIKE %s)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term])
    
    query += " ORDER BY updated_at DESC"
    
    cursor.execute(query, params)
    notes = cursor.fetchall()
    cursor.close()
    
    return render_template('note/list.html', notes=notes, search=search)

@note_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """创建笔记(新版)"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        keywords = request.form.get('keywords', '').strip()
        video_id = request.form.get('video_id', type=int)
        is_public_raw = request.form.get('is_public')
        is_public = 1 if is_public_raw in ('on', 'y', 'yes', 'true', '1') else 0
        action = request.form.get('action', 'save')
        
        if not title or not content:
            flash('标题和内容不能为空', 'danger')
            return redirect(url_for('note.add'))
        
        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)
        
        # AI增强功能
        summary = None
        
        if action == 'ai_enhance':
            ai_service = AIService()
            try:
                summary = ai_service.summarize_text(content)
                if not keywords:
                    keywords = ai_service.extract_keywords(content)
            except Exception as e:
                flash(f'AI处理失败: {str(e)}', 'warning')
        
        # 保存笔记
        cursor.execute("""
            INSERT INTO notes (user_id, video_id, title, content, summary, keywords, is_public)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (current_user.id, video_id, title, content, summary, keywords, is_public))
        
        note_id = cursor.lastrowid
        db.commit()
        cursor.close()
        
        flash('笔记创建成功!', 'success')
        return redirect(url_for('note.detail', id=note_id))
    
    # GET请求 - 显示创建表单
    video_id = request.args.get('video_id', type=int)
    
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
    # 获取用户的所有视频供选择
    cursor.execute("""
        SELECT id, title, platform FROM videos 
        WHERE user_id = %s AND status = 'active'
        ORDER BY created_at DESC
    """, (current_user.id,))
    videos = cursor.fetchall()
    
    cursor.close()
    
    from flask_wtf import FlaskForm
    from wtforms import StringField, TextAreaField, BooleanField
    from wtforms.validators import DataRequired
    
    class NoteForm(FlaskForm):
        title = StringField('标题', validators=[DataRequired()])
        content = TextAreaField('内容', validators=[DataRequired()])
        keywords = StringField('关键词')
        is_public = BooleanField('公开笔记')
    
    form = NoteForm()
    
    return render_template('note/add.html', form=form, videos=videos, video_id=video_id)

@note_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """创建笔记"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        video_id = request.form.get('video_id', type=int)
        is_public_raw = request.form.get('is_public')
        is_public = 1 if is_public_raw in ('on', 'y', 'yes', 'true', '1') else 0
        tags = request.form.get('tags', '').strip()
        use_ai = request.form.get('use_ai') == 'on'
        
        if not title or not content:
            flash('标题和内容不能为空', 'danger')
            return render_template('note/create.html')
        
        db = get_db()
        cursor = db.cursor(MySQLdb.cursors.DictCursor)
        
        # AI增强功能
        summary = None
        keywords = None
        
        if use_ai:
            ai_service = AIService()
            try:
                summary = ai_service.summarize_text(content)
                keywords = ai_service.extract_keywords(content)
            except Exception as e:
                flash(f'AI处理失败: {str(e)}', 'warning')
        
        # 保存笔记
        cursor.execute("""
            INSERT INTO notes (user_id, video_id, title, content, summary, keywords, is_public)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (current_user.id, video_id, title, content, summary, keywords, is_public))
        
        note_id = cursor.lastrowid
        
        # 处理标签（改用 TagService）
        if tags:
            tag_service = TagService(db)
            tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
            for tag_name in tag_list:
                tag_id = tag_service.get_or_create(tag_name, user_id=current_user.id)
                tag_service.attach_to_note(note_id, tag_id)
        
        db.commit()
        cursor.close()
        
        flash('笔记创建成功!', 'success')
        return redirect(url_for('note.detail', id=note_id))
    
    # GET请求 - 显示创建表单
    video_id = request.args.get('video_id', type=int)
    
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
    video = None
    if video_id:
        cursor.execute("SELECT * FROM videos WHERE id = %s", (video_id,))
        video = cursor.fetchone()
    
    # 获取所有视频列表(用于下拉选择)
    cursor.execute("""
        SELECT id, title, platform 
        FROM videos 
        WHERE user_id = %s AND status = 'active'
        ORDER BY created_at DESC
    """, (current_user.id,))
    videos = cursor.fetchall()
    
    cursor.close()
    
    # 创建表单对象
    from flask_wtf import FlaskForm
    from wtforms import StringField, TextAreaField, BooleanField
    from wtforms.validators import DataRequired
    
    class NoteForm(FlaskForm):
        title = StringField('标题', validators=[DataRequired()])
        content = TextAreaField('内容', validators=[DataRequired()])
        keywords = StringField('关键词')
        is_public = BooleanField('公开笔记')
    
    form = NoteForm()
    
    return render_template('note/add.html', form=form, videos=videos, video_id=video_id, video=video)

@note_bp.route('/<int:id>')
@login_required
def detail(id):
    """笔记详情"""
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
    # 获取笔记
    cursor.execute("""
        SELECT n.*, u.username, u.nickname, v.title as video_title
        FROM notes n
        JOIN users u ON n.user_id = u.id
        LEFT JOIN videos v ON n.video_id = v.id
        WHERE n.id = %s
    """, (id,))
    
    note = cursor.fetchone()
    
    if not note:
        flash('笔记不存在', 'danger')
        cursor.close()
        return redirect(url_for('note.index'))
    
    # 权限检查
    if not note['is_public'] and note['user_id'] != current_user.id:
        flash('您没有权限查看此笔记', 'danger')
        cursor.close()
        return redirect(url_for('note.index'))
    
    # 转换Markdown
    content = markdown.markdown(
        note['content'],
        extensions=['fenced_code', 'tables', 'nl2br']
    )
    content = bleach.clean(
        content,
        tags=['p', 'br', 'strong', 'em', 'u', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
              'ul', 'ol', 'li', 'code', 'pre', 'blockquote', 'a', 'table', 'thead',
              'tbody', 'tr', 'th', 'td'],
        attributes={'a': ['href', 'title'], 'code': ['class']}
    )
    
    # 增加浏览次数
    if note['user_id'] != current_user.id:
        cursor.execute("UPDATE notes SET view_count = COALESCE(view_count, 0) + 1 WHERE id = %s", (id,))
        db.commit()
    
    cursor.close()
    
    return render_template('note/detail.html', note=note, content=content)

@note_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    """编辑笔记"""
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
    # 获取笔记
    cursor.execute("SELECT * FROM notes WHERE id = %s AND user_id = %s", (id, current_user.id))
    note = cursor.fetchone()
    
    if not note:
        flash('笔记不存在或无权编辑', 'danger')
        cursor.close()
        return redirect(url_for('note.index'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        keywords = request.form.get('keywords', '').strip()
        is_public_raw = request.form.get('is_public')
        is_public = 1 if is_public_raw in ('on', 'y', 'yes', 'true', '1') else 0
        action = request.form.get('action', 'save')
        
        if not title or not content:
            flash('标题和内容不能为空', 'danger')
            cursor.close()
            return render_template('note/edit.html', note=note, form=None)
        
        # AI增强
        summary = note['summary']
        if action == 'ai_enhance':
            ai_service = AIService()
            try:
                summary = ai_service.summarize_text(content)
                if not keywords:
                    keywords = ai_service.extract_keywords(content)
            except Exception as e:
                flash(f'AI处理失败: {str(e)}', 'warning')
        
        cursor.execute("""
            UPDATE notes
            SET title = %s, content = %s, keywords = %s, summary = %s, is_public = %s
            WHERE id = %s
        """, (title, content, keywords, summary, is_public, id))
        
        db.commit()
        cursor.close()
        
        flash('笔记更新成功!', 'success')
        return redirect(url_for('note.detail', id=id))
    
    cursor.close()
    
    from flask_wtf import FlaskForm
    from wtforms import StringField, TextAreaField, BooleanField
    from wtforms.validators import DataRequired
    
    class NoteForm(FlaskForm):
        title = StringField('标题', validators=[DataRequired()])
        content = TextAreaField('内容', validators=[DataRequired()])
        keywords = StringField('关键词')
        is_public = BooleanField('公开笔记')
    
    form = NoteForm(data=note)
    
    return render_template('note/edit.html', note=note, form=form)

@note_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    """删除笔记"""
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    
    cursor.execute("SELECT user_id FROM notes WHERE id = %s", (id,))
    note = cursor.fetchone()
    
    if not note or note['user_id'] != current_user.id:
        cursor.close()
        return jsonify({'success': False, 'message': '无权删除此笔记'}), 403
    
    cursor.execute("DELETE FROM notes WHERE id = %s", (id,))
    db.commit()
    cursor.close()
    
    return jsonify({'success': True, 'message': '笔记已删除'})


@note_bp.route('/<int:id>/toggle-public', methods=['POST'])
@login_required
def toggle_public(id):
    """公开或取消公开笔记"""
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("SELECT id, is_public FROM notes WHERE id = %s AND user_id = %s", (id, current_user.id))
    note = cursor.fetchone()
    if not note:
        cursor.close()
        return jsonify({'success': False, 'message': '笔记不存在或无权操作'}), 404

    new_value = 0 if note.get('is_public') else 1
    cursor.execute("UPDATE notes SET is_public = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s", (new_value, id))
    db.commit()
    cursor.close()
    return jsonify({
        'success': True,
        'is_public': bool(new_value),
        'message': '已公开到学习社区' if new_value else '已转为私密'
    })
