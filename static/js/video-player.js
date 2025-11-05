/**
 * 视频播放器配置和解析服务
 * 支持多平台视频在线播放 + B站本地播放器
 */

// Video.js 播放器实例
let currentPlayer = null;

// 视频解析接口配置
const VIDEO_PARSERS = {
    // 备用解析1 - 综合解析
    parser1: {
        name: '综合解析',
        url: 'https://jx.m3u8.tv/jiexi/?url=',
        platforms: ['bilibili', 'iqiyi', 'youku', 'tencent', 'mgtv']
    },
    
    // 备用解析2 - 无名小站
    parser2: {
        name: '无名小站',
        url: 'https://www.wmxz.wang/video.php?url=',
        platforms: ['bilibili', 'youtube', 'iqiyi', 'youku', 'tencent']
    },
    
    // 备用解析3 - BL解析
    parser3: {
        name: 'BL解析',
        url: 'https://jx.bozrc.com:4433/player/?url=',
        platforms: ['bilibili', 'youtube', 'iqiyi', 'youku', 'tencent']
    },
    
    // 备用解析4 - 思古解析
    parser4: {
        name: '思古解析',
        url: 'https://jx.playerjy.com/?url=',
        platforms: ['bilibili', 'iqiyi', 'youku', 'tencent', 'mgtv']
    },
    
    // 备用解析5 - OK解析
    parser5: {
        name: 'OK解析',
        url: 'https://okjx.cc/?url=',
        platforms: ['bilibili', 'iqiyi', 'youku', 'tencent']
    }
};

/**
 * 获取B站视频嵌入播放器URL
 * @param {string} url - 视频URL
 * @returns {string} 播放器URL
 */
function getBilibiliEmbedUrl(url) {
    // 提取BV号
    const bvMatch = url.match(/BV[\w]+/);
    if (bvMatch) {
        const bvid = bvMatch[0];
        return `https://player.bilibili.com/player.html?bvid=${bvid}&page=1&high_quality=1&danmaku=0`;
    }
    
    // 提取av号
    const avMatch = url.match(/av(\d+)/);
    if (avMatch) {
        const aid = avMatch[1];
        return `https://player.bilibili.com/player.html?aid=${aid}&page=1&high_quality=1&danmaku=0`;
    }
    
    return null;
}

/**
 * 获取YouTube视频嵌入播放器URL
 * @param {string} url - 视频URL
 * @returns {string} 播放器URL
 */
function getYouTubeEmbedUrl(url) {
    let videoId = '';
    
    // 匹配 youtube.com/watch?v=xxx
    const match1 = url.match(/[?&]v=([^&]+)/);
    if (match1) {
        videoId = match1[1];
    }
    
    // 匹配 youtu.be/xxx
    const match2 = url.match(/youtu\.be\/([^?]+)/);
    if (match2) {
        videoId = match2[1];
    }
    
    if (videoId) {
        return `https://www.youtube.com/embed/${videoId}?autoplay=0&rel=0`;
    }
    
    return null;
}

/**
 * 获取抖音视频嵌入URL(使用解析接口)
 * @param {string} url - 视频URL
 * @returns {string} 播放器URL
 */
function getDouyinEmbedUrl(url) {
    // 抖音需要使用第三方解析
    return VIDEO_PARSERS.parser1.url + encodeURIComponent(url);
}

/**
 * 检测视频平台
 * @param {string} url - 视频URL
 * @returns {string} 平台名称
 */
function detectPlatform(url) {
    if (url.includes('bilibili.com') || url.includes('b23.tv')) {
        return 'bilibili';
    } else if (url.includes('youtube.com') || url.includes('youtu.be')) {
        return 'youtube';
    } else if (url.includes('douyin.com')) {
        return 'douyin';
    } else if (url.includes('iqiyi.com')) {
        return 'iqiyi';
    } else if (url.includes('youku.com')) {
        return 'youku';
    } else if (url.includes('v.qq.com')) {
        return 'tencent';
    } else if (url.includes('mgtv.com')) {
        return 'mgtv';
    }
    return 'unknown';
}

