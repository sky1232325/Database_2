let studyStartTime = null;
let currentVideoId = null;
let loadingMore = false;
let searchTimeout = null;

document.addEventListener('DOMContentLoaded', () => {
    initTooltips();
    initFlashMessages();
    initDeleteConfirm();
    initAjaxDelete();
    initFavoriteToggle();
    initLikeButtons();
    initStudyTracking();
    initSearchInputs();
    initFilePreview();
    initMarkdownEditor();
    initForms();
    initLazyImages();
    initBackToTop();
    initGlobalWidgets();
});

function initTooltips() {
    if (!window.bootstrap || !bootstrap.Tooltip) return;
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((element) => {
        new bootstrap.Tooltip(element);
    });
}

function initFlashMessages() {
    window.setTimeout(() => {
        document.querySelectorAll('.alert').forEach((alert) => dismissElement(alert, 200));
    }, 5000);
}

function initDeleteConfirm() {
    document.querySelectorAll('.delete-confirm').forEach((button) => {
        button.addEventListener('click', (event) => {
            if (!window.confirm('确认删除？此操作不能撤销。')) {
                event.preventDefault();
            }
        });
    });
}

function initAjaxDelete() {
    document.querySelectorAll('.ajax-delete').forEach((button) => {
        button.addEventListener('click', async (event) => {
            event.preventDefault();
            if (!window.confirm('确认删除？')) return;

            const url = button.dataset.url;
            const item = button.closest('.deletable-item');
            if (!url) return;

            try {
                const response = await fetch(url, { method: 'POST' });
                const data = await response.json();
                if (data.success) {
                    if (item) dismissElement(item, 200);
                    showNotification('success', data.message || '删除成功');
                } else {
                    showNotification('danger', data.message || '删除失败');
                }
            } catch (error) {
                showNotification('danger', '请求失败');
            }
        });
    });
}

function initFavoriteToggle() {
    document.querySelectorAll('.favorite-toggle').forEach((button) => {
        button.addEventListener('click', async (event) => {
            event.preventDefault();
            const url = button.dataset.url;
            const icon = button.querySelector('i');
            if (!url) return;

            try {
                const response = await fetch(url, { method: 'POST' });
                const data = await response.json();
                if (!data.success) return;

                if (icon) icon.classList.toggle('active', !!data.favorited);
                button.classList.toggle('text-danger', !!data.favorited);
                showNotification(data.favorited ? 'success' : 'info', data.favorited ? '已收藏' : '已取消收藏');
            } catch (error) {
                showNotification('danger', '请求失败');
            }
        });
    });
}

function initLikeButtons() {
    document.querySelectorAll('.like-btn').forEach((button) => {
        button.addEventListener('click', async (event) => {
            event.preventDefault();
            const url = button.dataset.url;
            const countSpan = button.querySelector('.like-count');
            if (!url) return;

            try {
                const response = await fetch(url, { method: 'POST' });
                const data = await response.json();
                if (!data.success) return;

                if (countSpan) {
                    const count = parseInt(countSpan.textContent || '0', 10) || 0;
                    countSpan.textContent = String(count + 1);
                }
                button.classList.add('text-primary');
                button.disabled = true;
                showNotification('success', '已点赞');
            } catch (error) {
                showNotification('danger', '请求失败');
            }
        });
    });
}

function initStudyTracking() {
    document.querySelectorAll('.start-study').forEach((button) => {
        button.addEventListener('click', () => {
            studyStartTime = new Date();
            currentVideoId = button.dataset.videoId;
            button.disabled = true;
            document.querySelectorAll('.stop-study').forEach((stopButton) => {
                stopButton.disabled = false;
            });
            showNotification('info', '已开始计时');
        });
    });

    document.querySelectorAll('.stop-study').forEach((button) => {
        button.addEventListener('click', async () => {
            if (!studyStartTime || !currentVideoId) return;

            const duration = Math.floor((Date.now() - studyStartTime.getTime()) / 1000 / 60);
            try {
                const response = await fetch(`/video/${currentVideoId}/record`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ duration, progress: 100 })
                });
                const data = await response.json();
                if (!data.success) return;

                showNotification('success', `已记录 ${duration} 分钟`);
                studyStartTime = null;
                currentVideoId = null;
                document.querySelectorAll('.start-study').forEach((startButton) => {
                    startButton.disabled = false;
                });
                document.querySelectorAll('.stop-study').forEach((stopButton) => {
                    stopButton.disabled = true;
                });
            } catch (error) {
                showNotification('danger', '请求失败');
            }
        });
    });
}

