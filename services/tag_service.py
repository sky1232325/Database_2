"""
标签服务 - 合并标签查找/创建与关联逻辑
"""
from typing import Optional


class TagService:
    def __init__(self, db):
        self.db = db

    def get_or_create(self, name: str, user_id: Optional[int] = None, tag_type: str = 'custom') -> int:
        """根据名称查找标签，不存在则创建，返回 tag_id。"""
        cursor = self.db.cursor()
        try:
            cursor.execute("SELECT id FROM tags WHERE name = %s", (name,))
            tag = cursor.fetchone()
            if tag:
                return tag['id'] if isinstance(tag, dict) else tag[0]
            # 创建
            if user_id is not None:
                cursor.execute(
                    "INSERT INTO tags (name, user_id) VALUES (%s, %s)",
                    (name, user_id),
                )
            else:
                cursor.execute(
                    "INSERT INTO tags (name, type) VALUES (%s, %s)",
                    (name, tag_type),
                )
            self.db.commit()
            return cursor.lastrowid
        finally:
            cursor.close()

    def attach_to_video(self, video_id: int, tag_id: int) -> None:
        cursor = self.db.cursor()
        try:
            cursor.execute(
                "INSERT IGNORE INTO video_tags (video_id, tag_id) VALUES (%s, %s)",
                (video_id, tag_id),
            )
            self.db.commit()
        finally:
            cursor.close()

    def attach_to_note(self, note_id: int, tag_id: int) -> None:
        cursor = self.db.cursor()
        try:
            cursor.execute(
                "INSERT IGNORE INTO note_tags (note_id, tag_id) VALUES (%s, %s)",
                (note_id, tag_id),
            )
            self.db.commit()
        finally:
            cursor.close()
