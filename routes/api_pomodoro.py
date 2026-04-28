"""
番茄钟 API
"""
from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from routes.utils import get_db
from services.pomodoro_service import PomodoroService

pomodoro_bp = Blueprint('pomodoro', __name__, url_prefix='/api/pomodoro')


@pomodoro_bp.route('/start', methods=['POST'])
@login_required
def start_pomodoro():
    data = request.get_json() or {}
    task_name = (data.get('task_name') or '专注学习').strip()
    task_type = data.get('task_type', 'custom')
    task_id = data.get('task_id')
    try:
        duration = int(data.get('duration', 25))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': '时长格式不正确'}), 400
    white_noise = data.get('white_noise', 'none')
    timer_mode = data.get('timer_mode', 'countdown')
    goal_type = data.get('goal_type', 'normal')
    goal_target_hours = data.get('goal_target_hours')
    goal_deadline = data.get('goal_deadline') or None

    if duration not in [15, 25, 30, 45, 60]:
        return jsonify({'success': False, 'message': '时长必须是 15/25/30/45/60 分钟之一'}), 400

    if white_noise not in PomodoroService.WHITE_NOISE_TYPES:
        return jsonify({'success': False, 'message': '白噪音类型无效'}), 400

    result = PomodoroService.start_pomodoro(
        get_db(),
        current_user.id,
        task_name=task_name,
        task_type=task_type,
        task_id=task_id,
        duration=duration,
        white_noise=white_noise,
        timer_mode=timer_mode,
        goal_type=goal_type,
        goal_target_hours=goal_target_hours,
        goal_deadline=goal_deadline
    )
    return jsonify(result), 200 if result.get('success') else 400


@pomodoro_bp.route('/complete/<int:session_id>', methods=['POST'])
@login_required
def complete_pomodoro(session_id):
    result = PomodoroService.complete_pomodoro(get_db(), session_id, current_user.id)
    return jsonify(result), 200 if result.get('success') else 400


@pomodoro_bp.route('/interrupt/<int:session_id>', methods=['POST'])
@login_required
def interrupt_pomodoro(session_id):
    result = PomodoroService.interrupt_pomodoro(get_db(), session_id, current_user.id)
    return jsonify(result), 200 if result.get('success') else 400


@pomodoro_bp.route('/current', methods=['GET'])
@login_required
def get_current_session():
    current_session = PomodoroService.get_current_session(get_db(), current_user.id)
    if current_session and 'session_id' not in current_session:
        current_session['session_id'] = current_session.get('id')
    return jsonify({
        'success': True,
        'session': current_session,
        'message': 'ok' if current_session else '当前没有进行中的番茄钟'
    })


@pomodoro_bp.route('/summary', methods=['GET'])
@login_required
def get_summary():
    summary = PomodoroService.get_summary(get_db(), current_user.id)
    return jsonify({'success': True, 'data': summary})


@pomodoro_bp.route('/statistics', methods=['GET'])
@login_required
def get_statistics():
    days = request.args.get('days', 7, type=int)
    if days < 1 or days > 365:
        return jsonify({'success': False, 'message': '统计天数必须在 1-365 之间'}), 400

    stats = PomodoroService.get_statistics(get_db(), current_user.id, days)
    return jsonify({'success': True, 'data': stats})


@pomodoro_bp.route('/leaderboard', methods=['GET'])
@login_required
def get_leaderboard():
    period = request.args.get('period', 'weekly')
    limit = request.args.get('limit', 10, type=int)

    if period not in ['daily', 'weekly', 'monthly']:
        return jsonify({'success': False, 'message': '周期必须是 daily/weekly/monthly'}), 400
    if limit < 1 or limit > 100:
        return jsonify({'success': False, 'message': '数量必须在 1-100 之间'}), 400

    leaderboard = PomodoroService.get_leaderboard(get_db(), period, limit)
    return jsonify({'success': True, 'period': period, 'leaderboard': leaderboard})


@pomodoro_bp.route('/white-noises', methods=['GET'])
def get_white_noises():
    white_noises = [
        {'key': 'none', 'name': '无'},
        {'key': 'rain', 'name': '雨声'},
        {'key': 'coffee_shop', 'name': '咖啡店'},
        {'key': 'forest', 'name': '森林'},
        {'key': 'ocean', 'name': '海浪'},
        {'key': 'piano', 'name': '钢琴'},
        {'key': 'fireplace', 'name': '壁炉'},
        {'key': 'thunder', 'name': '雷声'},
        {'key': 'birds', 'name': '鸟鸣'},
        {'key': 'wind', 'name': '风声'},
    ]
    return jsonify({'success': True, 'white_noises': white_noises})
