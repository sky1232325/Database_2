"""
AI助手路由
"""
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from services.ai_service import AIService
from .utils import get_db

ai_bp = Blueprint('ai', __name__)

@ai_bp.route('/')
@login_required
def index():
    """AI助手主页"""
    db = get_db()
    cursor = db.cursor()
    
    # 获取最近的对话
    cursor.execute("""
        SELECT * FROM ai_conversations
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT 10
    """, (current_user.id,))
    
    conversations = cursor.fetchall()
    cursor.close()
    
    return render_template('ai/index.html', conversations=conversations)

@ai_bp.route('/ask', methods=['GET', 'POST'])
@login_required
def ask():
    """向AI提问"""
    if request.method == 'GET':
        # GET请求用于流式输出（EventSource）
        question = request.args.get('question', '').strip()
        model_key = request.args.get('model')
        stream_mode = request.args.get('stream') == 'true'
        
        if not question or not stream_mode:
            return jsonify({'success': False, 'message': '参数错误'}), 400
        
        # 在请求上下文中保存用户ID和app实例
        user_id = current_user.id
        
        # 获取Flask app实例和数据库连接函数
        from flask import current_app as app_proxy
        flask_app = app_proxy._get_current_object()
        
        ai_service = AIService(model_key=model_key)
        
        from flask import Response
        import json
        
        def generate():
            """生成器函数，逐块返回 AI 响应"""
            try:
                full_answer = []
                
                # 发送开始信号
                yield f"data: {json.dumps({'status': 'started', 'done': False}, ensure_ascii=False)}\n\n"
                
                stream_response = ai_service.ask_question_stream(question, '')
                
                for chunk in stream_response:
                    # 检查 chunk 是否有 choices 属性且不为空
                    if hasattr(chunk, 'choices') and len(chunk.choices) > 0:
                        delta = chunk.choices[0].delta
                        
                        # 只提取 content(最终回答),忽略 reasoning_content(思维链)
                        # 这样用户看到的是简洁的答案,而不是冗长的思考过程
                        if hasattr(delta, 'content') and delta.content:
                            content = delta.content
                            full_answer.append(content)
                            # 发送 SSE 格式数据
                            yield f"data: {json.dumps({'content': content, 'done': False}, ensure_ascii=False)}\n\n"
                
                # 流式输出完成后保存记录
                answer = ''.join(full_answer)
                with flask_app.app_context():
                    db = get_db()
                    cursor = db.cursor()
                    cursor.execute("""
                        INSERT INTO ai_conversations 
                        (user_id, video_id, note_id, question, answer, context)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (user_id, None, None, question, answer, ''))
                    db.commit()
                    conversation_id = cursor.lastrowid
                    cursor.close()
                
                # 发送完成信号
                yield f"data: {json.dumps({'done': True, 'conversation_id': conversation_id}, ensure_ascii=False)}\n\n"
                
            except Exception as e:
                import traceback
                error_detail = traceback.format_exc()
                print(f"流式输出错误: {error_detail}")
                yield f"data: {json.dumps({'error': str(e), 'done': True}, ensure_ascii=False)}\n\n"
        
        return Response(generate(), mimetype='text/event-stream')
    
    # POST请求用于非流式输出
    data = request.get_json()
    question = data.get('question', '').strip()
    video_id = data.get('video_id')
    note_id = data.get('note_id')
    context = data.get('context', '')
    model_key = data.get('model') or data.get('model_key')
    use_stream = data.get('stream', False)
    
    if not question:
        return jsonify({'success': False, 'message': '请输入问题'})
    
    # 在请求上下文中保存用户ID和app实例
    user_id = current_user.id
    
    # 获取Flask app实例
    from flask import current_app as app_proxy
    flask_app = app_proxy._get_current_object()
    
    ai_service = AIService(model_key=model_key)
    
    try:
        if use_stream:
            # POST流式输出
            from flask import Response
            import json
            
            def generate():
                """生成器函数，逐块返回 AI 响应"""
                try:
                    full_answer = []
                    
                    # 发送开始信号
                    yield f"data: {json.dumps({'status': 'started', 'done': False}, ensure_ascii=False)}\n\n"
                    
                    stream_response = ai_service.ask_question_stream(question, context)
                    
                    for chunk in stream_response:
                        # 检查 chunk 是否有 choices 属性且不为空
                        if hasattr(chunk, 'choices') and len(chunk.choices) > 0:
                            delta = chunk.choices[0].delta
                            
                            # 只提取 content(最终回答),忽略 reasoning_content(思维链)
                            # 这样用户看到的是简洁的答案,而不是冗长的思考过程
                            if hasattr(delta, 'content') and delta.content:
                                content = delta.content
                                full_answer.append(content)
                                # 发送 SSE 格式数据
                                yield f"data: {json.dumps({'content': content, 'done': False}, ensure_ascii=False)}\n\n"
                    
                    # 流式输出完成后保存记录
                    answer = ''.join(full_answer)
                    with flask_app.app_context():
                        db = get_db()
                        cursor = db.cursor()
                        cursor.execute("""
                            INSERT INTO ai_conversations 
                            (user_id, video_id, note_id, question, answer, context)
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, (user_id, video_id, note_id, question, answer, context))
                        db.commit()
                        conversation_id = cursor.lastrowid
                        cursor.close()
                    
                    # 发送完成信号
                    yield f"data: {json.dumps({'done': True, 'conversation_id': conversation_id}, ensure_ascii=False)}\n\n"
                    
                except Exception as e:
                    import traceback
                    error_detail = traceback.format_exc()
                    print(f"流式输出错误: {error_detail}")
                    yield f"data: {json.dumps({'error': str(e), 'done': True}, ensure_ascii=False)}\n\n"
            
            return Response(generate(), mimetype='text/event-stream')
        
        else:
            # 非流式输出（原有逻辑）
            answer = ai_service.ask_question(question, context)
            
            # 保存对话记录
            db = get_db()
            cursor = db.cursor()
            
            cursor.execute("""
                INSERT INTO ai_conversations 
                (user_id, video_id, note_id, question, answer, context)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (current_user.id, video_id, note_id, question, answer, context))
            
            db.commit()
            conversation_id = cursor.lastrowid
            cursor.close()
            
            return jsonify({
                'success': True,
                'answer': answer,
                'conversation_id': conversation_id
            })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI服务错误: {str(e)}', 'model_key': model_key})

@ai_bp.route('/summarize', methods=['POST'])
@login_required
def summarize():
    """总结文本内容"""
    data = request.get_json()
    content = data.get('content', '').strip()
    model_key = data.get('model') or data.get('model_key')
    
    if not content:
        return jsonify({'success': False, 'message': '请提供要总结的内容'})
    
    ai_service = AIService(model_key=model_key)
    
    try:
        summary = ai_service.summarize_text(content)
        
        return jsonify({
            'success': True,
            'summary': summary
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'总结失败: {str(e)}', 'model_key': model_key})

@ai_bp.route('/extract-keywords', methods=['POST'])
@login_required
def extract_keywords():
    """提取关键词"""
    data = request.get_json()
    content = data.get('content', '').strip()
    model_key = data.get('model') or data.get('model_key')
    
    if not content:
        return jsonify({'success': False, 'message': '请提供要分析的内容'})
    
    ai_service = AIService(model_key=model_key)
    
    try:
        keywords = ai_service.extract_keywords(content)
        
        return jsonify({
            'success': True,
            'keywords': keywords
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'关键词提取失败: {str(e)}', 'model_key': model_key})

@ai_bp.route('/generate-quiz', methods=['POST'])
@login_required
def generate_quiz():
    """生成测验题"""
    data = request.get_json()
    content = data.get('content', '').strip()
    count = data.get('count', 5)
    model_key = data.get('model') or data.get('model_key')
    
    if not content:
        return jsonify({'success': False, 'message': '请提供学习内容'})
    
    ai_service = AIService(model_key=model_key)
    
    try:
        quiz = ai_service.generate_quiz(content, count)
        
        return jsonify({
            'success': True,
            'quiz': quiz
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'生成测验失败: {str(e)}', 'model_key': model_key})

@ai_bp.route('/explain', methods=['POST'])
@login_required
def explain():
    """解释概念"""
    data = request.get_json()
    concept = data.get('concept', '').strip()
    model_key = data.get('model') or data.get('model_key')
    
    if not concept:
        return jsonify({'success': False, 'message': '请提供要解释的概念'})
    
    ai_service = AIService(model_key=model_key)
    
    try:
        explanation = ai_service.explain_concept(concept)
        
        return jsonify({
            'success': True,
            'explanation': explanation
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'解释失败: {str(e)}', 'model_key': model_key})

@ai_bp.route('/history')
@login_required
def history():
    """AI对话历史"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    db = get_db()
    cursor = db.cursor()
    
    # 获取对话历史
    offset = (page - 1) * per_page
    cursor.execute("""
        SELECT ac.*, v.title as video_title, n.title as note_title
        FROM ai_conversations ac
        LEFT JOIN videos v ON ac.video_id = v.id
        LEFT JOIN notes n ON ac.note_id = n.id
        WHERE ac.user_id = %s
        ORDER BY ac.created_at DESC
        LIMIT %s OFFSET %s
    """, (current_user.id, per_page, offset))
    
    conversations = cursor.fetchall()
    
    # 获取总数
    cursor.execute("""
        SELECT COUNT(*) as total
        FROM ai_conversations
        WHERE user_id = %s
    """, (current_user.id,))
    
    total = cursor.fetchone()['total']
    cursor.close()
    
    return render_template('ai/history.html', 
                         conversations=conversations,
                         page=page,
                         total=total,
                         per_page=per_page)
