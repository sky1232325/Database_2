"""
导出功能API路由 📄
提供数据导出相关接口
"""
from flask import Blueprint, request, jsonify, session, send_file
from functools import wraps
from services.export_service import ExportService
import MySQLdb.cursors
from config import Config
import os

# 创建蓝图
export_bp = Blueprint('export', __name__, url_prefix='/api/export')

def login_required(f):
    """登录验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        return f(*args, **kwargs)
    return decorated_function

def get_db_connection():
    """获取数据库连接"""
    return MySQLdb.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        charset='utf8mb4',
        cursorclass=MySQLdb.cursors.DictCursor
    )


@export_bp.route('/create', methods=['POST'])
@login_required
def create_export_task():
    """
    创建导出任务
    
    请求: POST /api/export/create
    Body:
    {
        "task_type": "notes",
        "export_format": "markdown",
        "filters": {
            "start_date": "2024-01-01",
            "end_date": "2024-12-31",
            "tags": [1, 2, 3]
        },
        "template_id": 1
    }
    
    响应:
    {
        "success": true,
        "task_id": 1,
        "message": "导出任务已创建，正在处理..."
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    task_type = data.get('task_type')
    export_format = data.get('export_format')
    filters = data.get('filters', {})
    template_id = data.get('template_id')
    
    if not task_type:
        return jsonify({'error': '请指定导出类型'}), 400
    
    if task_type not in ['notes', 'videos', 'progress', 'all']:
        return jsonify({'error': '无效的导出类型'}), 400
    
    if not export_format:
        return jsonify({'error': '请指定导出格式'}), 400
    
    if export_format not in ExportService.EXPORT_FORMATS:
        return jsonify({'error': f'不支持的导出格式，支持: {", ".join(ExportService.EXPORT_FORMATS)}'}), 400
    
    try:
        conn = get_db_connection()
        result = ExportService.create_export_task(
            conn, user_id, task_type, export_format, filters, template_id
        )
        
        if result['success']:
            # 异步处理导出任务（这里简化为同步处理）
            task_id = result['task_id']
            process_result = ExportService.process_export_task(conn, task_id)
            
            if process_result['success']:
                result['file_path'] = process_result['file_path']
                result['file_size'] = process_result['file_size']
                result['message'] = '导出成功!'
        
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@export_bp.route('/tasks', methods=['GET'])
@login_required
def get_tasks():
    """
    获取导出任务列表
    
    请求: GET /api/export/tasks?limit=20
    
    参数:
    - limit: 返回数量 (默认20)
    
    响应:
    {
        "tasks": [
            {
                "id": 1,
                "task_type": "notes",
                "export_format": "markdown",
                "status": "completed",
                "file_path": "/static/exports/...",
                "file_size": 12345,
                "created_at": "2024-01-01 10:00:00",
                "completed_at": "2024-01-01 10:01:00"
            }
        ]
    }
    """
    user_id = session['user_id']
    limit = request.args.get('limit', 20, type=int)
    
    if limit > 100:
        return jsonify({'error': '最多返回100条记录'}), 400
    
    try:
        conn = get_db_connection()
        tasks = ExportService.get_user_tasks(conn, user_id, limit)
        conn.close()
        
        # 转换日期时间为字符串
        for task in tasks:
            if task['created_at']:
                task['created_at'] = task['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            if task['completed_at']:
                task['completed_at'] = task['completed_at'].strftime('%Y-%m-%d %H:%M:%S')
            
            # 解析JSON字段
            if isinstance(task['filters'], str):
                import json
                task['filters'] = json.loads(task['filters'])
        
        return jsonify({'tasks': tasks}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@export_bp.route('/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task_status(task_id):
    """
    获取导出任务状态
    
    请求: GET /api/export/tasks/<task_id>
    
    响应:
    {
        "success": true,
        "task": {
            "id": 1,
            "status": "completed",
            "file_path": "/static/exports/...",
            "file_size": 12345
        }
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = ExportService.get_task_status(conn, task_id)
        conn.close()
        
        if not result['success']:
            return jsonify({'error': result['message']}), 404
        
        # 验证任务所有权
        if result['task']['user_id'] != user_id:
            return jsonify({'error': '无权访问此任务'}), 403
        
        # 转换日期时间
        task = result['task']
        if task['created_at']:
            task['created_at'] = task['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        if task['completed_at']:
            task['completed_at'] = task['completed_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@export_bp.route('/download/<int:task_id>', methods=['GET'])
@login_required
def download_file(task_id):
    """
    下载导出文件
    
    请求: GET /api/export/download/<task_id>
    
    响应: 文件下载流
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = ExportService.get_task_status(conn, task_id)
        conn.close()
        
        if not result['success']:
            return jsonify({'error': result['message']}), 404
        
        task = result['task']
        
        # 验证任务所有权
        if task['user_id'] != user_id:
            return jsonify({'error': '无权访问此文件'}), 403
        
        # 验证任务状态
        if task['status'] != 'completed':
            return jsonify({'error': '文件尚未生成'}), 400
        
        # 验证文件存在
        file_path = task['file_path']
        if not os.path.exists(file_path):
            return jsonify({'error': '文件不存在'}), 404
        
        # 发送文件
        return send_file(
            file_path,
            as_attachment=True,
            download_name=os.path.basename(file_path)
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@export_bp.route('/templates', methods=['GET'])
@login_required
def get_templates():
    """
    获取导出模板列表
    
    请求: GET /api/export/templates
    
    响应:
    {
        "templates": [
            {
                "id": 1,
                "name": "简洁模板",
                "template_type": "simple",
                "config": {...},
                "is_default": true
            }
        ]
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        templates = ExportService.get_templates(conn, user_id)
        conn.close()
        
        return jsonify({'templates': templates}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@export_bp.route('/templates', methods=['POST'])
@login_required
def create_template():
    """
    创建自定义模板
    
    请求: POST /api/export/templates
    Body:
    {
        "name": "我的模板",
        "template_type": "custom",
        "config": {
            "font_size": 12,
            "line_height": 1.5,
            "include_toc": true
        }
    }
    
    响应:
    {
        "success": true,
        "template_id": 1,
        "message": "模板创建成功"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    name = data.get('name')
    template_type = data.get('template_type')
    config = data.get('config', {})
    
    if not name:
        return jsonify({'error': '请输入模板名称'}), 400
    
    if not template_type:
        return jsonify({'error': '请指定模板类型'}), 400
    
    if template_type not in ExportService.TEMPLATE_TYPES:
        return jsonify({'error': f'无效的模板类型，支持: {", ".join(ExportService.TEMPLATE_TYPES.keys())}'}), 400
    
    try:
        conn = get_db_connection()
        result = ExportService.create_template(conn, user_id, name, template_type, config)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@export_bp.route('/formats', methods=['GET'])
@login_required
def get_formats():
    """
    获取支持的导出格式
    
    请求: GET /api/export/formats
    
    响应:
    {
        "formats": ["pdf", "docx", "markdown", "html", "json"]
    }
    """
    return jsonify({'formats': ExportService.EXPORT_FORMATS}), 200
