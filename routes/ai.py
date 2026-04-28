"""
AI 助手路由
"""
from datetime import date, timedelta
import json
import re
import uuid

from flask import Blueprint, Response, jsonify, render_template, request, stream_with_context
from flask_login import current_user, login_required
from config import Config

from services.ai_service import AIService
from services.video_service import VideoService
from services.bilibili_service import BilibiliService
from .utils import get_db

ai_bp = Blueprint('ai', __name__)


def _save_conversation(user_id, question, answer, video_id=None, note_id=None, context=''):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO ai_conversations
        (user_id, video_id, note_id, question, answer, context)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (user_id, video_id, note_id, question, answer, context))
    db.commit()
    conversation_id = cursor.lastrowid
    cursor.close()
    return conversation_id


def _clamp_int(value, default=0, minimum=0):
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = default
    return max(minimum, value)


def _build_agent_context(user_id):
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        SELECT id, title, platform, course_total_pages, course_completed_pages, is_manual_course
        FROM videos
        WHERE user_id = %s AND status = 'active'
        ORDER BY updated_at DESC
        LIMIT 8
    """, (user_id,))
    courses = cursor.fetchall()

    cursor.execute("""
        SELECT id, title, target_hours, progress, status, start_date, end_date
        FROM study_plans
        WHERE user_id = %s
        ORDER BY updated_at DESC
        LIMIT 5
    """, (user_id,))
    plans = cursor.fetchall()
    cursor.execute("""
        SELECT id, title, author, total_pages
        FROM books
        WHERE user_id = %s
        ORDER BY updated_at DESC, created_at DESC
        LIMIT 5
    """, (user_id,))
    books = cursor.fetchall()
    cursor.execute("""
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN next_review_date IS NOT NULL AND next_review_date <= CURDATE() THEN 1 ELSE 0 END) AS due_count
        FROM wrong_book_entries
        WHERE user_id = %s AND status = 'active'
    """, (user_id,))
    wrong_book = cursor.fetchone() or {'total': 0, 'due_count': 0}
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM notes
        WHERE user_id = %s
    """, (user_id,))
    note_total = (cursor.fetchone() or {}).get('total') or 0
    cursor.close()

    lines = ['当前课程：']
    if courses:
        for course in courses:
            total_pages = course.get('course_total_pages') or 0
            completed_pages = course.get('course_completed_pages') or 0
            course_type = '手动课程' if course.get('is_manual_course') else (course.get('platform') or '课程')
            if total_pages > 0:
                lines.append(
                    f"- #{course['id']} {course['title']} ({course_type})，页数进度 {completed_pages}/{total_pages}"
                )
            else:
                lines.append(f"- #{course['id']} {course['title']} ({course_type})")
    else:
        lines.append('- 暂无课程')

    lines.append('当前学习计划：')
    if plans:
        for plan in plans:
            lines.append(
                f"- #{plan['id']} {plan['title']}，进度 {plan.get('progress') or 0}% ，状态 {plan.get('status')}"
            )
    else:
        lines.append('- 暂无学习计划')

    lines.append(f"Notes: {note_total}")
    lines.append(f"WrongBook: total={wrong_book.get('total') or 0}, due={wrong_book.get('due_count') or 0}")
    if books:
        lines.append('Books:')
        for book in books:
            lines.append(
                f"- #{book['id']} {book['title']} / {book.get('author') or 'Unknown'} / {book.get('total_pages') or 0} pages"
            )
    else:
        lines.append('Books: none')

    return '\n'.join(lines)


def _find_course(cursor, user_id, course_id=None, course_title=None):
    if course_id:
        cursor.execute("""
            SELECT * FROM videos
            WHERE id = %s AND user_id = %s AND status = 'active'
        """, (course_id, user_id))
        return cursor.fetchone()

    course_title = (course_title or '').strip()
    if not course_title:
        return None

    cursor.execute("""
        SELECT * FROM videos
        WHERE user_id = %s AND status = 'active' AND title = %s
        ORDER BY updated_at DESC
        LIMIT 1
    """, (user_id, course_title))
    exact_match = cursor.fetchone()
    if exact_match:
        return exact_match

    cursor.execute("""
        SELECT * FROM videos
        WHERE user_id = %s AND status = 'active' AND title LIKE %s
        ORDER BY updated_at DESC
        LIMIT 1
    """, (user_id, f"%{course_title}%"))
    return cursor.fetchone()


def _create_manual_course(cursor, user_id, title, description='', total_pages=0, completed_pages=0):
    total_pages = _clamp_int(total_pages, default=0, minimum=0)
    completed_pages = min(_clamp_int(completed_pages, default=0, minimum=0), total_pages or 10**9)
    manual_url = f"manual://course/{uuid.uuid4().hex}"
    cursor.execute("""
        INSERT INTO videos
        (user_id, title, description, url, platform, duration, status,
         is_manual_course, course_total_pages, course_completed_pages, progress_updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, 'active', %s, %s, %s, NOW())
    """, (
        user_id,
        title,
        description,
        manual_url,
        'manual',
        0,
        True,
        total_pages,
        completed_pages
    ))
    return cursor.lastrowid


