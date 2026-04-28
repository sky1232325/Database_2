"""
路由工具模块 - 提供通用的数据库连接和认证装饰器
"""
from flask import g, current_app, request, jsonify
from functools import wraps
import jwt
import MySQLdb.cursors
import os

# JWT密钥
SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-change-this')


def get_db():
    """
    获取数据库连接(线程安全)
    
    优先从g对象获取,如果不存在则从app导入。
    这样既支持API路由,也支持普通Web路由。
    
    Returns:
        MySQLdb.Connection: 数据库连接对象
    """
    if 'db' not in g:
        # 尝试从app模块导入get_db函数
        try:
            from app import get_db as app_get_db
            return app_get_db()
        except ImportError:
            # 如果导入失败,直接创建连接
            g.db = MySQLdb.connect(
                host=current_app.config['MYSQL_HOST'],
                user=current_app.config['MYSQL_USER'],
                password=current_app.config['MYSQL_PASSWORD'],
                database=current_app.config['MYSQL_DB'],
                charset='utf8mb4',
                cursorclass=MySQLdb.cursors.DictCursor
            )
    return g.db


def token_required(f):
    """
    JWT令牌验证装饰器
    
    用于保护需要认证的API端点。
    从Authorization头中提取Bearer令牌并验证。
    验证成功后将用户信息存储在g.current_user中。
    
    Usage:
        @api_bp.route('/protected')
        @token_required
        def protected_route():
            user = g.current_user
            return jsonify({'user_id': user['id']})
    
    Returns:
        function: 装饰后的函数
        
    Raises:
        401: 令牌缺失、无效或已过期
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # 从Authorization头中提取令牌
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]
            except IndexError:
                return jsonify({
                    'success': False,
                    'message': '无效的Authorization头格式'
                }), 401
        
        if not token:
            return jsonify({
                'success': False,
                'message': '缺少认证令牌'
            }), 401
        
        try:
            # 解码JWT令牌
            data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            current_user_id = data['user_id']
            
            # 验证用户是否存在且处于活跃状态
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "SELECT * FROM users WHERE id = %s",
                (current_user_id,)
            )
            user = cursor.fetchone()
            cursor.close()
            
            if not user or user.get('account_status', 'active') != 'active':
                return jsonify({
                    'success': False,
                    'message': '用户不存在或已禁用'
                }), 401
            
            # 将用户信息存储在g对象中
            g.current_user = user
            
        except jwt.ExpiredSignatureError:
            return jsonify({
                'success': False,
                'message': '令牌已过期'
            }), 401
        except jwt.InvalidTokenError:
            return jsonify({
                'success': False,
                'message': '无效的令牌'
            }), 401
        
        return f(*args, **kwargs)
    
    return decorated


def is_admin() -> bool:
    """判断当前请求是否为管理员用户。

    支持两种身份来源：
    - Web 路由：flask_login.current_user（User 对象）
    - API 路由：g.current_user（dict）

    约定：用户名为 'admin' 视为管理员。
    """
    # Web 场景：flask_login
    try:
        from flask_login import current_user as login_current_user
        if getattr(login_current_user, 'is_authenticated', False):
            username = getattr(login_current_user, 'username', '')
            if isinstance(username, str) and username.lower() == 'admin':
                return True
    except Exception:
        pass

    # API 场景：g.current_user
    try:
        user = getattr(g, 'current_user', None)
        if user and isinstance(user, dict):
            username = str(user.get('username', '')).lower()
            if username == 'admin':
                return True
    except Exception:
        pass

    return False
