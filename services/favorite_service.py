"""
收藏/点赞服务 - 合并重复逻辑，提供统一的收藏/点赞切换接口
"""
from typing import Tuple


def toggle_video_favorite(db, user_id: int, video_id: int) -> bool:
    """
    切换视频收藏状态。

    Returns:
        bool: True 表示已收藏；False 表示取消收藏
    """
    cursor = db.cursor()
    try:
        # 检查是否已收藏
        cursor.execute(
            """
            SELECT id FROM favorites
            WHERE user_id = %s AND video_id = %s AND type = 'video'
            """,
            (user_id, video_id),
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                """
                DELETE FROM favorites
                WHERE user_id = %s AND video_id = %s AND type = 'video'
                """,
                (user_id, video_id),
            )
            db.commit()
            return False
        else:
            cursor.execute(
                """
                INSERT INTO favorites (user_id, video_id, type)
                VALUES (%s, %s, 'video')
                """,
                (user_id, video_id),
            )
            db.commit()
            return True
    finally:
        cursor.close()


def toggle_note_favorite(db, user_id: int, note_id: int) -> Tuple[bool, int]:
    """
    切换笔记点赞/收藏状态（type='note'）。同时维护 notes.like_count。

    Returns:
        (liked: bool, like_count: int)
    """
    cursor = db.cursor()
    try:
        # 检查笔记是否存在，并获取当前 like_count
        cursor.execute(
            "SELECT id, like_count FROM notes WHERE id = %s",
            (note_id,),
        )
        note = cursor.fetchone()
        if not note:
            raise ValueError("笔记不存在")

        # 检查是否已点赞
        cursor.execute(
            """
            SELECT id FROM favorites 
            WHERE user_id = %s AND note_id = %s AND type = 'note'
            """,
            (user_id, note_id),
        )
        existing = cursor.fetchone()

        if existing:
            # 取消点赞
            cursor.execute("DELETE FROM favorites WHERE id = %s", (existing["id"],))
            cursor.execute(
                "UPDATE notes SET like_count = GREATEST(like_count - 1, 0) WHERE id = %s",
                (note_id,),
            )
            db.commit()
            cursor.execute("SELECT like_count FROM notes WHERE id = %s", (note_id,))
            return False, cursor.fetchone()["like_count"]
        else:
            # 新增点赞
            cursor.execute(
                """
                INSERT INTO favorites (user_id, note_id, type)
                VALUES (%s, %s, 'note')
                """,
                (user_id, note_id),
            )
            cursor.execute(
                "UPDATE notes SET like_count = like_count + 1 WHERE id = %s",
                (note_id,),
            )
            db.commit()
            cursor.execute("SELECT like_count FROM notes WHERE id = %s", (note_id,))
            return True, cursor.fetchone()["like_count"]
    finally:
        cursor.close()
