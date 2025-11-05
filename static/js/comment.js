/**
 * 评论系统 JavaScript
 * 支持评论、回复、点赞、删除、编辑等功能
 */

// CSRF Token处理 (暂时不使用)
function getCSRFToken() {
    return null; // 简化版本,不使用CSRF token
}

// 格式化时间
function formatTime(timeStr) {
    const time = new Date(timeStr);
    const now = new Date();
    const diff = now - time;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (days > 7) {
        return time.toLocaleDateString('zh-CN');
    } else if (days > 0) {
        return `${days}天前`;
    } else if (hours > 0) {
        return `${hours}小时前`;
    } else if (minutes > 0) {
        return `${minutes}分钟前`;
    } else {
        return '刚刚';
    }
}

// 评论类
class CommentSystem {
    constructor(noteId) {
        this.noteId = noteId;
        this.currentPage = 1;
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadComments();
    }

    bindEvents() {
        // 发表评论按钮
        document.getElementById('submitComment')?.addEventListener('click', () => {
            this.submitComment();
        });

        // 全局代理事件
        document.addEventListener('click', (e) => {
            // 回复按钮
            if (e.target.classList.contains('reply-btn')) {
                e.preventDefault();
                const commentId = e.target.dataset.commentId;
                const username = e.target.dataset.username;
                this.showReplyBox(commentId, username);
            }

            // 删除按钮
            if (e.target.classList.contains('delete-comment-btn')) {
                e.preventDefault();
                const commentId = e.target.dataset.commentId;
                this.deleteComment(commentId);
            }

            // 编辑按钮
            if (e.target.classList.contains('edit-comment-btn')) {
                e.preventDefault();
                const commentId = e.target.dataset.commentId;
                const content = e.target.dataset.content;
                this.showEditBox(commentId, content);
            }

            // 点赞按钮
            if (e.target.classList.contains('like-comment-btn') || 
                e.target.parentElement?.classList.contains('like-comment-btn')) {
                e.preventDefault();
                const btn = e.target.classList.contains('like-comment-btn') ? 
                           e.target : e.target.parentElement;
                const commentId = btn.dataset.commentId;
                this.likeComment(commentId, btn);
            }

            // 取消回复
            if (e.target.classList.contains('cancel-reply-btn')) {
                e.preventDefault();
                document.getElementById('replyBox')?.remove();
                document.getElementById('commentContent').value = '';
                document.getElementById('parentIdInput').value = '';
            }
        });
    }

    // 加载评论列表
    async loadComments() {
        const container = document.getElementById('commentsList');
        if (!container) return;

        // 显示加载中
        container.innerHTML = `
            <div class="text-center comment-loading py-4">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">加载中...</span>
                </div>
                <p class="text-muted mt-2">正在加载评论...</p>
            </div>
        `;

        try {
            const response = await fetch(`/comment/list/${this.noteId}?page=${this.currentPage}`);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();

            if (data.success) {
                this.renderComments(data.comments);
                this.renderPagination(data.pagination);
            } else {
                // API返回失败
                container.innerHTML = `
                    <div class="alert alert-warning">
                        <i class="bi bi-exclamation-triangle"></i> ${data.message || '加载评论失败'}
                    </div>
                `;
            }
        } catch (error) {
            console.error('加载评论失败:', error);
            // 显示错误信息
            container.innerHTML = `
                <div class="alert alert-danger">
                    <i class="bi bi-exclamation-circle"></i> 加载评论失败: ${error.message}
                    <br><small>请刷新页面重试</small>
                </div>
            `;
        }
    }

    // 渲染评论列表
    renderComments(comments) {
        const container = document.getElementById('commentsList');
        if (!container) return;

        if (comments.length === 0) {
            container.innerHTML = `
                <div class="text-center text-muted py-5">
                    <i class="bi bi-chat-dots" style="font-size: 3rem;"></i>
                    <p class="mt-3">还没有评论,快来抢沙发吧!</p>
                </div>
            `;
            return;
        }

        container.innerHTML = comments.map(comment => this.renderComment(comment)).join('');
    }

