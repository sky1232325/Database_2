"""
游戏化系统服务模块 🎮
提供签到、任务、钱包、排行榜等功能
"""
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional
import json
import MySQLdb.cursors


def _dict_cursor(conn):
    return conn.cursor(MySQLdb.cursors.DictCursor)


class GamificationService:
    """游戏化系统服务类"""
    
    # 签到奖励配置
    CHECK_IN_REWARDS = {
        1: {'exp': 5, 'coins': 10},       # 第1天
        3: {'exp': 10, 'coins': 30},      # 连续3天
        7: {'exp': 20, 'coins': 70},      # 连续7天
        14: {'exp': 40, 'coins': 150},    # 连续14天
        30: {'exp': 100, 'coins': 300},   # 连续30天
        100: {'exp': 300, 'coins': 1000}, # 连续100天
    }
    
    @staticmethod
    def check_in(conn, user_id: int) -> Dict:
        """
        每日签到
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            
        Returns:
            签到结果
        """
        cursor = _dict_cursor(conn)
        try:
            today = date.today()
            yesterday = today - timedelta(days=1)
            
            # 检查今天是否已签到
            cursor.execute("""
                SELECT id FROM check_in_records
                WHERE user_id = %s AND check_in_date = %s
            """, (user_id, today))
            
            if cursor.fetchone():
                return {
                    'success': False,
                    'message': '今天已经签到过了'
                }
            
            # 获取昨天的签到记录
            cursor.execute("""
                SELECT continuous_days FROM check_in_records
                WHERE user_id = %s AND check_in_date = %s
            """, (user_id, yesterday))
            
            yesterday_record = cursor.fetchone()
            continuous_days = yesterday_record['continuous_days'] + 1 if yesterday_record else 1
            
            # 计算奖励
            base_exp = 5
            base_coins = 10
            bonus_exp = 0
            bonus_coins = 0
            
            for milestone, reward in GamificationService.CHECK_IN_REWARDS.items():
                if continuous_days == milestone:
                    bonus_exp = reward['exp'] - base_exp
                    bonus_coins = reward['coins'] - base_coins
                    break
            
            total_exp = base_exp + bonus_exp
            total_coins = base_coins + bonus_coins
            
            # 插入签到记录
            cursor.execute("""
                INSERT INTO check_in_records
                (user_id, check_in_date, continuous_days, reward_exp, reward_coins)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, today, continuous_days, total_exp, total_coins))
            
            # 更新用户经验值
            cursor.execute("""
                UPDATE users SET exp = exp + %s
                WHERE id = %s
            """, (total_exp, user_id))
            
            # 更新钱包
            GamificationService._update_wallet(cursor, user_id, total_coins, 
                                              f'签到奖励(连续{continuous_days}天)')
            
            conn.commit()
            
            return {
                'success': True,
                'message': f'签到成功! 连续签到{continuous_days}天',
                'continuous_days': continuous_days,
                'reward_exp': total_exp,
                'reward_coins': total_coins,
                'is_milestone': bonus_exp > 0
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def get_check_in_status(conn, user_id: int) -> Dict:
        """
        获取签到状态
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            
        Returns:
            签到状态
        """
        cursor = _dict_cursor(conn)
        try:
            today = date.today()
            
            # 检查今天是否已签到
            cursor.execute("""
                SELECT * FROM check_in_records
                WHERE user_id = %s AND check_in_date = %s
            """, (user_id, today))
            
            today_record = cursor.fetchone()
            checked_today = today_record is not None
            
            # 获取连续签到天数
            if checked_today:
                continuous_days = today_record['continuous_days']
            else:
                yesterday = today - timedelta(days=1)
                cursor.execute("""
                    SELECT continuous_days FROM check_in_records
                    WHERE user_id = %s AND check_in_date = %s
                """, (user_id, yesterday))
                yesterday_record = cursor.fetchone()
                continuous_days = yesterday_record['continuous_days'] if yesterday_record else 0
            
            # 获取最近7天的签到记录
            week_ago = today - timedelta(days=6)
            cursor.execute("""
                SELECT check_in_date FROM check_in_records
                WHERE user_id = %s AND check_in_date >= %s
                ORDER BY check_in_date
            """, (user_id, week_ago))
            
            recent_records = [r['check_in_date'] for r in cursor.fetchall()]
            
            # 计算下一个里程碑
            next_milestone = None
            next_reward = None
            for milestone in sorted(GamificationService.CHECK_IN_REWARDS.keys()):
                if milestone > continuous_days:
                    next_milestone = milestone
                    next_reward = GamificationService.CHECK_IN_REWARDS[milestone]
                    break
            
            return {
                'checked_today': checked_today,
                'continuous_days': continuous_days,
                'recent_records': recent_records,
                'next_milestone': next_milestone,
                'next_reward': next_reward
            }
            
        finally:
            cursor.close()
    
    @staticmethod
    def get_daily_tasks(conn, user_id: int) -> List[Dict]:
        """
        获取每日任务列表
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            
        Returns:
            任务列表
        """
        cursor = _dict_cursor(conn)
        try:
            today = date.today()
            
            # 获取今天的任务
            cursor.execute("""
                SELECT dt.*, 
                       udt.progress, udt.is_completed, udt.completed_at
                FROM daily_tasks dt
                LEFT JOIN user_daily_tasks udt 
                    ON dt.id = udt.task_id AND udt.user_id = %s
                WHERE dt.valid_date IS NULL OR dt.valid_date = %s
                ORDER BY dt.id
            """, (user_id, today))
            
            tasks = cursor.fetchall()
            
            # 解析JSON字段
            for task in tasks:
                if isinstance(task['requirement'], str):
                    task['requirement'] = json.loads(task['requirement'])
                task['progress'] = task['progress'] or 0
                task['is_completed'] = task['is_completed'] or False
            
            return tasks
            
        finally:
            cursor.close()
    
    @staticmethod
    def update_task_progress(conn, user_id: int, task_type: str, increment: int = 1) -> None:
        """
        更新任务进度
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            task_type: 任务类型
            increment: 增量
        """
        cursor = _dict_cursor(conn)
        try:
            today = date.today()
            
            # 获取相关任务
            cursor.execute("""
                SELECT id, requirement FROM daily_tasks
                WHERE task_type = %s AND (valid_date IS NULL OR valid_date = %s)
            """, (task_type, today))
            
            tasks = cursor.fetchall()
            
            for task in tasks:
                requirement = json.loads(task['requirement']) if isinstance(task['requirement'], str) else task['requirement']
                target = requirement.get('count', 1)
                
                # 更新或插入进度
                cursor.execute("""
                    INSERT INTO user_daily_tasks 
                    (user_id, task_id, progress, target, is_completed)
                    VALUES (%s, %s, %s, %s, FALSE)
                    ON DUPLICATE KEY UPDATE
                        progress = LEAST(progress + %s, target),
                        is_completed = (progress + %s >= target),
                        completed_at = IF(progress + %s >= target AND completed_at IS NULL, NOW(), completed_at)
                """, (user_id, task['id'], increment, target, increment, increment, increment))
            
            conn.commit()
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
    
    @staticmethod
    def claim_task_reward(conn, user_id: int, task_id: int) -> Dict:
        """
        领取任务奖励
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            task_id: 任务ID
            
        Returns:
            领取结果
        """
        cursor = _dict_cursor(conn)
        try:
            # 检查任务完成状态
            cursor.execute("""
                SELECT udt.*, dt.reward_exp, dt.reward_coins, dt.name
                FROM user_daily_tasks udt
                JOIN daily_tasks dt ON udt.task_id = dt.id
                WHERE udt.user_id = %s AND udt.task_id = %s
            """, (user_id, task_id))
            
            task = cursor.fetchone()
            
            if not task:
                return {'success': False, 'message': '任务不存在'}
            
            if not task['is_completed']:
                return {'success': False, 'message': '任务未完成'}
            
            # 给予奖励
            cursor.execute("""
                UPDATE users SET exp = exp + %s
                WHERE id = %s
            """, (task['reward_exp'], user_id))
            
            GamificationService._update_wallet(cursor, user_id, task['reward_coins'],
                                              f'任务奖励: {task["name"]}')
            
            conn.commit()
            
            return {
                'success': True,
                'message': '领取成功!',
                'reward_exp': task['reward_exp'],
                'reward_coins': task['reward_coins']
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': str(e)}
        finally:
            cursor.close()
    
    @staticmethod
    def get_wallet(conn, user_id: int) -> Dict:
        """
        获取钱包信息
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            
        Returns:
            钱包信息
        """
        cursor = _dict_cursor(conn)
        try:
            cursor.execute("""
                SELECT * FROM user_wallet
                WHERE user_id = %s
            """, (user_id,))
            
            wallet = cursor.fetchone()
            
            if not wallet:
                # 创建钱包
                cursor.execute("""
                    INSERT INTO user_wallet (user_id) VALUES (%s)
                """, (user_id,))
                conn.commit()
                wallet = {
                    'coins': 0,
                    'points': 0,
                    'total_earned_coins': 0,
                    'total_spent_coins': 0
                }
            
            return wallet
            
        finally:
            cursor.close()
    
    @staticmethod
    def get_transactions(conn, user_id: int, limit: int = 20) -> List[Dict]:
        """
        获取交易记录
        
        Args:
            conn: 数据库连接
            user_id: 用户ID
            limit: 返回数量
            
        Returns:
            交易记录列表
        """
        cursor = _dict_cursor(conn)
        try:
            cursor.execute("""
                SELECT * FROM wallet_transactions
                WHERE user_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (user_id, limit))
            
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    @staticmethod
    def get_leaderboard(conn, board_type: str, period: str = 'weekly', limit: int = 10) -> List[Dict]:
        """
        获取排行榜
        
        Args:
            conn: 数据库连接
            board_type: 排行榜类型 (study_time/exp/pomodoro)
            period: 周期 (daily/weekly/monthly/all)
            limit: 返回数量
            
        Returns:
            排行榜数据
        """
        cursor = _dict_cursor(conn)
        try:
            today = date.today()
            
            # 计算周期日期
            if period == 'daily':
                period_date = today
            elif period == 'weekly':
                period_date = today - timedelta(days=today.weekday())
            elif period == 'monthly':
                period_date = today.replace(day=1)
            else:
                period_date = None
            
            # 查询或更新排行榜
            cursor.execute("""
                SELECT 
                    u.id,
                    u.username,
                    u.nickname,
                    u.avatar,
                    u.level,
                    lb.score,
                    lb.rank_position
                FROM leaderboards lb
                JOIN users u ON lb.user_id = u.id
                WHERE lb.board_type = %s 
                  AND lb.period = %s
                  AND (lb.period_date = %s OR %s IS NULL)
                ORDER BY lb.rank_position
                LIMIT %s
            """, (board_type, period, period_date, period_date, limit))
            
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    @staticmethod
    def _update_wallet(cursor, user_id: int, amount: int, description: str, 
                      transaction_type: str = 'reward') -> None:
        """
        更新钱包余额（内部方法）
        
        Args:
            cursor: 数据库游标
            user_id: 用户ID
            amount: 金额（正数为收入，负数为支出）
            description: 描述
            transaction_type: 交易类型
        """
        # 更新钱包
        if amount > 0:
            cursor.execute("""
                INSERT INTO user_wallet (user_id, coins, total_earned_coins)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    coins = coins + VALUES(coins),
                    total_earned_coins = total_earned_coins + VALUES(total_earned_coins)
            """, (user_id, amount, amount))
        else:
            cursor.execute("""
                UPDATE user_wallet
                SET coins = coins + %s,
                    total_spent_coins = total_spent_coins + %s
                WHERE user_id = %s
            """, (amount, abs(amount), user_id))
        
        # 获取更新后的余额
        cursor.execute("""
            SELECT coins FROM user_wallet WHERE user_id = %s
        """, (user_id,))
        
        balance_after = cursor.fetchone()['coins']
        
        # 记录交易
        cursor.execute("""
            INSERT INTO wallet_transactions
            (user_id, transaction_type, amount, balance_after, description)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, transaction_type, amount, balance_after, description))
