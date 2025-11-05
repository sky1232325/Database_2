"""
AI助手API路由 - 为移动端提供JSON格式的AI接口
"""
from flask import Blueprint, request, jsonify, g, current_app
from .utils import get_db, token_required
from services.ai_service import AIService

api_ai_bp = Blueprint('api_ai', __name__)

@api_ai_bp.route('/chat', methods=['POST'])
@token_required
def api_chat():
    """
    AI聊天接口
    请求体: {"message": "问题内容", "conversation_id": 1}
    响应: {"success": true, "data": {"reply": "回答", "conversation_id": 1, "tokens_used": 100}}
    """
    try:
        user = g.current_user
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': '请求体不能为空'
            }), 400
        
        message = data.get('message', '').strip()
        conversation_id = data.get('conversation_id')
        
        if not message:
            return jsonify({
                'success': False,
                'message': '消息内容不能为空'
            }), 400
        
        db = get_db()
        cursor = db.cursor()
        
        # 如果没有对话ID,创建新对话
        if not conversation_id:
            cursor.execute("""
                INSERT INTO ai_conversations (user_id, title, created_at, updated_at)
                VALUES (%s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (user['id'], message[:50]))  # 使用前50个字符作为标题
            db.commit()
            conversation_id = cursor.lastrowid
        else:
            # 验证对话是否属于当前用户
            cursor.execute("""
                SELECT id FROM ai_conversations 
                WHERE id = %s AND user_id = %s
            """, (conversation_id, user['id']))
            if not cursor.fetchone():
                cursor.close()
                return jsonify({
                    'success': False,
                    'message': '对话不存在或无权访问'
                }), 404
        
        # 获取对话历史作为上下文
        cursor.execute("""
            SELECT question, answer FROM ai_conversations
            WHERE id = %s
            ORDER BY created_at DESC
            LIMIT 5
        """, (conversation_id,))
        
        history = cursor.fetchall()
        context = "\n".join([f"Q: {h['question']}\nA: {h['answer']}" for h in history if h.get('question') and h.get('answer')])
        
        # 调用AI服务
        ai_service = AIService()
        try:
            reply = ai_service.ask_question(message, context)
            tokens_used = len(message) + len(reply)  # 简单估算token数
            
            # 更新对话记录
            cursor.execute("""
                UPDATE ai_conversations 
                SET question = %s, answer = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (message, reply, conversation_id))
            db.commit()
            
            cursor.close()
            
            return jsonify({
                'success': True,
                'data': {
                    'reply': reply,
                    'conversation_id': conversation_id,
                    'tokens_used': tokens_used
                },
                'message': '回复成功'
            }), 200
            
        except Exception as ai_error:
            cursor.close()
            return jsonify({
                'success': False,
                'message': f'AI服务错误: {str(ai_error)}'
            }), 500
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'聊天失败: {str(e)}'
        }), 500

@api_ai_bp.route('/conversations', methods=['GET'])
@token_required
def api_get_conversations():
    """
    获取对话列表
    响应: {"success": true, "data": [{"id": 1, "title": "...", ...}]}
    """
    try:
        user = g.current_user
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        db = get_db()
        cursor = db.cursor()
        
        offset = (page - 1) * page_size
        cursor.execute("""
            SELECT id, user_id, title, created_at, updated_at
            FROM ai_conversations
            WHERE user_id = %s
            ORDER BY updated_at DESC
            LIMIT %s OFFSET %s
        """, (user['id'], page_size, offset))
        
        conversations = cursor.fetchall()
        cursor.close()
        
        # 转换日期格式
        for conv in conversations:
            if conv.get('created_at'):
                conv['created_at'] = conv['created_at'].isoformat()
            if conv.get('updated_at'):
                conv['updated_at'] = conv['updated_at'].isoformat()
        
        return jsonify({
            'success': True,
            'data': conversations,
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取对话列表失败: {str(e)}'
        }), 500

@api_ai_bp.route('/conversations/<int:conversation_id>/messages', methods=['GET'])
@token_required
def api_get_messages(conversation_id):
    """
    获取对话历史消息
    响应: {"success": true, "data": [{"id": 1, "role": "user", "content": "...", ...}]}
    """
    try:
        user = g.current_user
        
        db = get_db()
        cursor = db.cursor()
        
        # 验证对话所有权
        cursor.execute("""
            SELECT id, question, answer, created_at
            FROM ai_conversations
            WHERE id = %s AND user_id = %s
        """, (conversation_id, user['id']))
        
        conversation = cursor.fetchone()
        cursor.close()
        
        if not conversation:
            return jsonify({
                'success': False,
                'message': '对话不存在或无权访问'
            }), 404
        
        # 构建消息列表
        messages = []
        if conversation.get('question'):
            messages.append({
                'id': conversation['id'] * 2 - 1,
                'conversation_id': conversation['id'],
                'role': 'user',
                'content': conversation['question'],
                'tokens_used': None,
                'created_at': conversation['created_at'].isoformat() if conversation.get('created_at') else None
            })
        
        if conversation.get('answer'):
            messages.append({
                'id': conversation['id'] * 2,
                'conversation_id': conversation['id'],
                'role': 'assistant',
                'content': conversation['answer'],
                'tokens_used': len(conversation['answer']),
                'created_at': conversation['created_at'].isoformat() if conversation.get('created_at') else None
            })
        
        return jsonify({
            'success': True,
            'data': messages,
            'message': '获取成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'获取消息失败: {str(e)}'
        }), 500

@api_ai_bp.route('/conversations/<int:conversation_id>', methods=['DELETE'])
@token_required
def api_delete_conversation(conversation_id):
    """
    删除对话
    响应: {"success": true, "message": "删除成功"}
    """
    try:
        user = g.current_user
        
        db = get_db()
        cursor = db.cursor()
        
        # 验证对话所有权并删除
        cursor.execute("""
            DELETE FROM ai_conversations
            WHERE id = %s AND user_id = %s
        """, (conversation_id, user['id']))
        
        db.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        
        if affected_rows == 0:
            return jsonify({
                'success': False,
                'message': '对话不存在或无权删除'
            }), 404
        
        return jsonify({
            'success': True,
            'message': '删除成功'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'删除对话失败: {str(e)}'
        }), 500