    // 渲染单条评论
    renderComment(comment) {
        const isOwner = comment.user_id === window.currentUserId;
        const avatar = comment.avatar || '/static/images/default-avatar.png';
        const displayName = comment.nickname || comment.username;

        return `
            <div class="comment-item mb-4" data-comment-id="${comment.id}">
                <div class="d-flex">
                    <img src="${avatar}" alt="${displayName}" class="rounded-circle me-3" 
                         style="width: 48px; height: 48px; object-fit: cover;">
                    <div class="flex-grow-1">
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <div>
                                <strong class="text-dark">${displayName}</strong>
                                <small class="text-muted ms-2">${formatTime(comment.created_at)}</small>
                            </div>
                            <div class="comment-actions">
                                <button class="btn btn-sm btn-link like-comment-btn ${comment.liked_by_user ? 'text-danger' : 'text-muted'}" 
                                        data-comment-id="${comment.id}">
                                    <i class="bi bi-heart${comment.liked_by_user ? '-fill' : ''}"></i>
                                    <span class="like-count">${comment.like_count || 0}</span>
                                </button>
                                <button class="btn btn-sm btn-link text-muted reply-btn" 
                                        data-comment-id="${comment.id}" data-username="${displayName}">
                                    <i class="bi bi-reply"></i> 回复
                                </button>
                                ${isOwner ? `
                                    <button class="btn btn-sm btn-link text-muted edit-comment-btn" 
                                            data-comment-id="${comment.id}" data-content="${comment.content}">
                                        <i class="bi bi-pencil"></i> 编辑
                                    </button>
                                    <button class="btn btn-sm btn-link text-danger delete-comment-btn" 
                                            data-comment-id="${comment.id}">
                                        <i class="bi bi-trash"></i> 删除
                                    </button>
                                ` : ''}
                            </div>
                        </div>
                        <div class="comment-content mb-2">${this.escapeHtml(comment.content)}</div>
                        ${comment.replies && comment.replies.length > 0 ? `
                            <div class="replies ms-4 mt-3">
                                ${comment.replies.map(reply => this.renderReply(reply)).join('')}
                            </div>
                        ` : ''}
                    </div>
                </div>
            </div>
        `;
    }

    // 渲染回复
    renderReply(reply) {
        const isOwner = reply.user_id === window.currentUserId;
        const avatar = reply.avatar || '/static/images/default-avatar.png';
        const displayName = reply.nickname || reply.username;

        return `
            <div class="reply-item mb-3 d-flex" data-comment-id="${reply.id}">
                <img src="${avatar}" alt="${displayName}" class="rounded-circle me-3" 
                     style="width: 32px; height: 32px; object-fit: cover;">
                <div class="flex-grow-1">
                    <div class="d-flex justify-content-between align-items-start mb-1">
                        <div>
                            <strong class="text-dark small">${displayName}</strong>
                            <small class="text-muted ms-2">${formatTime(reply.created_at)}</small>
                        </div>
                        <div class="reply-actions">
                            <button class="btn btn-sm btn-link like-comment-btn ${reply.liked_by_user ? 'text-danger' : 'text-muted'}" 
                                    data-comment-id="${reply.id}">
                                <i class="bi bi-heart${reply.liked_by_user ? '-fill' : ''}"></i>
                                <span class="like-count">${reply.like_count || 0}</span>
                            </button>
                            ${isOwner ? `
                                <button class="btn btn-sm btn-link text-danger delete-comment-btn" 
                                        data-comment-id="${reply.id}">
                                    <i class="bi bi-trash"></i>
                                </button>
                            ` : ''}
                        </div>
                    </div>
                    <div class="reply-content small">${this.escapeHtml(reply.content)}</div>
                </div>
            </div>
        `;
    }

    // 渲染分页
    renderPagination(pagination) {
        const container = document.getElementById('commentsPagination');
        if (!container) return;

        if (!pagination.has_more) {
            container.innerHTML = '';
            return;
        }

        container.innerHTML = `
            <div class="text-center mt-4">
                <button class="btn btn-outline-primary" id="loadMoreComments">
                    加载更多评论
                </button>
            </div>
        `;

        document.getElementById('loadMoreComments')?.addEventListener('click', () => {
            this.currentPage++;
            this.loadComments();
        });
    }