/**
 * 获取默认播放器URL
 * @param {string} url - 视频URL
 * @param {string} platform - 平台名称(可选)
 * @returns {string} 播放器URL
 */
function getDefaultPlayerUrl(url, platform = null) {
    // 自动检测平台
    if (!platform) {
        platform = detectPlatform(url);
    }
    
    platform = platform.toLowerCase();
    
    // 根据平台返回对应的播放器
    switch (platform) {
        case 'bilibili':
        case 'b站':
            const biliUrl = getBilibiliEmbedUrl(url);
            return biliUrl || (VIDEO_PARSERS.parser1.url + encodeURIComponent(url));
            
        case 'youtube':
            const ytUrl = getYouTubeEmbedUrl(url);
            return ytUrl || (VIDEO_PARSERS.parser1.url + encodeURIComponent(url));
            
        case 'douyin':
        case '抖音':
            return getDouyinEmbedUrl(url);
            
        default:
            // 其他平台使用通用解析
            return VIDEO_PARSERS.parser1.url + encodeURIComponent(url);
    }
}

/**
 * 获取解析线路播放器URL
 * @param {string} url - 视频URL
 * @param {string} parserKey - 解析器key (parser1, parser2, etc.)
 * @returns {string} 播放器URL
 */
function getParserUrl(url, parserKey) {
    const parser = VIDEO_PARSERS[parserKey];
    if (!parser) {
        console.error('未找到解析器:', parserKey);
        return getDefaultPlayerUrl(url);
    }
    return parser.url + encodeURIComponent(url);
}

/**
 * 创建Video.js本地播放器
 * @param {string} videoUrl - 视频真实播放地址
 * @param {HTMLElement} container - 容器元素
 */
function createLocalPlayer(videoUrl, container) {
    // 销毁旧播放器
    if (currentPlayer) {
        currentPlayer.dispose();
        currentPlayer = null;
    }
    
    // 创建video元素
    container.innerHTML = `
        <video id="local-video-player" 
               class="video-js vjs-default-skin vjs-big-play-centered"
               controls 
               preload="auto"
               style="width: 100%; height: 100%;">
            <source src="${videoUrl}" type="video/mp4">
            您的浏览器不支持 HTML5 video 标签。
        </video>
    `;
    
    // 初始化Video.js播放器
    try {
        currentPlayer = videojs('local-video-player', {
            fluid: true,  // 自适应容器
            playbackRates: [0.5, 0.75, 1, 1.25, 1.5, 2],  // 播放速度选项
            controlBar: {
                volumePanel: {
                    inline: false
                }
            },
            language: 'zh-CN',
            languages: {
                'zh-CN': {
                    'Play': '播放',
                    'Pause': '暂停',
                    'Current Time': '当前时间',
                    'Duration': '时长',
                    'Remaining Time': '剩余时间',
                    'Fullscreen': '全屏',
                    'Non-Fullscreen': '退出全屏',
                    'Mute': '静音',
                    'Unmute': '取消静音',
                    'Playback Rate': '播放速度',
                    'Subtitles': '字幕',
                    'subtitles off': '关闭字幕',
                    'Captions': '内嵌字幕',
                    'captions off': '关闭内嵌字幕',
                    'Chapters': '节目段落',
                    'Close Modal Dialog': '关闭弹窗',
                    'Descriptions': '描述',
                    'descriptions off': '关闭描述',
                    'Audio Track': '音轨',
                    'Quality': '画质'
                }
            }
        });
        
        // 播放器就绪
        currentPlayer.ready(function() {
            // 监听播放事件,记录进度
            this.on('timeupdate', function() {
                const currentTime = this.currentTime();
                const duration = this.duration();
                if (duration > 0) {
                    saveProgress(currentTime, duration);
                }
            });
            
            // 监听播放完成
            this.on('ended', function() {
                markCompleted();
            });
        });
        
        return currentPlayer;
        
    } catch (error) {
        console.error('创建Video.js播放器失败:', error);
        showError(container, '播放器初始化失败: ' + error.message);
        return null;
    }
}

