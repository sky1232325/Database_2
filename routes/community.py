"""
社区路由
"""
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from .utils import get_db
from services.favorite_service import toggle_note_favorite
import MySQLdb.cursors
import markdown
import bleach

community_bp = Blueprint('community', __name__)


def _build_page_range(page: int, total_pages: int):
    if total_pages <= 1:
        return [1]
    start = max(1, page - 2)
    end = min(total_pages, page + 2)
    return list(range(start, end + 1))


def _is_authenticated_user():
    auth_attr = getattr(current_user, 'is_authenticated', False)
    return bool(auth_attr() if callable(auth_attr) else auth_attr)


@community_bp.route('/')
def index():
    """社区首页"""
    page = request.args.get('page', 1, type=int)
    per_page = 8
    keyword = (request.args.get('q') or '').strip()
    content_type = (request.args.get('type') or 'all').strip()
    offset = max(page - 1, 0) * per_page

    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)

    shared_notes = []
    shared_courses = []
    note_total = 0
    course_total = 0

    note_where = ["n.is_public = TRUE"]
    note_params = []
    if keyword:
        note_where.append("(n.title LIKE %s OR n.content LIKE %s OR COALESCE(n.keywords, '') LIKE %s)")
        note_params.extend([f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'])

    course_where = ["v.is_public = TRUE", "v.status = 'active'"]
    course_params = []
    if keyword:
        course_where.append("(v.title LIKE %s OR COALESCE(v.description, '') LIKE %s)")
        course_params.extend([f'%{keyword}%', f'%{keyword}%'])

    if content_type in ('all', 'note'):
        cursor.execute(f"""
            SELECT n.id, n.title, n.summary, n.keywords, n.created_at, n.updated_at,
                   COALESCE(n.view_count, 0) AS view_count,
                   COALESCE(n.like_count, 0) AS like_count,
                   COALESCE(NULLIF(u.nickname, ''), u.username) AS owner_name,
                   (SELECT COUNT(*) FROM comments WHERE note_id = n.id) AS comment_count
            FROM notes n
            JOIN users u ON u.id = n.user_id
            WHERE {' AND '.join(note_where)}
            ORDER BY n.updated_at DESC, n.created_at DESC
            LIMIT %s OFFSET %s
        """, (*note_params, per_page, offset))
        shared_notes = cursor.fetchall()

        cursor.execute(f"""
            SELECT COUNT(*) AS total
            FROM notes n
            WHERE {' AND '.join(note_where)}
        """, tuple(note_params))
        note_total = int(cursor.fetchone()['total'] or 0)

    if content_type in ('all', 'course'):
        cursor.execute(f"""
            SELECT v.id, v.title, v.description, v.thumbnail, v.platform, v.created_at,
                   v.is_manual_course, v.course_total_pages, v.course_completed_pages,
                   COALESCE(v.view_count, 0) AS view_count,
                   COALESCE(NULLIF(u.nickname, ''), u.username) AS owner_name,
                   COALESCE(v.source_video_id, v.id) AS source_root_id,
                   (
                       SELECT COUNT(*)
                       FROM videos c
                       WHERE c.status = 'active'
                         AND c.source_video_id = COALESCE(v.source_video_id, v.id)
                   ) AS clone_count,
                   (
                       SELECT COUNT(*)
                       FROM comments cm
                       WHERE cm.video_id = v.id
                   ) AS comment_count
            FROM videos v
            JOIN users u ON u.id = v.user_id
            WHERE {' AND '.join(course_where)}
            ORDER BY v.updated_at DESC, v.created_at DESC
            LIMIT %s OFFSET %s
        """, (*course_params, per_page, offset))
        shared_courses = cursor.fetchall()

        cursor.execute(f"""
            SELECT COUNT(*) AS total
            FROM videos v
            WHERE {' AND '.join(course_where)}
        """, tuple(course_params))
        course_total = int(cursor.fetchone()['total'] or 0)

    total = max(note_total, course_total) if content_type == 'all' else (note_total if content_type == 'note' else course_total)
    total_pages = max((total + per_page - 1) // per_page, 1)

    cursor.close()

    return render_template(
        'community/index.html',
        shared_notes=shared_notes,
        shared_courses=shared_courses,
        keyword=keyword,
        content_type=content_type,
        note_total=note_total,
        course_total=course_total,
        total_pages=total_pages,
        page=page,
        page_numbers=_build_page_range(page, total_pages),
        is_authenticated=_is_authenticated_user()
    )


@community_bp.route('/note/<int:note_id>')
def note_detail(note_id):
    """社区笔记详情"""
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)

    cursor.execute("""
        SELECT n.*, u.username, u.nickname, u.avatar,
               v.title AS video_title,
               (SELECT COUNT(*) FROM favorites WHERE note_id = n.id AND type = 'note') AS favorite_count,
               (SELECT COUNT(*) FROM comments WHERE note_id = n.id) AS comment_count
        FROM notes n
        JOIN users u ON u.id = n.user_id
        LEFT JOIN videos v ON v.id = n.video_id
        WHERE n.id = %s AND n.is_public = TRUE
    """, (note_id,))
    note = cursor.fetchone()

    if not note:
        flash('笔记不存在或未公开', 'danger')
        cursor.close()
        return redirect(url_for('community.index'))

    is_authenticated = _is_authenticated_user()
    current_user_id = current_user.id if is_authenticated else None

    is_favorited = False
    if is_authenticated:
        cursor.execute("""
            SELECT id
            FROM favorites
            WHERE user_id = %s AND note_id = %s AND type = 'note'
        """, (current_user_id, note_id))
        is_favorited = cursor.fetchone() is not None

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
        attributes={'a': ['href', 'title', 'target', 'rel'], 'code': ['class']}
    )

    return render_template(
        'community/note_detail.html',
        note=note,
        content=content,
        is_favorited=is_favorited,
        is_authenticated=is_authenticated,
        current_user_id=current_user_id
    )


@community_bp.route('/course/<int:video_id>')
def course_detail(video_id):
    """社区公开课程详情"""
    db = get_db()
    cursor = db.cursor(MySQLdb.cursors.DictCursor)

    cursor.execute("""
        SELECT v.*, u.username, u.nickname, u.avatar,
               b.title AS book_title, b.author AS book_author,
               b.total_pages AS book_total_pages,
               COALESCE(v.view_count, 0) AS view_count,
               (
                   SELECT COUNT(*)
                   FROM comments cm
                   WHERE cm.video_id = v.id
               ) AS comment_count,
               (
                   SELECT COUNT(*)
                   FROM videos c
                   WHERE c.status = 'active'
                     AND c.source_video_id = COALESCE(v.source_video_id, v.id)
               ) AS clone_count
        FROM videos v
        JOIN users u ON u.id = v.user_id
        LEFT JOIN books b ON b.id = v.book_id
        WHERE v.id = %s
          AND v.is_public = TRUE
          AND v.status = 'active'
    """, (video_id,))
    course = cursor.fetchone()

    if not course:
        flash('课程不存在或未公开', 'danger')
        cursor.close()
        return redirect(url_for('community.index'))

    cursor.execute("""
        SELECT id, episode_number, title, duration, description
        FROM video_episodes
        WHERE video_id = %s
        ORDER BY episode_number ASC
    """, (video_id,))
    episodes = cursor.fetchall()

    is_authenticated = _is_authenticated_user()
    current_user_id = current_user.id if is_authenticated else None
    has_added = False
    existing_video_id = None

    if is_authenticated:
        origin_id = course.get('source_video_id') or course['id']
        cursor.execute("""
            SELECT id
            FROM videos
            WHERE user_id = %s
              AND status = 'active'
              AND (id = %s OR source_video_id = %s)
            LIMIT 1
        """, (current_user_id, origin_id, origin_id))
        existing = cursor.fetchone()
        if existing:
            has_added = True
            existing_video_id = existing['id']

    if not (is_authenticated and current_user_id == course['user_id']):
        cursor.execute("""
            UPDATE videos
            SET view_count = view_count + 1
            WHERE id = %s
        """, (video_id,))
        db.commit()
        course['view_count'] = int(course.get('view_count') or 0) + 1

    cursor.close()

    return render_template(
        'community/course_detail.html',
        course=course,
        episodes=episodes,
        is_authenticated=is_authenticated,
        current_user_id=current_user_id,
        has_added=has_added,
        existing_video_id=existing_video_id
    )


@community_bp.route('/course/<int:video_id>/add', methods=['POST'])
@login_required
def add_shared_course(video_id):
    """将公开课程添加到我的课程"""
    from .video import _clone_video_to_user

    new_video_id, message = _clone_video_to_user(get_db(), video_id, current_user.id)
    if not new_video_id:
        return jsonify({'success': False, 'message': message}), 400

    return jsonify({
        'success': True,
        'message': message,
        'video_id': new_video_id,
        'redirect_url': url_for('video.detail', video_id=new_video_id)
    })


@community_bp.route('/note/<int:note_id>/like', methods=['POST'])
@login_required
def like_note(note_id):
    """点赞笔记"""
    db = get_db()
    try:
        liked, like_count = toggle_note_favorite(db, current_user.id, note_id)
        return jsonify({'success': True, 'liked': liked, 'like_count': like_count})
    except ValueError as exc:
        return jsonify({'success': False, 'message': str(exc)})


@community_bp.route('/search')
def search():
    keyword = (request.args.get('q') or '').strip()
    if not keyword:
        return redirect(url_for('community.index'))
    return redirect(url_for('community.index', q=keyword))
