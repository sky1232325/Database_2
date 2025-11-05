"""
统计服务
"""
from datetime import datetime, timedelta

class StatsService:
    """统计服务类"""
    
    def __init__(self, db_connection):
        self.db = db_connection
    
    def get_user_overview(self, user_id):
        """获取用户概览统计"""
        cursor = self.db.cursor()
        
        stats = {}
        
        # 视频数量
        cursor.execute("""
            SELECT COUNT(*) as count FROM videos 
            WHERE user_id = %s AND status = 'active'
        """, (user_id,))
        stats['video_count'] = cursor.fetchone()['count']
        
        # 笔记数量
        cursor.execute("""
            SELECT COUNT(*) as count FROM notes WHERE user_id = %s
        """, (user_id,))
        stats['note_count'] = cursor.fetchone()['count']
        
        # 学习计划数量
        cursor.execute("""
            SELECT COUNT(*) as count FROM study_plans 
            WHERE user_id = %s AND status = 'active'
        """, (user_id,))
        stats['plan_count'] = cursor.fetchone()['count']
        
        # 总学习时长(分钟)
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) as total
            FROM study_records WHERE user_id = %s
        """, (user_id,))
        stats['total_study_minutes'] = cursor.fetchone()['total']
        stats['total_study_hours'] = round(stats['total_study_minutes'] / 60, 1)
        
        # 本周学习时长
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) as total
            FROM study_records 
            WHERE user_id = %s 
            AND study_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
        """, (user_id,))
        stats['week_study_minutes'] = cursor.fetchone()['total']
        
        # 今日学习时长
        cursor.execute("""
            SELECT COALESCE(SUM(duration), 0) as total
            FROM study_records 
            WHERE user_id = %s AND study_date = CURDATE()
        """, (user_id,))
        stats['today_study_minutes'] = cursor.fetchone()['total']
        
        cursor.close()
        return stats
    
    def get_study_trend(self, user_id, days=30):
        """获取学习趋势数据"""
        cursor = self.db.cursor()
        
        cursor.execute("""
            SELECT study_date, SUM(duration) as total_duration
            FROM study_records
            WHERE user_id = %s 
            AND study_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
            GROUP BY study_date
            ORDER BY study_date
        """, (user_id, days))
        
        data = cursor.fetchall()
        cursor.close()
        
        return data
    
    def get_category_stats(self, user_id):
        """获取分类统计"""
        cursor = self.db.cursor()
        
        # 按标签统计视频
        cursor.execute("""
            SELECT t.name, COUNT(DISTINCT vt.video_id) as count
            FROM tags t
            JOIN video_tags vt ON t.id = vt.tag_id
            JOIN videos v ON vt.video_id = v.id
            WHERE v.user_id = %s AND v.status = 'active'
            GROUP BY t.id, t.name
            ORDER BY count DESC
            LIMIT 10
        """, (user_id,))
        
        data = cursor.fetchall()
        cursor.close()
        
        return data
