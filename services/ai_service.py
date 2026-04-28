"""
AI服务 - 集成AI API进行智能分析
优化版本 - 支持流式输出、多轮对话、智能记忆
"""
from openai import OpenAI
from config import Config
import json
import re
from typing import List, Dict, Optional

class AIService:
    """AI服务类 - 优化版(支持多模型/多提供商)"""
    
    def __init__(self, model_key: str | None = None):
        """
        初始化AI服务
        Args:
            model_key: 使用 Config.AI_MODELS 的键选择模型; 若为空则使用默认 Config.AI_MODEL
        """
        # 解析提供商/模型配置
        self.provider_key = None
        self.model_key = model_key
        self.extra_body = {}
        self.temperature = 0.7
        self.top_p = None
        self.frequency_penalty = None

        # 基础配置
        base_url = Config.AI_API_BASE
        api_key = Config.AI_API_KEY
        api_keys = None
        default_headers = {}
        self.model = Config.AI_MODEL
        self.max_tokens = Config.AI_MAX_TOKENS

        # 按模型预设覆盖配置
        if model_key and model_key in getattr(Config, 'AI_MODELS', {}):
            model_cfg = Config.AI_MODELS[model_key]
            self.model = model_cfg.get('model', self.model)
            self.temperature = model_cfg.get('temperature', self.temperature)
            self.top_p = model_cfg.get('top_p', self.top_p)
            self.frequency_penalty = model_cfg.get('frequency_penalty', self.frequency_penalty)
            self.max_tokens = model_cfg.get('max_tokens', self.max_tokens)
            self.extra_body = model_cfg.get('extra_body', {}) or {}
            self.provider_key = model_cfg.get('provider')

        # 提供商覆盖
        providers = getattr(Config, 'AI_PROVIDERS', {})
        if self.provider_key and self.provider_key in providers:
            # 使用指定提供商
            p = providers[self.provider_key]
            base_url = p.get('base_url') or base_url
            api_key = p.get('api_key') or api_key
            api_keys = p.get('api_keys') or None
            default_headers = p.get('default_headers') or {}
        else:
            # 未指定时，自动选择可用的提供商（优先 gitee，再 openai）
            gitee = providers.get('gitee') if providers else None
            if gitee and (gitee.get('api_key') or (gitee.get('api_keys') and len(gitee.get('api_keys')) > 0)):
                base_url = gitee.get('base_url') or base_url
                api_key = gitee.get('api_key') or api_key
                api_keys = gitee.get('api_keys') or api_keys
                default_headers = gitee.get('default_headers') or default_headers
                self.provider_key = 'gitee'

        # 配置客户端 + 故障切换密钥池
        # 构建可用密钥列表（去重、去空）
        keys_raw = []
        if api_key:
            keys_raw.append(api_key)
        if api_keys and isinstance(api_keys, list):
            keys_raw.extend(api_keys)
        seen = set()
        self._api_keys_cycle = []
        for k in keys_raw:
            if not k:
                continue
            if k in seen:
                continue
            seen.add(k)
            self._api_keys_cycle.append(k)
        if not self._api_keys_cycle:
            raise Exception("未配置可用的AI API Key，请在 .env 设置 GITEE_AI_API_KEY 或 GITEE_AI_API_KEYS（可逗号分隔多个）。")

        self.base_url = base_url
        self.default_headers = default_headers if default_headers else None
        
        # 调试日志：打印实际使用的配置
        print(f"[AIService] Provider: {self.provider_key or 'default'}")
        print(f"[AIService] Base URL: {self.base_url}")
        print(f"[AIService] Model: {self.model}")
        print(f"[AIService] Available keys count: {len(self._api_keys_cycle)}")
        print(f"[AIService] First key (masked): {self._api_keys_cycle[0][:10]}...{self._api_keys_cycle[0][-4:] if len(self._api_keys_cycle[0]) > 14 else ''}")
        
        self._reset_client(self._api_keys_cycle[0])

        # 系统提示词模板
        self.system_prompts = {
            'default': '你是一个专业的学习助手,名叫"小智"。你能够回答各种学习相关的问题,提供清晰、准确、易懂的解答。请用友好、鼓励的语气与用户交流。',
            'summarize': '你是一个专业的文本摘要专家。请用简洁的语言总结内容的核心要点,重点突出关键信息。使用结构化的格式(如标题、要点列表)使摘要更清晰。',
            'keywords': '你是一个关键词提取专家。请从文本中提取最重要的关键词,按重要性排序。只返回关键词,用逗号分隔,不要其他说明。',
            'quiz': '你是一个出题专家。请根据学习内容生成选择题,题目要有深度,能够检验对知识的理解。每题包含问题、4个选项(其中只有1个正确)和正确答案索引。严格返回JSON数组格式。',
            'explain': '你是一个知识渊博的老师,擅长用简单易懂的方式解释复杂概念。请用以下结构解释:\n1. 简明定义\n2. 核心特点\n3. 实际应用\n4. 举例说明\n5. 常见误区(如有)',
            'plan': '你是一个专业的学习规划师。请制定科学、可行的学习计划,考虑学习曲线和遗忘规律。计划要包含:\n1. 阶段划分\n2. 每日安排\n3. 重点难点\n4. 复习安排\n5. 检验方法',
            'analyze': '你是一个学习分析专家。请客观分析学习数据,找出优势和不足,给出具体、可操作的改进建议。',
            'translate': '你是一个专业的翻译。请准确翻译,保持原文的语气和风格。对专业术语要特别注意准确性。',
            'code_explain': '你是一个编程导师。请详细解释代码的功能、逻辑和关键点。使用通俗的语言,配合代码注释。',
            'debug': '你是一个调试专家。请分析代码问题,指出错误原因,提供修复方案和预防措施。'
        }

    def _reset_client(self, key: str):
        self.client = OpenAI(
            api_key=key,
            base_url=self.base_url,
            default_headers=self.default_headers
        )
    
    def _call_ai(self, messages, temperature=0.7, stream=False):
        """
        调用AI API的通用方法
        支持OpenAI兼容的API (新版SDK)
        
        Args:
            messages: 消息列表
            temperature: 温度参数(0-2),越高越随机
            stream: 是否使用流式输出
        """
        try:
            # 允许传递拓展参数(如 top_p/top_k/thinking等)
            kwargs = {
                'model': self.model,
                'messages': messages,
                'max_tokens': self.max_tokens,
                'temperature': temperature if temperature is not None else self.temperature,
                'stream': stream
            }
            if self.top_p is not None:
                kwargs['top_p'] = self.top_p
            if self.frequency_penalty is not None:
                kwargs['frequency_penalty'] = self.frequency_penalty
            if self.extra_body:
                kwargs['extra_body'] = self.extra_body

            # 带重试与密钥故障切换
            last_err = None
            for idx, key in enumerate(self._api_keys_cycle):
                try:
                    if idx > 0:
                        # 切换到备用密钥
                        print(f"[AIService] 主密钥失败，切换到备用密钥 #{idx+1}")
                        self._reset_client(key)
                    response = self.client.chat.completions.create(**kwargs)
                    if idx > 0:
                        print(f"[AIService] ✅ 备用密钥 #{idx+1} 调用成功")
                    break
                except Exception as e:
                    print(f"[AIService] ❌ 密钥 #{idx+1} 失败: {str(e)[:100]}")
                    last_err = e
                    continue
            else:
                # 所有密钥都失败
                raise last_err or Exception('AI API请求失败(所有密钥均不可用)')
            
            if stream:
                return response  # 返回生成器
            else:
                return response.choices[0].message.content.strip()
        except Exception as e:
            raise Exception(f"AI API调用失败: {str(e)}")
    
    def _normalize_attachments(self, attachments: Optional[List[Dict]] = None) -> List[Dict]:
        normalized = []
        for item in attachments or []:
            if not isinstance(item, dict):
                continue
            item_type = (item.get('type') or '').strip().lower()
            if item_type != 'image':
                continue
            image_url = item.get('data_url') or item.get('url')
            if not image_url:
                continue
            normalized.append({
                'type': 'image',
                'name': item.get('name') or 'image',
                'url': image_url
            })
        return normalized

    def _build_user_content(self, user_message: str, context: Optional[str] = None,
                            attachments: Optional[List[Dict]] = None):
        prompt_text = user_message
        if context:
            context_limit = context[:4000] if len(context) > 4000 else context
            prompt_text = f"【背景信息】\n{context_limit}\n\n【我的问题】\n{user_message}"

        image_attachments = self._normalize_attachments(attachments)
        if not image_attachments:
            return prompt_text

        content = [{
            "type": "text",
            "text": prompt_text
        }]
        for item in image_attachments[:6]:
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": item['url']
                }
            })
        return content

    def _build_messages(self, prompt_type: str, user_message: str,
                       context: Optional[str] = None,
                       history: Optional[List[Dict]] = None,
                       attachments: Optional[List[Dict]] = None) -> List[Dict]:
        """
        构建消息列表
        
        Args:
            prompt_type: 系统提示词类型
            user_message: 用户消息
            context: 上下文信息
            history: 对话历史
        """
        messages = [{
            "role": "system",
            "content": self.system_prompts.get(prompt_type, self.system_prompts['default'])
        }]
        
        # 添加历史对话(用于多轮对话)
        if history:
            messages.extend(history[-3:])  # 优化：只保留最近3轮对话，减少token消耗
        
        messages.append({
            "role": "user",
            "content": self._build_user_content(user_message, context, attachments)
        })
        
        return messages
    
    def ask_question(self, question, context="", history=None, attachments=None):
        """
        智能问答 - 支持多轮对话
        
        Args:
            question: 用户的问题
            context: 上下文信息(可选)
            history: 对话历史(可选)
        
        Returns:
            AI的回答
        """
        messages = self._build_messages('default', question, context, history, attachments)
        return self._call_ai(messages)
    
    def ask_question_stream(self, question, context="", history=None, attachments=None):
        """
        智能问答 - 流式输出版本
        
        Args:
            question: 用户的问题
            context: 上下文信息(可选)
            history: 对话历史(可选)
        
        Returns:
            生成器,逐字输出
        """
        messages = self._build_messages('default', question, context, history, attachments)
        return self._call_ai(messages, stream=True)
    
    def summarize_text(self, text, length="medium"):
        """
        文本摘要 - 支持不同长度
        
        Args:
            text: 要总结的文本内容
            length: 摘要长度 (short/medium/long)
        
        Returns:
            文本摘要
        """
        length_guide = {
            'short': '50-100字的简短摘要',
            'medium': '150-300字的中等长度摘要',
            'long': '400-600字的详细摘要'
        }
        
        guide = length_guide.get(length, length_guide['medium'])
        prompt = f"请生成{guide},突出核心要点:\n\n{text[:5000]}"
        
        messages = self._build_messages('summarize', prompt)
        return self._call_ai(messages, temperature=0.5)
    
    def extract_keywords(self, text, count=10):
        """
        提取关键词 - 支持指定数量
        
        Args:
            text: 要分析的文本
            count: 关键词数量
        
        Returns:
            关键词列表(逗号分隔的字符串)
        """
        prompt = f"请提取{count}个最重要的关键词(按重要性排序,用逗号分隔):\n\n{text[:4000]}"
        messages = self._build_messages('keywords', prompt)
        keywords = self._call_ai(messages, temperature=0.3)
        
        # 清理关键词
        keywords = re.sub(r'[、。！？，]', ',', keywords)
        keywords = ','.join([k.strip() for k in keywords.split(',') if k.strip()])
        
        return keywords
    
    def generate_quiz(self, content, count=5, difficulty="medium"):
        """
        生成测验题 - 支持难度选择
        
        Args:
            content: 学习内容
            count: 题目数量
            difficulty: 难度等级 (easy/medium/hard)
        
        Returns:
            测验题列表(JSON格式)
        """
        difficulty_guide = {
            'easy': '基础题,考查基本概念',
            'medium': '中等难度,需要理解和应用',
            'hard': '较难题目,需要深入分析和综合运用'
        }
        
        guide = difficulty_guide.get(difficulty, difficulty_guide['medium'])
        prompt = f"""请根据以下内容生成{count}道选择题({guide}):

{content[:4000]}

严格按照以下JSON格式返回(不要有任何其他文字):
[
  {{
    "question": "问题内容",
    "options": ["选项A", "选项B", "选项C", "选项D"],
    "answer": 0,
    "explanation": "答案解析"
  }}
]"""
        
        messages = self._build_messages('quiz', prompt)
        
        try:
            result = self._call_ai(messages, temperature=0.7)
            # 提取JSON部分
            json_match = re.search(r'\[.*\]', result, re.DOTALL)
            if json_match:
                quiz = json.loads(json_match.group())
                return quiz
            else:
                raise ValueError("未找到有效的JSON格式")
        except (json.JSONDecodeError, ValueError) as e:
            # 返回错误提示
            return [{
                "question": "生成失败",
                "options": ["AI返回格式不正确", "请重试", "", ""],
                "answer": 0,
                "explanation": f"错误: {str(e)}"
            }]
    
    def explain_concept(self, concept, depth="detailed"):
        """
        解释概念 - 支持不同深度
        
        Args:
            concept: 要解释的概念
            depth: 解释深度 (simple/detailed/expert)
        
        Returns:
            概念解释
        """
        depth_guide = {
            'simple': '用最简单的语言解释,适合完全不了解的初学者',
            'detailed': '详细解释,包含定义、特点、应用和例子',
            'expert': '专业深入的解释,包含原理、实现和高级应用'
        }
        
        guide = depth_guide.get(depth, depth_guide['detailed'])
        prompt = f"请{guide},解释这个概念: {concept}"
        
        messages = self._build_messages('explain', prompt)
        return self._call_ai(messages)
    
    def generate_study_plan(self, goal, duration_days, current_level="初学者", daily_hours=2):
        """
        生成学习计划 - 更详细的参数
        
        Args:
            goal: 学习目标
            duration_days: 学习天数
            current_level: 当前水平
            daily_hours: 每天可学习小时数
        
        Returns:
            学习计划
        """
        prompt = f"""请制定详细的学习计划:
        
学习目标: {goal}
学习天数: {duration_days}天
当前水平: {current_level}
每天可学习: {daily_hours}小时

请提供:
1. 总体规划(分几个阶段)
2. 每日详细安排
3. 重点难点分析
4. 复习巩固计划
5. 阶段检验方式
6. 学习建议和注意事项"""
        
        messages = self._build_messages('plan', prompt)
        return self._call_ai(messages)
    
    def optimize_study_plan(self, original_plan, feedback):
        """
        优化学习计划 - 根据反馈调整
        
        Args:
            original_plan: 原计划
            feedback: 用户反馈
        
        Returns:
            优化后的计划
        """
        prompt = f"""原学习计划:
{original_plan}

用户反馈:
{feedback}

请根据反馈优化学习计划,给出调整建议。"""
        
        messages = self._build_messages('plan', prompt)
        return self._call_ai(messages)
    
    def analyze_learning_progress(self, study_data):
        """
        分析学习进度 - 生成详细报告
        
        Args:
            study_data: 学习数据(字典)
        
        Returns:
            分析报告
        """
        prompt = f"""请分析以下学习数据:

{json.dumps(study_data, ensure_ascii=False, indent=2)}

请提供:
1. 学习情况总结
2. 优势分析
3. 不足之处
4. 进步趋势
5. 具体改进建议
6. 下一步行动计划"""
        
        messages = self._build_messages('analyze', prompt)
        return self._call_ai(messages)
    
    def compare_progress(self, current_data, previous_data):
        """
        对比学习进度
        
        Args:
            current_data: 当前数据
            previous_data: 之前数据
        
        Returns:
            对比分析
        """
        prompt = f"""当前学习数据:
{json.dumps(current_data, ensure_ascii=False, indent=2)}

之前学习数据:
{json.dumps(previous_data, ensure_ascii=False, indent=2)}

请对比分析进步情况,指出变化趋势。"""
        
        messages = self._build_messages('analyze', prompt)
        return self._call_ai(messages)
    
    
    def translate_text(self, text, target_lang="zh", source_lang="auto"):
        """
        文本翻译 - 支持更多语言
        
        Args:
            text: 要翻译的文本
            target_lang: 目标语言
            source_lang: 源语言(auto为自动检测)
        
        Returns:
            翻译结果
        """
        lang_map = {
            'zh': '中文', 'en': '英文', 'ja': '日文', 'ko': '韩文',
            'fr': '法文', 'de': '德文', 'es': '西班牙文', 'ru': '俄文',
            'ar': '阿拉伯文', 'pt': '葡萄牙文', 'it': '意大利文'
        }
        
        target_language = lang_map.get(target_lang, '中文')
        source_hint = f"(源语言: {lang_map.get(source_lang, '自动检测')})" if source_lang != 'auto' else ""
        
        prompt = f"请翻译成{target_language}{source_hint}:\n\n{text}"
        messages = self._build_messages('translate', prompt)
        return self._call_ai(messages, temperature=0.3)
    
    def explain_code(self, code, language="python"):
        """
        解释代码
        
        Args:
            code: 代码内容
            language: 编程语言
        
        Returns:
            代码解释
        """
        prompt = f"""请详细解释以下{language}代码:

```{language}
{code}
```

请说明:
1. 代码功能
2. 执行流程
3. 关键语句解析
4. 可能的改进点"""
        
        messages = self._build_messages('code_explain', prompt)
        return self._call_ai(messages)
    
    def debug_code(self, code, error_msg="", language="python"):
        """
        代码调试助手
        
        Args:
            code: 出问题的代码
            error_msg: 错误信息
            language: 编程语言
        
        Returns:
            调试建议
        """
        prompt = f"""代码({language}):
```{language}
{code}
```

错误信息:
{error_msg if error_msg else '未提供错误信息'}

请帮助:
1. 找出问题原因
2. 提供修复方案
3. 给出正确代码
4. 说明预防措施"""
        
        messages = self._build_messages('debug', prompt)
        return self._call_ai(messages)
    
    def generate_practice_problems(self, topic, count=5, difficulty="medium"):
        """
        生成练习题
        
        Args:
            topic: 主题
            count: 题目数量
            difficulty: 难度
        
        Returns:
            练习题列表
        """
        prompt = f"""请生成{count}道关于"{topic}"的练习题(难度: {difficulty})。

每道题包含:
1. 题目描述
2. 参考答案
3. 解题思路"""
        
        messages = self._build_messages('quiz', prompt)
        return self._call_ai(messages)
    
    def improve_writing(self, text, aspect="grammar"):
        """
        改进写作
        
        Args:
            text: 原文
            aspect: 改进方面 (grammar/style/clarity/all)
        
        Returns:
            改进建议和修改后的文本
        """
        aspect_map = {
            'grammar': '语法和拼写',
            'style': '文风和表达',
            'clarity': '清晰度和逻辑',
            'all': '全方位'
        }
        
        focus = aspect_map.get(aspect, '全方位')
        prompt = f"""请{focus}改进以下文本:

{text}

请提供:
1. 问题分析
2. 修改后的文本
3. 改进说明"""
        
        messages = self._build_messages('default', prompt)
        return self._call_ai(messages)

    def plan_agent_actions_legacy(self, user_request: str, context: str = "") -> Dict:
        """
        将自然语言请求转换为结构化 agent 动作。
        """
        prompt = f"""你是学习系统内的 Agent 规划器。请根据用户请求输出可执行 JSON。

你只能使用以下动作：
1. create_course
2. update_course_progress
3. create_study_plan

动作格式示例：
{{
  "reply": "已理解你的请求，我会先添加课程并同步进度。",
  "actions": [
    {{
      "type": "create_course",
      "title": "数据结构",
      "description": "王道数据结构课程",
      "total_pages": 120,
      "completed_pages": 0
    }},
    {{
      "type": "update_course_progress",
      "course_id": null,
      "course_title": "数据结构",
      "total_pages": 120,
      "completed_pages": 36
    }},
    {{
      "type": "create_study_plan",
      "title": "数据结构 30 天推进计划",
      "description": "围绕课程页数推进的阶段式计划",
      "duration_days": 30,
      "daily_hours": 2
    }}
  ]
}}

规则：
- 只能返回 JSON，不要返回 Markdown。
- 如果用户只是咨询，不需要执行动作，actions 返回空数组。
- 如果信息不足，也可以 actions 为空，但 reply 要说明缺少的信息。
- 数值字段必须尽量输出数字。

系统上下文：
{context or "无"}

用户请求：
{user_request}
"""
        messages = [
            {
                "role": "system",
                "content": "你是严格的 JSON 规划器，只能输出合法 JSON 对象。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ]

        raw = self._call_ai(messages, temperature=0.2)
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if not match:
            return {'reply': raw.strip(), 'actions': []}

        try:
            data = json.loads(match.group(0))
        except (json.JSONDecodeError, TypeError, ValueError):
            return {'reply': raw.strip(), 'actions': []}

        if not isinstance(data, dict):
            return {'reply': raw.strip(), 'actions': []}

        allowed_types = {'create_video', 'create_course', 'update_course_progress', 'create_study_plan'}
        actions = data.get('actions')
        if not isinstance(actions, list):
            actions = []

        normalized_actions = []
        for action in actions[:3]:
            if not isinstance(action, dict):
                continue
            action_type = str(action.get('type', '')).strip()
            if action_type not in allowed_types:
                continue
            normalized_actions.append(action)

        return {
            'reply': str(data.get('reply', '')).strip(),
            'actions': normalized_actions
        }

    def plan_agent_actions(self, user_request: str, context: str = "") -> Dict:
        """
        将自然语言请求转换为结构化 agent 动作。
        """
        prompt = f"""你是学习系统内的 Agent 规划器。请根据用户请求输出可执行 JSON。
你只能使用以下动作：
1. create_video
2. create_course
3. update_course_progress
4. create_study_plan
5. bind_course_book
6. create_note
7. create_wrong_book_entry
8. start_pomodoro

动作字段约定：
- create_video: {{"type":"create_video","url":"视频链接"}}
- create_course: {{"type":"create_course","title":"课程名","description":"描述","total_pages":120,"completed_pages":0}}
- update_course_progress: {{"type":"update_course_progress","course_id":null,"course_title":"课程名","total_pages":120,"completed_pages":36}}
- create_study_plan: {{"type":"create_study_plan","title":"计划名","description":"描述","duration_days":30,"daily_hours":2}}
- bind_course_book: {{"type":"bind_course_book","course_id":null,"course_title":"课程名","book_id":null,"book_title":"书名","book_author":"作者","book_total_pages":320}}
- create_note: {{"type":"create_note","title":"笔记标题","content":"笔记内容","course_id":null,"course_title":"课程名","keywords":"关键词1,关键词2"}}
- create_wrong_book_entry: {{"type":"create_wrong_book_entry","title":"错题标题","course_name":"课程名","question_text":"题目","wrong_answer":"错误答案","correct_answer":"正确答案","knowledge_point":"知识点","error_reason":"出错原因","mastery_level":40}}
- start_pomodoro: {{"type":"start_pomodoro","task_name":"任务名","duration":25}}

输出格式示例：
{{
  "reply": "我会先导入视频，再补课程进度，并生成学习计划。",
  "actions": [
    {{"type":"create_video","url":"https://www.bilibili.com/video/BVxxxx"}},
    {{"type":"create_course","title":"C语言程序设计","description":"手动添加课程","total_pages":120,"completed_pages":20}},
    {{"type":"bind_course_book","course_title":"C语言程序设计","book_title":"C语言程序设计","book_author":"谭浩强","book_total_pages":320}},
    {{"type":"create_study_plan","title":"C语言30天冲刺计划","description":"围绕课程和书籍推进","duration_days":30,"daily_hours":2}}
  ]
}}

规则：
- 只能返回 JSON，不要返回 Markdown。
- 如果用户只是咨询，不需要执行动作，actions 返回空数组。
- 如果信息不足，也可以 actions 为空，但 reply 要指出缺什么。
- 优先提取明确的课程名、书名、URL、页数、天数、分钟数。
- 数值字段尽量输出数字。
- 单次最多输出 5 个最关键动作。

系统上下文：
{context or "无"}

用户请求：
{user_request}
"""
        messages = [
            {
                "role": "system",
                "content": "你是严格的 JSON 规划器，只能输出合法 JSON 对象。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ]

        raw = self._call_ai(messages, temperature=0.2)
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if not match:
            return {'reply': raw.strip(), 'actions': []}

        try:
            data = json.loads(match.group(0))
        except (json.JSONDecodeError, TypeError, ValueError):
            return {'reply': raw.strip(), 'actions': []}

        if not isinstance(data, dict):
            return {'reply': raw.strip(), 'actions': []}

        allowed_types = {
            'create_video',
            'create_course',
            'update_course_progress',
            'create_study_plan',
            'bind_course_book',
            'create_note',
            'create_wrong_book_entry',
            'start_pomodoro'
        }
        actions = data.get('actions')
        if not isinstance(actions, list):
            actions = []

        normalized_actions = []
        for action in actions[:5]:
            if not isinstance(action, dict):
                continue
            action_type = str(action.get('type', '')).strip()
            if action_type not in allowed_types:
                continue
            for int_key in (
                'course_id', 'book_id', 'total_pages', 'completed_pages',
                'duration_days', 'duration', 'mastery_level', 'book_total_pages'
            ):
                if int_key in action and action.get(int_key) not in (None, ''):
                    try:
                        action[int_key] = int(float(action[int_key]))
                    except (TypeError, ValueError):
                        action.pop(int_key, None)
            if 'daily_hours' in action and action.get('daily_hours') not in (None, ''):
                try:
                    action['daily_hours'] = float(action['daily_hours'])
                except (TypeError, ValueError):
                    action.pop('daily_hours', None)
            normalized_actions.append(action)

        return {
            'reply': str(data.get('reply', '')).strip(),
            'actions': normalized_actions
        }