function initSearchInputs() {
    document.querySelectorAll('.search-input').forEach((input) => {
        input.addEventListener('keyup', () => {
            window.clearTimeout(searchTimeout);
            const form = input.closest('form');
            if (!form) return;

            searchTimeout = window.setTimeout(() => {
                if ((input.value || '').length > 2) form.submit();
            }, 400);
        });
    });
}

function initFilePreview() {
    document.querySelectorAll('.file-input').forEach((input) => {
        input.addEventListener('change', (event) => {
            const file = event.target.files && event.target.files[0];
            const preview = document.querySelector('.preview-image');
            if (!file || !preview) return;

            const reader = new FileReader();
            reader.onload = (loadEvent) => {
                preview.src = loadEvent.target.result;
                preview.style.display = '';
            };
            reader.readAsDataURL(file);
        });
    });
}

function initMarkdownEditor() {
    document.querySelectorAll('.markdown-editor').forEach((editor) => {
        editor.addEventListener('keydown', (event) => {
            if (event.key !== 'Tab') return;
            event.preventDefault();
            const start = editor.selectionStart;
            const end = editor.selectionEnd;
            const value = editor.value;
            editor.value = `${value.substring(0, start)}    ${value.substring(end)}`;
            editor.selectionStart = editor.selectionEnd = start + 4;
        });
    });
}

function initForms() {
    document.querySelectorAll('form').forEach((form) => {
        if (form.dataset.skipAutoSubmitState === 'true') return;

        form.addEventListener('submit', () => {
            const submitButton = form.querySelector('button[type="submit"]');
            if (!submitButton) return;

            if (!submitButton.dataset.originalText) {
                submitButton.dataset.originalText = submitButton.innerHTML;
            }

            submitButton.disabled = true;
            submitButton.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>处理中...';

            window.setTimeout(() => {
                submitButton.disabled = false;
                submitButton.innerHTML = submitButton.dataset.originalText || '提交';
            }, 5000);
        });
    });
}

function showNotification(type, message) {
    const wrapper = document.createElement('div');
    wrapper.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-3`;
    wrapper.style.zIndex = '9999';
    wrapper.style.minWidth = '300px';
    wrapper.role = 'alert';
    wrapper.innerHTML = `
        <div>${escapeHtml(message)}</div>
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="关闭"></button>
    `;

    document.body.appendChild(wrapper);
    window.setTimeout(() => dismissElement(wrapper, 200), 2600);
}

function formatDuration(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;

    if (hours > 0) {
        return `${hours}:${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
    }
    return `${minutes}:${String(secs).padStart(2, '0')}`;
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('zh-CN') + ' ' + date.toLocaleTimeString('zh-CN');
}

function copyToClipboard(text) {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand('copy');
    document.body.removeChild(textarea);
    showNotification('success', '已复制');
}

function initInfiniteScroll() {
    window.addEventListener('scroll', () => {
        const loadMoreButton = document.querySelector('.load-more-btn');
        if (!loadMoreButton || loadingMore) return;

        const scrollPosition = window.scrollY + window.innerHeight;
        const pageHeight = document.documentElement.scrollHeight;
        if (scrollPosition <= pageHeight - 100) return;

        loadingMore = true;
        loadMoreButton.click();
        window.setTimeout(() => {
            loadingMore = false;
        }, 1000);
    });
}

function initLazyImages() {
    if (!('IntersectionObserver' in window)) return;

    const imageObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            const image = entry.target;
            if (image.dataset.src) image.src = image.dataset.src;
            image.classList.remove('lazy');
            imageObserver.unobserve(image);
        });
    });

    document.querySelectorAll('img.lazy').forEach((image) => imageObserver.observe(image));
}

