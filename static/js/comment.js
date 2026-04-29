function formatCommentTime(timeStr) {
    const time = new Date(timeStr);
    const now = new Date();
    const diff = now - time;
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    if (days > 7) return time.toLocaleDateString('zh-CN');
    if (days > 0) return `${days}天前`;
    if (hours > 0) return `${hours}小时前`;
    if (minutes > 0) return `${minutes}分钟前`;
    return '刚刚';
}

class CommentSystem {
    constructor(targetType, targetId) {
        this.targetType = targetType;
        this.targetId = targetId;
        this.currentPage = 1;
        this.isAuthenticated = !!window.isAuthenticated;
        this.bindEvents();
        this.loadComments();
    }

    bindEvents() {
        document.getElementById('submitComment')?.addEventListener('click', () => this.submitComment());

        document.addEventListener('click', (event) => {
            const target = event.target.closest('[data-comment-action]');
            if (!target) return;

            const action = target.dataset.commentAction;
            const commentId = target.dataset.commentId;
            if (action === 'reply') this.showReplyBox(commentId, target.dataset.username || '');
            if (action === 'delete') this.deleteComment(commentId);
            if (action === 'edit') this.showEditBox(commentId, target.dataset.content || '');
            if (action === 'like') this.likeComment(commentId, target);
            if (action === 'cancel-reply') this.clearReplyBox();
            if (action === 'load-more') {
                this.currentPage += 1;
                this.loadComments();
            }
        });
    }

