// 智能学习伙伴系统 - 主JavaScript文件

$(document).ready(function() {
    // 初始化工具提示
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // 自动隐藏提示消息
    setTimeout(function() {
        $('.alert').fadeOut('slow');
    }, 5000);
    
    // 确认删除对话框
    $('.delete-confirm').click(function(e) {
        if (!confirm('确定要删除吗?此操作不可撤销!')) {
            e.preventDefault();
        }
    });
    
    // AJAX删除功能
    $('.ajax-delete').click(function(e) {
        e.preventDefault();
        var url = $(this).data('url');
        var element = $(this).closest('.deletable-item');
        
        if (confirm('确定要删除吗?')) {
            $.ajax({
                url: url,
                method: 'POST',
                success: function(response) {
                    if (response.success) {
                        element.fadeOut('slow', function() {
                            $(this).remove();
                        });
                        showNotification('success', response.message || '删除成功');
                    } else {
                        showNotification('danger', response.message || '删除失败');
                    }
                },
                error: function() {
                    showNotification('danger', '操作失败,请稍后重试');
                }
            });
        }
    });
    
    // 收藏功能
    $('.favorite-toggle').click(function(e) {
        e.preventDefault();
        var btn = $(this);
        var url = btn.data('url');
        var icon = btn.find('i');
        
        $.ajax({
            url: url,
            method: 'POST',
            success: function(response) {
                if (response.success) {
                    if (response.favorited) {
                        icon.removeClass('bi-heart').addClass('bi-heart-fill');
                        btn.addClass('text-danger');
                        showNotification('success', '已收藏');
                    } else {
                        icon.removeClass('bi-heart-fill').addClass('bi-heart');
                        btn.removeClass('text-danger');
                        showNotification('info', '已取消收藏');
                    }
                }
            },
            error: function() {
                showNotification('danger', '操作失败');
            }
        });
    });
    
    // 点赞功能
    $('.like-btn').click(function(e) {
        e.preventDefault();
        var btn = $(this);
        var url = btn.data('url');
        var countSpan = btn.find('.like-count');
        
        $.ajax({
            url: url,
            method: 'POST',
            success: function(response) {
                if (response.success) {
                    var count = parseInt(countSpan.text()) || 0;
                    countSpan.text(count + 1);
                    btn.addClass('text-primary').prop('disabled', true);
                    showNotification('success', '点赞成功');
                }
            },
            error: function() {
                showNotification('danger', '操作失败');
            }
        });
    });
    
    // 学习时长记录
    var studyStartTime = null;
    var currentVideoId = null;
    
    $('.start-study').click(function() {
        studyStartTime = new Date();
        currentVideoId = $(this).data('video-id');
        $(this).prop('disabled', true);
        $('.stop-study').prop('disabled', false);
        showNotification('info', '开始记录学习时间');
    });
    
    $('.stop-study').click(function() {
        if (studyStartTime && currentVideoId) {
            var duration = Math.floor((new Date() - studyStartTime) / 1000 / 60); // 分钟
            
            $.ajax({
                url: `/video/${currentVideoId}/record`,
                method: 'POST',
                contentType: 'application/json',
                data: JSON.stringify({
                    duration: duration,
                    progress: 100
                }),
                success: function(response) {
                    if (response.success) {
                        showNotification('success', `已记录学习时长: ${duration}分钟`);
                        studyStartTime = null;
                        currentVideoId = null;
                        $('.start-study').prop('disabled', false);
                        $('.stop-study').prop('disabled', true);
                    }
                }
            });
        }
    });
    
    // 搜索功能增强
    var searchTimeout;
    $('.search-input').on('keyup', function() {
        clearTimeout(searchTimeout);
        var query = $(this).val();
        var form = $(this).closest('form');
        
        searchTimeout = setTimeout(function() {
            if (query.length > 2) {
                form.submit();
            }
        }, 500);
    });
    
    // 文件上传预览
    $('.file-input').change(function(e) {
        var file = e.target.files[0];
        if (file) {
            var reader = new FileReader();
            reader.onload = function(e) {
                $('.preview-image').attr('src', e.target.result).show();
            };
            reader.readAsDataURL(file);
        }
    });
    
    // Markdown编辑器增强
    if ($('.markdown-editor').length) {
        $('.markdown-editor').on('keydown', function(e) {
            // Tab键插入空格
            if (e.key === 'Tab') {
                e.preventDefault();
                var start = this.selectionStart;
                var end = this.selectionEnd;
                var value = $(this).val();
                $(this).val(value.substring(0, start) + '    ' + value.substring(end));
                this.selectionStart = this.selectionEnd = start + 4;
            }
        });
    }
    
    // 表单验证增强
    $('form').submit(function() {
        var submitBtn = $(this).find('button[type="submit"]');
        submitBtn.prop('disabled', true);
        submitBtn.html('<i class="spinner-border spinner-border-sm"></i> 处理中...');
        
        // 5秒后自动恢复按钮
        setTimeout(function() {
            submitBtn.prop('disabled', false);
            submitBtn.html(submitBtn.data('original-text') || '提交');
        }, 5000);
    });
});

// 显示通知消息
function showNotification(type, message) {
    var alertClass = 'alert-' + type;
    var html = `
        <div class="alert ${alertClass} alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-3" 
             style="z-index: 9999; min-width: 300px;" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    $('body').append(html);
    
    setTimeout(function() {
        $('.alert').fadeOut('slow', function() {
            $(this).remove();
        });
    }, 3000);
}

// 格式化时间
function formatDuration(seconds) {
    var hours = Math.floor(seconds / 3600);
    var minutes = Math.floor((seconds % 3600) / 60);
    var secs = seconds % 60;
    
    if (hours > 0) {
        return `${hours}:${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
    }
    return `${minutes}:${String(secs).padStart(2, '0')}`;
}

// 格式化日期
function formatDate(dateString) {
    var date = new Date(dateString);
    return date.toLocaleDateString('zh-CN') + ' ' + date.toLocaleTimeString('zh-CN');
}

// 复制到剪贴板
function copyToClipboard(text) {
    var textarea = document.createElement('textarea');
    textarea.value = text;
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand('copy');
    document.body.removeChild(textarea);
    showNotification('success', '已复制到剪贴板');
}

// 加载更多数据(无限滚动)
var loadingMore = false;
$(window).scroll(function() {
    if ($(window).scrollTop() + $(window).height() > $(document).height() - 100) {
        if (!loadingMore && $('.load-more-btn').length) {
            loadingMore = true;
            $('.load-more-btn').click();
            setTimeout(function() {
                loadingMore = false;
            }, 1000);
        }
    }
});

// 图片懒加载
if ('IntersectionObserver' in window) {
    var imageObserver = new IntersectionObserver(function(entries, observer) {
        entries.forEach(function(entry) {
            if (entry.isIntersecting) {
                var image = entry.target;
                image.src = image.dataset.src;
                image.classList.remove('lazy');
                imageObserver.unobserve(image);
            }
        });
    });
    
    document.querySelectorAll('img.lazy').forEach(function(img) {
        imageObserver.observe(img);
    });
}

// 返回顶部按钮
$(window).scroll(function() {
    if ($(this).scrollTop() > 200) {
        $('#backToTop').fadeIn();
    } else {
        $('#backToTop').fadeOut();
    }
});

$('#backToTop').click(function() {
    $('html, body').animate({scrollTop: 0}, 'slow');
    return false;
});
