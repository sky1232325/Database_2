"""
认证路由 - 用户注册、登录、登出
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import User
from .utils import get_db
import re
import os
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """用户注册"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # 验证输入
        if not username or not email or not password:
            flash('所有字段都是必填的', 'danger')
            return render_template('register.html')
        
        if len(username) < 3 or len(username) > 20:
            flash('用户名长度应在3-20个字符之间', 'danger')
            return render_template('register.html')
        
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            flash('用户名只能包含字母、数字和下划线', 'danger')
            return render_template('register.html')
        
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            flash('请输入有效的邮箱地址', 'danger')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('密码长度至少为6个字符', 'danger')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('两次输入的密码不一致', 'danger')
            return render_template('register.html')
        
        db = get_db()
        cursor = db.cursor()
        
        # 检查用户名是否已存在
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            flash('用户名已存在', 'danger')
            cursor.close()
            return render_template('register.html')
        
        # 检查邮箱是否已存在
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            flash('邮箱已被注册', 'danger')
            cursor.close()
            return render_template('register.html')
        
        # 创建新用户
        password_hash = generate_password_hash(password)
        cursor.execute("""
            INSERT INTO users (username, email, password, nickname)
            VALUES (%s, %s, %s, %s)
        """, (username, email, password_hash, username))
        
        db.commit()
        cursor.close()
        
        flash('注册成功!请登录', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """用户登录"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)
        
        if not username or not password:
            flash('请输入用户名和密码', 'danger')
            return render_template('login.html')
        
        db = get_db()
        cursor = db.cursor()
        
        # 查找用户(支持用户名或邮箱登录)
        cursor.execute("""
            SELECT * FROM users
            WHERE username = %s OR email = %s
        """, (username, username))

        user_data = cursor.fetchone()

        if user_data and check_password_hash(user_data['password'], password):
            if user_data.get('account_status', 'active') != 'active':
                flash('账号已被停用，请联系管理员', 'danger')
                cursor.close()
                return render_template('login.html')

            # 更新最后登录时间
            cursor.execute("""
                UPDATE users SET updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (user_data['id'],))
            db.commit()
            
            user = User(user_data)
            login_user(user, remember=remember)
            
            cursor.close()
            
            # 重定向到之前访问的页面或仪表板
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('dashboard'))
        else:
            flash('用户名或密码错误', 'danger')
            cursor.close()
    
    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    """用户登出"""
    logout_user()
    flash('您已成功登出', 'info')
    return redirect(url_for('index'))

@auth_bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """编辑个人资料"""
    if request.method == 'POST':
        nickname = request.form.get('nickname', '').strip()
        bio = request.form.get('bio', '').strip()
        avatar_url = current_user.avatar  # 默认使用当前头像
        
        # 处理头像上传
        if 'avatar' in request.files:
            avatar_file = request.files['avatar']
            if avatar_file and avatar_file.filename:
                # 验证文件类型
                allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
                filename = secure_filename(avatar_file.filename)
                file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
                
                if file_ext not in allowed_extensions:
                    flash('只支持 JPG、PNG、GIF 格式的图片', 'danger')
                    return redirect(url_for('auth.edit_profile'))
                
                # 验证文件大小 (5MB)
                avatar_file.seek(0, 2)  # 移动到文件末尾
                file_size = avatar_file.tell()
                avatar_file.seek(0)  # 回到文件开头
                
                if file_size > 5 * 1024 * 1024:
                    flash('图片大小不能超过 5MB', 'danger')
                    return redirect(url_for('auth.edit_profile'))
                
                # 生成唯一文件名
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
                new_filename = f"avatar_{current_user.id}_{timestamp}.{file_ext}"
                
                # 确保上传目录存在
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'avatars')
                os.makedirs(upload_folder, exist_ok=True)
                
                # 保存文件
                filepath = os.path.join(upload_folder, new_filename)
                avatar_file.save(filepath)
                
                # 生成URL
                avatar_url = url_for('static', filename=f'uploads/avatars/{new_filename}')
                
                # 删除旧头像 (如果存在且不是默认头像)
                if current_user.avatar and '/uploads/avatars/' in current_user.avatar:
                    old_avatar_path = os.path.join(
                        current_app.root_path, 
                        'static', 
                        current_user.avatar.replace('/static/', '')
                    )
                    if os.path.exists(old_avatar_path):
                        try:
                            os.remove(old_avatar_path)
                        except:
                            pass
        
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("""
            UPDATE users 
            SET nickname = %s, bio = %s, avatar = %s
            WHERE id = %s
        """, (nickname or current_user.username, bio, avatar_url, current_user.id))
        
        db.commit()
        cursor.close()
        
        flash('个人资料更新成功', 'success')
        return redirect(url_for('profile'))
    
    return render_template('edit_profile.html')

@auth_bp.route('/profile/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """修改密码"""
    if request.method == 'POST':
        old_password = request.form.get('old_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not old_password or not new_password or not confirm_password:
            flash('所有字段都是必填的', 'danger')
            return render_template('change_password.html')
        
        if not current_user.check_password(old_password):
            flash('原密码错误', 'danger')
            return render_template('change_password.html')
        
        if len(new_password) < 6:
            flash('新密码长度至少为6个字符', 'danger')
            return render_template('change_password.html')
        
        if new_password != confirm_password:
            flash('两次输入的新密码不一致', 'danger')
            return render_template('change_password.html')
        
        db = get_db()
        cursor = db.cursor()
        
        new_password_hash = generate_password_hash(new_password)
        cursor.execute("""
            UPDATE users
            SET password = %s
            WHERE id = %s
        """, (new_password_hash, current_user.id))
        
        db.commit()
        cursor.close()
        
        flash('密码修改成功,请重新登录', 'success')
        logout_user()
        return redirect(url_for('auth.login'))
    
    return render_template('change_password.html')