    // 发表评论
    async submitComment() {
        const content = document.getElementById('commentContent').value.trim();
        const parentId = document.getElementById('parentIdInput')?.value || null;

        if (!content) {
            alert('请输入评论内容');
            return;
        }

        const btn = document.getElementById('submitComment');
        const originalText = btn.innerHTML;
        
        // 禁用按钮,显示加载中
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>发送中...';

        const formData = new FormData();
        formData.append('note_id', this.noteId);
        formData.append('content', content);
        if (parentId) {
            formData.append('parent_id', parentId);
        }

        try {
            const response = await fetch('/comment/add', {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();

            if (data.success) {
                // 清空输入框
                document.getElementById('commentContent').value = '';
                document.getElementById('replyBox')?.remove();
                if (parentId) {
                    document.getElementById('parentIdInput').value = '';
                }
                
                // 重新加载评论
                this.currentPage = 1;
                await this.loadComments();
                
                // 显示成功消息
                const alertDiv = document.createElement('div');
                alertDiv.className = 'alert alert-success alert-dismissible fade show';
                alertDiv.innerHTML = `
                    <i class="bi bi-check-circle"></i> ${data.message}
                    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                `;
                document.getElementById('commentForm').prepend(alertDiv);
                
                // 3秒后自动关闭
                setTimeout(() => alertDiv.remove(), 3000);
            } else {
                alert(data.message || '评论失败');
            }
        } catch (error) {
            console.error('发表评论失败:', error);
            alert('发表评论失败: ' + error.message + '\n请检查网络连接或刷新页面重试');
        } finally {
            // 恢复按钮状态
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
    }

    // 显示回复框
    showReplyBox(commentId, username) {
        // 移除旧的回复框
        document.getElementById('replyBox')?.remove();

        // 创建新的回复提示
        const replyBox = document.createElement('div');
        replyBox.id = 'replyBox';
        replyBox.className = 'alert alert-info alert-dismissible fade show mt-2';
        replyBox.innerHTML = `
            <small>回复 <strong>@${username}</strong></small>
            <button type="button" class="btn-close cancel-reply-btn" aria-label="Close"></button>
        `;

        const commentForm = document.getElementById('commentForm');
        commentForm.insertBefore(replyBox, commentForm.firstChild);

        // 设置parent_id
        let parentInput = document.getElementById('parentIdInput');
        if (!parentInput) {
            parentInput = document.createElement('input');
            parentInput.type = 'hidden';
            parentInput.id = 'parentIdInput';
            commentForm.appendChild(parentInput);
        }
        parentInput.value = commentId;

        // 聚焦到输入框
        document.getElementById('commentContent').focus();
    }

    // 删除评论
    async deleteComment(commentId) {
        if (!confirm('确定要删除这条评论吗?此操作不可恢复!')) {
            return;
        }

        try {
            const response = await fetch(`/comment/${commentId}/delete`, {
                method: 'POST'});

            const data = await response.json();

            if (data.success) {
                alert(data.message);
                // 重新加载评论
                await this.loadComments();
            } else {
                alert(data.message);
            }
        } catch (error) {
            console.error('删除评论失败:', error);
            alert('删除评论失败,请重试');
        }
    }

    // 显示编辑框
    showEditBox(commentId, content) {
        const newContent = prompt('编辑评论内容:', content);
        if (newContent && newContent.trim() !== content) {
            this.editComment(commentId, newContent.trim());
        }
    }

    // 编辑评论
    async editComment(commentId, content) {
        const formData = new FormData();
        formData.append('content', content);

        try {
            const response = await fetch(`/comment/${commentId}/edit`, {
                method: 'POST',
                body: formData});

            const data = await response.json();

            if (data.success) {
                alert(data.message);
                // 重新加载评论
                await this.loadComments();
            } else {
                alert(data.message);
            }
        } catch (error) {
            console.error('编辑评论失败:', error);
            alert('编辑评论失败,请重试');
        }
    }

    // 点赞评论
    async likeComment(commentId, btn) {
        try {
            const response = await fetch(`/comment/${commentId}/like`, {
                method: 'POST'});

            const data = await response.json();

            if (data.success) {
                // 更新UI
                const icon = btn.querySelector('i');
                const countSpan = btn.querySelector('.like-count');

                if (data.liked) {
                    btn.classList.remove('text-muted');
                    btn.classList.add('text-danger');
                    icon.classList.remove('bi-heart');
                    icon.classList.add('bi-heart-fill');
                } else {
                    btn.classList.remove('text-danger');
                    btn.classList.add('text-muted');
                    icon.classList.remove('bi-heart-fill');
                    icon.classList.add('bi-heart');
                }

                countSpan.textContent = data.like_count;
            } else {
                alert(data.message);
            }
        } catch (error) {
            console.error('点赞失败:', error);
        }
    }

    // HTML转义
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    const noteId = document.querySelector('[data-note-id]')?.dataset.noteId;
    if (noteId) {
        window.commentSystem = new CommentSystem(noteId);
    }
});
