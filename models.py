"""
数据模型定义
"""
from flask_login import UserMixin

class User(UserMixin):
    """用户模型"""
    
    def __init__(self, user_data):
        """初始化用户对象
        
        Args:
            user_data: 从数据库查询的用户字典数据
        """
        self.id = user_data['id']
        self.username = user_data['username']
        self.email = user_data['email']
        self.nickname = user_data.get('nickname', '')
        self.avatar = user_data.get('avatar', '')
        self.bio = user_data.get('bio', '')
        self.level = user_data.get('level', 1)
        self.exp = user_data.get('exp', user_data.get('experience', 0))
        self.experience = self.exp
        self.account_status = user_data.get('account_status', 'active')
        self.created_at = user_data.get('created_at')
        self.updated_at = user_data.get('updated_at')
    
    def get_id(self):
        """返回用户ID（Flask-Login需要）"""
        return str(self.id)
    
    def is_active(self):
        """用户是否激活"""
        return self.account_status == 'active'
    
    def is_authenticated(self):
        """用户是否已认证"""
        return True
    
    def is_anonymous(self):
        """是否是匿名用户"""
        return False
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'nickname': self.nickname,
            'avatar': self.avatar,
            'bio': self.bio,
            'level': self.level,
            'exp': self.exp,
            'experience': self.experience,
            'account_status': self.account_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
