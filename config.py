"""
应用配置文件
"""
import os
from dotenv import load_dotenv
from datetime import timedelta

# 加载环境变量 - 强制使用UTF-8编码
load_dotenv(encoding='utf-8')

class Config:
    """应用配置类"""
    
    # Flask基础配置
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-please-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', '0') == '1'
    
    # MySQL数据库配置
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DB = os.getenv('MYSQL_DB', 'learning_partner')
    MYSQL_CHARSET = 'utf8mb4'
    
    # Session配置
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # 文件上传配置
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'mp4', 'avi', 'mov'}
    
    # AI API配置
    AI_API_KEY = os.getenv('AI_API_KEY', '')
    AI_API_BASE = os.getenv('AI_API_BASE', 'https://ai.gitee.com/v1')
    AI_MODEL = os.getenv('AI_MODEL', 'DeepSeek-V3_1')
    AI_MAX_TOKENS = 2000
    
    # Gitee AI配置
    GITEE_AI_API_KEY = os.getenv('GITEE_AI_API_KEY', '')
    GITEE_AI_API_KEYS = [k.strip() for k in os.getenv('GITEE_AI_API_KEYS', '').split(',') if k.strip()]
    GITEE_AI_BASE_URL = os.getenv('GITEE_AI_BASE_URL', 'https://ai.gitee.com/v1')
    
    # AI提供商配置
    AI_PROVIDERS = {
        'openai': {
            'base_url': os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1'),
            'api_key': os.getenv('OPENAI_API_KEY', ''),
            'default_headers': {}
        },
        'gitee': {
            'base_url': os.getenv('GITEE_AI_BASE_URL', 'https://ai.gitee.com/v1'),
            'api_key': os.getenv('GITEE_AI_API_KEY', ''),
            'api_keys': [k.strip() for k in os.getenv('GITEE_AI_API_KEYS', '').split(',') if k.strip()],
            'default_headers': {'X-Failover-Enabled': 'true'}
        },
        'deepseek': {
            'base_url': os.getenv('DEEPSEEK_BASE_URL', os.getenv('GITEE_AI_BASE_URL', 'https://ai.gitee.com/v1')),
            'api_key': os.getenv('DEEPSEEK_API_KEY', os.getenv('GITEE_AI_API_KEY', '')),
            'default_headers': {'X-Failover-Enabled': 'true'}
        }
    }
    
    # AI模型预设配置
    AI_MODELS = {
        'DeepSeek-V3_1': {
            'provider': 'gitee',
            'model': 'DeepSeek-V3_1',
            'temperature': 0.7,
            'top_p': 0.9,
            'max_tokens': 800,
            'extra_body': {'thinking': False, 'top_k': 15}
        },
        'DeepSeek-R1': {
            'provider': 'gitee',
            'model': 'DeepSeek-R1',
            'temperature': 0.6,
            'top_p': 0.7,
            'max_tokens': 8192,
            'extra_body': {'top_k': 50}
        },
        'Qwen3-4B': {
            'provider': 'gitee',
            'model': 'Qwen3-4B',
            'temperature': 0.7,
            'top_p': 0.7,
            'max_tokens': 1024,
            'extra_body': {'top_k': 50, 'frequency_penalty': 1}
        },
        'Qwen3-8B': {
            'provider': 'gitee',
            'model': 'Qwen3-8B',
            'temperature': 0.7,
            'top_p': 0.7,
            'max_tokens': 1024,
            'extra_body': {'top_k': 50, 'frequency_penalty': 1}
        },
        'Qwen3-32B': {
            'provider': 'gitee',
            'model': 'Qwen3-32B',
            'temperature': 0.7,
            'top_p': 0.7,
            'max_tokens': 1024,
            'extra_body': {'top_k': 50, 'frequency_penalty': 1}
        },
        'ERNIE-4.5-Turbo': {
            'provider': 'gitee',
            'model': 'ERNIE-4.5-Turbo',
            'temperature': 0.7,
            'top_p': 0.85,
            'max_tokens': 800,
            'extra_body': {'top_k': 15}
        }
    }
    
    # 视频下载路径配置
    VIDEO_DOWNLOAD_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'downloads', 'videos')
    VIDEO_THUMBNAIL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'thumbnails')
    
    # B站视频提取配置
    BILIBILI_USE_FAST_MODE = os.getenv('BILIBILI_USE_FAST_MODE', '1') == '1'  # 1=快速模式(默认), 0=完整模式
    # 快速模式: 5-15秒, 标题可能是P1/P2/P3
    # 完整模式: 3-10分钟, 标题100%准确
    
    # 分页配置
    ITEMS_PER_PAGE = 12
    
    # 应用信息
    APP_NAME = os.getenv('APP_NAME', '智能学习伙伴系统')
    APP_VERSION = os.getenv('APP_VERSION', '1.0.0')
    
    @staticmethod
    def init_app(app):
        """初始化应用配置"""
        # 创建必要的目录
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.VIDEO_DOWNLOAD_PATH, exist_ok=True)
        os.makedirs(Config.VIDEO_THUMBNAIL_PATH, exist_ok=True)
