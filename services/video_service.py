"""
视频服务 - 处理视频抓取和管理
"""
import yt_dlp
import re
from urllib.parse import urlparse, parse_qs
from config import Config
import os
from services.tag_service import TagService

class VideoService:
    """视频服务类"""
    
    def __init__(self, db_connection):
        self.db = db_connection
    
    def extract_video_info(self, url):
        """
        从URL提取视频信息
        支持B站、YouTube、抖音等平台
        """
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                # 识别平台
                platform = self._detect_platform(url)
                
                return {
                    'title': info.get('title', '未知标题'),
                    'description': info.get('description', ''),
                    'url': url,
                    'platform': platform,
                    'duration': info.get('duration', 0),
                    'thumbnail': info.get('thumbnail', ''),
                }
        except Exception as e:
            return None
    
    def _detect_platform(self, url):
        """检测视频平台"""
        domain = urlparse(url).netloc.lower()
        
        if 'bilibili.com' in domain or 'b23.tv' in domain:
            return 'bilibili'
        elif 'youtube.com' in domain or 'youtu.be' in domain:
            return 'youtube'
        elif 'douyin.com' in domain:
            return 'douyin'
        elif 'ixigua.com' in domain:
            return 'xigua'
        elif 'qq.com' in domain:
            return 'tencent'
        elif 'iqiyi.com' in domain:
            return 'iqiyi'
        elif 'youku.com' in domain:
            return 'youku'
        else:
            return 'other'
    
    def save_video(self, user_id, video_info):
        """保存视频到数据库"""
        cursor = self.db.cursor()
        
        cursor.execute("""
            INSERT INTO videos 
            (user_id, title, description, url, platform, duration, thumbnail)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            user_id,
            video_info['title'],
            video_info['description'],
            video_info['url'],
            video_info['platform'],
            video_info['duration'],
            video_info['thumbnail']
        ))
        
        self.db.commit()
        video_id = cursor.lastrowid
        cursor.close()
        
        return video_id
    
    def download_video(self, video_id, url):
        """
        下载视频到本地
        注意:此功能可能需要较长时间,建议使用异步任务队列
        """
        # 获取视频信息
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM videos WHERE id = %s", (video_id,))
        video = cursor.fetchone()
        
        if not video:
            cursor.close()
            return False
        
        # 创建下载目录
        download_path = os.path.join(Config.VIDEO_DOWNLOAD_PATH, str(video_id))
        os.makedirs(download_path, exist_ok=True)
        
        # 配置下载选项
        ydl_opts = {
            'format': 'best',
            'outtmpl': os.path.join(download_path, '%(title)s.%(ext)s'),
            'quiet': False,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                
                # 更新数据库
                cursor.execute("""
                    UPDATE videos
                    SET is_downloaded = TRUE, local_path = %s
                    WHERE id = %s
                """, (filename, video_id))
                
                self.db.commit()
                cursor.close()
                
                return True
        except Exception as e:
            cursor.close()
            return False
    
    def get_video_by_id(self, video_id):
        """根据ID获取视频"""
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM videos WHERE id = %s", (video_id,))
        video = cursor.fetchone()
        cursor.close()
        return video
    
    def get_user_videos(self, user_id, limit=None):
        """获取用户的视频列表"""
        cursor = self.db.cursor()
        
        query = "SELECT * FROM videos WHERE user_id = %s AND status = 'active' ORDER BY created_at DESC"
        
        if limit:
            query += f" LIMIT {limit}"
        
        cursor.execute(query, (user_id,))
        videos = cursor.fetchall()
        cursor.close()
        
        return videos
    
    def search_videos(self, user_id, keyword, platform=None):
        """搜索视频"""
        cursor = self.db.cursor()
        
        query = """
            SELECT * FROM videos 
            WHERE user_id = %s AND status = 'active'
            AND (title LIKE %s OR description LIKE %s)
        """
        params = [user_id, f'%{keyword}%', f'%{keyword}%']
        
        if platform:
            query += " AND platform = %s"
            params.append(platform)
        
        query += " ORDER BY created_at DESC"
        
        cursor.execute(query, params)
        videos = cursor.fetchall()
        cursor.close()
        
        return videos
    
    def add_tags_to_video(self, video_id, tag_names):
        """为视频添加标签（使用 TagService 去重与关联）"""
        if not tag_names:
            return
        tag_service = TagService(self.db)
        for tag_name in tag_names:
            name = (tag_name or '').strip()
            if not name:
                continue
            tag_id = tag_service.get_or_create(name)
            tag_service.attach_to_video(video_id, tag_id)
