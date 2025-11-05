import os
import re
import pymysql
from dotenv import load_dotenv

"""
根据 B 站官方 API 的 pages 纠正已入库分P标题与时长。
- 仅处理 platform='bilibili' 的视频
- 以 URL 中的 BV 号为键
- 仅当原分P标题形如 P1/P2 或 BV 开头 等占位标题时才更新
"""

load_dotenv()
DB = dict(
    host=os.getenv('MYSQL_HOST', 'localhost'),
    user=os.getenv('MYSQL_USER', 'root'),
    password=os.getenv('MYSQL_PASSWORD', ''),
    database=os.getenv('MYSQL_DB', 'learning_partner'),
    charset='utf8mb4'
)

import requests

def get_view(bvid: str):
    try:
        resp = requests.get(
            f'https://api.bilibili.com/x/web-interface/view?bvid={bvid}',
            headers={'User-Agent': 'Mozilla/5.0'}, timeout=10
        )
        j = resp.json()
        if j.get('code') == 0:
            return j['data']
    except Exception as e:
        print('view api error:', e)
    return None

BV_RE = re.compile(r'BV[\w]+', re.I)

PLACEHOLDER_RE = re.compile(r'^(P\d+|BV\w+|\d+)$', re.I)
QUALITY_RE = re.compile(r'(高清|超清|蓝光|标清|流畅|\b(240|360|480|720|1080|2160)p\b)', re.I)

def is_placeholder(title: str) -> bool:
    if not title:
        return True
    return bool(PLACEHOLDER_RE.match(title.strip()))

def looks_like_quality(title: str) -> bool:
    if not title:
        return False
    return bool(QUALITY_RE.search(title))


def main():
    conn = pymysql.connect(**DB)
    cur = conn.cursor(pymysql.cursors.DictCursor)

    # 找到全部 B 站视频
    cur.execute("SELECT id, url, title FROM videos WHERE platform='bilibili' AND status='active'")
    videos = cur.fetchall()
    updated = 0

    for v in videos:
        vid = v['id']
        url = v['url'] or ''
        m = BV_RE.search(url)
        if not m:
            continue
        bvid = m.group(0)
        data = get_view(bvid)
        if not data:
            continue
        pages = data.get('pages') or []
        if not pages:
            continue

        # 当前库里的 episodes
        cur.execute("SELECT id, episode_number, title FROM video_episodes WHERE video_id=%s ORDER BY episode_number", (vid,))
        eps = cur.fetchall()
        if not eps:
            continue

        # 如果主标题不一致或看起来像质量占位，也一并修正
        api_title = data.get('title') or ''
        if api_title and (v['title'] != api_title or looks_like_quality(v['title'])):
            cur.execute("UPDATE videos SET title=%s WHERE id=%s", (api_title, vid))

        for ep in eps:
            idx = ep['episode_number']
            if 1 <= idx <= len(pages):
                part = pages[idx-1].get('part') or ''
                duration = pages[idx-1].get('duration') or 0
                need_update = is_placeholder(ep['title']) or looks_like_quality(ep['title']) or (not ep['title']) or (ep['title'] == v['title'])
                if need_update:
                    cur.execute(
                        "UPDATE video_episodes SET title=%s, duration=%s WHERE id=%s",
                        (part, duration, ep['id'])
                    )
                    updated += 1
        conn.commit()

    print(f"已更新 {updated} 个分P标题/时长占位记录")
    cur.close()
    conn.close()

if __name__ == '__main__':
    main()