def _update_course_progress(cursor, course_id, total_pages=None, completed_pages=None):
    updates = []
    params = []

    if total_pages is not None:
        total_pages = _clamp_int(total_pages, default=0, minimum=0)
        updates.append("course_total_pages = %s")
        params.append(total_pages)

    if completed_pages is not None:
        completed_pages = _clamp_int(completed_pages, default=0, minimum=0)
        updates.append("course_completed_pages = %s")
        params.append(completed_pages)

    updates.append("progress_updated_at = NOW()")
    params.append(course_id)

    cursor.execute(f"""
        UPDATE videos
        SET {', '.join(updates)}
        WHERE id = %s
    """, tuple(params))

    cursor.execute("""
        SELECT id, title, course_total_pages, course_completed_pages
        FROM videos
        WHERE id = %s
    """, (course_id,))
    course = cursor.fetchone()

    if course:
        total_pages = course.get('course_total_pages') or 0
        completed_pages = course.get('course_completed_pages') or 0
        if total_pages > 0 and completed_pages > total_pages:
            cursor.execute("""
                UPDATE videos
                SET course_completed_pages = %s
                WHERE id = %s
            """, (total_pages, course_id))
            course['course_completed_pages'] = total_pages

    return course


def _create_study_plan(cursor, user_id, title, description='', duration_days=30, daily_hours=2):
    duration_days = _clamp_int(duration_days, default=30, minimum=1)
    daily_hours = max(0.5, float(daily_hours or 2))
    start_date = date.today()
    end_date = start_date + timedelta(days=duration_days - 1)
    target_hours = round(duration_days * daily_hours, 1)

    cursor.execute("""
        INSERT INTO study_plans
        (user_id, title, description, start_date, end_date, target_hours, completed_hours, progress, status)
        VALUES (%s, %s, %s, %s, %s, %s, 0, 0, 'active')
    """, (user_id, title, description, start_date, end_date, target_hours))
    return cursor.lastrowid, start_date, end_date, target_hours


def _extract_quoted_segments(message):
    return [item.strip() for item in re.findall(r'[《“\"]([^》”\"]+)[》”\"]', message or '') if item.strip()]


def _find_book(cursor, user_id, book_id=None, book_title=None):
    if book_id:
        cursor.execute("""
            SELECT * FROM books
            WHERE id = %s AND user_id = %s
        """, (book_id, user_id))
        return cursor.fetchone()

    book_title = (book_title or '').strip()
    if not book_title:
        return None

    cursor.execute("""
        SELECT * FROM books
        WHERE user_id = %s AND title = %s
        ORDER BY updated_at DESC, created_at DESC
        LIMIT 1
    """, (user_id, book_title))
    book = cursor.fetchone()
    if book:
        return book

    cursor.execute("""
        SELECT * FROM books
        WHERE user_id = %s AND title LIKE %s
        ORDER BY updated_at DESC, created_at DESC
        LIMIT 1
    """, (user_id, f"%{book_title}%"))
    return cursor.fetchone()


def _create_book(cursor, user_id, title, author='', total_pages=0, description=''):
    cursor.execute("""
        INSERT INTO books (user_id, title, author, total_pages, description)
        VALUES (%s, %s, %s, %s, %s)
    """, (user_id, title, author or None, _clamp_int(total_pages, 0, 0), description or None))
    return cursor.lastrowid


def _bind_course_book(cursor, user_id, course_id, book_id):
    cursor.execute("""
        UPDATE videos
        SET book_id = %s
        WHERE id = %s AND user_id = %s AND status = 'active'
    """, (book_id, course_id, user_id))


def _create_note(cursor, user_id, title, content, video_id=None, keywords=''):
    cursor.execute("""
        INSERT INTO notes (user_id, video_id, title, content, summary, keywords, is_public)
        VALUES (%s, %s, %s, %s, NULL, %s, 0)
    """, (user_id, video_id, title, content, keywords or None))
    return cursor.lastrowid


