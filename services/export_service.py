"""
导出功能服务模块 📄
支持导出笔记为PDF、Word、Markdown等格式
"""
from datetime import datetime
from typing import Dict, List, Optional
import json
import os
from pathlib import Path


class ExportService:
    """导出服务类"""
    
    # 支持的导出格式
    EXPORT_FORMATS = ['pdf', 'docx', 'markdown', 'html', 'json']
    
    # 模板类型
    TEMPLATE_TYPES = {
        'simple': '简洁模板',
        'standard': '标准模板',
        'detailed': '详细模板',
        'academic': '学术模板',
        'custom': '自定义模板'
    }
    
    @staticmethod
    def create_export_task(conn, user_id: int, task_type: str, 
                          export_format: str, filters: Dict, 
                          template_id: Optional[int] = None) -> Dict:
        """
        创建导出任务
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            task_type: 任务类型 (notes/videos/progress/all)
            export_format: 导出格式
            filters: 筛选条件
            template_id: 模板ID
            
        Returns:
            任务信息
        """
        cursor = conn.cursor(dictionary=True)
        try:
            if export_format not in ExportService.EXPORT_FORMATS:
                return {
                    'success': False,
                    'message': f'不支持的格式: {export_format}'
                }
            
            # 插入导出任务
            cursor.execute("""
                INSERT INTO export_tasks
                (user_id, task_type, export_format, filters, template_id, status)
                VALUES (%s, %s, %s, %s, %s, 'pending')
            """, (user_id, task_type, export_format, json.dumps(filters), template_id))
            
            task_id = cursor.lastrowid
            conn.commit()
            
            return {
                'success': True,
                'task_id': task_id,
                'message': '导出任务已创建，正在处理...'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def process_export_task(conn, task_id: int) -> Dict:
        """
        处理导出任务
        
        Args:
            conn: 数据库连接
            task_id: 任务ID
            
        Returns:
            处理结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            # 获取任务信息
            cursor.execute("""
                SELECT * FROM export_tasks WHERE id = %s
            """, (task_id,))
            
            task = cursor.fetchone()
            if not task:
                return {'success': False, 'message': '任务不存在'}
            
            if task['status'] != 'pending':
                return {'success': False, 'message': f'任务状态无效: {task["status"]}'}
            
            # 更新状态为处理中
            cursor.execute("""
                UPDATE export_tasks SET status = 'processing'
                WHERE id = %s
            """, (task_id,))
            conn.commit()
            
            # 获取数据
            filters = json.loads(task['filters']) if isinstance(task['filters'], str) else task['filters']
            data = ExportService._fetch_data(conn, task['user_id'], task['task_type'], filters)
            
            # 根据格式导出
            export_func = {
                'markdown': ExportService._export_markdown,
                'html': ExportService._export_html,
                'json': ExportService._export_json,
                'pdf': ExportService._export_pdf,
                'docx': ExportService._export_docx
            }.get(task['export_format'])
            
            if not export_func:
                raise ValueError(f'不支持的导出格式: {task["export_format"]}')
            
            # 执行导出
            result = export_func(data, task, conn)
            
            # 更新任务状态
            if result['success']:
                cursor.execute("""
                    UPDATE export_tasks
                    SET status = 'completed',
                        file_path = %s,
                        file_size = %s,
                        completed_at = NOW()
                    WHERE id = %s
                """, (result['file_path'], result['file_size'], task_id))
            else:
                cursor.execute("""
                    UPDATE export_tasks
                    SET status = 'failed',
                        error_message = %s
                    WHERE id = %s
                """, (result.get('message', '未知错误'), task_id))
            
            conn.commit()
            return result
            
        except Exception as e:
            # 更新任务为失败状态
            cursor.execute("""
                UPDATE export_tasks
                SET status = 'failed',
                    error_message = %s
                WHERE id = %s
            """, (str(e), task_id))
            conn.commit()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def get_task_status(conn, task_id: int) -> Dict:
        """
        获取任务状态
        
        Args:
            conn: 数据库连接
            task_id: 任务ID
            
        Returns:
            任务状态
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT * FROM export_tasks WHERE id = %s
            """, (task_id,))
            
            task = cursor.fetchone()
            if not task:
                return {'success': False, 'message': '任务不存在'}
            
            return {
                'success': True,
                'task': task
            }
            
        finally:
            cursor.close()
    
    @staticmethod
    def get_user_tasks(conn, user_id: int, limit: int = 20) -> List[Dict]:
        """
        获取用户的导出任务列表
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            limit: 返回数量
            
        Returns:
            任务列表
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT * FROM export_tasks
                WHERE user_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (user_id, limit))
            
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    @staticmethod
    def get_templates(conn, user_id: Optional[int] = None) -> List[Dict]:
        """
        获取导出模板列表
        
        Args:
            conn: 数据库连接
            user_id: 用户ID (可选)
            
        Returns:
            模板列表
        """
        cursor = conn.cursor(dictionary=True)
        try:
            if user_id:
                cursor.execute("""
                    SELECT * FROM export_templates
                    WHERE user_id IS NULL OR user_id = %s
                    ORDER BY is_default DESC, created_at DESC
                """, (user_id,))
            else:
                cursor.execute("""
                    SELECT * FROM export_templates
                    WHERE user_id IS NULL
                    ORDER BY is_default DESC, created_at DESC
                """)
            
            templates = cursor.fetchall()
            
            # 解析JSON配置
            for template in templates:
                if isinstance(template['config'], str):
                    template['config'] = json.loads(template['config'])
            
            return templates
            
        finally:
            cursor.close()
    
    @staticmethod
    def create_template(conn, user_id: int, name: str, 
                       template_type: str, config: Dict) -> Dict:
        """
        创建自定义模板
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            name: 模板名称
            template_type: 模板类型
            config: 模板配置
            
        Returns:
            创建结果
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                INSERT INTO export_templates
                (user_id, name, template_type, config)
                VALUES (%s, %s, %s, %s)
            """, (user_id, name, template_type, json.dumps(config)))
            
            template_id = cursor.lastrowid
            conn.commit()
            
            return {
                'success': True,
                'template_id': template_id,
                'message': '模板创建成功'
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def _fetch_data(conn, user_id: int, task_type: str, filters: Dict) -> Dict:
        """
        根据类型获取数据
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            task_type: 任务类型
            filters: 筛选条件
            
        Returns:
            数据字典
        """
        cursor = conn.cursor(dictionary=True)
        try:
            data = {'user_id': user_id, 'task_type': task_type}
            
            if task_type in ['notes', 'all']:
                # 获取笔记
                query = "SELECT * FROM notes WHERE user_id = %s"
                params = [user_id]
                
                if filters.get('start_date'):
                    query += " AND created_at >= %s"
                    params.append(filters['start_date'])
                
                if filters.get('end_date'):
                    query += " AND created_at <= %s"
                    params.append(filters['end_date'])
                
                if filters.get('tags'):
                    query += " AND id IN (SELECT note_id FROM note_tags WHERE tag_id IN (%s))"
                    params.append(','.join(map(str, filters['tags'])))
                
                query += " ORDER BY created_at DESC"
                
                cursor.execute(query, params)
                data['notes'] = cursor.fetchall()
            
            if task_type in ['videos', 'all']:
                # 获取视频
                query = "SELECT * FROM videos WHERE user_id = %s"
                params = [user_id]
                
                if filters.get('start_date'):
                    query += " AND created_at >= %s"
                    params.append(filters['start_date'])
                
                if filters.get('end_date'):
                    query += " AND created_at <= %s"
                    params.append(filters['end_date'])
                
                query += " ORDER BY created_at DESC"
                
                cursor.execute(query, params)
                data['videos'] = cursor.fetchall()
            
            if task_type in ['progress', 'all']:
                # 获取学习进度
                cursor.execute("""
                    SELECT * FROM study_sessions
                    WHERE user_id = %s
                    ORDER BY start_time DESC
                """, (user_id,))
                data['sessions'] = cursor.fetchall()
            
            return data
            
        finally:
            cursor.close()
    
    @staticmethod
    def _export_markdown(data: Dict, task: Dict, conn) -> Dict:
        """导出为Markdown格式"""
        try:
            content = f"# 学习数据导出\n\n"
            content += f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            
            if 'notes' in data:
                content += "## 📝 笔记\n\n"
                for note in data['notes']:
                    content += f"### {note['title']}\n\n"
                    content += f"{note['content']}\n\n"
                    content += f"*创建时间: {note['created_at']}*\n\n---\n\n"
            
            if 'videos' in data:
                content += "## 🎥 视频\n\n"
                for video in data['videos']:
                    content += f"- **{video['title']}** ({video['duration']}秒)\n"
                    content += f"  - 来源: {video['source']}\n"
                    content += f"  - 描述: {video.get('description', '无')}\n\n"
            
            # 保存文件
            filename = f"export_{task['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
            file_path = os.path.join('static', 'exports', filename)
            
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            file_size = os.path.getsize(file_path)
            
            return {
                'success': True,
                'file_path': file_path,
                'file_size': file_size
            }
            
        except Exception as e:
            return {'success': False, 'message': str(e)}
    
    @staticmethod
    def _export_html(data: Dict, task: Dict, conn) -> Dict:
        """导出为HTML格式"""
        try:
            html = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>学习数据导出</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }
        h1 { color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }
        h2 { color: #007bff; margin-top: 30px; }
        .note { background: #f8f9fa; padding: 15px; margin: 15px 0; border-radius: 5px; }
        .meta { color: #666; font-size: 0.9em; }
    </style>
</head>
<body>
"""
            html += f"<h1>📚 学习数据导出</h1>\n"
            html += f"<p class='meta'>导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>\n"
            
            if 'notes' in data:
                html += "<h2>📝 笔记</h2>\n"
                for note in data['notes']:
                    html += f"<div class='note'>\n"
                    html += f"<h3>{note['title']}</h3>\n"
                    html += f"<div>{note['content']}</div>\n"
                    html += f"<p class='meta'>创建时间: {note['created_at']}</p>\n"
                    html += "</div>\n"
            
            html += "</body>\n</html>"
            
            # 保存文件
            filename = f"export_{task['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            file_path = os.path.join('static', 'exports', filename)
            
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(html)
            
            file_size = os.path.getsize(file_path)
            
            return {
                'success': True,
                'file_path': file_path,
                'file_size': file_size
            }
            
        except Exception as e:
            return {'success': False, 'message': str(e)}
    
    @staticmethod
    def _export_json(data: Dict, task: Dict, conn) -> Dict:
        """导出为JSON格式"""
        try:
            # 转换日期时间为字符串
            def convert_datetime(obj):
                if isinstance(obj, datetime):
                    return obj.strftime('%Y-%m-%d %H:%M:%S')
                elif isinstance(obj, dict):
                    return {k: convert_datetime(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_datetime(item) for item in obj]
                return obj
            
            export_data = convert_datetime(data)
            
            # 保存文件
            filename = f"export_{task['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            file_path = os.path.join('static', 'exports', filename)
            
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            file_size = os.path.getsize(file_path)
            
            return {
                'success': True,
                'file_path': file_path,
                'file_size': file_size
            }
            
        except Exception as e:
            return {'success': False, 'message': str(e)}
    
    @staticmethod
    def _export_pdf(data: Dict, task: Dict, conn) -> Dict:
        """导出为PDF格式 (需要安装reportlab库)"""
        return {
            'success': False,
            'message': 'PDF导出功能需要安装reportlab库，请运行: pip install reportlab'
        }
    
    @staticmethod
    def _export_docx(data: Dict, task: Dict, conn) -> Dict:
        """导出为Word格式 (需要安装python-docx库)"""
        return {
            'success': False,
            'message': 'Word导出功能需要安装python-docx库，请运行: pip install python-docx'
        }