function initBackToTop() {
    initInfiniteScroll();

    const backToTop = document.getElementById('backToTop');
    if (!backToTop) return;

    const syncBackToTop = () => {
        backToTop.style.display = window.scrollY > 240 ? 'inline-flex' : 'none';
    };

    window.addEventListener('scroll', syncBackToTop);
    syncBackToTop();

    backToTop.addEventListener('click', (event) => {
        event.preventDefault();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
}

function dismissElement(element, delayMs) {
    if (!element) return;
    element.style.transition = `opacity ${delayMs}ms ease`;
    element.style.opacity = '0';
    window.setTimeout(() => element.remove(), delayMs);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text == null ? '' : String(text);
    return div.innerHTML;
}

function initGlobalWidgets() {
    if (!document.getElementById('widgetDock')) return;
    initGlobalAiWidget();
    initGlobalPomodoroWidget();
}

function initGlobalAiWidget() {
    const panel = document.getElementById('globalAiPanel');
    const fab = document.getElementById('globalAiFab');
    const closeButton = document.querySelector('[data-close-widget="ai"]');
    const input = document.getElementById('globalAiInput');
    const sendButton = document.getElementById('globalAiSend');
    const messages = document.getElementById('globalAiMessages');
    const status = document.getElementById('globalAiStatus');
    const fileInput = document.getElementById('globalAiFileInput');
    const fileList = document.getElementById('globalAiFiles');

    if (!panel || !fab || !input || !sendButton || !messages || !status || !fileInput || !fileList) return;

    let attachments = [];
    let sending = false;

    const scrollMessages = () => {
        messages.scrollTop = messages.scrollHeight;
    };

    const togglePanel = (forceOpen) => {
        const open = typeof forceOpen === 'boolean' ? forceOpen : !panel.classList.contains('is-open');
        panel.classList.toggle('is-open', open);
        fab.classList.toggle('is-open', open);
        if (open) {
            input.focus();
            scrollMessages();
            document.getElementById('globalPomodoroPanel')?.classList.remove('is-open');
            document.getElementById('globalPomodoroFab')?.classList.remove('is-open');
        }
    };

    const appendMessage = (role, content) => {
        const wrapper = document.createElement('div');
        wrapper.className = `dock-message ${role}`;
        const bubble = document.createElement('div');
        bubble.className = 'dock-bubble';
        bubble.innerHTML = escapeHtml(content).replace(/\n/g, '<br>');
        wrapper.appendChild(bubble);
        messages.appendChild(wrapper);
        scrollMessages();
        return bubble;
    };

    const renderFiles = () => {
        if (!attachments.length) {
            fileList.innerHTML = '';
            return;
        }

        fileList.innerHTML = attachments.map((item) => `
            <div class="dock-file-item">
                <div class="d-flex justify-content-between gap-2 align-items-start">
                    <div>
                        <div class="fw-semibold text-truncate">${escapeHtml(item.name)}</div>
                        <div class="small text-muted">${escapeHtml(item.summary || '')}</div>
                    </div>
                    <button type="button" class="btn btn-sm btn-link text-danger p-0" data-remove-ai-file="${item.id}">移除</button>
                </div>
            </div>
        `).join('');

        fileList.querySelectorAll('[data-remove-ai-file]').forEach((button) => {
            button.addEventListener('click', () => {
                attachments = attachments.filter((item) => item.id !== button.dataset.removeAiFile);
                renderFiles();
            });
        });
    };

    const buildAttachmentContext = () => attachments
        .filter((item) => item.status === 'ready')
        .map((item) => item.content
            ? `【附件：${item.name}】\n${item.content.slice(0, 5000)}`
            : `【附件：${item.name}】\n${item.summary || '已附加'}`)
        .join('\n\n');

    const extractAttachment = async (file) => {
        const record = {
            id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
            name: file.name,
            status: 'ready',
            content: '',
            summary: ''
        };

        if (file.type.startsWith('text/') || /\.(txt|md|py|json|csv|sql|js|ts|html|css|java|cpp|c)$/i.test(file.name)) {
            record.content = await file.text();
            record.summary = `已提取 ${Math.min(record.content.length, 5000)} 个字符`;
            return record;
        }

        if (file.type.startsWith('image/')) {
            record.summary = '已附加图片，请在问题中补充需要分析的内容';
            return record;
        }

        record.summary = '当前类型暂不自动提取内容';
        return record;
    };

    const sendMessage = async () => {
        const question = input.value.trim();
        if (!question || sending) return;

        sending = true;
        sendButton.disabled = true;
        status.textContent = '发送中...';
        appendMessage('user', question);
        input.value = '';

        const attachmentContext = buildAttachmentContext();
        const streamBubble = appendMessage('assistant', '正在整理...');
        let fullAnswer = '';

        try {
            if (!attachmentContext) {
                const params = new URLSearchParams({ question, stream: 'true' });
                const source = new EventSource(`/ai/ask?${params.toString()}`);

                await new Promise((resolve, reject) => {
                    source.onmessage = (event) => {
                        const data = JSON.parse(event.data);
                        if (data.error) {
                            source.close();
                            reject(new Error(data.error));
                            return;
                        }
                        if (data.content) {
                            fullAnswer += data.content;
                            streamBubble.innerHTML = escapeHtml(fullAnswer).replace(/\n/g, '<br>');
                            scrollMessages();
                        }
                        if (data.done) {
                            source.close();
                            if (!fullAnswer) {
                                fullAnswer = '暂时没有返回内容';
                                streamBubble.innerHTML = escapeHtml(fullAnswer);
                            }
                            resolve();
                        }
                    };
                    source.onerror = () => {
                        source.close();
                        reject(new Error('流式连接中断'));
                    };
                });
            } else {
                const response = await fetch('/ai/ask', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ question, context: attachmentContext })
                });
                const data = await response.json();
                if (!response.ok || !data.success) throw new Error(data.message || '请求失败');
                fullAnswer = data.answer || '暂时没有返回内容';
                streamBubble.innerHTML = escapeHtml(fullAnswer).replace(/\n/g, '<br>');
            }
            status.textContent = '已完成';
        } catch (error) {
            streamBubble.parentElement.className = 'dock-message error';
            streamBubble.innerHTML = escapeHtml(error.message || '请求失败');
            status.textContent = '请求失败';
        } finally {
            sending = false;
            sendButton.disabled = false;
            scrollMessages();
        }
    };

    fab.addEventListener('click', () => togglePanel());
    closeButton?.addEventListener('click', () => togglePanel(false));
    sendButton.addEventListener('click', sendMessage);
    input.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' && event.ctrlKey) {
            event.preventDefault();
            sendMessage();
        }
    });

    fileInput.addEventListener('change', async (event) => {
        const files = Array.from(event.target.files || []);
        if (!files.length) return;
        status.textContent = '正在处理附件...';
        for (const file of files) {
            try {
                attachments.push(await extractAttachment(file));
            } catch (error) {
                attachments.push({
                    id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
                    name: file.name,
                    status: 'error',
                    content: '',
                    summary: error.message || '附件处理失败'
                });
            }
        }
        renderFiles();
        status.textContent = '附件已更新';
        fileInput.value = '';
    });

    window.addEventListener('open-global-ai', (event) => {
        togglePanel(true);
        const prompt = event.detail && event.detail.prompt ? String(event.detail.prompt) : '';
        if (prompt) {
            input.value = prompt;
            input.focus();
        }
    });
}

