"""
API笔记路由 - 为移动端提供JSON格式的笔记接口
"""
from flask import Blueprint, request, jsonify, g, current_app
from flask_login import login_required, current_user
from .utils import get_db, token_required
from services.ai_service import AIService
from datetime import datetime
import json

api_note_bp = Blueprint('api_note', __name__)

@api_note_bp.route('/notes', methods=['GET'])
@token_required
def api_get_notes():
    """
    获取笔记列表
    查询参数:
    - page: 页码 (默认1)
    - page_size: 每页数量 (默认20)
    - video_id: 关联视频ID (可选)
    - tag: 标签筛选 (可选)
    - search: 搜索关键词 (可选)
    """
    try:
        user = g.current_user
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        video_id = request.args.get('video_id', type=int)
        tag = request.args.get('tag', type=str)
        search = request.args.get('search', type=str)
        
        db = get_db()
        cursor = db.cursor()
        
        # 构建查询
        query = """
            SELECT n.*, v.title as video_title
            FROM notes n
            LEFT JOIN videos v ON n.video_id = v.id
            WHERE n.user_id = %s
        """
        params = [user['id']]
        
        # 添加筛选条件
        if video_id:
            query += " AND n.video_id = %s"
            params.append(video_id)
        
        if tag:
            query += " AND n.keywords LIKE %s"
            params.append(f"%{tag}%")
        
        if search:
            query += " AND (n.title LIKE %s OR n.content LIKE %s)"
            search_term = f"%{search}%"
            params.extend([search_term, search_term])
        
        # 获取总数
        count_query = f"SELECT COUNT(*) as total FROM ({query}) as t"
        cursor.execute(count_query, params)
        total = cursor.fetchone()['total']
        
        # 分页
        query += " ORDER BY n.updated_at DESC LIMIT %s OFFSET %s"
        offset = (page - 1) * page_size
        params.extend([page_size, offset])
        
        cursor.execute(query, params)
        notes = cursor.fetchall()
        
        # 格式化笔记数据
        note_list = []
        for note in notes:
            note_list.append({
                'id': note['id'],
                'title': note['title'],
                'content': note['content'],
                'summary': note.get('summary'),
                'keywords': note.get('keywords'),
                'video_id': note.get('video_id'),
                'video_title': note.get('video_title'),
                'is_public': bool(note.get('is_public', 0)),
                'created_at': note['created_at'].isoformat() if note.get('created_at') else None,
                'updated_at': note['updated_at'].isoformat() if note.get('updated_at') else None
            })
        
        cursor.close()
        
        return jsonify({
            'success': True,
            'data': {
                'notes': note_list,
                'page': page,
                'page_size': page_size,
                'total': total,
                'total_pages': (total + page_size - 1) // page_size
            },
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取笔记列表失败: {str(e)}'
        }), 500

@api_note_bp.route('/notes/<int:note_id>', methods=['GET'])
@token_required
def api_get_note_detail(note_id):
    """
    获取笔记详情
    """
    try:
        user = g.current_user
        db = get_db()
        cursor = db.cursor()
        
        # 查询笔记
        cursor.execute("""
            SELECT n.*, v.title as video_title
            FROM notes n
            LEFT JOIN videos v ON n.video_id = v.id
            WHERE n.id = %s AND n.user_id = %s
        """, (note_id, user['id']))
        
        note = cursor.fetchone()
        cursor.close()
        
        if not note:
            return jsonify({
                'success': False,
                'message': '笔记不存在'
            }), 404
        
        # 格式化笔记详情
        note_detail = {
            'id': note['id'],
            'title': note['title'],
            'content': note['content'],
            'summary': note.get('summary'),
            'keywords': note.get('keywords'),
            'video_id': note.get('video_id'),
            'video_title': note.get('video_title'),
            'is_public': bool(note.get('is_public', 0)),
            'created_at': note['created_at'].isoformat() if note.get('created_at') else None,
            'updated_at': note['updated_at'].isoformat() if note.get('updated_at') else None
        }
        
        return jsonify({
            'success': True,
            'data': note_detail,
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取笔记详情失败: {str(e)}'
        }), 500

