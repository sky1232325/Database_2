"""
AI学习路径规划服务模块 🤖
提供个性化学习路径推荐、知识图谱构建等功能
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json


class LearningPathService:
    """学习路径规划服务类"""
    
    # 路径难度级别
    DIFFICULTY_LEVELS = {
        'beginner': '入门',
        'intermediate': '进阶',
        'advanced': '高级',
        'expert': '专家'
    }
    
    # 节点类型
    NODE_TYPES = {
        'video': '视频',
        'reading': '阅读',
        'practice': '练习',
        'project': '项目',
        'quiz': '测验'
    }
    
    @staticmethod
    def create_learning_path(conn, user_id: int, title: str, 
                            description: str, difficulty: str,
                            estimated_hours: int, tags: List[str]) -> Dict:
        """
        创建学习路径
        
        Args:
            conn: 数据库连接
            user_id: 创建者ID
            title: 路径标题
            description: 路径描述
            difficulty: 难度级别
            estimated_hours: 预估学时
            tags: 标签列表
            
        Returns:
            创建结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            if difficulty not in LearningPathService.DIFFICULTY_LEVELS:
                return {
                    'success': False,
                    'message': f'无效的难度级别: {difficulty}'
                }
            
            # 插入学习路径
            cursor.execute("""
                INSERT INTO learning_paths
                (creator_id, title, description, difficulty, estimated_hours, tags)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (user_id, title, description, difficulty, estimated_hours, json.dumps(tags)))
            
            path_id = cursor.lastrowid
            conn.commit()
            
            return {
                'success': True,
                'path_id': path_id,
                'message': '学习路径创建成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def add_path_node(conn, path_id: int, title: str, 
                     node_type: str, content: Dict,
                     order_index: int, parent_id: Optional[int] = None) -> Dict:
        """
        添加路径节点
        
        Args:
            conn: 数据库连接
            path_id: 路径ID
            title: 节点标题
            node_type: 节点类型
            content: 节点内容
            order_index: 排序索引
            parent_id: 父节点ID
            
        Returns:
            添加结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            if node_type not in LearningPathService.NODE_TYPES:
                return {
                    'success': False,
                    'message': f'无效的节点类型: {node_type}'
                }
            
            cursor.execute("""
                INSERT INTO path_nodes
                (path_id, title, node_type, content, order_index, parent_id)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (path_id, title, node_type, json.dumps(content), order_index, parent_id))
            
            node_id = cursor.lastrowid
            conn.commit()
            
            return {
                'success': True,
                'node_id': node_id,
                'message': '节点添加成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def start_path(conn, user_id: int, path_id: int) -> Dict:
        """
        开始学习路径
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            path_id: 路径ID
            
        Returns:
            开始结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 检查是否已经开始
            cursor.execute("""
                SELECT id FROM user_path_progress
                WHERE user_id = %s AND path_id = %s
            """, (user_id, path_id))
            
            if cursor.fetchone():
                return {
                    'success': False,
                    'message': '已经开始学习此路径'
                }
            
            # 创建进度记录
            cursor.execute("""
                INSERT INTO user_path_progress
                (user_id, path_id, status, start_date)
                VALUES (%s, %s, 'in_progress', NOW())
            """, (user_id, path_id))
            
            # 增加路径的学习人数
            cursor.execute("""
                UPDATE learning_paths
                SET enrolled_count = enrolled_count + 1
                WHERE id = %s
            """, (path_id,))
            
            conn.commit()
            
            return {
                'success': True,
                'message': '开始学习路径!'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def complete_node(conn, user_id: int, path_id: int, node_id: int) -> Dict:
        """
        完成路径节点
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            path_id: 路径ID
            node_id: 节点ID
            
        Returns:
            完成结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 更新进度中的完成节点
            cursor.execute("""
                SELECT completed_nodes FROM user_path_progress
                WHERE user_id = %s AND path_id = %s
            """, (user_id, path_id))
            
            progress = cursor.fetchone()
            if not progress:
                return {
                    'success': False,
                    'message': '未开始学习此路径'
                }
            
            completed_nodes = json.loads(progress['completed_nodes']) if progress['completed_nodes'] else []
            
            if node_id not in completed_nodes:
                completed_nodes.append(node_id)
            
            # 计算进度百分比
            cursor.execute("""
                SELECT COUNT(*) as total FROM path_nodes
                WHERE path_id = %s
            """, (path_id,))
            
            total_nodes = cursor.fetchone()['total']
            progress_percent = int((len(completed_nodes) / total_nodes * 100)) if total_nodes > 0 else 0
            
            # 更新进度
            status = 'completed' if progress_percent == 100 else 'in_progress'
            
            cursor.execute("""
                UPDATE user_path_progress
                SET completed_nodes = %s,
                    progress_percent = %s,
                    status = %s,
                    completion_date = IF(%s = 'completed', NOW(), NULL)
                WHERE user_id = %s AND path_id = %s
            """, (json.dumps(completed_nodes), progress_percent, status, status, user_id, path_id))
            
            # 如果完成了路径，增加完成人数
            if status == 'completed':
                cursor.execute("""
                    UPDATE learning_paths
                    SET completed_count = completed_count + 1
                    WHERE id = %s
                """, (path_id,))
            
            conn.commit()
            
            return {
                'success': True,
                'message': '节点已完成!',
                'progress_percent': progress_percent,
                'is_path_completed': status == 'completed'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def get_path_detail(conn, path_id: int, user_id: Optional[int] = None) -> Dict:
        """
        获取路径详情
        
        Args:
            conn: 数据库连接
            path_id: 路径ID
            user_id: 用户ID (可选)
            
        Returns:
            路径详情
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 获取路径信息
            cursor.execute("""
                SELECT * FROM learning_paths WHERE id = %s
            """, (path_id,))
            
            path = cursor.fetchone()
            if not path:
                return {'success': False, 'message': '路径不存在'}
            
            # 解析JSON字段
            if isinstance(path['tags'], str):
                path['tags'] = json.loads(path['tags'])
            
            # 获取路径节点
            cursor.execute("""
                SELECT * FROM path_nodes
                WHERE path_id = %s
                ORDER BY order_index
            """, (path_id,))
            
            nodes = cursor.fetchall()
            
            # 解析节点内容
            for node in nodes:
                if isinstance(node['content'], str):
                    node['content'] = json.loads(node['content'])
            
            path['nodes'] = nodes
            
            # 如果提供了用户ID，获取学习进度
            if user_id:
                cursor.execute("""
                    SELECT * FROM user_path_progress
                    WHERE user_id = %s AND path_id = %s
                """, (user_id, path_id))
                
                progress = cursor.fetchone()
                if progress and isinstance(progress['completed_nodes'], str):
                    progress['completed_nodes'] = json.loads(progress['completed_nodes'])
                
                path['user_progress'] = progress
            
            return {
                'success': True,
                'path': path
            }
            
        finally:
            cursor.close()
    
    @staticmethod
    def get_recommended_paths(conn, user_id: int, limit: int = 5) -> List[Dict]:
        """
        获取推荐学习路径
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            limit: 返回数量
            
        Returns:
            推荐路径列表
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 获取用户的学习历史标签
            cursor.execute("""
                SELECT DISTINCT t.name
                FROM notes n
                JOIN note_tags nt ON n.id = nt.note_id
                JOIN tags t ON nt.tag_id = t.id
                WHERE n.user_id = %s
                LIMIT 10
            """, (user_id,))
            
            user_tags = [row['name'] for row in cursor.fetchall()]
            
            # 获取路径（简单推荐算法：基于标签匹配）
            cursor.execute("""
                SELECT * FROM learning_paths
                WHERE is_published = TRUE
                ORDER BY enrolled_count DESC, created_at DESC
                LIMIT %s
            """, (limit * 2,))
            
            paths = cursor.fetchall()
            
            # 计算匹配度
            for path in paths:
                if isinstance(path['tags'], str):
                    path['tags'] = json.loads(path['tags'])
                
                # 计算标签匹配数
                match_count = len(set(path['tags']) & set(user_tags))
                path['match_score'] = match_count
            
            # 按匹配度排序
            paths.sort(key=lambda x: x['match_score'], reverse=True)
            
            return paths[:limit]
            
        finally:
            cursor.close()
    
    @staticmethod
    def get_knowledge_graph(conn, user_id: int) -> Dict:
        """
        获取用户的知识图谱
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            
        Returns:
            知识图谱数据
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 获取知识节点
            cursor.execute("""
                SELECT * FROM knowledge_graph
                ORDER BY id
            """)
            
            nodes = cursor.fetchall()
            
            # 解析JSON字段
            for node in nodes:
                if isinstance(node['related_nodes'], str):
                    node['related_nodes'] = json.loads(node['related_nodes'])
            
            # 获取用户的知识掌握情况
            cursor.execute("""
                SELECT * FROM user_knowledge_mastery
                WHERE user_id = %s
            """, (user_id,))
            
            mastery = {row['knowledge_id']: row for row in cursor.fetchall()}
            
            # 合并数据
            for node in nodes:
                node_id = node['id']
                if node_id in mastery:
                    node['mastery_level'] = mastery[node_id]['mastery_level']
                    node['practice_count'] = mastery[node_id]['practice_count']
                else:
                    node['mastery_level'] = 0
                    node['practice_count'] = 0
            
            return {
                'success': True,
                'nodes': nodes
            }
            
        finally:
            cursor.close()
    
    @staticmethod
    def update_knowledge_mastery(conn, user_id: int, knowledge_id: int, 
                                score: int) -> Dict:
        """
        更新知识掌握情况
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            knowledge_id: 知识点ID
            score: 练习得分 (0-100)
            
        Returns:
            更新结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 更新或插入掌握记录
            cursor.execute("""
                INSERT INTO user_knowledge_mastery
                (user_id, knowledge_id, mastery_level, practice_count, last_practice_at)
                VALUES (%s, %s, %s, 1, NOW())
                ON DUPLICATE KEY UPDATE
                    mastery_level = LEAST(100, mastery_level + %s),
                    practice_count = practice_count + 1,
                    last_practice_at = NOW()
            """, (user_id, knowledge_id, score, score // 10))
            
            conn.commit()
            
            return {
                'success': True,
                'message': '知识掌握情况已更新'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def get_weak_points(conn, user_id: int, limit: int = 5) -> List[Dict]:
        """
        获取薄弱知识点
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            limit: 返回数量
            
        Returns:
            薄弱知识点列表
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT kg.*, ukm.mastery_level, ukm.practice_count
                FROM knowledge_graph kg
                JOIN user_knowledge_mastery ukm ON kg.id = ukm.knowledge_id
                WHERE ukm.user_id = %s AND ukm.mastery_level < 60
                ORDER BY ukm.mastery_level ASC, ukm.last_practice_at ASC
                LIMIT %s
            """, (user_id, limit))
            
            return cursor.fetchall()
            
        finally:
            cursor.close()
