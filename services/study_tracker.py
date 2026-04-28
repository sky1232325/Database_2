"""
学习时间追踪服务
"""
from datetime import datetime, timedelta


class StudyTracker:
    """学习时间追踪器"""

    def __init__(self, get_db_func=None):
        """
        初始化学习追踪器

        Args:
            get_db_func: 获取数据库连接的函数
        """
        self.get_db_func = get_db_func
        self.active_sessions = {}  # {user_id: {video_id: session_data}}

    def start_session(self, user_id, video_id, episode_id=None):
        """开始学习会话"""
        if user_id not in self.active_sessions:
            self.active_sessions[user_id] = {}

        now = datetime.now()
        self.active_sessions[user_id][video_id] = {
            'start_time': now,
            'last_update': now,
            'tracked_seconds': 0,
            'episode_id': episode_id
        }
        return True

    def update_session(self, user_id, video_id, duration_seconds=None, episode_id=None):
        """更新会话心跳和已播放时长"""
        if user_id not in self.active_sessions or video_id not in self.active_sessions[user_id]:
            return False

        session = self.active_sessions[user_id][video_id]
        session['last_update'] = datetime.now()

        if duration_seconds is not None:
            try:
                session['tracked_seconds'] = max(
                    int(session.get('tracked_seconds') or 0),
                    max(0, int(duration_seconds))
                )
            except (TypeError, ValueError):
                pass

        if episode_id is not None:
            session['episode_id'] = episode_id

        return True

    def end_session(self, user_id, video_id, progress=0, duration_seconds=None):
        """结束学习会话并记录时长"""
        if user_id not in self.active_sessions or video_id not in self.active_sessions[user_id]:
            return False

        session = self.active_sessions[user_id][video_id]
        end_time = datetime.now()

        tracked_seconds = 0
        try:
            tracked_seconds = int(session.get('tracked_seconds') or 0)
        except (TypeError, ValueError):
            tracked_seconds = 0

        actual_seconds = max(0, int(duration_seconds or 0), tracked_seconds)
        if actual_seconds <= 0:
            actual_seconds = int((end_time - session['start_time']).total_seconds())

        if actual_seconds > 240 * 60:
            actual_seconds = 30 * 60

        db = self.get_db_func() if self.get_db_func else None
        if not db:
            return False

        cursor = db.cursor()

        try:
            cursor.execute("""
                SELECT id, duration
                FROM study_records
                WHERE user_id = %s AND video_id = %s AND study_date = CURDATE()
            """, (user_id, video_id))
            existing = cursor.fetchone()

            existing_minutes = int(existing['duration']) if existing else 0
            total_seconds = existing_minutes * 60 + actual_seconds
            total_minutes = max(1, round(total_seconds / 60))
            added_minutes = max(total_minutes - existing_minutes, 0)

            if existing:
                cursor.execute("""
                    UPDATE study_records
                    SET duration = %s, progress = %s
                    WHERE id = %s
                """, (total_minutes, progress, existing['id']))
            else:
                cursor.execute("""
                    INSERT INTO study_records
                    (user_id, video_id, study_date, duration, progress, created_at)
                    VALUES (%s, %s, CURDATE(), %s, %s, NOW())
                """, (user_id, video_id, total_minutes, progress))

            if added_minutes > 0:
                cursor.execute("""
                    UPDATE users
                    SET exp = exp + %s
                    WHERE id = %s
                """, (added_minutes * 2, user_id))

            cursor.execute("SELECT level, exp FROM users WHERE id = %s", (user_id,))
            user = cursor.fetchone()

            if user:
                new_level = self._calculate_level(user['exp'])
                if new_level > user['level']:
                    cursor.execute("""
                        UPDATE users
                        SET level = %s
                        WHERE id = %s
                    """, (new_level, user_id))

            db.commit()
            del self.active_sessions[user_id][video_id]

            return {
                'duration': total_minutes,
                'added_minutes': added_minutes,
                'session_seconds': actual_seconds,
                'experience_gained': added_minutes * 2
            }

        except Exception as e:
            db.rollback()
            print(f"保存学习记录失败: {e}")
            return False
        finally:
            cursor.close()

    def get_active_sessions(self, user_id):
        """获取用户的活跃会话"""
        if user_id in self.active_sessions:
            return self.active_sessions[user_id]
        return {}

    def cleanup_stale_sessions(self, timeout_minutes=30):
        """清理超时未更新的会话"""
        now = datetime.now()
        cleaned = 0

        for user_id in list(self.active_sessions.keys()):
            for video_id in list(self.active_sessions[user_id].keys()):
                session = self.active_sessions[user_id][video_id]
                last_update = session['last_update']

                if (now - last_update).total_seconds() > timeout_minutes * 60:
                    self.end_session(
                        user_id,
                        video_id,
                        duration_seconds=session.get('tracked_seconds')
                    )
                    cleaned += 1

        return cleaned

    def _calculate_level(self, experience):
        """根据经验值计算等级"""
        import math

        level = int(math.sqrt(experience / 100)) + 1
        return min(level, 100)

    def get_today_study_time(self, user_id):
        """获取今日学习时长"""
        db = self.get_db_func() if self.get_db_func else None
        if not db:
            return 0

        cursor = db.cursor()
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) AS total
            FROM study_records
            WHERE user_id = %s AND study_date = CURDATE()
        """, (user_id,))
        result = cursor.fetchone()
        cursor.close()
        return result['total'] if result else 0

    def get_week_study_time(self, user_id):
        """获取本周学习时长"""
        db = self.get_db_func() if self.get_db_func else None
        if not db:
            return 0

        cursor = db.cursor()
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) AS total
            FROM study_records
            WHERE user_id = %s
              AND study_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        """, (user_id,))
        result = cursor.fetchone()
        cursor.close()
        return result['total'] if result else 0

    def get_study_streak(self, user_id):
        """获取连续学习天数"""
        db = self.get_db_func() if self.get_db_func else None
        if not db:
            return 0

        cursor = db.cursor()
        cursor.execute("""
            SELECT DISTINCT study_date
            FROM study_records
            WHERE user_id = %s
            ORDER BY study_date DESC
            LIMIT 365
        """, (user_id,))
        dates = cursor.fetchall()
        cursor.close()

        if not dates:
            return 0

        streak = 0
        today = datetime.now().date()
        for index, record in enumerate(dates):
            expected_date = today - timedelta(days=index)
            if record['study_date'] == expected_date:
                streak += 1
            else:
                break

        return streak


_study_tracker = None


def get_study_tracker(get_db_func):
    """获取学习追踪器实例（单例模式）"""
    global _study_tracker
    if _study_tracker is None:
        _study_tracker = StudyTracker(get_db_func)
    _study_tracker.get_db_func = get_db_func
    return _study_tracker