function initGlobalPomodoroWidget() {
    const panel = document.getElementById('globalPomodoroPanel');
    const fab = document.getElementById('globalPomodoroFab');
    const closeButton = document.querySelector('[data-close-widget="pomodoro"]');
    const stateEl = document.getElementById('globalPomodoroState');
    const metaEl = document.getElementById('globalPomodoroMeta');
    const timeEl = document.getElementById('globalPomodoroTime');
    const taskEl = document.getElementById('globalPomodoroTask');
    const startBtn = document.getElementById('globalPomodoroStart');
    const completeBtn = document.getElementById('globalPomodoroComplete');
    const interruptBtn = document.getElementById('globalPomodoroInterrupt');
    const presetButtons = Array.from(document.querySelectorAll('[data-pomodoro-duration]'));
    const goalModeButtons = Array.from(document.querySelectorAll('[data-goal-type]'));
    const timerModeButtons = Array.from(document.querySelectorAll('[data-timer-mode]'));
    const goalFields = document.getElementById('globalPomodoroGoalFields');
    const targetHoursEl = document.getElementById('globalPomodoroTargetHours');
    const deadlineEl = document.getElementById('globalPomodoroDeadline');
    const goalHintEl = document.getElementById('globalPomodoroGoalHint');

    if (!panel || !fab || !stateEl || !timeEl || !taskEl || !startBtn || !completeBtn || !interruptBtn) return;

    let selectedDuration = 25;
    let selectedGoalType = 'normal';
    let selectedTimerMode = 'countdown';
    let currentSession = null;
    let timer = null;
    let autoCompleting = false;

    const emitSessionUpdate = () => {
        window.dispatchEvent(new CustomEvent('pomodoro-session-updated'));
    };

    const togglePanel = (forceOpen) => {
        const open = typeof forceOpen === 'boolean' ? forceOpen : !panel.classList.contains('is-open');
        panel.classList.toggle('is-open', open);
        fab.classList.toggle('is-open', open);
        if (open) {
            document.getElementById('globalAiPanel')?.classList.remove('is-open');
            document.getElementById('globalAiFab')?.classList.remove('is-open');
        }
    };

    const renderTime = (totalSeconds) => {
        const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, '0');
        const seconds = String(totalSeconds % 60).padStart(2, '0');
        timeEl.textContent = `${minutes}:${seconds}`;
    };

    const syncButtonGroup = (buttons, dataName, value) => {
        buttons.forEach((button) => {
            const active = button.dataset[dataName] === value;
            button.classList.toggle('active', active);
            button.classList.toggle('btn-outline-secondary', !active);
        });
    };

    const syncPresetButtons = () => {
        presetButtons.forEach((button) => {
            const active = Number(button.dataset.pomodoroDuration) === selectedDuration;
            button.classList.toggle('active', active);
            button.classList.toggle('btn-outline-secondary', !active);
        });
        syncButtonGroup(goalModeButtons, 'goalType', selectedGoalType);
        syncButtonGroup(timerModeButtons, 'timerMode', selectedTimerMode);
        goalFields?.classList.toggle('is-open', selectedGoalType !== 'normal');
        if (goalHintEl) {
            goalHintEl.textContent = selectedGoalType === 'habit'
                ? '养习惯：每天完成指定小时，适合长期任务。'
                : '定目标：在目标日期前累计完成指定小时。';
        }
        if (deadlineEl) {
            deadlineEl.style.display = selectedGoalType === 'deadline' ? '' : 'none';
        }
    };

    const describeTimerMode = (timerMode) => {
        if (timerMode === 'countup') return '正计时';
        if (timerMode === 'none') return '不计时';
        return '倒计时';
    };

    const describeGoalType = (goalType) => {
        if (goalType === 'deadline') return '定目标';
        if (goalType === 'habit') return '养习惯';
        return '普通番茄钟';
    };

    const renderMeta = (session) => {
        if (!metaEl) return;
        if (!session) {
            metaEl.textContent = '快捷开始一场新的专注。';
            return;
        }

        const parts = [describeGoalType(session.goal_type), describeTimerMode(session.timer_mode)];
        if (session.plan_title) {
            parts.push(`计划：${session.plan_title}`);
        }
        if (session.course_title) {
            parts.push(`课程：${session.course_title}`);
        }
        if (session.task_type === 'custom' && !session.course_title) {
            parts.push('自由专注');
        }
        if (session.timer_mode === 'countdown') {
            parts.push(`剩余 ${Number(session.remaining_minutes || 0)} 分钟`);
        } else {
            parts.push(`已用 ${Number(session.elapsed_minutes || 0)} 分钟`);
        }
        metaEl.textContent = parts.join(' · ');
    };

    const renderIdle = (message = '未开始') => {
        currentSession = null;
        autoCompleting = false;
        window.clearInterval(timer);
        timer = null;
        stateEl.textContent = message;
        renderMeta(null);
        startBtn.disabled = false;
        completeBtn.disabled = true;
        interruptBtn.disabled = true;
        renderTime(selectedDuration * 60);
    };

    const parseSessionDate = (value) => {
        if (!value) return null;
        const parsed = new Date(String(value).replace(' ', 'T'));
        return Number.isNaN(parsed.getTime()) ? null : parsed;
    };

    const updateClock = () => {
        if (!currentSession) {
            renderIdle();
            return;
        }

        const startedAt = parseSessionDate(currentSession.started_at);
        if (!startedAt) {
            renderIdle('状态异常');
            return;
        }

        const endTime = startedAt.getTime() + Number(currentSession.duration || selectedDuration) * 60 * 1000;
        const elapsedSeconds = Math.max(0, Math.floor((Date.now() - startedAt.getTime()) / 1000));
        const secondsLeft = Math.max(0, Math.floor((endTime - Date.now()) / 1000));
        if (selectedTimerMode === 'countdown') {
            renderTime(secondsLeft);
        } else {
            renderTime(elapsedSeconds);
        }
        currentSession.elapsed_minutes = Math.floor(elapsedSeconds / 60);
        currentSession.remaining_minutes = Math.floor(secondsLeft / 60);
        stateEl.textContent = currentSession.task_name || '专注中';
        renderMeta(currentSession);
        startBtn.disabled = true;
        completeBtn.disabled = false;
        interruptBtn.disabled = false;

        if (selectedTimerMode === 'countdown' && secondsLeft <= 0 && !autoCompleting) {
            autoCompleting = true;
            completePomodoro();
        }
    };

    const startTicker = () => {
        window.clearInterval(timer);
        updateClock();
        timer = window.setInterval(updateClock, 1000);
    };

    const applySession = (session) => {
        currentSession = session || null;
        if (!currentSession) {
            renderIdle();
            return;
        }

        currentSession.session_id = currentSession.session_id || currentSession.id;
        selectedDuration = Number(currentSession.duration || 25);
        selectedGoalType = currentSession.goal_type || 'normal';
        selectedTimerMode = currentSession.timer_mode || 'countdown';
        taskEl.value = currentSession.task_name || taskEl.value;
        if (targetHoursEl) targetHoursEl.value = currentSession.goal_target_hours || '';
        if (deadlineEl) deadlineEl.value = currentSession.goal_deadline ? String(currentSession.goal_deadline).slice(0, 10) : '';
        syncPresetButtons();
        startTicker();
    };

    const loadCurrentSession = async () => {
        try {
            const response = await fetch('/api/pomodoro/current');
            const data = await response.json();
            if (data.success && data.session) {
                applySession(data.session);
                return;
            }
        } catch (error) {
            showNotification('danger', error.message || '番茄钟加载失败');
        }
        syncPresetButtons();
        renderIdle();
    };

    const startPomodoro = async () => {
        try {
            const response = await fetch('/api/pomodoro/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    task_name: taskEl.value.trim() || '专注学习',
                    task_type: 'custom',
                    duration: selectedDuration,
                    white_noise: 'none',
                    timer_mode: selectedTimerMode,
                    goal_type: selectedGoalType,
                    goal_target_hours: targetHoursEl?.value || null,
                    goal_deadline: selectedGoalType === 'deadline' ? (deadlineEl?.value || null) : null
                })
            });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || '启动失败');
            autoCompleting = false;
            applySession(data);
            emitSessionUpdate();
            showNotification('success', '番茄钟已启动');
        } catch (error) {
            if (String(error.message || '').includes('进行中')) {
                await loadCurrentSession();
                togglePanel(true);
            }
            showNotification('danger', error.message || '启动失败');
        }
    };

    const completePomodoro = async () => {
        if (!currentSession?.session_id) return;
        try {
            const response = await fetch(`/api/pomodoro/complete/${currentSession.session_id}`, { method: 'POST' });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || '完成失败');
            renderIdle('已完成');
            emitSessionUpdate();
            showNotification('success', data.message || '本轮专注已完成');
        } catch (error) {
            autoCompleting = false;
            showNotification('danger', error.message || '完成失败');
        }
    };

    const interruptPomodoro = async () => {
        if (!currentSession?.session_id) return;
        try {
            const response = await fetch(`/api/pomodoro/interrupt/${currentSession.session_id}`, { method: 'POST' });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || '中断失败');
            renderIdle('已中断');
            emitSessionUpdate();
            showNotification('warning', data.message || '本轮专注已中断');
        } catch (error) {
            showNotification('danger', error.message || '中断失败');
        }
    };

    fab.addEventListener('click', () => togglePanel());
    closeButton?.addEventListener('click', () => togglePanel(false));
    startBtn.addEventListener('click', startPomodoro);
    completeBtn.addEventListener('click', completePomodoro);
    interruptBtn.addEventListener('click', interruptPomodoro);

    presetButtons.forEach((button) => {
        button.addEventListener('click', () => {
            selectedDuration = Number(button.dataset.pomodoroDuration || 25);
            syncPresetButtons();
            if (!currentSession) renderTime(selectedDuration * 60);
        });
    });

    goalModeButtons.forEach((button) => {
        button.addEventListener('click', () => {
            selectedGoalType = button.dataset.goalType || 'normal';
            syncPresetButtons();
        });
    });

    timerModeButtons.forEach((button) => {
        button.addEventListener('click', () => {
            selectedTimerMode = button.dataset.timerMode || 'countdown';
            syncPresetButtons();
            if (!currentSession) renderTime(selectedDuration * 60);
        });
    });

    window.GlobalPomodoro = {
        reload: loadCurrentSession,
        open: () => togglePanel(true),
        close: () => togglePanel(false)
    };
    window.addEventListener('pomodoro-session-updated', () => {
        loadCurrentSession().catch(() => {});
    });

    loadCurrentSession();
}