def _ensure_wrong_book_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wrong_book_entries (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            title VARCHAR(255) NOT NULL,
            course_id INT NULL,
            course_name VARCHAR(255) NULL,
            question_text MEDIUMTEXT NULL,
            wrong_answer MEDIUMTEXT NULL,
            correct_answer MEDIUMTEXT NULL,
            knowledge_point VARCHAR(255) NULL,
            error_reason VARCHAR(255) NULL,
            mastery_level INT NOT NULL DEFAULT 40,
            review_count INT NOT NULL DEFAULT 0,
            next_review_date DATE NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_user_id (user_id),
            INDEX idx_next_review_date (next_review_date),
            INDEX idx_course_id (course_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    cursor.execute("SHOW COLUMNS FROM wrong_book_entries LIKE 'course_id'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE wrong_book_entries ADD COLUMN course_id INT NULL AFTER title")

    cursor.execute("SHOW INDEX FROM wrong_book_entries WHERE Key_name = 'idx_course_id'")
    if not cursor.fetchone():
        cursor.execute("ALTER TABLE wrong_book_entries ADD INDEX idx_course_id (course_id)")


def _create_wrong_book_entry(cursor, user_id, title, course_name='', question_text='', wrong_answer='',
                             correct_answer='', knowledge_point='', error_reason='', mastery_level=40):
    _ensure_wrong_book_table(cursor)
    next_review_date = date.today() + timedelta(days=1)
    cursor.execute("""
        INSERT INTO wrong_book_entries
        (user_id, title, course_name, question_text, wrong_answer, correct_answer,
         knowledge_point, error_reason, mastery_level, next_review_date, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'active')
    """, (
        user_id, title, course_name or None, question_text or None, wrong_answer or None,
        correct_answer or None, knowledge_point or None, error_reason or None,
        max(0, min(_clamp_int(mastery_level, 40, 0), 100)), next_review_date
    ))
    return cursor.lastrowid, next_review_date


def _start_pomodoro(db, user_id, task_name, duration=25):
    from services.pomodoro_service import PomodoroService
    result = PomodoroService.start_pomodoro(
        db,
        user_id,
        task_name=task_name or '专注学习',
        task_type='custom',
        task_id=None,
        duration=_clamp_int(duration, 25, 15),
        white_noise='none'
    )
    return result


def _extract_first_url(message):
    match = re.search(r'https?://[^\s<>"\u3001\uff0c]+', message or '')
    return match.group(0).strip() if match else ''


def _create_video_from_url(db, user_id, url):
    url = (url or '').strip()
    if not url:
        raise ValueError('缺少视频链接')

    cursor = db.cursor()
    cursor.execute("""
        SELECT id, title, platform
        FROM videos
        WHERE user_id = %s AND url = %s AND status = 'active'
        LIMIT 1
    """, (user_id, url))
    existing_video = cursor.fetchone()
    cursor.close()

    if existing_video:
        return {
            'status': 'skipped',
            'video_id': existing_video['id'],
            'title': existing_video['title'],
            'platform': existing_video.get('platform') or 'unknown'
        }

    is_bilibili = 'bilibili.com' in url or 'b23.tv' in url

    if is_bilibili:
        bilibili_service = BilibiliService(db)
        video_info = bilibili_service.extract_bilibili_info(
            url,
            use_fast_mode=Config.BILIBILI_USE_FAST_MODE
        )
        if not video_info:
            raise ValueError('无法提取 B 站视频信息，请检查链接是否可访问')

        video_id = bilibili_service.save_bilibili_video_with_episodes(user_id, video_info)
        return {
            'status': 'success',
            'video_id': video_id,
            'title': video_info.get('title') or '未命名视频',
            'platform': 'bilibili',
            'is_series': bool(video_info.get('is_series')),
            'total_episodes': int(video_info.get('total_episodes') or 1)
        }

    video_service = VideoService(db)
    video_info = video_service.extract_video_info(url)
    if not video_info:
        platform = video_service._detect_platform(url)
        platform_label_map = {
            'youtube': 'YouTube',
            'douyin': '抖音',
            'tencent': '腾讯视频',
            'iqiyi': '爱奇艺',
            'youku': '优酷',
            'other': '视频'
        }
        platform_label = platform_label_map.get(platform, platform)
        video_info = {
            'title': f'{platform_label}视频 - {url.split("/")[-1][:50]}',
            'description': '',
            'url': url,
            'platform': platform,
            'duration': 0,
            'thumbnail': '',
        }

    video_id = video_service.save_video(user_id, video_info)
    return {
        'status': 'success',
        'video_id': video_id,
        'title': video_info.get('title') or '未命名视频',
        'platform': video_info.get('platform') or 'unknown',
        'is_series': False,
        'total_episodes': 1
    }


def _extract_course_title_legacy(message):
    left = message.find('《')
    right = message.find('》', left + 1) if left != -1 else -1
    if left != -1 and right != -1 and right > left + 1:
        return message[left + 1:right].strip()

    keyword_match = re.search(r'(?:添加课程|新增课程|创建课程|加课程)[:：]?\s*([^\n，。,；;]+)', message)
    if keyword_match:
        return keyword_match.group(1).strip()

    return ''


def _infer_actions_from_message_legacy(message):
    actions = []
    course_title = _extract_course_title(message)
    video_url = _extract_first_url(message)
    total_pages_match = re.search(r'总页数\s*(\d+)\s*页', message)
    completed_match = re.search(r'(?:当前完成|已完成|完成到|进度到)\s*(\d+)\s*页', message)
    duration_match = re.search(r'(\d+)\s*天', message)
    daily_hours_match = re.search(r'每天\s*(\d+(?:\.\d+)?)\s*小时', message)

    total_pages = int(total_pages_match.group(1)) if total_pages_match else 0
    completed_pages = int(completed_match.group(1)) if completed_match else 0
    duration_days = int(duration_match.group(1)) if duration_match else 7
    daily_hours = float(daily_hours_match.group(1)) if daily_hours_match else 2

    lowered = message.lower()

    if (
        video_url
        and any(keyword in message for keyword in ['添加', '新增', '导入', '保存', '加入'])
        and any(keyword in message for keyword in ['视频', 'B站', 'b站'])
    ):
        actions.append({
            'type': 'create_video',
            'url': video_url
        })

    if any(keyword in message for keyword in ['添加课程', '新增课程', '创建课程', '加课程']) and course_title:
        actions.append({
            'type': 'create_course',
            'title': course_title,
            'description': message[:120],
            'total_pages': total_pages,
            'completed_pages': completed_pages
        })

    if any(keyword in message for keyword in ['更新进度', '更新课程', '完成到', '进度到']) and course_title:
        actions.append({
            'type': 'update_course_progress',
            'course_title': course_title,
            'total_pages': total_pages or None,
            'completed_pages': completed_pages
        })

    if any(keyword in message for keyword in ['学习计划', '规划', '计划']) and ('天' in message or '周' in message):
        plan_title = f"{course_title}学习计划" if course_title else "智能生成学习计划"
        actions.append({
            'type': 'create_study_plan',
            'title': plan_title,
            'description': message[:200],
            'duration_days': duration_days,
            'daily_hours': daily_hours
        })

    reply = '已根据你的描述生成可执行动作。' if actions else ''
    return {'reply': reply, 'actions': actions}


def _extract_first_match(message, patterns, cast=None, default=None):
    for pattern in patterns:
        match = re.search(pattern, message or '', re.IGNORECASE)
        if not match:
            continue
        value = match.group(1).strip()
        if cast is None:
            return value
        try:
            return cast(value)
        except (TypeError, ValueError):
            continue
    return default


def _extract_marked_value(message, labels):
    for label in labels:
        match = re.search(rf'{label}\s*[：:]\s*([^\n]+)', message or '', re.IGNORECASE)
        if match:
            return match.group(1).strip().strip('，。；;')
    return ''


def _extract_course_title(message):
    quoted = _extract_quoted_segments(message)
    explicit = _extract_first_match(message, [
        r'课程[《“"]([^》”"\n]+)[》”"]',
        r'视频[《“"]([^》”"\n]+)[》”"]',
        r'教程[《“"]([^》”"\n]+)[》”"]',
        r'(?:添加|新建|创建|更新|修改|绑定|关联)(?:一个)?(?:手动)?课程\s*[：: ]*\s*[《“"]?([^\n，。；;]+)',
        r'(?:给|把)\s*[《“"]?([^\n，。；;]+?)\s*[》”"]?(?:这门)?课程'
    ])
    if explicit:
        return explicit.strip('《》“”" ')
    return quoted[0] if quoted else ''


def _extract_book_title(message):
    quoted = _extract_quoted_segments(message)
    explicit = _extract_first_match(message, [
        r'书籍[《“"]([^》”"\n]+)[》”"]',
        r'教材[《“"]([^》”"\n]+)[》”"]',
        r'书[《“"]([^》”"\n]+)[》”"]',
        r'(?:绑定|关联|创建|添加)(?:一本)?(?:书籍|教材|书)\s*[：: ]*\s*[《“"]?([^\n，。；;]+)'
    ])
    if explicit:
        return explicit.strip('《》“”" ')
    return quoted[1] if len(quoted) > 1 else ''


def _extract_note_title(message):
    explicit = _extract_first_match(message, [
        r'笔记[《“"]([^》”"\n]+)[》”"]',
        r'(?:记录|添加|新建)(?:一条)?笔记\s*[：: ]*\s*[《“"]?([^\n，。；;]+)'
    ])
    if explicit:
        return explicit.strip('《》“”" ')
    quoted = _extract_quoted_segments(message)
    return quoted[0] if quoted else ''


def _merge_agent_actions(primary_actions, secondary_actions):
    merged = []
    seen = set()
    for source in (primary_actions or [], secondary_actions or []):
        for action in source:
            if not isinstance(action, dict):
                continue
            try:
                signature = json.dumps(action, ensure_ascii=False, sort_keys=True)
            except TypeError:
                continue
            if signature in seen:
                continue
            seen.add(signature)
            merged.append(action)
    order = {
        'create_video': 10,
        'create_course': 20,
        'update_course_progress': 30,
        'bind_course_book': 40,
        'create_note': 50,
        'create_wrong_book_entry': 60,
        'create_study_plan': 70,
        'start_pomodoro': 80
    }
    return sorted(merged, key=lambda item: order.get(item.get('type'), 999))


def _infer_actions_from_message(message):
    message = (message or '').strip()
    if not message:
        return {'reply': '', 'actions': []}

    actions = []
    lowered = message.lower()
    course_title = _extract_course_title(message)
    book_title = _extract_book_title(message)
    note_title = _extract_note_title(message)
    video_url = _extract_first_url(message)

    total_pages = _extract_first_match(message, [
        r'总页数\s*(\d+)',
        r'共\s*(\d+)\s*页',
        r'全书\s*(\d+)\s*页'
    ], int, 0)
    completed_pages = _extract_first_match(message, [
        r'当前完成\s*(\d+)',
        r'已完成\s*(\d+)',
        r'完成到第?\s*(\d+)',
        r'看到第?\s*(\d+)',
        r'学到第?\s*(\d+)'
    ], int, 0)
    duration_days = _extract_first_match(message, [
        r'(\d+)\s*天',
        r'(\d+)\s*日'
    ], int, 30)
    daily_hours = _extract_first_match(message, [
        r'每天\s*(\d+(?:\.\d+)?)\s*小时',
        r'每日\s*(\d+(?:\.\d+)?)\s*小时'
    ], float, 2.0)
    pomodoro_duration = _extract_first_match(message, [
        r'(\d+)\s*分钟',
        r'番茄钟\s*(\d+)',
        r'专注\s*(\d+)'
    ], int, 25)

    if (
        video_url and
        any(keyword in message for keyword in ['添加', '新增', '导入', '保存', '加入', '创建']) and
        any(keyword in lowered for keyword in ['视频', 'b站', 'bilibili', 'youtube', '链接', 'url', '课程'])
    ):
        actions.append({
            'type': 'create_video',
            'url': video_url
        })

    if any(keyword in message for keyword in ['添加课程', '新增课程', '创建课程', '新建课程', '手动课程']) and course_title:
        actions.append({
            'type': 'create_course',
            'title': course_title,
            'description': message[:160],
            'total_pages': total_pages,
            'completed_pages': completed_pages
        })

    if any(keyword in message for keyword in ['更新进度', '同步进度', '完成到', '看到第', '学到第', '已完成']) and course_title:
        actions.append({
            'type': 'update_course_progress',
            'course_title': course_title,
            'total_pages': total_pages or None,
            'completed_pages': completed_pages or None
        })

    if any(keyword in message for keyword in ['绑定书', '绑定书籍', '关联书籍', '关联教材', '视频绑定书籍', '课程绑定书籍']):
        action = {
            'type': 'bind_course_book',
            'course_title': course_title or None,
            'book_title': book_title or None,
            'book_author': _extract_marked_value(message, ['作者', 'author']) or None,
            'book_total_pages': _extract_first_match(message, [
                r'书籍总页数\s*(\d+)',
                r'教材总页数\s*(\d+)',
                r'全书\s*(\d+)\s*页'
            ], int, None)
        }
        if action.get('course_title') or action.get('book_title'):
            actions.append(action)

    if any(keyword in message for keyword in ['添加笔记', '记录笔记', '新建笔记', '记一条笔记']):
        content = _extract_marked_value(message, ['内容', '笔记内容', '正文'])
        if not content and '\n' in message:
            content = message.split('\n', 1)[1].strip()
        if not content:
            content = message
        actions.append({
            'type': 'create_note',
            'title': note_title or (course_title and f'{course_title}笔记') or '学习笔记',
            'content': content[:4000],
            'course_title': course_title or None,
            'keywords': _extract_marked_value(message, ['关键词', '标签'])
        })

    if any(keyword in message for keyword in ['错题本', '加入错题', '记录错题', '添加错题', '新增错题']):
        question_text = _extract_marked_value(message, ['题目', '问题'])
        wrong_answer = _extract_marked_value(message, ['错误答案', '错因答案'])
        correct_answer = _extract_marked_value(message, ['正确答案', '答案'])
        knowledge_point = _extract_marked_value(message, ['知识点'])
        error_reason = _extract_marked_value(message, ['原因', '错误原因'])
        actions.append({
            'type': 'create_wrong_book_entry',
            'title': _extract_marked_value(message, ['错题标题', '标题']) or note_title or '新的错题记录',
            'course_name': course_title or _extract_marked_value(message, ['课程', '课程名']),
            'question_text': question_text,
            'wrong_answer': wrong_answer,
            'correct_answer': correct_answer,
            'knowledge_point': knowledge_point,
            'error_reason': error_reason,
            'mastery_level': _extract_first_match(message, [r'掌握度\s*(\d+)'], int, 40)
        })

    if any(keyword in message for keyword in ['学习计划', '学习规划', '冲刺计划', '复习计划', '路线图']) and (
        any(keyword in message for keyword in ['天', '日', '周', '冲刺', '每天']) or course_title
    ):
        plan_title = _extract_marked_value(message, ['计划标题', '标题']) or (
            f'{course_title}学习计划' if course_title else '智能学习计划'
        )
        actions.append({
            'type': 'create_study_plan',
            'title': plan_title,
            'description': message[:240],
            'duration_days': duration_days,
            'daily_hours': daily_hours
        })

    if any(keyword in message for keyword in ['番茄钟', '专注', '开始计时', '开启计时']) and any(
        keyword in message for keyword in ['开始', '启动', '开启', '打开']
    ):
        actions.append({
            'type': 'start_pomodoro',
            'task_name': course_title or note_title or _extract_marked_value(message, ['任务', '任务名']) or '专注学习',
            'duration': pomodoro_duration
        })

    reply = f'已识别 {len(actions)} 个可执行动作。' if actions else ''
    return {'reply': reply, 'actions': actions[:5]}


@ai_bp.route('/')
@login_required
def index():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT * FROM ai_conversations
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT 10
    """, (current_user.id,))
    conversations = cursor.fetchall()

    cursor.execute("""
        SELECT id, title, course_total_pages, course_completed_pages
        FROM videos
        WHERE user_id = %s AND status = 'active'
        ORDER BY updated_at DESC
        LIMIT 6
    """, (current_user.id,))
    courses = cursor.fetchall()
    cursor.close()
    model_options = []
    for key, cfg in getattr(Config, 'AI_MODELS', {}).items():
        model_options.append({
            'key': key,
            'label': cfg.get('model') or key
        })
    return render_template(
        'ai/index.html',
        conversations=conversations,
        courses=courses,
        model_options=model_options,
        default_model=Config.AI_MODEL,
        default_vision_model=Config.AI_VISION_MODEL
    )


@ai_bp.route('/ask', methods=['GET', 'POST'])
@login_required
def ask():
    if request.method == 'GET':
        question = request.args.get('question', '').strip()
        model_key = request.args.get('model')
        context = request.args.get('context', '')
        video_id = request.args.get('video_id', type=int)
        note_id = request.args.get('note_id', type=int)
        user_id = current_user.id
        stream_mode = request.args.get('stream') == 'true'

        if not question or not stream_mode:
            return jsonify({'success': False, 'message': '参数错误'}), 400

        ai_service = AIService(model_key=model_key)
        question_text = question
        request_context = context
        request_video_id = video_id
        request_note_id = note_id

        def generate():
            try:
                full_answer = []
                yield f"data: {json.dumps({'status': 'started', 'done': False}, ensure_ascii=False)}\n\n"

                for chunk in ai_service.ask_question_stream(question_text, request_context):
                    if hasattr(chunk, 'choices') and chunk.choices:
                        delta = chunk.choices[0].delta
                        if hasattr(delta, 'content') and delta.content:
                            content = delta.content
                            full_answer.append(content)
                            yield f"data: {json.dumps({'content': content, 'done': False}, ensure_ascii=False)}\n\n"

                answer = ''.join(full_answer)
                conversation_id = _save_conversation(user_id, question_text, answer, request_video_id, request_note_id, request_context)
                yield f"data: {json.dumps({'done': True, 'conversation_id': conversation_id}, ensure_ascii=False)}\n\n"
            except Exception as exc:
                yield f"data: {json.dumps({'error': str(exc), 'done': True}, ensure_ascii=False)}\n\n"

        return Response(stream_with_context(generate()), mimetype='text/event-stream')

    data = request.get_json() or {}
    question = data.get('question', '').strip()
    video_id = data.get('video_id')
    note_id = data.get('note_id')
    context = data.get('context', '')
    model_key = data.get('model') or data.get('model_key')
    attachments = data.get('attachments') or []
    if attachments and not model_key:
        model_key = Config.AI_VISION_MODEL

    if not question:
        return jsonify({'success': False, 'message': '请输入问题'}), 400

    ai_service = AIService(model_key=model_key)
    try:
        answer = ai_service.ask_question(question, context, attachments=attachments)
        conversation_id = _save_conversation(current_user.id, question, answer, video_id, note_id, context)
        return jsonify({'success': True, 'answer': answer, 'conversation_id': conversation_id})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'AI 服务错误: {exc}'}), 500


@ai_bp.route('/summarize', methods=['POST'])
@login_required
def summarize():
    data = request.get_json() or {}
    content = data.get('content', '').strip()
    model_key = data.get('model') or data.get('model_key')
    if not content:
        return jsonify({'success': False, 'message': '请提供要总结的内容'}), 400

    try:
        summary = AIService(model_key=model_key).summarize_text(content)
        return jsonify({'success': True, 'summary': summary})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'总结失败: {exc}'}), 500


@ai_bp.route('/extract-keywords', methods=['POST'])
@login_required
def extract_keywords():
    data = request.get_json() or {}
    content = data.get('content', '').strip()
    model_key = data.get('model') or data.get('model_key')
    if not content:
        return jsonify({'success': False, 'message': '请提供要分析的内容'}), 400

    try:
        keywords = AIService(model_key=model_key).extract_keywords(content)
        return jsonify({'success': True, 'keywords': keywords})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'关键词提取失败: {exc}'}), 500


@ai_bp.route('/generate-quiz', methods=['POST'])
@login_required
def generate_quiz():
    data = request.get_json() or {}
    content = data.get('content', '').strip()
    count = data.get('count', 5)
    model_key = data.get('model') or data.get('model_key')
    if not content:
        return jsonify({'success': False, 'message': '请提供学习内容'}), 400

    try:
        quiz = AIService(model_key=model_key).generate_quiz(content, count)
        return jsonify({'success': True, 'quiz': quiz})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'生成测验失败: {exc}'}), 500


@ai_bp.route('/explain', methods=['POST'])
@login_required
def explain():
    data = request.get_json() or {}
    concept = data.get('concept', '').strip()
    model_key = data.get('model') or data.get('model_key')
    if not concept:
        return jsonify({'success': False, 'message': '请提供要解释的概念'}), 400

    try:
        explanation = AIService(model_key=model_key).explain_concept(concept)
        return jsonify({'success': True, 'explanation': explanation})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'解释失败: {exc}'}), 500


@ai_bp.route('/plan', methods=['POST'])
@login_required
def plan():
    data = request.get_json() or {}
    goal = (data.get('goal') or data.get('content') or '').strip()
    duration_days = _clamp_int(data.get('duration_days', 30), default=30, minimum=1)
    current_level = data.get('current_level', '初学者')
    daily_hours = data.get('daily_hours', 2)
    model_key = data.get('model') or data.get('model_key')

    if not goal:
        return jsonify({'success': False, 'message': '请提供学习目标'}), 400

    try:
        result = AIService(model_key=model_key).generate_study_plan(
            goal,
            duration_days=duration_days,
            current_level=current_level,
            daily_hours=daily_hours
        )
        return jsonify({'success': True, 'plan': result})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'生成学习计划失败: {exc}'}), 500


@ai_bp.route('/translate', methods=['POST'])
@login_required
def translate():
    data = request.get_json() or {}
    text = (data.get('text') or data.get('content') or '').strip()
    target_lang = data.get('target_lang', 'zh')
    source_lang = data.get('source_lang', 'auto')
    model_key = data.get('model') or data.get('model_key')

    if not text:
        return jsonify({'success': False, 'message': '请提供要翻译的文本'}), 400

    try:
        translated = AIService(model_key=model_key).translate_text(text, target_lang, source_lang)
        return jsonify({'success': True, 'translation': translated})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'翻译失败: {exc}'}), 500


@ai_bp.route('/code', methods=['POST'])
@login_required
def code():
    data = request.get_json() or {}
    code_text = (data.get('code') or data.get('content') or '').strip()
    error_msg = (data.get('error') or '').strip()
    language = data.get('language', 'python')
    model_key = data.get('model') or data.get('model_key')

    if not code_text:
        return jsonify({'success': False, 'message': '请提供代码内容'}), 400

    service = AIService(model_key=model_key)
    try:
        if error_msg:
            result = service.debug_code(code_text, error_msg, language)
        else:
            result = service.explain_code(code_text, language)
        return jsonify({'success': True, 'result': result})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'代码助手调用失败: {exc}'}), 500


@ai_bp.route('/agent', methods=['POST'])
@login_required
def agent():
    data = request.get_json() or {}
    message = (data.get('message') or data.get('question') or '').strip()
    model_key = data.get('model') or data.get('model_key') or Config.AI_AGENT_MODEL

    if not message:
        return jsonify({'success': False, 'message': '请输入 Agent 指令'}), 400

    ai_service = AIService(model_key=model_key)
    context = _build_agent_context(current_user.id)

    try:
        planned = ai_service.plan_agent_actions(message, context)
    except Exception as exc:
        return jsonify({'success': False, 'message': f'Agent 规划失败: {exc}'}), 500

    heuristic_plan = _infer_actions_from_message(message)
    planned = {
        'reply': (planned.get('reply') or heuristic_plan.get('reply') or '').strip(),
        'actions': _merge_agent_actions(planned.get('actions', []), heuristic_plan.get('actions', []))
    }

    db = get_db()
    cursor = db.cursor()
    executed = []

    try:
        for action in planned.get('actions', []):
            action_type = action.get('type')

            if action_type == 'create_video':
                video_url = (action.get('url') or '').strip()
                if not video_url:
                    executed.append({
                        'type': action_type,
                        'status': 'failed',
                        'message': '缺少视频链接'
                    })
                    continue

                video_result = _create_video_from_url(db, current_user.id, video_url)
                if video_result['status'] == 'skipped':
                    executed.append({
                        'type': action_type,
                        'status': 'skipped',
                        'message': f"视频《{video_result['title']}》已存在",
                        'video_id': video_result['video_id']
                    })
                else:
                    series_suffix = ''
                    if video_result.get('is_series') and (video_result.get('total_episodes') or 0) > 1:
                        series_suffix = f"，共 {video_result['total_episodes']} 个分P"
                    executed.append({
                        'type': action_type,
                        'status': 'success',
                        'message': f"已添加视频《{video_result['title']}》{series_suffix}",
                        'video_id': video_result['video_id']
                    })

            elif action_type == 'create_course':
                title = (action.get('title') or '').strip()
                if not title:
                    continue

                existing_course = _find_course(cursor, current_user.id, course_title=title)
                if existing_course:
                    executed.append({
                        'type': action_type,
                        'status': 'skipped',
                        'message': f'课程《{title}》已存在'
                    })
                    continue

                course_id = _create_manual_course(
                    cursor,
                    current_user.id,
                    title=title,
                    description=(action.get('description') or '').strip(),
                    total_pages=action.get('total_pages', 0),
                    completed_pages=action.get('completed_pages', 0)
                )
                executed.append({
                    'type': action_type,
                    'status': 'success',
                    'message': f'已添加课程《{title}》',
                    'course_id': course_id
                })

            elif action_type == 'update_course_progress':
                course = _find_course(
                    cursor,
                    current_user.id,
                    course_id=action.get('course_id'),
                    course_title=action.get('course_title')
                )
                if not course:
                    executed.append({
                        'type': action_type,
                        'status': 'failed',
                        'message': '未找到要更新的课程'
                    })
                    continue

                updated_course = _update_course_progress(
                    cursor,
                    course['id'],
                    total_pages=action.get('total_pages'),
                    completed_pages=action.get('completed_pages')
                )
                executed.append({
                    'type': action_type,
                    'status': 'success',
                    'message': (
                        f"已更新《{updated_course['title']}》进度为 "
                        f"{updated_course.get('course_completed_pages') or 0}/"
                        f"{updated_course.get('course_total_pages') or 0}"
                    ),
                    'course_id': updated_course['id']
                })

            elif action_type == 'bind_course_book':
                course = _find_course(
                    cursor,
                    current_user.id,
                    course_id=action.get('course_id'),
                    course_title=action.get('course_title')
                )
                if not course:
                    executed.append({
                        'type': action_type,
                        'status': 'failed',
                        'message': '未找到要绑定书籍的课程'
                    })
                    continue

                book = _find_book(
                    cursor,
                    current_user.id,
                    book_id=action.get('book_id'),
                    book_title=action.get('book_title')
                )
                if not book:
                    book_title = (action.get('book_title') or '').strip()
                    if not book_title:
                        executed.append({
                            'type': action_type,
                            'status': 'failed',
                            'message': '缺少书籍名称'
                        })
                        continue
                    book_id = _create_book(
                        cursor,
                        current_user.id,
                        title=book_title,
                        author=(action.get('book_author') or '').strip(),
                        total_pages=action.get('book_total_pages', 0),
                        description=(action.get('description') or '').strip()
                    )
                    book = {'id': book_id, 'title': book_title}

                _bind_course_book(cursor, current_user.id, course['id'], book['id'])
                executed.append({
                    'type': action_type,
                    'status': 'success',
                    'message': f"已将课程《{course['title']}》绑定到书籍《{book['title']}》",
                    'course_id': course['id'],
                    'book_id': book['id']
                })

            elif action_type == 'create_note':
                note_title = (action.get('title') or '').strip() or '学习笔记'
                note_content = (action.get('content') or '').strip()
                if not note_content:
                    executed.append({
                        'type': action_type,
                        'status': 'failed',
                        'message': '缺少笔记内容'
                    })
                    continue

                course = None
                if action.get('course_id') or action.get('course_title'):
                    course = _find_course(
                        cursor,
                        current_user.id,
                        course_id=action.get('course_id'),
                        course_title=action.get('course_title')
                    )
                note_id = _create_note(
                    cursor,
                    current_user.id,
                    title=note_title,
                    content=note_content,
                    video_id=course['id'] if course else None,
                    keywords=(action.get('keywords') or '').strip()
                )
                executed.append({
                    'type': action_type,
                    'status': 'success',
                    'message': f'已添加笔记《{note_title}》',
                    'note_id': note_id
                })

            elif action_type == 'create_wrong_book_entry':
                entry_title = (action.get('title') or '').strip() or '新的错题记录'
                entry_id, next_review_date = _create_wrong_book_entry(
                    cursor,
                    current_user.id,
                    title=entry_title,
                    course_name=(action.get('course_name') or '').strip(),
                    question_text=(action.get('question_text') or '').strip(),
                    wrong_answer=(action.get('wrong_answer') or '').strip(),
                    correct_answer=(action.get('correct_answer') or '').strip(),
                    knowledge_point=(action.get('knowledge_point') or '').strip(),
                    error_reason=(action.get('error_reason') or '').strip(),
                    mastery_level=action.get('mastery_level', 40)
                )
                executed.append({
                    'type': action_type,
                    'status': 'success',
                    'message': f'已加入错题本《{entry_title}》，下次复盘日期 {next_review_date}',
                    'entry_id': entry_id
                })

            elif action_type == 'start_pomodoro':
                pomodoro_result = _start_pomodoro(
                    db,
                    current_user.id,
                    task_name=(action.get('task_name') or '').strip(),
                    duration=action.get('duration', 25)
                )
                if not pomodoro_result.get('success'):
                    executed.append({
                        'type': action_type,
                        'status': 'failed',
                        'message': pomodoro_result.get('message') or '番茄钟启动失败'
                    })
                    continue
                executed.append({
                    'type': action_type,
                    'status': 'success',
                    'message': f"已启动 {pomodoro_result.get('duration', 25)} 分钟番茄钟：{pomodoro_result.get('task_name') or '专注学习'}",
                    'session_id': pomodoro_result.get('session_id')
                })

            elif action_type == 'create_study_plan':
                title = (action.get('title') or '').strip()
                if not title:
                    continue
                plan_id, start_date, end_date, target_hours = _create_study_plan(
                    cursor,
                    current_user.id,
                    title=title,
                    description=(action.get('description') or '').strip(),
                    duration_days=action.get('duration_days', 30),
                    daily_hours=action.get('daily_hours', 2)
                )
                executed.append({
                    'type': action_type,
                    'status': 'success',
                    'message': (
                        f'已创建学习计划《{title}》，周期 {start_date} 至 {end_date}，'
                        f'目标 {target_hours} 小时'
                    ),
                    'plan_id': plan_id
                })

        db.commit()

        answer_parts = []
        if planned.get('reply'):
            answer_parts.append(planned['reply'])
        if executed:
            answer_parts.append('已执行操作：')
            answer_parts.extend([f"- {item['message']}" for item in executed])

        answer = '\n'.join(answer_parts).strip()
        if not answer:
            answer = ai_service.ask_question(message, context)

        conversation_id = _save_conversation(current_user.id, f'[Agent] {message}', answer, context=context)
        return jsonify({
            'success': True,
            'answer': answer,
            'actions': executed,
            'conversation_id': conversation_id
        })
    except Exception as exc:
        db.rollback()
        return jsonify({'success': False, 'message': f'Agent 执行失败: {exc}'}), 500
    finally:
        cursor.close()


@ai_bp.route('/history')
@login_required
def history():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    offset = (page - 1) * per_page

    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT ac.*, v.title AS video_title, n.title AS note_title
        FROM ai_conversations ac
        LEFT JOIN videos v ON ac.video_id = v.id
        LEFT JOIN notes n ON ac.note_id = n.id
        WHERE ac.user_id = %s
        ORDER BY ac.created_at DESC
        LIMIT %s OFFSET %s
    """, (current_user.id, per_page, offset))
    conversations = cursor.fetchall()

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM ai_conversations
        WHERE user_id = %s
    """, (current_user.id,))
    total = cursor.fetchone()['total']
    cursor.close()

    return render_template(
        'ai/history.html',
        conversations=conversations,
        page=page,
        total=total,
        per_page=per_page
    )