/**
 * 保存播放进度(节流函数)
 */
let saveProgressTimer = null;
function saveProgress(currentTime, duration) {
    // 使用节流,每5秒保存一次
    if (saveProgressTimer) {
        clearTimeout(saveProgressTimer);
    }
    
    saveProgressTimer = setTimeout(() => {
        const videoId = getVideoIdFromUrl();
        if (!videoId) return;
        
        fetch(`/video/${videoId}/progress`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                current_position: Math.floor(currentTime),
                total_duration: Math.floor(duration)
            })
        }).then(response => {
            if (!response.ok) {
                console.error('保存播放进度失败');
            }
        }).catch(error => {
            console.error('保存播放进度出错:', error);
        });
    }, 5000);
}

/**
 * 标记视频为已完成
 */
function markCompleted() {
    const videoId = getVideoIdFromUrl();
    if (!videoId) return;
    
    fetch(`/video/${videoId}/complete`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    }).then(response => {
        if (response.ok) {
            // Video marked as completed
        }
    }).catch(error => {
        console.error('标记完成失败:', error);
    });
}

/**
 * 从URL获取视频ID
 */
function getVideoIdFromUrl() {
    const pathParts = window.location.pathname.split('/');
    const videoIndex = pathParts.indexOf('video');
    if (videoIndex >= 0 && pathParts.length > videoIndex + 1) {
        return parseInt(pathParts[videoIndex + 1]);
    }
    return null;
}

/**
 * 创建视频播放器iframe
 * @param {string} playerUrl - 播放器URL
 * @param {HTMLElement} container - 容器元素
 */
function createVideoPlayer(playerUrl, container) {
    const iframe = document.createElement('iframe');
    iframe.src = playerUrl;
    iframe.frameBorder = '0';
    iframe.allowFullscreen = true;
    iframe.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    iframe.referrerPolicy = 'no-referrer';
    iframe.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-presentation allow-forms');
    iframe.style.width = '100%';
    iframe.style.height = '100%';
    
    container.innerHTML = '';
    container.appendChild(iframe);
}

/**
 * 显示加载中状态
 * @param {HTMLElement} container - 容器元素
 */
function showLoading(container) {
    container.innerHTML = `
        <div class="d-flex align-items-center justify-content-center bg-dark text-white h-100">
            <div class="text-center">
                <div class="spinner-border text-light mb-3" role="status">
                    <span class="visually-hidden">加载中...</span>
                </div>
                <p class="mb-0">正在加载视频播放器...</p>
                <small class="text-muted">如果长时间无法加载,请尝试切换解析线路</small>
            </div>
        </div>
    `;
}

/**
 * 显示错误信息
 * @param {HTMLElement} container - 容器元素
 * @param {string} message - 错误信息
 */
function showError(container, message) {
    container.innerHTML = `
        <div class="d-flex align-items-center justify-content-center bg-danger text-white h-100">
            <div class="text-center">
                <i class="bi bi-exclamation-triangle-fill" style="font-size: 3rem;"></i>
                <p class="mt-3 mb-0">${message}</p>
                <small>请尝试切换其他解析线路</small>
            </div>
        </div>
    `;
}

// 导出函数供外部使用
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        VIDEO_PARSERS,
        getBilibiliEmbedUrl,
        getYouTubeEmbedUrl,
        getDouyinEmbedUrl,
        detectPlatform,
        getDefaultPlayerUrl,
        getParserUrl,
        createVideoPlayer,
        showLoading,
        showError
    };
}