@api_note_bp.route('/notes', methods=['POST'])
@token_required
def api_create_note():
    """
    创建笔记
    请求体: {
        "title": "笔记标题",
        "content": "笔记内容",
        "video_id": 1,  // 可选
        "keywords": "关键词1,关键词2",  // 可选
        "is_public": false  // 可选
    }
    """
    try:
        user = g.current_user
        data = request.get_json()
        
        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        video_id = data.get('video_id')
        keywords = data.get('keywords', '').strip()
        is_public = data.get('is_public', False)
        
        # 验证必填字段
        if not title:
            return jsonify({
                'success': False,
                'message': '标题不能为空'
            }), 400
        
        if not content:
            return jsonify({
                'success': False,
                'message': '内容不能为空'
            }), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 如果指定了视频,检查视频是否存在且属于当前用户
        if video_id:
            cursor.execute("""
                SELECT id FROM videos 
                WHERE id = %s AND user_id = %s AND status = 'active'
            """, (video_id, user['id']))
            if not cursor.fetchone():
                cursor.close()
                return jsonify({
                    'success': False,
                    'message': '视频不存在'
                }), 404
        
        # 创建笔记
        cursor.execute("""
            INSERT INTO notes 
            (user_id, video_id, title, content, keywords, is_public, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """, (user['id'], video_id, title, content, keywords, is_public))
        
        note_id = cursor.lastrowid
        db.commit()
        
        # 获取创建的笔记
        cursor.execute("""
            SELECT n.*, v.title as video_title
            FROM notes n
            LEFT JOIN videos v ON n.video_id = v.id
            WHERE n.id = %s
        """, (note_id,))
        
        note = cursor.fetchone()
        cursor.close()
        
        # 格式化返回数据
        note_data = {
            'id': note['id'],
            'title': note['title'],
            'content': note['content'],
            'summary': note.get('summary'),
            'keywords': note.get('keywords'),
            'video_id': note.get('video_id'),
            'video_title': note.get('video_title'),
            'is_public': bool(note.get('is_public', 0)),
            'created_at': note['created_at'].isoformat() if note.get('created_at') else None,
            'updated_at': note['updated_at'].isoformat() if note.get('updated_at') else None
        }
        
        return jsonify({
            'success': True,
            'data': note_data,
            'message': '创建成功'
        }), 201
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'创建笔记失败: {str(e)}'
        }), 500

@api_note_bp.route('/notes/<int:note_id>', methods=['PUT'])
@token_required
def api_update_note(note_id):
    """
    更新笔记
    请求体: {
        "title": "笔记标题",
        "content": "笔记内容",
        "video_id": 1,  // 可选
        "keywords": "关键词1,关键词2",  // 可选
        "is_public": false  // 可选
    }
    """
    try:
        user = g.current_user
        data = request.get_json()
        
        title = data.get('title', '').strip()
        content = data.get('content', '').strip()
        video_id = data.get('video_id')
        keywords = data.get('keywords', '').strip()
        is_public = data.get('is_public', False)
        
        # 验证必填字段
        if not title:
            return jsonify({
                'success': False,
                'message': '标题不能为空'
            }), 400
        
        if not content:
            return jsonify({
                'success': False,
                'message': '内容不能为空'
            }), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 检查笔记是否存在且属于当前用户
        cursor.execute("""
            SELECT id FROM notes 
            WHERE id = %s AND user_id = %s
        """, (note_id, user['id']))
        
        if not cursor.fetchone():
            cursor.close()
            return jsonify({
                'success': False,
                'message': '笔记不存在'
            }), 404
        
        # 如果指定了视频,检查视频是否存在且属于当前用户
        if video_id:
            cursor.execute("""
                SELECT id FROM videos 
                WHERE id = %s AND user_id = %s AND status = 'active'
            """, (video_id, user['id']))
            if not cursor.fetchone():
                cursor.close()
                return jsonify({
                    'success': False,
                    'message': '视频不存在'
                }), 404
        
        # 更新笔记
        cursor.execute("""
            UPDATE notes 
            SET title = %s, 
                content = %s, 
                video_id = %s, 
                keywords = %s, 
                is_public = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s AND user_id = %s
        """, (title, content, video_id, keywords, is_public, note_id, user['id']))
        
        db.commit()
        
        # 获取更新后的笔记
        cursor.execute("""
            SELECT n.*, v.title as video_title
            FROM notes n
            LEFT JOIN videos v ON n.video_id = v.id
            WHERE n.id = %s
        """, (note_id,))
        
        note = cursor.fetchone()
        cursor.close()
        
        # 格式化返回数据
        note_data = {
            'id': note['id'],
            'title': note['title'],
            'content': note['content'],
            'summary': note.get('summary'),
            'keywords': note.get('keywords'),
            'video_id': note.get('video_id'),
            'video_title': note.get('video_title'),
            'is_public': bool(note.get('is_public', 0)),
            'created_at': note['created_at'].isoformat() if note.get('created_at') else None,
            'updated_at': note['updated_at'].isoformat() if note.get('updated_at') else None
        }
        
        return jsonify({
            'success': True,
            'data': note_data,
            'message': '更新成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'更新笔记失败: {str(e)}'
        }), 500

