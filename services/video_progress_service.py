"""
视频播放进度服务
处理播放进度记录、剧集管理等
"""

class VideoProgressService:
    """视频播放进度服务类"""
    
    def __init__(self, db):
        self.db = db
    
    def save_progress(self, user_id, video_id, current_position, total_duration, episode_id=None):
        """
        保存播放进度
        
        Args:
            user_id: 用户ID
            video_id: 视频ID
            current_position: 当前播放位置(秒)
            total_duration: 总时长(秒)
            episode_id: 剧集ID(可选)
        """
        cursor = self.db.cursor()
        
        try:
            # 计算进度百分比
            current_position = max(0, int(current_position or 0))
            total_duration = max(0, int(total_duration or 0))
            progress_percent = (current_position / total_duration * 100) if total_duration > 0 else 0
            is_completed = progress_percent >= 90  # 90%以上视为完成
            
            # 检查是否已有记录
            cursor.execute("""
                SELECT id, watch_count FROM video_progress
                WHERE user_id = %s AND video_id = %s AND 
                      (episode_id = %s OR (episode_id IS NULL AND %s IS NULL))
            """, (user_id, video_id, episode_id, episode_id))
            
            existing = cursor.fetchone()
            
            if existing:
                # 更新现有记录
                cursor.execute("""
                    UPDATE video_progress
                    SET current_position = %s,
                        total_duration = %s,
                        progress_percent = %s,
                        is_completed = %s,
                        last_watch_time = NOW()
                    WHERE id = %s
                """, (current_position, total_duration, progress_percent, is_completed, existing['id']))
            else:
                # 插入新记录
                cursor.execute("""
                    INSERT INTO video_progress 
                    (user_id, video_id, episode_id, current_position, total_duration, 
                     progress_percent, is_completed, watch_count)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (user_id, video_id, episode_id, current_position, total_duration, 
                      progress_percent, is_completed, 1))
            
            self.db.commit()
            return True
            
        except Exception as e:
            self.db.rollback()
            return False
        finally:
            cursor.close()
    
    def get_progress(self, user_id, video_id, episode_id=None):
        """
        获取播放进度
        
        Returns:
            dict: 包含current_position, progress_percent等信息
        """
        cursor = self.db.cursor()
        
        try:
            cursor.execute("""
                SELECT current_position, total_duration, progress_percent, 
                       is_completed, watch_count, last_watch_time
                FROM video_progress
                WHERE user_id = %s AND video_id = %s AND 
                      (episode_id = %s OR (episode_id IS NULL AND %s IS NULL))
            """, (user_id, video_id, episode_id, episode_id))
            
            return cursor.fetchone()
            
        finally:
            cursor.close()
    
    def get_episode_list(self, user_id, video_id):
        """
        获取视频的所有剧集
        
        Returns:
            list: 剧集列表
        """
        cursor = self.db.cursor()
        
        try:
            cursor.execute("""
                SELECT e.*, 
                       COALESCE(vp.progress_percent, 0) as watch_progress,
                       vp.is_completed,
                       vp.last_watch_time
                FROM video_episodes e
                LEFT JOIN video_progress vp
                  ON e.id = vp.episode_id
                 AND vp.user_id = %s
                 AND vp.video_id = %s
                WHERE e.video_id = %s
                ORDER BY e.episode_number ASC
            """, (user_id, video_id, video_id))
            
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    def add_episode(self, video_id, episode_number, title, url, duration=None, 
                   thumbnail=None, description=None):
        """
        添加剧集
        """
        cursor = self.db.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO video_episodes 
                (video_id, episode_number, title, url, duration, thumbnail, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (video_id, episode_number, title, url, duration, thumbnail, description))
            
            episode_id = cursor.lastrowid
            
            # 更新主视频的总集数
            cursor.execute("""
                UPDATE videos 
                SET total_episodes = (
                    SELECT COUNT(*) FROM video_episodes WHERE video_id = %s
                ),
                is_series = TRUE
                WHERE id = %s
            """, (video_id, video_id))
            
            self.db.commit()
            return episode_id
            
        except Exception as e:
            self.db.rollback()
            return None
        finally:
            cursor.close()
    
    def get_user_watch_stats(self, user_id):
        """
        获取用户观看统计
        
        Returns:
            dict: 统计信息
        """
        cursor = self.db.cursor()
        
        try:
            # 总观看时长(分钟)
            cursor.execute("""
                SELECT SUM(current_position) / 60 as total_minutes
                FROM video_progress
                WHERE user_id = %s
            """, (user_id,))
            total_minutes = cursor.fetchone()['total_minutes'] or 0
            
            # 完成的视频数
            cursor.execute("""
                SELECT COUNT(*) as completed_count
                FROM video_progress
                WHERE user_id = %s AND is_completed = TRUE
            """, (user_id,))
            completed_count = cursor.fetchone()['completed_count']
            
            # 正在观看的视频数
            cursor.execute("""
                SELECT COUNT(*) as watching_count
                FROM video_progress
                WHERE user_id = %s AND is_completed = FALSE AND progress_percent > 0
            """, (user_id,))
            watching_count = cursor.fetchone()['watching_count']
            
            return {
                'total_minutes': int(total_minutes),
                'total_hours': round(total_minutes / 60, 1),
                'completed_count': completed_count,
                'watching_count': watching_count
            }
            
        finally:
            cursor.close()
    
    def format_duration(self, seconds):
        """
        格式化时长显示
        
        Args:
            seconds: 秒数
            
        Returns:
            str: 格式化后的时长 (如 "1:23:45" 或 "12:34")
        """
        if not seconds or seconds <= 0:
            return "0:00"
        
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes}:{secs:02d}"
