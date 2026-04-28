"""
Pomodoro sessions, focus statistics, and study-record synchronization.
"""
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional


class PomodoroService:
    """Keep focus sessions connected with courses and study plans."""

    WHITE_NOISE_TYPES = [
        'rain', 'coffee_shop', 'forest', 'ocean', 'piano',
        'fireplace', 'thunder', 'birds', 'wind', 'none'
    ]

    STATUS_WORKING = 'working'
    STATUS_BREAK = 'break'
    STATUS_COMPLETED = 'completed'
    STATUS_INTERRUPTED = 'interrupted'

    TASK_TYPE_CUSTOM = 'custom'
    TASK_TYPE_COURSE = 'course'
    TASK_TYPE_STUDY_PLAN = 'study_plan'
    VALID_TASK_TYPES = (TASK_TYPE_CUSTOM, TASK_TYPE_COURSE, TASK_TYPE_STUDY_PLAN)

    @staticmethod
    def _to_iso(value):
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if isinstance(value, Decimal):
            return float(value)
        return value

    @staticmethod
    def _normalize_row(row: Optional[Dict]) -> Optional[Dict]:
        if not row:
            return None
        normalized = dict(row)
        for key, value in list(normalized.items()):
            normalized[key] = PomodoroService._to_iso(value)
        return normalized

    @staticmethod
    def _get_plan(cursor, user_id: int, plan_id: int) -> Optional[Dict]:
        cursor.execute("""
            SELECT sp.id, sp.title, sp.target_hours, sp.completed_hours, sp.progress,
                   sp.status, sp.start_date, sp.end_date, sp.course_id,
                   v.title AS course_title
            FROM study_plans sp
            LEFT JOIN videos v ON v.id = sp.course_id AND v.user_id = sp.user_id
            WHERE sp.id = %s AND sp.user_id = %s
        """, (plan_id, user_id))
        return cursor.fetchone()

    @staticmethod
    def _get_course(cursor, user_id: int, course_id: int) -> Optional[Dict]:
        cursor.execute("""
            SELECT id, title, platform, is_manual_course,
                   course_total_pages, course_completed_pages
            FROM videos
            WHERE id = %s AND user_id = %s AND status = 'active'
        """, (course_id, user_id))
        return cursor.fetchone()

    @staticmethod
    def _get_or_create_free_focus_course(cursor, user_id: int) -> int:
        cursor.execute("""
            SELECT id
            FROM videos
            WHERE user_id = %s
              AND status = 'active'
              AND url = 'system://free-focus'
            LIMIT 1
        """, (user_id,))
        existing = cursor.fetchone()
        if existing:
            return existing['id']

        cursor.execute("""
            INSERT INTO videos
            (user_id, title, description, url, platform, duration, status,
             is_manual_course, course_total_pages, course_completed_pages, progress_updated_at)
            VALUES (%s, '自由专注', '未绑定课程或计划的专注记录', 'system://free-focus',
                    'system', 0, 'active', TRUE, 0, 0, NOW())
        """, (user_id,))
        return cursor.lastrowid

    @staticmethod
    def _get_plan_completed_minutes(cursor, user_id: int, plan_id: int) -> int:
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) AS total_minutes
            FROM study_records
            WHERE user_id = %s AND plan_id = %s
        """, (user_id, plan_id))
        row = cursor.fetchone() or {}
        return int(row.get('total_minutes') or 0)

    @staticmethod
    def _calculate_focus_minutes(session: Dict, allow_zero: bool = False) -> int:
        duration = int(session.get('duration') or 25)
        started_at = session.get('started_at')
        if not started_at:
            return 0 if allow_zero else max(1, duration)

        elapsed_seconds = max(0, int((datetime.now() - started_at).total_seconds()))
        elapsed_minutes = elapsed_seconds // 60
        if elapsed_seconds > 0 and elapsed_minutes == 0 and not allow_zero:
            elapsed_minutes = 1

        if session.get('timer_mode') == 'countdown':
            elapsed_minutes = min(duration, elapsed_minutes)

        return max(0 if allow_zero else 1, elapsed_minutes)

    @staticmethod
    def _resolve_target(cursor, user_id: int, session: Dict) -> Dict:
        task_type = session.get('task_type') or PomodoroService.TASK_TYPE_CUSTOM
        task_id = session.get('task_id')
        result = {
            'task_type': task_type,
            'course_id': None,
            'course_title': None,
            'plan_id': None,
            'plan_title': None
        }

        if task_type == PomodoroService.TASK_TYPE_STUDY_PLAN and task_id:
            plan = PomodoroService._get_plan(cursor, user_id, int(task_id))
            if plan:
                result['plan_id'] = plan['id']
                result['plan_title'] = plan['title']
                if plan.get('course_id'):
                    result['course_id'] = plan['course_id']
                    result['course_title'] = plan.get('course_title')

        elif task_type == PomodoroService.TASK_TYPE_COURSE and task_id:
            course = PomodoroService._get_course(cursor, user_id, int(task_id))
            if course:
                result['course_id'] = course['id']
                result['course_title'] = course['title']

        if not result['course_id']:
            result['course_id'] = PomodoroService._get_or_create_free_focus_course(cursor, user_id)
            result['course_title'] = '自由专注'

        return result

    @staticmethod
    def _record_study_minutes(cursor, user_id: int, session: Dict, focus_minutes: int) -> Dict:
        target = PomodoroService._resolve_target(cursor, user_id, session)
        plan_id = target.get('plan_id')
        if plan_id is None:
            cursor.execute("""
                SELECT id, duration, progress, plan_id
                FROM study_records
                WHERE user_id = %s
                  AND video_id = %s
                  AND study_date = CURDATE()
                  AND plan_id IS NULL
                LIMIT 1
            """, (user_id, target['course_id']))
        else:
            cursor.execute("""
                SELECT id, duration, progress, plan_id
                FROM study_records
                WHERE user_id = %s
                  AND video_id = %s
                  AND study_date = CURDATE()
                  AND plan_id = %s
                LIMIT 1
            """, (user_id, target['course_id'], plan_id))
        existing = cursor.fetchone()

        if existing:
            cursor.execute("""
                UPDATE study_records
                SET duration = duration + %s,
                    updated_at = NOW()
                WHERE id = %s
            """, (focus_minutes, existing['id']))
            record_id = existing['id']
        else:
            cursor.execute("""
                INSERT INTO study_records
                (user_id, video_id, plan_id, study_date, duration, progress, created_at)
                VALUES (%s, %s, %s, CURDATE(), %s, 0, NOW())
            """, (user_id, target['course_id'], plan_id, focus_minutes))
            record_id = cursor.lastrowid

        target['record_id'] = record_id
        target['focus_minutes'] = focus_minutes
        return target

    @staticmethod
    def _build_today_goal(current_session: Optional[Dict], today_minutes: int, week_focus_minutes: int) -> Dict:
        goal_type = (current_session or {}).get('goal_type') or 'normal'
        target_hours = float((current_session or {}).get('goal_target_hours') or 0)
        deadline = PomodoroService._to_iso((current_session or {}).get('goal_deadline'))
        tracked_minutes = today_minutes if goal_type == 'habit' else week_focus_minutes
        target_minutes = int(target_hours * 60) if target_hours else 0
        progress_percent = min(100, round(tracked_minutes / target_minutes * 100, 1)) if target_minutes else 0
        return {
            'goal_type': goal_type,
            'target_hours': target_hours,
            'deadline': deadline,
            'tracked_minutes': tracked_minutes,
            'target_minutes': target_minutes,
            'progress_percent': progress_percent
        }

    @staticmethod
    def sync_plan_progress(conn, user_id: int, plan_id: int) -> Optional[Dict]:
        cursor = conn.cursor()
        try:
            plan = PomodoroService._get_plan(cursor, user_id, plan_id)
            if not plan:
                return None

            completed_minutes = PomodoroService._get_plan_completed_minutes(cursor, user_id, plan_id)
            completed_hours = round(completed_minutes / 60, 1)
            target_hours = float(plan.get('target_hours') or 0)
            progress = min(100, round((completed_hours / target_hours) * 100, 1)) if target_hours > 0 else 0
            status = 'completed' if target_hours > 0 and progress >= 100 else plan.get('status') or 'active'

            cursor.execute("""
                UPDATE study_plans
                SET completed_hours = %s,
                    progress = %s,
                    status = %s,
                    completed_at = CASE
                        WHEN %s = 'completed' AND completed_at IS NULL THEN NOW()
                        ELSE completed_at
                    END
                WHERE id = %s AND user_id = %s
            """, (completed_hours, progress, status, status, plan_id, user_id))

            plan['completed_minutes'] = completed_minutes
            plan['completed_hours'] = completed_hours
            plan['progress'] = progress
            plan['status'] = status
            return PomodoroService._normalize_row(plan)
        finally:
            cursor.close()

    @staticmethod
    def hydrate_plans(conn, user_id: int, plans: List[Dict]) -> List[Dict]:
        cursor = conn.cursor()
        try:
            for plan in plans:
                completed_minutes = PomodoroService._get_plan_completed_minutes(cursor, user_id, plan['id'])
                completed_hours = round(completed_minutes / 60, 1)
                target_hours = float(plan.get('target_hours') or 0)
                plan['pomodoro_focus_minutes'] = completed_minutes
                plan['completed_hours'] = completed_hours
                plan['progress'] = min(100, round((completed_hours / target_hours) * 100, 1)) if target_hours > 0 else 0
            return plans
        finally:
            cursor.close()

    @staticmethod
    def start_pomodoro(conn, user_id: int, task_name: str = None,
                       task_type: str = 'custom', task_id: int = None,
                       duration: int = 25, white_noise: str = 'none',
                       timer_mode: str = 'countdown', goal_type: str = 'normal',
                       goal_target_hours=None, goal_deadline=None) -> Dict:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT id FROM pomodoro_sessions
                WHERE user_id = %s AND status IN ('working', 'break')
                ORDER BY created_at DESC
                LIMIT 1
            """, (user_id,))
            if cursor.fetchone():
                return {'success': False, 'message': '当前有进行中的专注，请先完成或中断'}

            task_type = task_type if task_type in PomodoroService.VALID_TASK_TYPES else PomodoroService.TASK_TYPE_CUSTOM
            if timer_mode not in ('countdown', 'countup', 'none'):
                timer_mode = 'countdown'
            if goal_type not in ('normal', 'deadline', 'habit'):
                goal_type = 'normal'

            plan = None
            course = None
            if task_type == PomodoroService.TASK_TYPE_STUDY_PLAN:
                try:
                    task_id = int(task_id)
                except (TypeError, ValueError):
                    return {'success': False, 'message': '请选择有效的学习计划'}
                plan = PomodoroService._get_plan(cursor, user_id, task_id)
                if not plan:
                    return {'success': False, 'message': '学习计划不存在'}
                task_name = task_name or plan['title']
            elif task_type == PomodoroService.TASK_TYPE_COURSE:
                try:
                    task_id = int(task_id)
                except (TypeError, ValueError):
                    return {'success': False, 'message': '请选择有效的课程'}
                course = PomodoroService._get_course(cursor, user_id, task_id)
                if not course:
                    return {'success': False, 'message': '课程不存在'}
                task_name = task_name or course['title']
            else:
                task_id = None

            cursor.execute("""
                INSERT INTO pomodoro_sessions
                (user_id, task_name, task_type, task_id, duration, status, started_at, white_noise,
                 timer_mode, goal_type, goal_target_hours, goal_deadline)
                VALUES (%s, %s, %s, %s, %s, %s, NOW(), %s, %s, %s, %s, %s)
            """, (
                user_id,
                task_name or '专注学习',
                task_type,
                task_id,
                duration,
                PomodoroService.STATUS_WORKING,
                white_noise,
                timer_mode,
                goal_type,
                goal_target_hours or None,
                goal_deadline or None
            ))
            session_id = cursor.lastrowid
            conn.commit()

            return {
                'success': True,
                'session_id': session_id,
                'task_name': task_name or '专注学习',
                'task_type': task_type,
                'task_id': task_id,
                'plan_title': plan['title'] if plan else None,
                'course_id': (plan or {}).get('course_id') or (course or {}).get('id'),
                'course_title': (course or plan or {}).get('course_title') or (course or {}).get('title'),
                'remaining_hours': round(max(float((plan or {}).get('target_hours') or 0) - float((plan or {}).get('completed_hours') or 0), 0), 1) if plan else None,
                'duration': duration,
                'white_noise': white_noise,
                'timer_mode': timer_mode,
                'goal_type': goal_type,
                'goal_target_hours': goal_target_hours,
                'goal_deadline': str(goal_deadline) if goal_deadline else None,
                'plan_end_date': PomodoroService._to_iso((plan or {}).get('end_date')),
                'started_at': datetime.now().isoformat()
            }
        except Exception as exc:
            conn.rollback()
            return {'success': False, 'message': str(exc)}
        finally:
            cursor.close()

    @staticmethod
    def complete_pomodoro(conn, session_id: int, user_id: int) -> Dict:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT * FROM pomodoro_sessions
                WHERE id = %s AND user_id = %s
            """, (session_id, user_id))
            session = cursor.fetchone()

            if not session:
                return {'success': False, 'message': '专注记录不存在'}
            if session['status'] != PomodoroService.STATUS_WORKING:
                return {'success': False, 'message': '当前专注不能重复完成'}

            focus_minutes = PomodoroService._calculate_focus_minutes(session)

            study_record = PomodoroService._record_study_minutes(cursor, user_id, session, focus_minutes)

            cursor.execute("""
                UPDATE pomodoro_sessions
                SET status = %s, completed_at = NOW()
                WHERE id = %s
            """, (PomodoroService.STATUS_COMPLETED, session_id))

            PomodoroService._upsert_daily_statistics(
                cursor,
                user_id=user_id,
                stat_date=date.today(),
                completed_delta=1,
                interrupted_delta=0,
                focus_time_delta=focus_minutes
            )

            cursor.execute("""
                UPDATE users
                SET exp = exp + %s
                WHERE id = %s
            """, (max(10, focus_minutes * 2), user_id))

            plan_progress = None
            if study_record.get('plan_id'):
                plan_progress = PomodoroService.sync_plan_progress(conn, user_id, study_record['plan_id'])

            conn.commit()
            return {
                'success': True,
                'message': '已记录本次专注',
                'exp_gained': max(10, focus_minutes * 2),
                'focus_minutes': focus_minutes,
                'study_record': study_record,
                'plan_progress': plan_progress
            }
        except Exception as exc:
            conn.rollback()
            return {'success': False, 'message': str(exc)}
        finally:
            cursor.close()

    @staticmethod
    def interrupt_pomodoro(conn, session_id: int, user_id: int) -> Dict:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT * FROM pomodoro_sessions
                WHERE id = %s AND user_id = %s AND status = %s
            """, (session_id, user_id, PomodoroService.STATUS_WORKING))
            session = cursor.fetchone()

            if not session:
                return {'success': False, 'message': '专注记录不存在或已结束'}

            focus_minutes = PomodoroService._calculate_focus_minutes(session, allow_zero=True)

            cursor.execute("""
                UPDATE pomodoro_sessions
                SET status = %s,
                    interruption_count = interruption_count + 1,
                    completed_at = NOW()
                WHERE id = %s AND user_id = %s AND status = %s
            """, (
                PomodoroService.STATUS_INTERRUPTED,
                session_id,
                user_id,
                PomodoroService.STATUS_WORKING
            ))

            PomodoroService._upsert_daily_statistics(
                cursor,
                user_id=user_id,
                stat_date=date.today(),
                completed_delta=0,
                interrupted_delta=1,
                focus_time_delta=focus_minutes
            )
            conn.commit()
            return {'success': True, 'message': '已中断本次专注', 'focus_minutes': focus_minutes}
        except Exception as exc:
            conn.rollback()
            return {'success': False, 'message': str(exc)}
        finally:
            cursor.close()

    @staticmethod
    def get_current_session(conn, user_id: int) -> Optional[Dict]:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT * FROM pomodoro_sessions
                WHERE user_id = %s AND status IN ('working', 'break')
                ORDER BY created_at DESC
                LIMIT 1
            """, (user_id,))
            session = cursor.fetchone()
            if not session:
                return None

            started_at = session.get('started_at')
            if started_at:
                elapsed = (datetime.now() - started_at).total_seconds() / 60
                session['elapsed_minutes'] = max(0, int(elapsed))
                session['remaining_minutes'] = max(0, int(session['duration'] or 0) - int(elapsed))
            else:
                session['elapsed_minutes'] = 0
                session['remaining_minutes'] = session.get('duration') or 25

            if session.get('task_type') == PomodoroService.TASK_TYPE_STUDY_PLAN and session.get('task_id'):
                plan = PomodoroService._get_plan(cursor, user_id, session['task_id'])
                if plan:
                    session['plan_title'] = plan['title']
                    session['plan_status'] = plan['status']
                    session['course_id'] = plan.get('course_id')
                    session['course_title'] = plan.get('course_title')
                    session['target_hours'] = float(plan.get('target_hours') or 0)
                    session['completed_hours'] = round(PomodoroService._get_plan_completed_minutes(cursor, user_id, plan['id']) / 60, 1)
                    session['remaining_hours'] = round(max(session['target_hours'] - session['completed_hours'], 0), 1)
                    session['plan_end_date'] = plan.get('end_date')
            elif session.get('task_type') == PomodoroService.TASK_TYPE_COURSE and session.get('task_id'):
                course = PomodoroService._get_course(cursor, user_id, session['task_id'])
                if course:
                    session['course_id'] = course['id']
                    session['course_title'] = course['title']
                    total_pages = int(course.get('course_total_pages') or 0)
                    completed_pages = int(course.get('course_completed_pages') or 0)
                    session['course_progress_percent'] = round((completed_pages / total_pages) * 100, 1) if total_pages else 0

            return PomodoroService._normalize_row(session)
        finally:
            cursor.close()

    @staticmethod
    def get_statistics(conn, user_id: int, days: int = 7) -> Dict:
        cursor = conn.cursor()
        try:
            start_date = date.today() - timedelta(days=days - 1)
            cursor.execute("""
                SELECT stat_date, completed_count, interrupted_count, total_focus_time
                FROM pomodoro_statistics
                WHERE user_id = %s AND stat_date >= %s
                ORDER BY stat_date
            """, (user_id, start_date))
            rows = [PomodoroService._normalize_row(row) for row in cursor.fetchall()]

            total_completed = sum((row.get('completed_count') or 0) for row in rows)
            total_interrupted = sum((row.get('interrupted_count') or 0) for row in rows)
            total_focus_time = sum((row.get('total_focus_time') or 0) for row in rows)

            cursor.execute("""
                SELECT MAX(continuous_days) AS max_continuous
                FROM pomodoro_statistics
                WHERE user_id = %s
            """, (user_id,))
            streak_row = cursor.fetchone() or {}

            return {
                'daily_stats': rows,
                'total_completed': total_completed,
                'total_interrupted': total_interrupted,
                'total_focus_time': total_focus_time,
                'max_continuous_days': streak_row.get('max_continuous') or 0,
                'completion_rate': round(
                    total_completed / (total_completed + total_interrupted) * 100, 1
                ) if (total_completed + total_interrupted) > 0 else 0
            }
        finally:
            cursor.close()

    @staticmethod
    def get_summary(conn, user_id: int) -> Dict:
        cursor = conn.cursor()
        try:
            today = date.today()
            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) AS total
                FROM study_records
                WHERE user_id = %s AND study_date = CURDATE()
            """, (user_id,))
            today_minutes = int((cursor.fetchone() or {}).get('total') or 0)

            cursor.execute("""
                SELECT COALESCE(SUM(duration), 0) AS total
                FROM study_records
                WHERE user_id = %s AND study_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            """, (user_id,))
            week_minutes = int((cursor.fetchone() or {}).get('total') or 0)

            cursor.execute("""
                SELECT DISTINCT study_date
                FROM study_records
                WHERE user_id = %s
                ORDER BY study_date DESC
                LIMIT 365
            """, (user_id,))
            dates = [row['study_date'] for row in cursor.fetchall()]
            streak_days = 0
            for index, item in enumerate(dates):
                if item == today - timedelta(days=index):
                    streak_days += 1
                else:
                    break

            cursor.execute("""
                SELECT study_date, COALESCE(SUM(duration), 0) AS total_minutes
                FROM study_records
                WHERE user_id = %s AND study_date >= DATE_SUB(CURDATE(), INTERVAL 21 DAY)
                GROUP BY study_date
                ORDER BY study_date ASC
            """, (user_id,))
            heat_rows = cursor.fetchall()
            heat_map = {row['study_date']: int(row['total_minutes'] or 0) for row in heat_rows}
            habit_grid = []
            for index in range(21):
                day = today - timedelta(days=20 - index)
                minutes = heat_map.get(day, 0)
                habit_grid.append({
                    'date': day.isoformat(),
                    'label': day.strftime('%m-%d'),
                    'minutes': minutes,
                    'intensity': min(100, minutes * 2)
                })

            cursor.execute("""
                SELECT sp.id, sp.title, sp.target_hours, sp.completed_hours, sp.progress,
                       sp.status, sp.start_date, sp.end_date, sp.course_id,
                       v.title AS course_title
                FROM study_plans sp
                LEFT JOIN videos v ON v.id = sp.course_id AND v.user_id = sp.user_id
                WHERE sp.user_id = %s AND sp.status = 'active'
                ORDER BY sp.end_date ASC, sp.created_at DESC
                LIMIT 8
            """, (user_id,))
            active_plans = []
            for plan in cursor.fetchall():
                completed_minutes = PomodoroService._get_plan_completed_minutes(cursor, user_id, plan['id'])
                target_hours = float(plan.get('target_hours') or 0)
                completed_hours = round(completed_minutes / 60, 1)
                active_plans.append({
                    'id': plan['id'],
                    'title': plan['title'],
                    'course_id': plan.get('course_id'),
                    'course_title': plan.get('course_title'),
                    'target_hours': float(plan.get('target_hours') or 0),
                    'completed_hours': completed_hours,
                    'remaining_hours': round(max(target_hours - completed_hours, 0), 1),
                    'progress': min(100, round((completed_hours / target_hours) * 100, 1)) if target_hours else 0,
                    'start_date': PomodoroService._to_iso(plan.get('start_date')),
                    'end_date': PomodoroService._to_iso(plan.get('end_date'))
                })

            cursor.execute("""
                SELECT id, title, platform, is_manual_course,
                       course_total_pages, course_completed_pages
                FROM videos
                WHERE user_id = %s AND status = 'active'
                ORDER BY updated_at DESC, created_at DESC
                LIMIT 20
            """, (user_id,))
            courses = []
            for course in cursor.fetchall():
                total_pages = int(course.get('course_total_pages') or 0)
                completed_pages = int(course.get('course_completed_pages') or 0)
                courses.append({
                    'id': course['id'],
                    'title': course['title'],
                    'platform': course.get('platform'),
                    'is_manual_course': bool(course.get('is_manual_course')),
                    'progress_percent': round((completed_pages / total_pages) * 100, 1) if total_pages else 0
                })

            cursor.execute("""
                SELECT ps.id, ps.task_name, ps.task_type, ps.task_id, ps.duration,
                       ps.timer_mode, ps.goal_type, ps.goal_target_hours, ps.goal_deadline,
                       ps.status, ps.started_at, ps.completed_at,
                       sp.title AS plan_title,
                       COALESCE(vp.title, vc.title) AS course_title
                FROM pomodoro_sessions ps
                LEFT JOIN study_plans sp
                    ON ps.task_type = 'study_plan' AND ps.task_id = sp.id AND sp.user_id = ps.user_id
                LEFT JOIN videos vp
                    ON sp.course_id = vp.id AND vp.user_id = ps.user_id
                LEFT JOIN videos vc
                    ON ps.task_type = 'course' AND ps.task_id = vc.id AND vc.user_id = ps.user_id
                WHERE ps.user_id = %s
                ORDER BY ps.created_at DESC
                LIMIT 8
            """, (user_id,))
            recent_sessions = [PomodoroService._normalize_row(row) for row in cursor.fetchall()]

            stats = PomodoroService.get_statistics(conn, user_id, 7)
            current_session = PomodoroService.get_current_session(conn, user_id)
            today_goal = PomodoroService._build_today_goal(
                current_session,
                today_minutes=today_minutes,
                week_focus_minutes=int(stats.get('total_focus_time') or 0)
            )

            return {
                'today_minutes': today_minutes,
                'week_minutes': week_minutes,
                'streak_days': streak_days,
                'today_goal': today_goal,
                'pomodoro_stats': stats,
                'current_session': current_session,
                'habit_grid': habit_grid,
                'active_plans': active_plans,
                'courses': courses,
                'recent_sessions': recent_sessions
            }
        finally:
            cursor.close()

    @staticmethod
    def get_leaderboard(conn, period: str = 'weekly', limit: int = 10) -> List[Dict]:
        cursor = conn.cursor()
        try:
            today = date.today()
            if period == 'daily':
                start_date = today
            elif period == 'weekly':
                start_date = today - timedelta(days=today.weekday())
            else:
                start_date = today.replace(day=1)

            cursor.execute("""
                SELECT
                    u.id,
                    u.username,
                    u.nickname,
                    u.avatar,
                    SUM(ps.completed_count) AS total_completed,
                    SUM(ps.total_focus_time) AS total_focus_time
                FROM users u
                JOIN pomodoro_statistics ps ON u.id = ps.user_id
                WHERE ps.stat_date >= %s
                GROUP BY u.id, u.username, u.nickname, u.avatar
                ORDER BY total_completed DESC, total_focus_time DESC
                LIMIT %s
            """, (start_date, limit))
            return cursor.fetchall()
        finally:
            cursor.close()

    @staticmethod
    def _upsert_daily_statistics(cursor, user_id: int, stat_date: date,
                                 completed_delta: int, interrupted_delta: int,
                                 focus_time_delta: int) -> None:
        previous_days = PomodoroService._calculate_continuous_days(cursor, user_id, stat_date)
        cursor.execute("""
            INSERT INTO pomodoro_statistics
            (user_id, stat_date, completed_count, interrupted_count, total_focus_time, continuous_days)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                completed_count = completed_count + VALUES(completed_count),
                interrupted_count = interrupted_count + VALUES(interrupted_count),
                total_focus_time = total_focus_time + VALUES(total_focus_time),
                continuous_days = GREATEST(continuous_days, VALUES(continuous_days))
        """, (
            user_id,
            stat_date,
            completed_delta,
            interrupted_delta,
            focus_time_delta,
            previous_days
        ))

    @staticmethod
    def _calculate_continuous_days(cursor, user_id: int, stat_date: date) -> int:
        yesterday = stat_date - timedelta(days=1)
        cursor.execute("""
            SELECT continuous_days
            FROM pomodoro_statistics
            WHERE user_id = %s AND stat_date = %s
        """, (user_id, yesterday))
        previous = cursor.fetchone()
        return (previous.get('continuous_days') or 0) + 1 if previous else 1
