"""
AI学习路径规划API路由 🤖
提供学习路径推荐、知识图谱等接口
"""
from flask import Blueprint, request, jsonify, session
from functools import wraps
from services.learning_path_service import LearningPathService
import MySQLdb.cursors
from config import Config

# 创建蓝图
learning_path_bp = Blueprint('learning_path', __name__, url_prefix='/api/learning-path')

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


@learning_path_bp.route('/create', methods=['POST'])
@login_required
def create_path():
    """
    创建学习路径
    
    请求: POST /api/learning-path/create
    Body:
    {
        "title": "Python入门路径",
        "description": "从零开始学习Python编程",
        "difficulty": "beginner",
        "estimated_hours": 40,
        "tags": ["Python", "编程", "入门"]
    }
    
    响应:
    {
        "success": true,
        "path_id": 1,
        "message": "学习路径创建成功"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    # 参数验证
    title = data.get('title')
    description = data.get('description')
    difficulty = data.get('difficulty')
    estimated_hours = data.get('estimated_hours')
    tags = data.get('tags', [])
    
    if not title:
        return jsonify({'error': '请输入路径标题'}), 400
    
    if not difficulty:
        return jsonify({'error': '请选择难度级别'}), 400
    
    if difficulty not in LearningPathService.DIFFICULTY_LEVELS:
        return jsonify({'error': f'无效的难度级别，有效值: {", ".join(LearningPathService.DIFFICULTY_LEVELS.keys())}'}), 400
    
    try:
        conn = get_db_connection()
        result = LearningPathService.create_learning_path(
            conn, user_id, title, description or '', difficulty, estimated_hours or 0, tags
        )
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/<int:path_id>/nodes', methods=['POST'])
@login_required
def add_node(path_id):
    """
    添加路径节点
    
    请求: POST /api/learning-path/<path_id>/nodes
    Body:
    {
        "title": "变量和数据类型",
        "node_type": "video",
        "content": {
            "video_id": 123,
            "duration": 600,
            "description": "学习Python的基础数据类型"
        },
        "order_index": 1,
        "parent_id": null
    }
    
    响应:
    {
        "success": true,
        "node_id": 1,
        "message": "节点添加成功"
    }
    """
    data = request.get_json()
    
    # 参数验证
    title = data.get('title')
    node_type = data.get('node_type')
    content = data.get('content', {})
    order_index = data.get('order_index', 0)
    parent_id = data.get('parent_id')
    
    if not title:
        return jsonify({'error': '请输入节点标题'}), 400
    
    if not node_type:
        return jsonify({'error': '请选择节点类型'}), 400
    
    if node_type not in LearningPathService.NODE_TYPES:
        return jsonify({'error': f'无效的节点类型，有效值: {", ".join(LearningPathService.NODE_TYPES.keys())}'}), 400
    
    try:
        conn = get_db_connection()
        result = LearningPathService.add_path_node(
            conn, path_id, title, node_type, content, order_index, parent_id
        )
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/<int:path_id>/start', methods=['POST'])
@login_required
def start_path(path_id):
    """
    开始学习路径
    
    请求: POST /api/learning-path/<path_id>/start
    
    响应:
    {
        "success": true,
        "message": "开始学习路径!"
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = LearningPathService.start_path(conn, user_id, path_id)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/<int:path_id>/nodes/<int:node_id>/complete', methods=['POST'])
@login_required
def complete_node(path_id, node_id):
    """
    完成路径节点
    
    请求: POST /api/learning-path/<path_id>/nodes/<node_id>/complete
    
    响应:
    {
        "success": true,
        "message": "节点已完成!",
        "progress_percent": 25,
        "is_path_completed": false
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = LearningPathService.complete_node(conn, user_id, path_id, node_id)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/<int:path_id>', methods=['GET'])
@login_required
def get_path_detail(path_id):
    """
    获取路径详情
    
    请求: GET /api/learning-path/<path_id>
    
    响应:
    {
        "success": true,
        "path": {
            "id": 1,
            "title": "Python入门路径",
            "description": "...",
            "difficulty": "beginner",
            "nodes": [...],
            "user_progress": {...}
        }
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = LearningPathService.get_path_detail(conn, path_id, user_id)
        conn.close()
        
        if result['success']:
            # 转换日期时间
            path = result['path']
            if path['created_at']:
                path['created_at'] = path['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            
            if path.get('user_progress'):
                progress = path['user_progress']
                if progress['start_date']:
                    progress['start_date'] = progress['start_date'].strftime('%Y-%m-%d')
                if progress['completion_date']:
                    progress['completion_date'] = progress['completion_date'].strftime('%Y-%m-%d')
            
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/recommended', methods=['GET'])
@login_required
def get_recommended_paths():
    """
    获取推荐学习路径
    
    请求: GET /api/learning-path/recommended?limit=5
    
    参数:
    - limit: 返回数量 (默认5)
    
    响应:
    {
        "paths": [
            {
                "id": 1,
                "title": "Python入门路径",
                "difficulty": "beginner",
                "estimated_hours": 40,
                "enrolled_count": 100,
                "match_score": 3
            }
        ]
    }
    """
    user_id = session['user_id']
    limit = request.args.get('limit', 5, type=int)
    
    if limit > 20:
        return jsonify({'error': '最多返回20条记录'}), 400
    
    try:
        conn = get_db_connection()
        paths = LearningPathService.get_recommended_paths(conn, user_id, limit)
        conn.close()
        
        # 转换日期时间
        for path in paths:
            if path['created_at']:
                path['created_at'] = path['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({'paths': paths}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/knowledge-graph', methods=['GET'])
@login_required
def get_knowledge_graph():
    """
    获取知识图谱
    
    请求: GET /api/learning-path/knowledge-graph
    
    响应:
    {
        "success": true,
        "nodes": [
            {
                "id": 1,
                "name": "Python基础",
                "category": "编程语言",
                "difficulty": "beginner",
                "related_nodes": [2, 3],
                "mastery_level": 75,
                "practice_count": 10
            }
        ]
    }
    """
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        result = LearningPathService.get_knowledge_graph(conn, user_id)
        conn.close()
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/knowledge/<int:knowledge_id>/mastery', methods=['POST'])
@login_required
def update_knowledge_mastery(knowledge_id):
    """
    更新知识掌握情况
    
    请求: POST /api/learning-path/knowledge/<knowledge_id>/mastery
    Body:
    {
        "score": 85
    }
    
    响应:
    {
        "success": true,
        "message": "知识掌握情况已更新"
    }
    """
    user_id = session['user_id']
    data = request.get_json()
    
    score = data.get('score')
    
    if score is None:
        return jsonify({'error': '请提供练习得分'}), 400
    
    if not 0 <= score <= 100:
        return jsonify({'error': '得分必须在0-100之间'}), 400
    
    try:
        conn = get_db_connection()
        result = LearningPathService.update_knowledge_mastery(conn, user_id, knowledge_id, score)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/weak-points', methods=['GET'])
@login_required
def get_weak_points():
    """
    获取薄弱知识点
    
    请求: GET /api/learning-path/weak-points?limit=5
    
    参数:
    - limit: 返回数量 (默认5)
    
    响应:
    {
        "weak_points": [
            {
                "id": 1,
                "name": "递归算法",
                "category": "算法",
                "mastery_level": 45,
                "practice_count": 3
            }
        ]
    }
    """
    user_id = session['user_id']
    limit = request.args.get('limit', 5, type=int)
    
    if limit > 20:
        return jsonify({'error': '最多返回20条记录'}), 400
    
    try:
        conn = get_db_connection()
        weak_points = LearningPathService.get_weak_points(conn, user_id, limit)
        conn.close()
        
        return jsonify({'weak_points': weak_points}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@learning_path_bp.route('/difficulties', methods=['GET'])
@login_required
def get_difficulties():
    """
    获取难度级别列表
    
    请求: GET /api/learning-path/difficulties
    
    响应:
    {
        "difficulties": {
            "beginner": "入门",
            "intermediate": "进阶",
            "advanced": "高级",
            "expert": "专家"
        }
    }
    """
    return jsonify({'difficulties': LearningPathService.DIFFICULTY_LEVELS}), 200


@learning_path_bp.route('/node-types', methods=['GET'])
@login_required
def get_node_types():
    """
    获取节点类型列表
    
    请求: GET /api/learning-path/node-types
    
    响应:
    {
        "node_types": {
            "video": "视频",
            "reading": "阅读",
            "practice": "练习",
            "project": "项目",
            "quiz": "测验"
        }
    }
    """
    return jsonify({'node_types': LearningPathService.NODE_TYPES}), 200
