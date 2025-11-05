"""
学习时间追踪服务
"""
from datetime import datetime, timedelta
import time


class StudyTracker:
    """学习时间追踪器"""
    
    def __init__(self, get_db_func=None):
        """
        初始化学习追踪器
        
        Args:
            get_db_func: 获取数据库连接的函数（每次调用返回活跃连接）
        """
        self.get_db_func = get_db_func
        self.active_sessions = {}  # {user_id: {video_id: start_time}}
    
    def start_session(self, user_id, video_id):
        """开始学习会话"""
        if user_id not in self.active_sessions:
            self.active_sessions[user_id] = {}
        
        self.active_sessions[user_id][video_id] = {
            'start_time': datetime.now(),
            'last_update': datetime.now()
        }
        
        return True
    
    def update_session(self, user_id, video_id):
        """更新会话活跃时间"""
        if user_id in self.active_sessions and video_id in self.active_sessions[user_id]:
            self.active_sessions[user_id][video_id]['last_update'] = datetime.now()
            return True
        return False
    
    def end_session(self, user_id, video_id, progress=0):
        """结束学习会话并记录时长"""
        if user_id not in self.active_sessions or video_id not in self.active_sessions[user_id]:
            return False
        
        session = self.active_sessions[user_id][video_id]
        start_time = session['start_time']
        end_time = datetime.now()
        
        # 计算实际学习时长(分钟)
        duration_seconds = (end_time - start_time).total_seconds()
        duration_minutes = round(duration_seconds / 60)
        
        # 防止异常长时间(超过4小时认为是忘记关闭)
        if duration_minutes > 240:
            duration_minutes = 30  # 默认记录30分钟
        
        # 至少记录1分钟
        if duration_minutes < 1:
            duration_minutes = 1
        
        # 获取新鲜的数据库连接
        db = self.get_db_func() if self.get_db_func else None
        if not db:
            return False
        
        cursor = db.cursor()
        
        try:
            # 检查今天是否已有该视频的学习记录
            cursor.execute("""
                SELECT id, duration FROM study_records
                WHERE user_id = %s AND video_id = %s AND study_date = CURDATE()
            """, (user_id, video_id))
            
            existing = cursor.fetchone()
            
            if existing:
                # 累加到现有记录
                new_duration = existing['duration'] + duration_minutes
                cursor.execute("""
                    UPDATE study_records
                    SET duration = %s, progress = %s
                    WHERE id = %s
                """, (new_duration, progress, existing['id']))
            else:
                # 创建新记录
                cursor.execute("""
                    INSERT INTO study_records 
                    (user_id, video_id, study_date, duration, progress, created_at)
                    VALUES (%s, %s, CURDATE(), %s, %s, NOW())
                """, (user_id, video_id, duration_minutes, progress))
            
            # 更新用户总学习时长和经验值
            cursor.execute("""
                UPDATE users 
                SET total_study_time = total_study_time + %s,
                    experience = experience + %s
                WHERE id = %s
            """, (duration_minutes, duration_minutes * 2, user_id))  # 每分钟获得2经验
            
            # 检查是否需要升级
            cursor.execute("SELECT level, experience FROM users WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            
            if user:
                new_level = self._calculate_level(user['experience'])
                if new_level > user['level']:
                    cursor.execute("""
                        UPDATE users SET level = %s WHERE id = %s
                    """, (new_level, user_id))
            
            db.commit()
            
            # 移除会话
            del self.active_sessions[user_id][video_id]
            
            return {
                'duration': duration_minutes,
                'experience_gained': duration_minutes * 2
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
        """清理超时的会话"""
        now = datetime.now()
        cleaned = 0
        
        for user_id in list(self.active_sessions.keys()):
            for video_id in list(self.active_sessions[user_id].keys()):
                session = self.active_sessions[user_id][video_id]
                last_update = session['last_update']
                
                # 超过30分钟没更新,自动结束会话
                if (now - last_update).total_seconds() > timeout_minutes * 60:
                    self.end_session(user_id, video_id)
                    cleaned += 1
        
        return cleaned
    
    def _calculate_level(self, experience):
        """根据经验值计算等级"""
        # 等级公式: 等级 = floor(sqrt(经验值 / 100))
        import math
        level = int(math.sqrt(experience / 100)) + 1
        return min(level, 100)  # 最高100级
    
    def get_today_study_time(self, user_id):
        """获取今日学习时长"""
        db = self.get_db_func() if self.get_db_func else None
        if not db:
            return 0
        
        cursor = db.cursor()
        
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) as total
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
            SELECT COALESCE(SUM(duration), 0) as total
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
        
        # 检查连续性
        streak = 0
        today = datetime.now().date()
        
        for i, record in enumerate(dates):
            expected_date = today - timedelta(days=i)
            if record['study_date'] == expected_date:
                streak += 1
            else:
                break
        
        return streak


# 全局学习追踪器实例
_study_tracker = None


def get_study_tracker(get_db_func):
    """
    获取学习追踪器实例（单例模式）
    
    Args:
        get_db_func: 获取数据库连接的函数（每次调用返回活跃连接）
    """
    global _study_tracker
    if _study_tracker is None:
        _study_tracker = StudyTracker(get_db_func)
    # 更新 get_db 函数引用（以防变化）
    _study_tracker.get_db_func = get_db_func
    return _study_tracker
