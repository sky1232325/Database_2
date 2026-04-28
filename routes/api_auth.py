"""
API认证路由 - 为移动端提供JSON格式的API接口
"""
from flask import Blueprint, request, jsonify, g, current_app
from werkzeug.security import check_password_hash, generate_password_hash
from .utils import get_db, token_required, SECRET_KEY
import jwt
import datetime

api_auth_bp = Blueprint('api_auth', __name__)

@api_auth_bp.route('/login', methods=['POST'])
def api_login():
    """
    API登录接口
    请求体: {"username": "用户名", "password": "密码", "remember": false}
    响应: {"success": true, "data": {"token": "xxx", "user": {...}}, "message": "登录成功"}
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '请求体不能为空'
            }), 400
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        remember = data.get('remember', False)
        
        # 表单验证
        if not username:
            return jsonify({
                'success': False,
                'message': '用户名不能为空'
            }), 400
        
        if not password:
            return jsonify({
                'success': False,
                'message': '密码不能为空'
            }), 400
        
        # 查找用户
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("""
            SELECT * FROM users
            WHERE username = %s OR email = %s
        """, (username, username))

        user = cursor.fetchone()

        if not user:
            cursor.close()
            return jsonify({
                'success': False,
                'message': '用户名或密码错误'
            }), 401

        if user.get('account_status', 'active') != 'active':
            cursor.close()
            return jsonify({
                'success': False,
                'message': '账号已被停用，请联系管理员'
            }), 403

        # 验证密码
        if not check_password_hash(user['password'], password):
            cursor.close()
            return jsonify({
                'success': False,
                'message': '用户名或密码错误'
            }), 401

        # 更新最后登录时间
        cursor.execute("""
            UPDATE users SET updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """, (user['id'],))
        db.commit()
        cursor.close()
        
        # 生成JWT token
        token_expiry = datetime.timedelta(days=30 if remember else 7)
        token = jwt.encode({
            'user_id': user['id'],
            'exp': datetime.datetime.utcnow() + token_expiry
        }, SECRET_KEY, algorithm='HS256')
        
        # 返回用户信息和token
        return jsonify({
            'success': True,
            'data': {
                'token': token,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email'],
                    'created_at': user['created_at'].isoformat() if user['created_at'] else None
                }
            },
            'message': '登录成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'登录失败: {str(e)}'
        }), 500

@api_auth_bp.route('/register', methods=['POST'])
def api_register():
    """
    API注册接口
    请求体: {"username": "用户名", "email": "邮箱", "password": "密码"}
    响应: {"success": true, "data": {"id": 1, "username": "xxx", ...}, "message": "注册成功"}
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '请求体不能为空'
            }), 400
        
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        # 表单验证
        if not username:
            return jsonify({
                'success': False,
                'message': '用户名不能为空'
            }), 400
        
        if len(username) < 3 or len(username) > 50:
            return jsonify({
                'success': False,
                'message': '用户名长度必须在3-50个字符之间'
            }), 400
        
        if not email:
            return jsonify({
                'success': False,
                'message': '邮箱不能为空'
            }), 400
        
        # 简单的邮箱格式验证
        if '@' not in email or '.' not in email:
            return jsonify({
                'success': False,
                'message': '邮箱格式不正确'
            }), 400
        
        if not password:
            return jsonify({
                'success': False,
                'message': '密码不能为空'
            }), 400
        
        if len(password) < 6:
            return jsonify({
                'success': False,
                'message': '密码长度至少为6个字符'
            }), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 检查用户名是否已存在
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            cursor.close()
            return jsonify({
                'success': False,
                'message': '用户名已存在'
            }), 400
        
        # 检查邮箱是否已存在
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            return jsonify({
                'success': False,
                'message': '邮箱已被注册'
            }), 400
        
        # 创建新用户
        password_hash = generate_password_hash(password)
        cursor.execute("""
            INSERT INTO users (username, email, password)
            VALUES (%s, %s, %s)
        """, (username, email, password_hash))
        
        db.commit()
        user_id = cursor.lastrowid
        
        # 获取新创建的用户信息
        cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        cursor.close()
        
        return jsonify({
            'success': True,
            'data': {
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'created_at': user['created_at'].isoformat() if user['created_at'] else None
            },
            'message': '注册成功'
        }), 201
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'注册失败: {str(e)}'
        }), 500

