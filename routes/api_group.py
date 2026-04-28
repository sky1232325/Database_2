"""
学习小组API路由 👥
提供小组管理、资源共享、讨论、作业等接口
"""
from flask import Blueprint, request, jsonify, session
from functools import wraps
from services.group_service import GroupService
import MySQLdb.cursors
from config import Config
from datetime import datetime

# 创建蓝图
group_bp = Blueprint('group', __name__, url_prefix='/api/group')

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


@group_bp.route('/create', methods=['POST'])
@login_required
def create_group():
    """
    创建学习小组
    
    请求: POST /api/group/create
    Body:
    {
        "name": "Python学习小组",
        "description": "一起学习Python编程",
        "max_members": 50
    }
    
    响应:
    {
        "success": true,
        "group_id": 1,
        "message": "学习小组创建成功"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    name = data.get('name')
    description = data.get('description', '')
    max_members = data.get('max_members', 50)
    
    if not name:
        return jsonify({'error': '请输入小组名称'}), 400
    
    if max_members < 2 or max_members > 500:
        return jsonify({'error': '小组人数必须在2-500之间'}), 400
    
    try:
        conn = get_db_connection()
        result = GroupService.create_group(conn, user_id, name, description, max_members)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/<int:group_id>/join', methods=['POST'])
@login_required
def join_group(group_id):
    """
    加入学习小组
    
    请求: POST /api/group/<group_id>/join
    
    响应:
    {
        "success": true,
        "message": "加入小组成功!"
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = GroupService.join_group(conn, user_id, group_id)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/<int:group_id>/leave', methods=['POST'])
@login_required
def leave_group(group_id):
    """
    退出学习小组
    
    请求: POST /api/group/<group_id>/leave
    
    响应:
    {
        "success": true,
        "message": "退出小组成功"
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = GroupService.leave_group(conn, user_id, group_id)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/<int:group_id>', methods=['GET'])
@login_required
def get_group_detail(group_id):
    """
    获取小组详情
    
    请求: GET /api/group/<group_id>
    
    响应:
    {
        "success": true,
        "group": {
            "id": 1,
            "name": "Python学习小组",
            "description": "...",
            "member_count": 10,
            "max_members": 50,
            "members": [...],
            "user_role": "member"
        }
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = GroupService.get_group_detail(conn, group_id, user_id)
        conn.close()
        
        if result['success']:
            # 转换日期时间
            group = result['group']
            if group['created_at']:
                group['created_at'] = group['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            
            for member in group['members']:
                if member['joined_at']:
                    member['joined_at'] = member['joined_at'].strftime('%Y-%m-%d %H:%M:%S')
            
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/<int:group_id>/resources', methods=['POST'])
@login_required
def share_resource(group_id):
    """
    分享资源到小组
    
    请求: POST /api/group/<group_id>/resources
    Body:
    {
        "resource_type": "video",
        "resource_id": 123,
        "title": "Python基础教程",
        "description": "适合初学者的教程"
    }
    
    响应:
    {
        "success": true,
        "resource_id": 1,
        "message": "资源分享成功"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    resource_type = data.get('resource_type')
    resource_id = data.get('resource_id')
    title = data.get('title')
    description = data.get('description', '')
    
    if not resource_type:
        return jsonify({'error': '请指定资源类型'}), 400
    
    if resource_type not in ['video', 'note', 'document']:
        return jsonify({'error': '无效的资源类型，支持: video, note, document'}), 400
    
    if not resource_id:
        return jsonify({'error': '请指定资源ID'}), 400
    
    if not title:
        return jsonify({'error': '请输入资源标题'}), 400
    
    try:
        conn = get_db_connection()
        result = GroupService.share_resource(
            conn, user_id, group_id, resource_type, resource_id, title, description
        )
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/<int:group_id>/resources', methods=['GET'])
@login_required
def get_resources(group_id):
    """
    获取小组资源列表
    
    请求: GET /api/group/<group_id>/resources?type=video&limit=20
    
    参数:
    - type: 资源类型筛选 (可选)
    - limit: 返回数量 (默认20)
    
    响应:
    {
        "resources": [
            {
                "id": 1,
                "resource_type": "video",
                "resource_id": 123,
                "title": "Python基础教程",
                "description": "...",
                "username": "user1",
                "created_at": "2024-01-01 10:00:00"
            }
        ]
    }
    """
    resource_type = request.args.get('type')
    limit = request.args.get('limit', 20, type=int)
    
    if limit > 100:
        return jsonify({'error': '最多返回100条记录'}), 400
    
    try:
        conn = get_db_connection()
        resources = GroupService.get_group_resources(conn, group_id, resource_type, limit)
        conn.close()
        
        # 转换日期时间
        for resource in resources:
            if resource['created_at']:
                resource['created_at'] = resource['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({'resources': resources}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/<int:group_id>/discussions', methods=['POST'])
@login_required
def create_discussion(group_id):
    """
    创建小组讨论
    
    请求: POST /api/group/<group_id>/discussions
    Body:
    {
        "title": "如何学习Python?",
        "content": "大家有什么好的学习方法吗?"
    }
    
    响应:
    {
        "success": true,
        "discussion_id": 1,
        "message": "讨论创建成功"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    title = data.get('title')
    content = data.get('content')
    
    if not title:
        return jsonify({'error': '请输入讨论标题'}), 400
    
    if not content:
        return jsonify({'error': '请输入讨论内容'}), 400
    
    try:
        conn = get_db_connection()
        result = GroupService.create_discussion(conn, user_id, group_id, title, content)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/discussions/<int:discussion_id>/reply', methods=['POST'])
@login_required
def reply_discussion(discussion_id):
    """
    回复讨论
    
    请求: POST /api/group/discussions/<discussion_id>/reply
    Body:
    {
        "content": "我觉得可以从基础开始...",
        "parent_id": null
    }
    
    响应:
    {
        "success": true,
        "reply_id": 1,
        "message": "回复成功"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    content = data.get('content')
    parent_id = data.get('parent_id')
    
    if not content:
        return jsonify({'error': '请输入回复内容'}), 400
    
    try:
        conn = get_db_connection()
        result = GroupService.reply_discussion(conn, user_id, discussion_id, content, parent_id)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/<int:group_id>/discussions', methods=['GET'])
@login_required
def get_discussions(group_id):
    """
    获取小组讨论列表
    
    请求: GET /api/group/<group_id>/discussions?limit=20
    
    参数:
    - limit: 返回数量 (默认20)
    
    响应:
    {
        "discussions": [
            {
                "id": 1,
                "title": "如何学习Python?",
                "content": "...",
                "reply_count": 5,
                "view_count": 100,
                "is_pinned": false,
                "username": "user1",
                "created_at": "2024-01-01 10:00:00"
            }
        ]
    }
    """
    limit = request.args.get('limit', 20, type=int)
    
    if limit > 100:
        return jsonify({'error': '最多返回100条记录'}), 400
    
    try:
        conn = get_db_connection()
        discussions = GroupService.get_discussions(conn, group_id, limit)
        conn.close()
        
        # 转换日期时间
        for discussion in discussions:
            if discussion['created_at']:
                discussion['created_at'] = discussion['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            if discussion['last_reply_at']:
                discussion['last_reply_at'] = discussion['last_reply_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({'discussions': discussions}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/<int:group_id>/assignments', methods=['POST'])
@login_required
def create_assignment(group_id):
    """
    创建小组作业
    
    请求: POST /api/group/<group_id>/assignments
    Body:
    {
        "title": "Python练习题1",
        "description": "完成以下练习题...",
        "due_date": "2024-12-31 23:59:59"
    }
    
    响应:
    {
        "success": true,
        "assignment_id": 1,
        "message": "作业创建成功"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    title = data.get('title')
    description = data.get('description', '')
    due_date_str = data.get('due_date')
    
    if not title:
        return jsonify({'error': '请输入作业标题'}), 400
    
    if not due_date_str:
        return jsonify({'error': '请设置截止日期'}), 400
    
    try:
        due_date = datetime.strptime(due_date_str, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        return jsonify({'error': '日期格式错误，应为: YYYY-MM-DD HH:MM:SS'}), 400
    
    if due_date <= datetime.now():
        return jsonify({'error': '截止日期必须在未来'}), 400
    
    try:
        conn = get_db_connection()
        result = GroupService.create_assignment(conn, user_id, group_id, title, description, due_date)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/assignments/<int:assignment_id>/submit', methods=['POST'])
@login_required
def submit_assignment(assignment_id):
    """
    提交作业
    
    请求: POST /api/group/assignments/<assignment_id>/submit
    Body:
    {
        "content": "这是我的答案...",
        "attachments": "/uploads/homework1.pdf"
    }
    
    响应:
    {
        "success": true,
        "submission_id": 1,
        "message": "作业提交成功"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    content = data.get('content')
    attachments = data.get('attachments')
    
    if not content:
        return jsonify({'error': '请输入作业内容'}), 400
    
    try:
        conn = get_db_connection()
        result = GroupService.submit_assignment(conn, user_id, assignment_id, content, attachments)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/submissions/<int:submission_id>/grade', methods=['POST'])
@login_required
def grade_submission(submission_id):
    """
    批改作业
    
    请求: POST /api/group/submissions/<submission_id>/grade
    Body:
    {
        "score": 85,
        "feedback": "完成得很好，但有些地方可以改进..."
    }
    
    响应:
    {
        "success": true,
        "message": "批改完成"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    score = data.get('score')
    feedback = data.get('feedback', '')
    
    if score is None:
        return jsonify({'error': '请输入分数'}), 400
    
    if not 0 <= score <= 100:
        return jsonify({'error': '分数必须在0-100之间'}), 400
    
    try:
        conn = get_db_connection()
        result = GroupService.grade_submission(conn, user_id, submission_id, score, feedback)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@group_bp.route('/roles', methods=['GET'])
@login_required
def get_roles():
    """
    获取小组角色列表
    
    请求: GET /api/group/roles
    
    响应:
    {
        "roles": {
            "owner": "组长",
            "admin": "管理员",
            "member": "成员"
        }
    }
    """
    return jsonify({'roles': GroupService.MEMBER_ROLES}), 200
