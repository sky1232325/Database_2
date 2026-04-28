"""
B站视频服务 - 处理B站视频分P提取
"""
import yt_dlp
import re
import requests
import threading
import time
from urllib.parse import urlparse, parse_qs

class BilibiliService:
    """B站视频服务"""
    
    _stream_cache = {}
    _stream_cache_lock = threading.Lock()

    def __init__(self, db_connection):
        self.db = db_connection

    def _build_bilibili_headers(self):
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            'Referer': 'https://www.bilibili.com/',
            'Origin': 'https://www.bilibili.com',
            'Accept': '*/*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'keep-alive'
        }

    def _get_cached_stream_info(self, cache_key):
        with self._stream_cache_lock:
            item = self._stream_cache.get(cache_key)
            if not item:
                return None
            if item.get('expires_at', 0) <= time.time():
                self._stream_cache.pop(cache_key, None)
                return None
            return dict(item)

    def _set_cached_stream_info(self, cache_key, info, ttl=600):
        payload = dict(info)
        payload['expires_at'] = time.time() + ttl
        with self._stream_cache_lock:
            self._stream_cache[cache_key] = payload

    def _pick_progressive_format(self, formats, max_height=720):
        progressive = []
        fallback = []

        for fmt in formats or []:
            stream_url = fmt.get('url')
            if not stream_url:
                continue
            if fmt.get('vcodec') == 'none':
                continue

            height = int(fmt.get('height') or 0)
            ext = (fmt.get('ext') or '').lower()
            protocol = (fmt.get('protocol') or '').lower()
            acodec = fmt.get('acodec')

            score = (
                1 if acodec and acodec != 'none' else 0,
                1 if ext == 'mp4' else 0,
                1 if protocol in ('http', 'https') else 0,
                min(height, max_height or height or 0)
            )

            if acodec and acodec != 'none':
                progressive.append((score, fmt))
            else:
                fallback.append((score, fmt))

        if progressive:
            progressive.sort(key=lambda item: item[0], reverse=True)
            return progressive[0][1]
        if fallback:
            fallback.sort(key=lambda item: item[0], reverse=True)
            return fallback[0][1]
        return None

    def get_bilibili_stream_info(self, url, quality='720p'):
        """
        获取适合 HTML5 播放器使用的 B 站流信息。
        仅优先选择可直接播放的渐进式视频流。
        """
        cache_key = f"{url}|{quality}"
        cached = self._get_cached_stream_info(cache_key)
        if cached:
            return cached

        max_height = 720
        match = re.search(r'(\d+)', str(quality or '720'))
        if match:
            max_height = int(match.group(1))

        stream_info = self.get_bilibili_stream_info(url, quality=quality)
        if stream_info and stream_info.get('source_url'):
            return stream_info['source_url']

        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            'http_headers': self._build_bilibili_headers(),
            'format': f'best[ext=mp4][height<={max_height}]/best[height<={max_height}]/best'
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        selected_format = self._pick_progressive_format(info.get('formats') or [], max_height=max_height)
        if not selected_format and info.get('url'):
            selected_format = info

        if not selected_format or not selected_format.get('url'):
            return None

        ext = (selected_format.get('ext') or 'mp4').lower()
        content_type = 'video/mp4'
        if ext == 'flv':
            content_type = 'video/x-flv'
        elif ext == 'm3u8':
            content_type = 'application/vnd.apple.mpegurl'

        stream_info = {
            'source_url': selected_format['url'],
            'content_type': content_type,
            'ext': ext,
            'headers': self._build_bilibili_headers(),
            'quality': selected_format.get('format_note') or selected_format.get('format') or quality
        }
        self._set_cached_stream_info(cache_key, stream_info)
        return stream_info
    
    def _get_cover_from_bilibili_api(self, bv_id):
        """
        从B站API获取视频封面
        
        Args:
            bv_id: 视频BV号
            
        Returns:
            str: 封面URL,失败返回空字符串
        """
        try:
            api_url = f"https://api.bilibili.com/x/web-interface/view?bvid={bv_id}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(api_url, headers=headers, timeout=10)
            data = response.json()
            
            if data['code'] == 0 and 'data' in data:
                cover_url = data['data'].get('pic', '')
                # 确保使用https
                if cover_url and cover_url.startswith('//'):
                    cover_url = 'https:' + cover_url
                elif cover_url and cover_url.startswith('http://'):
                    cover_url = cover_url.replace('http://', 'https://')
                return cover_url
        except Exception as e:
            print(f"从B站API获取封面失败: {e}")
        return ''

    def _get_view_from_bilibili_api(self, bv_id):
        """
        调用 B 站 view 接口，获取完整视频信息（含分P与准确标题）

        Returns:
            dict|None: 响应中的 data 字段
        """
        try:
            api_url = f"https://api.bilibili.com/x/web-interface/view?bvid={bv_id}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            resp = requests.get(api_url, headers=headers, timeout=10)
            j = resp.json()
            if j.get('code') == 0 and 'data' in j:
                return j['data']
        except Exception as e:
            print(f"从B站API获取view失败: {e}")
        return None
    
    def _clean_episode_title(self, raw_title, episode_number, main_title):
        """
        智能清理分P标题,移除大标题部分
        
        支持多种格式:
        1. "大标题【小标题】" → "小标题"
        2. "大标题[小标题]" → "小标题"  
        3. "大标题-小标题" → "小标题"
        4. "大标题_小标题" → "小标题"
        5. "大标题 小标题" → "小标题"
        
        Args:
            raw_title: 原始标题
            episode_number: 集数
            main_title: 视频主标题
            
        Returns:
            str: 清理后的标题
        """
        if not raw_title:
            return f'P{episode_number}'
        
        # 如果标题就是BV号或纯数字,说明没提取到真实标题
        if raw_title.startswith('BV') or raw_title.isdigit():
            return f'P{episode_number}'
        
        cleaned_title = raw_title
        
        # 1. 优先提取【】中的内容 (中文括号)
        if '【' in raw_title and '】' in raw_title:
            match = re.search(r'【(.+?)】', raw_title)
            if match:
                cleaned_title = match.group(1).strip()
                return cleaned_title
        
        # 2. 提取[]中的内容 (英文括号)
        if '[' in raw_title and ']' in raw_title:
            match = re.search(r'\[(.+?)\]', raw_title)
            if match:
                cleaned_title = match.group(1).strip()
                return cleaned_title
        
        # 3. 尝试移除主标题部分
        # 如果标题包含主标题的关键词,尝试分离
        if main_title:
            # 提取主标题的前几个关键字
            main_keywords = main_title[:15]  # 取前15个字符作为关键词
            
            # 如果原标题包含主标题关键词,尝试分离
            if main_keywords in raw_title:
                # 尝试用常见分隔符分割
                for separator in ['【', '[', '-', '_', '—', '｜', '|', ' ']:
                    if separator in raw_title:
                        parts = raw_title.split(separator, 1)
                        if len(parts) > 1:
                            # 取后面部分,去掉可能的结尾括号
                            cleaned_title = parts[1].replace('】', '').replace(']', '').strip()
                            if cleaned_title:
                                return cleaned_title
        
        # 4. 如果标题很长且包含分隔符,尝试智能分割
        if len(raw_title) > 30:
            # 尝试用分隔符分割,取最后一部分(通常是小标题)
            for separator in ['-', '_', '—', '｜', '|']:
                if separator in raw_title:
                    parts = raw_title.split(separator)
                    # 取最后一部分,但确保不是太短
                    last_part = parts[-1].strip()
                    if len(last_part) >= 3:  # 至少3个字符
                        cleaned_title = last_part
                        return cleaned_title
        
        # 5. 都不匹配,返回原标题或默认标题
        if cleaned_title and cleaned_title != raw_title:
            return cleaned_title
        elif len(cleaned_title) < 3:  # 标题太短,可能提取失败
            return f'P{episode_number}'
        else:
            return cleaned_title
    
    def extract_bilibili_info(self, url, use_fast_mode=True):
        """
        提取B站视频信息（包括分P）
        
        Args:
            url: B站视频URL
            use_fast_mode: 是否使用快速模式 (默认True)
                          True: 5-15秒,标题可能是P1/P2
                          False: 3-10分钟,标题100%准确
        
        Returns:
            dict: {
                'title': 视频标题,
                'description': 简介,
                'cover': 封面,
                'duration': 总时长,
                'episodes': [  # 分P列表
                    {
                        'episode_number': 1,
                        'title': 分P标题,
                        'url': 播放地址,
                        'duration': 时长,
                        'thumbnail': 缩略图
                    }
                ]
            }
        """
        # 🔧 修复B站412错误：添加完整的请求头模拟真实浏览器
        common_opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            # 添加请求头防止B站反爬
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Referer': 'https://www.bilibili.com/',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
            },
        }
        
        # 根据模式选择不同的配置
        if use_fast_mode:
            ydl_opts = {
                **common_opts,
                'extract_flat': 'in_playlist',  # 快速模式
            }
        else:
            ydl_opts = {
                **common_opts,
                'extract_flat': False,  # 完整模式,提取所有信息
            }
        
        try:
            # 提取BV号
            bv_match = re.search(r'BV[a-zA-Z0-9]+', url)
            if not bv_match:
                print("无法从URL提取BV号")
                return None
            bv_id = bv_match.group(0)
            base_url = f"https://www.bilibili.com/video/{bv_id}"
            
            # 优先从B站API获取完整的导入信息，避免依赖 yt-dlp 触发 412
            view_data = self._get_view_from_bilibili_api(bv_id)
            if view_data:
                cover_url = view_data.get('pic') or ''
                # 统一 https
                if cover_url.startswith('//'):
                    cover_url = 'https:' + cover_url
                elif cover_url.startswith('http://'):
                    cover_url = cover_url.replace('http://', 'https://')
                api_title = view_data.get('title') or '未知标题'
                api_desc = view_data.get('desc', '')
                api_pages = view_data.get('pages') or []

                if api_pages:
                    episodes = []
                    for idx, page in enumerate(api_pages, 1):
                        episode_number = page.get('page') or idx
                        raw_title = page.get('part') or f'P{episode_number}'
                        episode_title = self._clean_episode_title(raw_title, episode_number, api_title)
                        episodes.append({
                            'episode_number': episode_number,
                            'title': episode_title,
                            'url': f"{base_url}?p={episode_number}",
                            'duration': page.get('duration', 0) or 0,
                            'thumbnail': cover_url,
                        })

                    return {
                        'title': api_title,
                        'description': api_desc,
                        'cover': cover_url,
                        'url': base_url,
                        'platform': 'bilibili',
                        'duration': view_data.get('duration', 0) or sum(ep['duration'] for ep in episodes),
                        'is_series': len(episodes) > 1,
                        'total_episodes': len(episodes),
                        'episodes': episodes,
                    }

            cover_url = self._get_cover_from_bilibili_api(bv_id)
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # 提取基本信息和播放列表
                info = ydl.extract_info(base_url, download=False)
                
                # 如果API没有获取到封面,尝试从yt-dlp获取
                if not cover_url:
                    cover_url = info.get('thumbnail', '')
                
                # 基本信息（标题优先使用 API 的准确标题）
                video_info = {
                    'title': view_data.get('title') if view_data else info.get('title', '未知标题'),
                    'description': info.get('description', ''),
                    'cover': cover_url,
                    'url': base_url,
                    'platform': 'bilibili',
                    'is_series': False,
                    'total_episodes': 1,
                    'episodes': []
                }
                
                # 检查是否有分P
                if 'entries' in info and info['entries']:
                    # 多P视频
                    video_info['is_series'] = True
                    video_info['total_episodes'] = len(info['entries'])
                    
                    print(f"检测到 {len(info['entries'])} 个分P，正在提取...")
                    
                    for idx, entry in enumerate(info['entries'], 1):
                        # 构建正确的URL (带?p=N参数)
                        episode_url = f"{base_url}?p={idx}"
                        
                        # 分P标题优先使用 API pages 的 part 字段
                        api_part = None
                        api_duration = None
                        if api_pages and len(api_pages) >= idx:
                            # pages 通常是按顺序的
                            page = api_pages[idx - 1]
                            api_part = page.get('part')
                            api_duration = page.get('duration')  # 秒

                        # 提取分P标题 - API 优先，其次 yt-dlp fallback
                        raw_title = (
                            api_part or
                            entry.get('title') or 
                            entry.get('webpage_url_basename') or 
                            entry.get('alt_title') or
                            f'P{idx}'
                        )
                        
                        # 🔧 智能清理标题: 移除大标题,只保留分P小标题
                        episode_title = self._clean_episode_title(raw_title, idx, video_info['title'])
                        
                        episode = {
                            'episode_number': idx,
                            'title': episode_title,
                            'url': episode_url,
                            'duration': api_duration if api_duration is not None else entry.get('duration', 0),
                            'thumbnail': cover_url  # 使用视频封面
                        }
                        video_info['episodes'].append(episode)
                        
                        # 每10集显示一次进度
                        if idx % 10 == 0 or idx == len(info['entries']):
                            print(f"  进度: {idx}/{len(info['entries'])} 集")
                    
                    print(f"完成，共 {len(info['entries'])} 集")
                    
                    # 计算总时长
                    video_info['duration'] = sum(ep['duration'] for ep in video_info['episodes'] if ep['duration'])
                else:
                    # 单P视频
                    single_duration = None
                    if api_pages and len(api_pages) >= 1:
                        single_duration = api_pages[0].get('duration')
                    video_info['duration'] = single_duration if single_duration is not None else info.get('duration', 0)
                    video_info['episodes'] = [{
                        'episode_number': 1,
                        'title': api_title or video_info['title'],
                        'url': base_url,
                        'duration': video_info['duration'],
                        'thumbnail': cover_url
                    }]
                
                return video_info
                
        except Exception as e:
            print(f"提取B站视频信息失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def get_bilibili_play_url(self, url, quality='720p'):
        """
        获取B站视频的真实播放地址
        
        Args:
            url: 视频URL
            quality: 清晰度 (360p, 480p, 720p, 1080p)
        
        Returns:
            str: 视频播放URL
        """
        ydl_opts = {
            'quiet': True,
            'format': f'bestvideo[height<={quality[:-1]}]+bestaudio/best',
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                # 获取最佳格式的URL
                if 'formats' in info:
                    for fmt in info['formats']:
                        if fmt.get('url'):
                            return fmt['url']
                
                # 回退到默认URL
                return info.get('url', url)
                
        except Exception as e:
            print(f"获取播放地址失败: {e}")
            return url
    
    def save_bilibili_video_with_episodes(self, user_id, video_info):
        """
        保存B站视频及其分P信息到数据库
        
        Args:
            user_id: 用户ID
            video_info: extract_bilibili_info返回的视频信息
        
        Returns:
            int: 视频ID
        """
        cursor = self.db.cursor()
        
        try:
            # 保存主视频信息
            cursor.execute("""
                INSERT INTO videos 
                (user_id, title, description, url, platform, duration, 
                 thumbnail, cover_image, is_series, total_episodes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id,
                video_info['title'],
                video_info['description'],
                video_info['url'],
                'bilibili',
                video_info['duration'],
                video_info['cover'],
                video_info['cover'],
                video_info['is_series'],
                video_info['total_episodes']
            ))
            
            video_id = cursor.lastrowid
            
            # 保存分P信息
            if video_info['episodes']:
                for episode in video_info['episodes']:
                    cursor.execute("""
                        INSERT INTO video_episodes
                        (video_id, episode_number, title, url, duration, thumbnail)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        video_id,
                        episode['episode_number'],
                        episode['title'],
                        episode['url'],
                        episode['duration'],
                        episode['thumbnail']
                    ))
            
            self.db.commit()
            return video_id
            
        except Exception as e:
            self.db.rollback()
            print(f"保存视频失败: {e}")
            raise
        finally:
            cursor.close()
    
    @staticmethod
    def extract_bvid(url):
        """从URL中提取BV号"""
        patterns = [
            r'BV[\w]+',
            r'/video/(BV[\w]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(0) if 'BV' in match.group(0) else match.group(1)
        
        return None
    
    @staticmethod
    def extract_aid(url):
        """从URL中提取av号"""
        patterns = [
            r'av(\d+)',
            r'/video/av(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