    async loadComments() {
        const container = document.getElementById('commentsList');
        if (!container) return;
        container.innerHTML = `
            <div class="text-center py-4 text-muted">
                <div class="spinner-border text-primary" role="status"></div>
            </div>
        `;

        try {
            const response = await fetch(`/comment/list/${this.targetType}/${this.targetId}?page=${this.currentPage}`);
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || '加载评论失败');
            this.renderComments(data.comments || []);
            this.renderPagination(data.pagination || {});
            this.updateCommentCount(data.pagination || {});
        } catch (error) {
            container.innerHTML = `<div class="alert alert-danger mb-0">${this.escapeHtml(error.message || '加载评论失败')}</div>`;
        }
    }

    updateCommentCount(pagination) {
        const totalComments = typeof pagination.total_comments === 'number'
            ? pagination.total_comments
            : pagination.total;
        if (typeof totalComments !== 'number') return;
        const countText = String(totalComments);
        const heading = document.getElementById('commentCountValue');
        const meta = document.getElementById('commentCountMeta');
        if (heading) heading.textContent = countText;
        if (meta) meta.textContent = countText;
    }

    renderComments(comments) {
        const container = document.getElementById('commentsList');
        if (!container) return;

        if (!comments.length) {
            container.innerHTML = `
                <div class="text-center text-muted py-4">
                    <i class="bi bi-chat-dots fs-1"></i>
                    <div class="mt-2">还没有评论</div>
                </div>
            `;
            return;
        }

        container.innerHTML = comments.map((comment) => this.renderComment(comment)).join('');
    }

    renderComment(comment) {
        const isOwner = comment.user_id === window.currentUserId;
        const avatar = comment.avatar || '/static/images/default-avatar.png';
        const displayName = comment.nickname || comment.username;

        return `
            <div class="comment-item mb-4" data-comment-id="${comment.id}">
                <div class="d-flex gap-3">
                    <img src="${avatar}" alt="${displayName}" class="rounded-circle" style="width: 46px; height: 46px; object-fit: cover;">
                    <div class="flex-grow-1">
                        <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
                            <div>
                                <div class="fw-semibold">${displayName}</div>
                                <div class="small text-muted">${formatCommentTime(comment.created_at)}</div>
                            </div>
                            <div class="d-flex flex-wrap gap-1">
                                <button class="btn btn-sm btn-link text-decoration-none px-1 ${comment.liked_by_user ? 'text-danger' : 'text-muted'}" data-comment-action="like" data-comment-id="${comment.id}">
                                    <i class="bi bi-heart${comment.liked_by_user ? '-fill' : ''}"></i>
                                    <span class="like-count">${comment.like_count || 0}</span>
                                </button>
                                <button class="btn btn-sm btn-link text-decoration-none px-1 text-muted" data-comment-action="reply" data-comment-id="${comment.id}" data-username="${this.escapeHtml(displayName)}">回复</button>
                                ${isOwner ? `<button class="btn btn-sm btn-link text-decoration-none px-1 text-muted" data-comment-action="edit" data-comment-id="${comment.id}" data-content="${this.escapeAttribute(comment.content)}">编辑</button>` : ''}
                                ${isOwner ? `<button class="btn btn-sm btn-link text-decoration-none px-1 text-danger" data-comment-action="delete" data-comment-id="${comment.id}">删除</button>` : ''}
                            </div>
                        </div>
                        <div class="comment-content">${this.escapeHtml(comment.content)}</div>
                        ${(comment.replies || []).length ? `<div class="mt-3 ms-3">${comment.replies.map((reply) => this.renderReply(reply)).join('')}</div>` : ''}
                    </div>
                </div>
            </div>
        `;
    }

    renderReply(reply) {
        const isOwner = reply.user_id === window.currentUserId;
        const avatar = reply.avatar || '/static/images/default-avatar.png';
        const displayName = reply.nickname || reply.username;
        return `
            <div class="reply-item d-flex gap-2 mb-3" data-comment-id="${reply.id}">
                <img src="${avatar}" alt="${displayName}" class="rounded-circle" style="width: 32px; height: 32px; object-fit: cover;">
                <div class="flex-grow-1">
                    <div class="d-flex justify-content-between align-items-start gap-2">
                        <div>
                            <div class="fw-semibold small">${displayName}</div>
                            <div class="small text-muted">${formatCommentTime(reply.created_at)}</div>
                        </div>
                        <div class="d-flex gap-1">
                            <button class="btn btn-sm btn-link text-decoration-none px-1 ${reply.liked_by_user ? 'text-danger' : 'text-muted'}" data-comment-action="like" data-comment-id="${reply.id}">
                                <i class="bi bi-heart${reply.liked_by_user ? '-fill' : ''}"></i>
                                <span class="like-count">${reply.like_count || 0}</span>
                            </button>
                            ${isOwner ? `<button class="btn btn-sm btn-link text-decoration-none px-1 text-danger" data-comment-action="delete" data-comment-id="${reply.id}">删除</button>` : ''}
                        </div>
                    </div>
                    <div class="small">${this.escapeHtml(reply.content)}</div>
                </div>
            </div>
        `;
    }

    renderPagination(pagination) {
        const container = document.getElementById('commentsPagination');
        if (!container) return;
        if (!pagination.has_more) {
            container.innerHTML = '';
            return;
        }
        container.innerHTML = `
            <div class="text-center mt-3">
                <button class="btn btn-outline-primary btn-sm" data-comment-action="load-more">加载更多</button>
            </div>
        `;
    }

    async submitComment() {
        if (!this.isAuthenticated) {
            window.location.href = window.communityLoginUrl || '/login';
            return;
        }

        const textarea = document.getElementById('commentContent');
        const content = (textarea?.value || '').trim();
        const parentId = document.getElementById('parentIdInput')?.value || '';
        if (!content) {
            alert('请输入评论内容');
            return;
        }

        const submitBtn = document.getElementById('submitComment');
        const originalText = submitBtn.textContent;
        submitBtn.disabled = true;
        submitBtn.textContent = '发送中...';

        const formData = new FormData();
        formData.append('target_type', this.targetType);
        formData.append('target_id', this.targetId);
        formData.append('content', content);
        if (parentId) formData.append('parent_id', parentId);

        try {
            const response = await fetch('/comment/add', { method: 'POST', body: formData });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || '评论失败');
            textarea.value = '';
            this.clearReplyBox();
            this.currentPage = 1;
            await this.loadComments();
        } catch (error) {
            alert(error.message || '评论失败');
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = originalText;
        }
    }

    showReplyBox(commentId, username) {
        if (!this.isAuthenticated) {
            window.location.href = window.communityLoginUrl || '/login';
            return;
        }

        this.clearReplyBox();
        const form = document.getElementById('commentForm');
        if (!form) return;

        const box = document.createElement('div');
        box.id = 'replyBox';
        box.className = 'alert alert-info d-flex justify-content-between align-items-center py-2 px-3 mb-3';
        box.innerHTML = `
            <span>回复 @${this.escapeHtml(username)}</span>
            <button type="button" class="btn btn-sm btn-link p-0 text-decoration-none" data-comment-action="cancel-reply">取消</button>
        `;
        form.prepend(box);

        let input = document.getElementById('parentIdInput');
        if (!input) {
            input = document.createElement('input');
            input.type = 'hidden';
            input.id = 'parentIdInput';
            form.appendChild(input);
        }
        input.value = commentId;
        document.getElementById('commentContent')?.focus();
    }

    clearReplyBox() {
        document.getElementById('replyBox')?.remove();
        const input = document.getElementById('parentIdInput');
        if (input) input.value = '';
    }

    showEditBox(commentId, content) {
        if (!this.isAuthenticated) {
            window.location.href = window.communityLoginUrl || '/login';
            return;
        }

        const nextContent = window.prompt('编辑评论', content);
        if (!nextContent || nextContent.trim() === content) return;
        this.editComment(commentId, nextContent.trim());
    }

    async editComment(commentId, content) {
        const formData = new FormData();
        formData.append('content', content);
        try {
            const response = await fetch(`/comment/${commentId}/edit`, { method: 'POST', body: formData });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || '编辑失败');
            await this.loadComments();
        } catch (error) {
            alert(error.message || '编辑失败');
        }
    }

    async deleteComment(commentId) {
        if (!this.isAuthenticated) {
            window.location.href = window.communityLoginUrl || '/login';
            return;
        }

        if (!window.confirm('确认删除这条评论吗？')) return;
        try {
            const response = await fetch(`/comment/${commentId}/delete`, { method: 'POST' });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || '删除失败');
            await this.loadComments();
        } catch (error) {
            alert(error.message || '删除失败');
        }
    }

    async likeComment(commentId, button) {
        if (!this.isAuthenticated) {
            window.location.href = window.communityLoginUrl || '/login';
            return;
        }

        try {
            const response = await fetch(`/comment/${commentId}/like`, { method: 'POST' });
            const data = await response.json();
            if (!response.ok || !data.success) throw new Error(data.message || '操作失败');
            const icon = button.querySelector('i');
            const count = button.querySelector('.like-count');
            button.classList.toggle('text-danger', !!data.liked);
            button.classList.toggle('text-muted', !data.liked);
            icon.className = `bi bi-heart${data.liked ? '-fill' : ''}`;
            count.textContent = data.like_count;
        } catch (error) {
            alert(error.message || '操作失败');
        }
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text == null ? '' : String(text);
        return div.innerHTML;
    }

    escapeAttribute(text) {
        return this.escapeHtml(text).replace(/"/g, '&quot;');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const commentTarget = document.querySelector('[data-comment-target-id]');
    const targetId = commentTarget?.dataset.commentTargetId || commentTarget?.dataset.noteId;
    const targetType = commentTarget?.dataset.commentTargetType || (targetId ? 'note' : '');
    if (targetId && targetType) {
        window.commentSystem = new CommentSystem(targetType, targetId);
    }
});
