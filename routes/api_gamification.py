"""
游戏化系统API路由 🎮
提供签到、任务、钱包、排行榜等接口
"""
from flask import Blueprint, request, jsonify
from flask_login import current_user, login_required as flask_login_required
from functools import wraps
from services.gamification_service import GamificationService
import MySQLdb.cursors
from config import Config

# 创建蓝图
gamification_bp = Blueprint('gamification', __name__, url_prefix='/api/gamification')

def login_required(f):
    """登录验证装饰器"""
    wrapped = flask_login_required(f)

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({'error': '请先登录'}), 401
        return wrapped(*args, **kwargs)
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


@gamification_bp.route('/checkin', methods=['POST'])
@login_required
def check_in():
    """
    每日签到
    
    请求: POST /api/gamification/checkin
    
    响应:
    {
        "success": true,
        "message": "签到成功! 连续签到7天",
        "continuous_days": 7,
        "reward_exp": 20,
        "reward_coins": 70,
        "is_milestone": true
    }
    """
    user_id = current_user.id
    
    try:
        conn = get_db_connection()
        result = GamificationService.check_in(conn, user_id)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gamification_bp.route('/checkin/status', methods=['GET'])
@login_required
def get_check_in_status():
    """
    获取签到状态
    
    请求: GET /api/gamification/checkin/status
    
    响应:
    {
        "checked_today": true,
        "continuous_days": 7,
        "recent_records": ["2024-01-01", "2024-01-02", ...],
        "next_milestone": 14,
        "next_reward": {"exp": 40, "coins": 150}
    }
    """
    user_id = current_user.id
    
    try:
        conn = get_db_connection()
        status = GamificationService.get_check_in_status(conn, user_id)
        conn.close()
        
        # 转换日期为字符串
        status['recent_records'] = [str(d) for d in status['recent_records']]
        
        return jsonify(status), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gamification_bp.route('/tasks', methods=['GET'])
@login_required
def get_tasks():
    """
    获取每日任务列表
    
    请求: GET /api/gamification/tasks
    
    响应:
    {
        "tasks": [
            {
                "id": 1,
                "name": "学习30分钟",
                "task_type": "study_time",
                "requirement": {"count": 30, "unit": "minutes"},
                "reward_exp": 10,
                "reward_coins": 20,
                "progress": 15,
                "is_completed": false
            }
        ]
    }
    """
    user_id = current_user.id
    
    try:
        conn = get_db_connection()
        tasks = GamificationService.get_daily_tasks(conn, user_id)
        conn.close()
        
        return jsonify({'tasks': tasks}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gamification_bp.route('/tasks/<int:task_id>/claim', methods=['POST'])
@login_required
def claim_task_reward(task_id):
    """
    领取任务奖励
    
    请求: POST /api/gamification/tasks/<task_id>/claim
    
    响应:
    {
        "success": true,
        "message": "领取成功!",
        "reward_exp": 10,
        "reward_coins": 20
    }
    """
    user_id = current_user.id
    
    try:
        conn = get_db_connection()
        result = GamificationService.claim_task_reward(conn, user_id, task_id)
        conn.close()
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify({'error': result['message']}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gamification_bp.route('/wallet', methods=['GET'])
@login_required
def get_wallet():
    """
    获取钱包信息
    
    请求: GET /api/gamification/wallet
    
    响应:
    {
        "coins": 520,
        "points": 100,
        "total_earned_coins": 1000,
        "total_spent_coins": 480
    }
    """
    user_id = current_user.id
    
    try:
        conn = get_db_connection()
        wallet = GamificationService.get_wallet(conn, user_id)
        conn.close()
        
        return jsonify(wallet), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gamification_bp.route('/wallet/transactions', methods=['GET'])
@login_required
def get_transactions():
    """
    获取交易记录
    
    请求: GET /api/gamification/wallet/transactions?limit=20
    
    参数:
    - limit: 返回数量 (默认20)
    
    响应:
    {
        "transactions": [
            {
                "id": 1,
                "transaction_type": "reward",
                "amount": 20,
                "balance_after": 520,
                "description": "签到奖励(连续7天)",
                "created_at": "2024-01-01 10:00:00"
            }
        ]
    }
    """
    user_id = current_user.id
    limit = request.args.get('limit', 20, type=int)
    
    if limit > 100:
        return jsonify({'error': '最多返回100条记录'}), 400
    
    try:
        conn = get_db_connection()
        transactions = GamificationService.get_transactions(conn, user_id, limit)
        conn.close()
        
        # 转换日期时间为字符串
        for t in transactions:
            if t['created_at']:
                t['created_at'] = t['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({'transactions': transactions}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gamification_bp.route('/leaderboard', methods=['GET'])
@login_required
def get_leaderboard():
    """
    获取排行榜
    
    请求: GET /api/gamification/leaderboard?type=study_time&period=weekly&limit=10
    
    参数:
    - type: 排行榜类型 (study_time/exp/pomodoro，默认study_time)
    - period: 周期 (daily/weekly/monthly/all，默认weekly)
    - limit: 返回数量 (默认10，最大50)
    
    响应:
    {
        "leaderboard": [
            {
                "id": 1,
                "username": "user1",
                "nickname": "学霸",
                "avatar": "/static/uploads/avatars/user1.jpg",
                "level": 10,
                "score": 1200,
                "rank_position": 1
            }
        ]
    }
    """
    board_type = request.args.get('type', 'study_time')
    period = request.args.get('period', 'weekly')
    limit = request.args.get('limit', 10, type=int)
    
    # 参数验证
    valid_types = ['study_time', 'exp', 'pomodoro']
    valid_periods = ['daily', 'weekly', 'monthly', 'all']
    
    if board_type not in valid_types:
        return jsonify({'error': f'无效的排行榜类型，有效值: {", ".join(valid_types)}'}), 400
    
    if period not in valid_periods:
        return jsonify({'error': f'无效的周期，有效值: {", ".join(valid_periods)}'}), 400
    
    if limit > 50:
        return jsonify({'error': '最多返回50条记录'}), 400
    
    try:
        conn = get_db_connection()
        leaderboard = GamificationService.get_leaderboard(conn, board_type, period, limit)
        conn.close()
        
        return jsonify({'leaderboard': leaderboard}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@gamification_bp.route('/rewards', methods=['GET'])
@login_required
def get_rewards():
    """
    获取奖励配置
    
    请求: GET /api/gamification/rewards
    
    响应:
    {
        "checkin_rewards": {
            "1": {"exp": 5, "coins": 10},
            "3": {"exp": 10, "coins": 30},
            "7": {"exp": 20, "coins": 70}
        }
    }
    """
    return jsonify({
        'checkin_rewards': {str(k): v for k, v in GamificationService.CHECK_IN_REWARDS.items()}
    }), 200