@api_note_bp.route('/notes/<int:note_id>', methods=['DELETE'])
@token_required
def api_delete_note(note_id):
    """
    删除笔记
    """
    try:
        user = g.current_user
        db = get_db()
        cursor = db.cursor()
        
        # 检查笔记是否存在且属于当前用户
        cursor.execute("""
            SELECT id FROM notes 
            WHERE id = %s AND user_id = %s
        """, (note_id, user['id']))
        
        if not cursor.fetchone():
            cursor.close()
            return jsonify({
                'success': False,
                'message': '笔记不存在'
            }), 404
        
        # 删除笔记
        cursor.execute("""
            DELETE FROM notes 
            WHERE id = %s AND user_id = %s
        """, (note_id, user['id']))
        
        db.commit()
        cursor.close()
        
        return jsonify({
            'success': True,
            'message': '删除成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'删除笔记失败: {str(e)}'
        }), 500

@api_note_bp.route('/ai-assist', methods=['POST'])
@login_required
def api_ai_assist():
    """
    AI辅助功能
    请求体: {
        "action": "summarize|expand|polish|translate|explain|quiz",
        "content": "要处理的内容"
    }
    """
    try:
        data = request.get_json()
        action = data.get('action', '').strip()
        content = data.get('content', '').strip()
        
        if not action or not content:
            return jsonify({
                'success': False,
                'message': '参数不完整'
            }), 400
        
        # 初始化AI服务
        ai_service = AIService()
        
        # 根据不同操作调用AI
        result = None
        
        if action == 'summarize':
            # 生成摘要
            result = ai_service.summarize_text(content, length='medium')
            
        elif action == 'expand':
            # 扩展内容
            prompt = f"请详细扩展以下内容，补充相关知识点和例子:\n\n{content}"
            result = ai_service.ask_question(prompt)
            
        elif action == 'polish':
            # 润色优化
            result = ai_service.improve_writing(content, aspect='all')
            
        elif action == 'translate':
            # 自动检测语言并翻译
            # 如果包含中文，翻译成英文；否则翻译成中文
            if any('\u4e00' <= char <= '\u9fff' for char in content):
                result = ai_service.translate_text(content, target_lang='en', source_lang='zh')
            else:
                result = ai_service.translate_text(content, target_lang='zh', source_lang='en')
                
        elif action == 'explain':
            # 解释概念
            result = ai_service.explain_concept(content, depth='detailed')
            
        elif action == 'quiz':
            # 生成测试题
            quiz_data = ai_service.generate_quiz(content, count=3, difficulty='medium')
            # 将测试题格式化为Markdown
            result = ""
            for i, q in enumerate(quiz_data, 1):
                result += f"**{i}. {q['question']}**\n\n"
                for j, opt in enumerate(q['options']):
                    result += f"  {chr(65+j)}. {opt}\n"
                result += f"\n*答案: {chr(65+q['answer'])}*\n"
                if q.get('explanation'):
                    result += f"\n*解析: {q['explanation']}*\n"
                result += "\n---\n\n"
        else:
            return jsonify({
                'success': False,
                'message': f'不支持的操作: {action}'
            }), 400
        
        return jsonify({
            'success': True,
            'result': result,
            'message': 'AI处理成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'AI处理失败: {str(e)}'
        }), 500

@api_note_bp.route('/extract-keywords', methods=['POST'])
@login_required
def api_extract_keywords():
    """
    提取关键词
    请求体: {
        "content": "要提取关键词的内容"
    }
    """
    try:
        data = request.get_json()
        content = data.get('content', '').strip()
        
        if not content:
            return jsonify({
                'success': False,
                'message': '内容不能为空'
            }), 400
        
        # 初始化AI服务
        ai_service = AIService()
        
        # 提取关键词
        keywords = ai_service.extract_keywords(content, count=10)
        
        return jsonify({
            'success': True,
            'keywords': keywords,
            'message': '提取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'提取关键词失败: {str(e)}'
        }), 500
