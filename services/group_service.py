"""
学习小组服务模块 👥
提供小组管理、资源共享、讨论、作业等功能
"""
from datetime import datetime
from typing import Dict, List, Optional
import json


class GroupService:
    """学习小组服务类"""
    
    # 小组角色
    MEMBER_ROLES = {
        'owner': '组长',
        'admin': '管理员',
        'member': '成员'
    }
    
    # 作业状态
    ASSIGNMENT_STATUS = {
        'pending': '待提交',
        'submitted': '已提交',
        'graded': '已批改'
    }
    
    @staticmethod
    def create_group(conn, creator_id: int, name: str, 
                    description: str, max_members: int = 50) -> Dict:
        """
        创建学习小组
        
        Args:
            conn: 数据库连接
            creator_id: 创建者ID
            name: 小组名称
            description: 小组描述
            max_members: 最大成员数
            
        Returns:
            创建结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 创建小组
            cursor.execute("""
                INSERT INTO study_groups
                (creator_id, name, description, max_members, member_count)
                VALUES (%s, %s, %s, %s, 1)
            """, (creator_id, name, description, max_members))
            
            group_id = cursor.lastrowid
            
            # 添加创建者为组长
            cursor.execute("""
                INSERT INTO group_members
                (group_id, user_id, role, joined_at)
                VALUES (%s, %s, 'owner', NOW())
            """, (group_id, creator_id))
            
            conn.commit()
            
            return {
                'success': True,
                'group_id': group_id,
                'message': '学习小组创建成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def join_group(conn, user_id: int, group_id: int) -> Dict:
        """
        加入学习小组
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            group_id: 小组ID
            
        Returns:
            加入结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 检查小组是否存在
            cursor.execute("""
                SELECT * FROM study_groups WHERE id = %s
            """, (group_id,))
            
            group = cursor.fetchone()
            if not group:
                return {'success': False, 'message': '小组不存在'}
            
            # 检查是否已加入
            cursor.execute("""
                SELECT id FROM group_members
                WHERE group_id = %s AND user_id = %s
            """, (group_id, user_id))
            
            if cursor.fetchone():
                return {'success': False, 'message': '已经是小组成员'}
            
            # 检查人数限制
            if group['member_count'] >= group['max_members']:
                return {'success': False, 'message': '小组人数已满'}
            
            # 添加成员
            cursor.execute("""
                INSERT INTO group_members
                (group_id, user_id, role, joined_at)
                VALUES (%s, %s, 'member', NOW())
            """, (group_id, user_id))
            
            # 更新小组成员数
            cursor.execute("""
                UPDATE study_groups
                SET member_count = member_count + 1
                WHERE id = %s
            """, (group_id,))
            
            conn.commit()
            
            return {
                'success': True,
                'message': '加入小组成功!'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def leave_group(conn, user_id: int, group_id: int) -> Dict:
        """
        退出学习小组
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            group_id: 小组ID
            
        Returns:
            退出结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 检查成员角色
            cursor.execute("""
                SELECT role FROM group_members
                WHERE group_id = %s AND user_id = %s
            """, (group_id, user_id))
            
            member = cursor.fetchone()
            if not member:
                return {'success': False, 'message': '不是小组成员'}
            
            if member['role'] == 'owner':
                return {'success': False, 'message': '组长不能退出小组，请先转让组长'}
            
            # 删除成员
            cursor.execute("""
                DELETE FROM group_members
                WHERE group_id = %s AND user_id = %s
            """, (group_id, user_id))
            
            # 更新小组成员数
            cursor.execute("""
                UPDATE study_groups
                SET member_count = member_count - 1
                WHERE id = %s
            """, (group_id,))
            
            conn.commit()
            
            return {
                'success': True,
                'message': '退出小组成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def get_group_detail(conn, group_id: int, user_id: Optional[int] = None) -> Dict:
        """
        获取小组详情
        
        Args:
            conn: 数据库连接
            group_id: 小组ID
            user_id: 用户ID (可选)
            
        Returns:
            小组详情
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 获取小组信息
            cursor.execute("""
                SELECT * FROM study_groups WHERE id = %s
            """, (group_id,))
            
            group = cursor.fetchone()
            if not group:
                return {'success': False, 'message': '小组不存在'}
            
            # 获取成员列表
            cursor.execute("""
                SELECT gm.*, u.username, u.nickname, u.avatar
                FROM group_members gm
                JOIN users u ON gm.user_id = u.id
                WHERE gm.group_id = %s
                ORDER BY 
                    CASE gm.role
                        WHEN 'owner' THEN 1
                        WHEN 'admin' THEN 2
                        ELSE 3
                    END,
                    gm.joined_at
            """, (group_id,))
            
            members = cursor.fetchall()
            group['members'] = members
            
            # 如果提供了用户ID，检查用户角色
            if user_id:
                user_member = next((m for m in members if m['user_id'] == user_id), None)
                group['user_role'] = user_member['role'] if user_member else None
            
            return {
                'success': True,
                'group': group
            }
            
        finally:
            cursor.close()
    
    @staticmethod
    def share_resource(conn, user_id: int, group_id: int,
                      resource_type: str, resource_id: int,
                      title: str, description: str = '') -> Dict:
        """
        分享资源到小组
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            group_id: 小组ID
            resource_type: 资源类型 (video/note/document)
            resource_id: 资源ID
            title: 资源标题
            description: 资源描述
            
        Returns:
            分享结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 验证成员资格
            cursor.execute("""
                SELECT id FROM group_members
                WHERE group_id = %s AND user_id = %s
            """, (group_id, user_id))
            
            if not cursor.fetchone():
                return {'success': False, 'message': '不是小组成员'}
            
            # 添加资源
            cursor.execute("""
                INSERT INTO group_resources
                (group_id, user_id, resource_type, resource_id, title, description)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (group_id, user_id, resource_type, resource_id, title, description))
            
            resource_share_id = cursor.lastrowid
            conn.commit()
            
            return {
                'success': True,
                'resource_id': resource_share_id,
                'message': '资源分享成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def get_group_resources(conn, group_id: int, resource_type: Optional[str] = None,
                           limit: int = 20) -> List[Dict]:
        """
        获取小组资源列表
        
        Args:
            conn: 数据库连接
            group_id: 小组ID
            resource_type: 资源类型筛选
            limit: 返回数量
            
        Returns:
            资源列表
        """
        cursor = conn.cursor(dictionary=True)
        try:
            query = """
                SELECT gr.*, u.username, u.nickname, u.avatar
                FROM group_resources gr
                JOIN users u ON gr.user_id = u.id
                WHERE gr.group_id = %s
            """
            params = [group_id]
            
            if resource_type:
                query += " AND gr.resource_type = %s"
                params.append(resource_type)
            
            query += " ORDER BY gr.created_at DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, params)
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    @staticmethod
    def create_discussion(conn, user_id: int, group_id: int,
                         title: str, content: str) -> Dict:
        """
        创建小组讨论
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            group_id: 小组ID
            title: 讨论标题
            content: 讨论内容
            
        Returns:
            创建结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 验证成员资格
            cursor.execute("""
                SELECT id FROM group_members
                WHERE group_id = %s AND user_id = %s
            """, (group_id, user_id))
            
            if not cursor.fetchone():
                return {'success': False, 'message': '不是小组成员'}
            
            # 创建讨论
            cursor.execute("""
                INSERT INTO group_discussions
                (group_id, user_id, title, content)
                VALUES (%s, %s, %s, %s)
            """, (group_id, user_id, title, content))
            
            discussion_id = cursor.lastrowid
            conn.commit()
            
            return {
                'success': True,
                'discussion_id': discussion_id,
                'message': '讨论创建成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def reply_discussion(conn, user_id: int, discussion_id: int,
                        content: str, parent_id: Optional[int] = None) -> Dict:
        """
        回复讨论
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            discussion_id: 讨论ID
            content: 回复内容
            parent_id: 父回复ID
            
        Returns:
            回复结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 验证讨论是否存在且用户是小组成员
            cursor.execute("""
                SELECT gd.group_id
                FROM group_discussions gd
                WHERE gd.id = %s
            """, (discussion_id,))
            
            discussion = cursor.fetchone()
            if not discussion:
                return {'success': False, 'message': '讨论不存在'}
            
            cursor.execute("""
                SELECT id FROM group_members
                WHERE group_id = %s AND user_id = %s
            """, (discussion['group_id'], user_id))
            
            if not cursor.fetchone():
                return {'success': False, 'message': '不是小组成员'}
            
            # 添加回复
            cursor.execute("""
                INSERT INTO group_discussion_replies
                (discussion_id, user_id, content, parent_id)
                VALUES (%s, %s, %s, %s)
            """, (discussion_id, user_id, content, parent_id))
            
            reply_id = cursor.lastrowid
            
            # 更新讨论回复数
            cursor.execute("""
                UPDATE group_discussions
                SET reply_count = reply_count + 1,
                    last_reply_at = NOW()
                WHERE id = %s
            """, (discussion_id,))
            
            conn.commit()
            
            return {
                'success': True,
                'reply_id': reply_id,
                'message': '回复成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def get_discussions(conn, group_id: int, limit: int = 20) -> List[Dict]:
        """
        获取小组讨论列表
        
        Args:
            conn: 数据库连接
            group_id: 小组ID
            limit: 返回数量
            
        Returns:
            讨论列表
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT gd.*, u.username, u.nickname, u.avatar
                FROM group_discussions gd
                JOIN users u ON gd.user_id = u.id
                WHERE gd.group_id = %s
                ORDER BY gd.is_pinned DESC, gd.last_reply_at DESC
                LIMIT %s
            """, (group_id, limit))
            
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    @staticmethod
    def create_assignment(conn, user_id: int, group_id: int,
                         title: str, description: str,
                         due_date: datetime) -> Dict:
        """
        创建小组作业
        
        Args:
            conn: 数据库连接
            user_id: 创建者ID
            group_id: 小组ID
            title: 作业标题
            description: 作业描述
            due_date: 截止日期
            
        Returns:
            创建结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 验证管理员权限
            cursor.execute("""
                SELECT role FROM group_members
                WHERE group_id = %s AND user_id = %s
            """, (group_id, user_id))
            
            member = cursor.fetchone()
            if not member or member['role'] not in ['owner', 'admin']:
                return {'success': False, 'message': '无权限创建作业'}
            
            # 创建作业
            cursor.execute("""
                INSERT INTO group_assignments
                (group_id, creator_id, title, description, due_date)
                VALUES (%s, %s, %s, %s, %s)
            """, (group_id, user_id, title, description, due_date))
            
            assignment_id = cursor.lastrowid
            conn.commit()
            
            return {
                'success': True,
                'assignment_id': assignment_id,
                'message': '作业创建成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def submit_assignment(conn, user_id: int, assignment_id: int,
                         content: str, attachments: Optional[str] = None) -> Dict:
        """
        提交作业
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            assignment_id: 作业ID
            content: 提交内容
            attachments: 附件路径
            
        Returns:
            提交结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 检查作业是否存在
            cursor.execute("""
                SELECT * FROM group_assignments WHERE id = %s
            """, (assignment_id,))
            
            assignment = cursor.fetchone()
            if not assignment:
                return {'success': False, 'message': '作业不存在'}
            
            # 检查是否过期
            if datetime.now() > assignment['due_date']:
                return {'success': False, 'message': '作业已过期'}
            
            # 检查是否已提交
            cursor.execute("""
                SELECT id FROM assignment_submissions
                WHERE assignment_id = %s AND user_id = %s
            """, (assignment_id, user_id))
            
            if cursor.fetchone():
                return {'success': False, 'message': '已经提交过作业'}
            
            # 提交作业
            cursor.execute("""
                INSERT INTO assignment_submissions
                (assignment_id, user_id, content, attachments, status)
                VALUES (%s, %s, %s, %s, 'submitted')
            """, (assignment_id, user_id, content, attachments))
            
            submission_id = cursor.lastrowid
            
            # 更新作业提交数
            cursor.execute("""
                UPDATE group_assignments
                SET submission_count = submission_count + 1
                WHERE id = %s
            """, (assignment_id,))
            
            conn.commit()
            
            return {
                'success': True,
                'submission_id': submission_id,
                'message': '作业提交成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def grade_submission(conn, user_id: int, submission_id: int,
                        score: int, feedback: str = '') -> Dict:
        """
        批改作业
        
        Args:
            conn: 数据库连接
            user_id: 批改者ID
            submission_id: 提交ID
            score: 分数
            feedback: 反馈
            
        Returns:
            批改结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 获取提交信息
            cursor.execute("""
                SELECT s.*, a.group_id
                FROM assignment_submissions s
                JOIN group_assignments a ON s.assignment_id = a.id
                WHERE s.id = %s
            """, (submission_id,))
            
            submission = cursor.fetchone()
            if not submission:
                return {'success': False, 'message': '提交不存在'}
            
            # 验证管理员权限
            cursor.execute("""
                SELECT role FROM group_members
                WHERE group_id = %s AND user_id = %s
            """, (submission['group_id'], user_id))
            
            member = cursor.fetchone()
            if not member or member['role'] not in ['owner', 'admin']:
                return {'success': False, 'message': '无权限批改作业'}
            
            # 更新提交状态
            cursor.execute("""
                UPDATE assignment_submissions
                SET score = %s,
                    feedback = %s,
                    status = 'graded',
                    graded_at = NOW()
                WHERE id = %s
            """, (score, feedback, submission_id))
            
            conn.commit()
            
            return {
                'success': True,
                'message': '批改完成'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
