"""
番茄钟服务。
"""
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional


class PomodoroService:
    """提供番茄钟会话、统计与学习计划联动能力。"""

    WHITE_NOISE_TYPES = [
        'rain', 'coffee_shop', 'forest', 'ocean', 'piano',
        'fireplace', 'thunder', 'birds', 'wind', 'none'
    ]

    STATUS_WORKING = 'working'
    STATUS_BREAK = 'break'
    STATUS_COMPLETED = 'completed'
    STATUS_INTERRUPTED = 'interrupted'

    TASK_TYPE_CUSTOM = 'custom'
    TASK_TYPE_STUDY_PLAN = 'study_plan'

    @staticmethod
    def _get_plan(cursor, user_id: int, plan_id: int) -> Optional[Dict]:
        cursor.execute("""
            SELECT id, title, target_hours, completed_hours, progress, status
            FROM study_plans
            WHERE id = %s AND user_id = %s
        """, (plan_id, user_id))
        return cursor.fetchone()

    @staticmethod
    def _get_plan_completed_minutes(cursor, user_id: int, plan_id: int) -> int:
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) AS total_minutes
            FROM study_records
            WHERE user_id = %s AND plan_id = %s
        """, (user_id, plan_id))
        study_row = cursor.fetchone() or {}

        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) AS total_minutes
            FROM pomodoro_sessions
            WHERE user_id = %s
              AND task_type = %s
              AND task_id = %s
              AND status = %s
        """, (
            user_id,
            PomodoroService.TASK_TYPE_STUDY_PLAN,
            plan_id,
            PomodoroService.STATUS_COMPLETED
        ))
        pomodoro_row = cursor.fetchone() or {}

        return int(study_row.get('total_minutes') or 0) + int(pomodoro_row.get('total_minutes') or 0)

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

            cursor.execute("""
                UPDATE study_plans
                SET completed_hours = %s,
                    progress = %s
                WHERE id = %s AND user_id = %s
            """, (completed_hours, progress, plan_id, user_id))

            plan['completed_minutes'] = completed_minutes
            plan['completed_hours'] = completed_hours
            plan['progress'] = progress
            return plan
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
            active_session = cursor.fetchone()

            if active_session:
                return {
                    'success': False,
                    'message': '当前还有进行中的番茄钟，请先完成或中断它'
                }

            if task_type not in (PomodoroService.TASK_TYPE_CUSTOM, PomodoroService.TASK_TYPE_STUDY_PLAN):
                return {'success': False, 'message': '不支持的番茄钟任务类型'}

            if timer_mode not in ('countdown', 'countup', 'none'):
                timer_mode = 'countdown'
            if goal_type not in ('normal', 'deadline', 'habit'):
                goal_type = 'normal'

            plan = None
            if task_type == PomodoroService.TASK_TYPE_STUDY_PLAN:
                try:
                    task_id = int(task_id)
                except (TypeError, ValueError):
                    return {'success': False, 'message': '学习计划不存在'}

                plan = PomodoroService._get_plan(cursor, user_id, task_id)
                if not plan:
                    return {'success': False, 'message': '学习计划不存在'}
                task_name = task_name or plan['title']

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
                goal_target_hours,
                goal_deadline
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
                'duration': duration,
                'white_noise': white_noise,
                'timer_mode': timer_mode,
                'goal_type': goal_type,
                'goal_target_hours': goal_target_hours,
                'goal_deadline': str(goal_deadline) if goal_deadline else None,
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
                return {'success': False, 'message': '会话不存在'}
            if session['status'] != PomodoroService.STATUS_WORKING:
                return {'success': False, 'message': '当前会话状态不允许完成'}

            cursor.execute("""
                UPDATE pomodoro_sessions
                SET status = %s, completed_at = NOW()
                WHERE id = %s
            """, (PomodoroService.STATUS_COMPLETED, session_id))

            focus_minutes = session['duration']
            if session.get('timer_mode') in ('countup', 'none') and session.get('started_at'):
                focus_minutes = max(1, int((datetime.now() - session['started_at']).total_seconds() // 60))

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
                SET exp = exp + 10
                WHERE id = %s
            """, (user_id,))

            plan_progress = None
            if session.get('task_type') == PomodoroService.TASK_TYPE_STUDY_PLAN and session.get('task_id'):
                plan_progress = PomodoroService.sync_plan_progress(conn, user_id, session['task_id'])

            conn.commit()
            return {
                'success': True,
                'message': '番茄钟已完成，获得 10 点经验',
                'exp_gained': 10,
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

            if cursor.rowcount == 0:
                return {'success': False, 'message': '会话不存在或状态不正确'}

            PomodoroService._upsert_daily_statistics(
                cursor,
                user_id=user_id,
                stat_date=date.today(),
                completed_delta=0,
                interrupted_delta=1,
                focus_time_delta=0
            )
            conn.commit()
            return {'success': True, 'message': '番茄钟已中断'}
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
                session['remaining_minutes'] = max(0, session['duration'] - int(elapsed))
            else:
                session['elapsed_minutes'] = 0
                session['remaining_minutes'] = session['duration']

            if session.get('task_type') == PomodoroService.TASK_TYPE_STUDY_PLAN and session.get('task_id'):
                plan = PomodoroService._get_plan(cursor, user_id, session['task_id'])
                if plan:
                    session['plan_title'] = plan['title']
                    session['plan_status'] = plan['status']

            return session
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
            rows = cursor.fetchall()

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
                    total_completed / (total_completed + total_interrupted) * 100, 2
                ) if (total_completed + total_interrupted) > 0 else 0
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