@api_auth_bp.route('/user', methods=['GET'])
@token_required
def api_get_user():
    """
    获取当前用户信息 (需要认证)
    响应: {"success": true, "data": {"id": 1, "username": "xxx", ...}, "message": "获取成功"}
    """
    try:
        user = g.current_user
        
        return jsonify({
            'success': True,
            'data': {
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'created_at': user['created_at'].isoformat() if user['created_at'] else None
            },
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取用户信息失败: {str(e)}'
        }), 500

@api_auth_bp.route('/logout', methods=['POST'])
@token_required
def api_logout():
    """
    退出登录 (需要认证)
    响应: {"success": true, "message": "退出成功"}
    """
    # 对于JWT,退出登录主要在客户端完成(删除token)
    # 服务端可以实现token黑名单机制,这里简化处理
    
    return jsonify({
        'success': True,
        'message': '退出成功'
    }), 200

@api_auth_bp.route('/user/profile', methods=['PUT'])
@token_required
def api_update_profile():
    """
    更新用户资料 (需要认证)
    请求体: {"nickname": "昵称", "bio": "个人简介"}
    响应: {"success": true, "data": {...}, "message": "更新成功"}
    """
    try:
        user = g.current_user
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '请求体不能为空'
            }), 400
        
        nickname = data.get('nickname', '').strip()
        bio = data.get('bio', '').strip()
        
        # 更新用户资料
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("""
            UPDATE users 
            SET nickname = %s, bio = %s
            WHERE id = %s
        """, (nickname or user['username'], bio, user['id']))
        
        db.commit()
        
        # 获取更新后的用户信息
        cursor.execute("SELECT * FROM users WHERE id = %s", (user['id'],))
        updated_user = cursor.fetchone()
        cursor.close()
        
        return jsonify({
            'success': True,
            'data': {
                'id': updated_user['id'],
                'username': updated_user['username'],
                'email': updated_user['email'],
                'nickname': updated_user['nickname'],
                'bio': updated_user['bio'],
                'created_at': updated_user['created_at'].isoformat() if updated_user['created_at'] else None
            },
            'message': '资料更新成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        }), 500

@api_auth_bp.route('/user/password', methods=['PUT'])
@token_required
def api_change_password():
    """
    修改密码 (需要认证)
    请求体: {"old_password": "原密码", "new_password": "新密码"}
    响应: {"success": true, "message": "密码修改成功"}
    """
    try:
        user = g.current_user
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '请求体不能为空'
            }), 400
        
        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')
        
        # 验证原密码
        if not old_password or not new_password:
            return jsonify({
                'success': False,
                'message': '原密码和新密码不能为空'
            }), 400
        
        # 验证原密码是否正确
        if not check_password_hash(user['password'], old_password):
            return jsonify({
                'success': False,
                'message': '原密码错误'
            }), 400
        
        # 验证新密码长度
        if len(new_password) < 6:
            return jsonify({
                'success': False,
                'message': '新密码长度至少为6个字符'
            }), 400
        
        # 更新密码
        db = get_db()
        cursor = db.cursor()
        
        new_password_hash = generate_password_hash(new_password)
        cursor.execute("""
            UPDATE users
            SET password = %s
            WHERE id = %s
        """, (new_password_hash, user['id']))
        
        db.commit()
        cursor.close()
        
        return jsonify({
            'success': True,
            'message': '密码修改成功,请重新登录'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'修改密码失败: {str(e)}'
        }), 500
