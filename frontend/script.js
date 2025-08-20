// 全局状态管理
class AppState {
    constructor() {
        this.uploadedFileId = null;
        this.currentAudioUrl = null;
        this.isProcessing = false;
    }
    
    setUploadedFile(fileId) {
        this.uploadedFileId = fileId;
        this.updateSynthesizeButton();
    }
    
    setProcessing(processing) {
        this.isProcessing = processing;
        this.updateSynthesizeButton();
    }
    
    updateSynthesizeButton() {
        const btn = document.getElementById('synthesizeBtn');
        const text = document.getElementById('inputText').value.trim();
        const canSynthesize = this.uploadedFileId && text && !this.isProcessing;
        
        btn.disabled = !canSynthesize;
    }
}

// 消息提示工具
class ToastManager {
    static show(message, type = 'info') {
        const toast = document.getElementById('toast');
        toast.textContent = message;
        toast.className = `toast show ${type}`;
        
        setTimeout(() => {
            toast.classList.remove('show');
        }, 3000);
    }
    
    static success(message) {
        this.show(message, 'success');
    }
    
    static error(message) {
        this.show(message, 'error');
    }
    
    static warning(message) {
        this.show(message, 'warning');
    }
}

// 加载遮罩管理
class LoadingManager {
    static show() {
        document.getElementById('loadingOverlay').style.display = 'flex';
    }
    
    static hide() {
        document.getElementById('loadingOverlay').style.display = 'none';
    }
}

// 文件上传管理
class FileUploadManager {
    constructor(appState) {
        this.appState = appState;
        this.initEventListeners();
    }
    
    initEventListeners() {
        const uploadArea = document.getElementById('uploadArea');
        const audioFile = document.getElementById('audioFile');
        
        // 点击上传
        uploadArea.addEventListener('click', () => {
            audioFile.click();
        });
        
        // 文件选择
        audioFile.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.handleFileUpload(e.target.files[0]);
            }
        });
        
        // 拖拽上传
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });
        
        uploadArea.addEventListener('dragleave', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
        });
        
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                const file = files[0];
                if (file.type.startsWith('audio/')) {
                    this.handleFileUpload(file);
                } else {
                    ToastManager.error('请上传音频文件');
                }
            }
        });
    }
    
    async handleFileUpload(file) {
        try {
            LoadingManager.show();
            
            const formData = new FormData();
            formData.append('file', file);
            
            const response = await fetch('/api/upload-audio', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.detail || '上传失败');
            }
            
            if (result.success) {
                this.displayAudioInfo(result);
                this.appState.setUploadedFile(result.file_id);
                ToastManager.success('音频上传成功');
            } else {
                throw new Error('上传失败');
            }
            
        } catch (error) {
            console.error('Upload error:', error);
            ToastManager.error(`上传失败: ${error.message}`);
        } finally {
            LoadingManager.hide();
        }
    }
    
    displayAudioInfo(result) {
        const audioInfo = document.getElementById('audioInfo');
        const audioDuration = document.getElementById('audioDuration');
        const audioSampleRate = document.getElementById('audioSampleRate');
        const audioFileSize = document.getElementById('audioFileSize');
        const referenceAudio = document.getElementById('referenceAudio');
        
        // 显示音频信息
        if (result.audio_info) {
            audioDuration.textContent = `${result.audio_info.duration}秒`;
            audioSampleRate.textContent = `${result.audio_info.sample_rate}Hz`;
            audioFileSize.textContent = this.formatFileSize(result.audio_info.file_size);
        }
        
        // 设置音频播放器
        referenceAudio.src = `/outputs/${result.file_id}`;
        
        // 显示音频信息区域
        audioInfo.style.display = 'block';
    }
    
    formatFileSize(bytes) {
        const units = ['B', 'KB', 'MB', 'GB'];
        let size = bytes;
        let unitIndex = 0;
        
        while (size >= 1024 && unitIndex < units.length - 1) {
            size /= 1024;
            unitIndex++;
        }
        
        return `${size.toFixed(1)}${units[unitIndex]}`;
    }
}

// 文本输入管理
class TextInputManager {
    constructor(appState) {
        this.appState = appState;
        this.initEventListeners();
    }
    
    initEventListeners() {
        const inputText = document.getElementById('inputText');
        const charCount = document.getElementById('charCount');
        
        inputText.addEventListener('input', (e) => {
            const length = e.target.value.length;
            charCount.textContent = length;
            
            // 更新按钮状态
            this.appState.updateSynthesizeButton();
            
            // 字数警告
            if (length > 800) {
                charCount.style.color = '#dc3545';
            } else if (length > 600) {
                charCount.style.color = '#ffc107';
            } else {
                charCount.style.color = '#666';
            }
        });
    }
}

// 语音合成管理
class SynthesisManager {
    constructor(appState) {
        this.appState = appState;
        this.initEventListeners();
    }
    
    initEventListeners() {
        const synthesizeBtn = document.getElementById('synthesizeBtn');
        synthesizeBtn.addEventListener('click', () => {
            this.handleSynthesize();
        });
    }
    
    async handleSynthesize() {
        try {
            const text = document.getElementById('inputText').value.trim();
            const language = document.getElementById('languageSelect').value;
            
            if (!text) {
                ToastManager.warning('请输入要合成的文本');
                return;
            }
            
            if (!this.appState.uploadedFileId) {
                ToastManager.warning('请先上传参考音频');
                return;
            }
            
            this.appState.setProcessing(true);
            this.updateButtonState(true);
            LoadingManager.show();
            
            const formData = new FormData();
            formData.append('text', text);
            formData.append('file_id', this.appState.uploadedFileId);
            formData.append('language', language);
            
            const response = await fetch('/api/synthesize', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.detail || '合成失败');
            }
            
            if (result.success) {
                this.displayResult(result);
                ToastManager.success('语音合成成功');
            } else {
                throw new Error('合成失败');
            }
            
        } catch (error) {
            console.error('Synthesis error:', error);
            ToastManager.error(`合成失败: ${error.message}`);
        } finally {
            this.appState.setProcessing(false);
            this.updateButtonState(false);
            LoadingManager.hide();
        }
    }
    
    updateButtonState(processing) {
        const btn = document.getElementById('synthesizeBtn');
        const btnText = btn.querySelector('.btn-text');
        const btnLoading = btn.querySelector('.btn-loading');
        
        if (processing) {
            btnText.style.display = 'none';
            btnLoading.style.display = 'inline';
        } else {
            btnText.style.display = 'inline';
            btnLoading.style.display = 'none';
        }
    }
    
    displayResult(result) {
        const resultSection = document.getElementById('resultSection');
        const resultText = document.getElementById('resultText');
        const resultLanguage = document.getElementById('resultLanguage');
        const resultDuration = document.getElementById('resultDuration');
        const resultAudio = document.getElementById('resultAudio');
        const downloadBtn = document.getElementById('downloadBtn');
        
        // 显示结果信息
        resultText.textContent = result.text;
        resultLanguage.textContent = this.getLanguageName(result.language);
        
        if (result.audio_info && result.audio_info.duration) {
            resultDuration.textContent = result.audio_info.duration;
        } else {
            resultDuration.textContent = '-';
        }
        
        // 设置音频播放器
        resultAudio.src = result.audio_url;
        this.appState.currentAudioUrl = result.audio_url;
        
        // 设置下载按钮
        downloadBtn.onclick = () => {
            this.downloadAudio(result.filename);
        };
        
        // 显示结果区域
        resultSection.style.display = 'block';
        resultSection.scrollIntoView({ behavior: 'smooth' });
        
        // 自动播放（可选）
        setTimeout(() => {
            resultAudio.play().catch(e => {
                console.log('Auto-play prevented:', e);
            });
        }, 500);
    }
    
    getLanguageName(lang) {
        const langMap = {
            'zh': '中文',
            'en': 'English',
            'zh-en': '中英混合'
        };
        return langMap[lang] || lang;
    }
    
    async downloadAudio(filename) {
        try {
            const response = await fetch(`/api/download/${filename}`);
            if (!response.ok) {
                throw new Error('下载失败');
            }
            
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            ToastManager.success('音频下载成功');
            
        } catch (error) {
            console.error('Download error:', error);
            ToastManager.error(`下载失败: ${error.message}`);
        }
    }
}

// 其他功能管理
class UtilityManager {
    constructor(appState) {
        this.appState = appState;
        this.initEventListeners();
    }
    
    initEventListeners() {
        // 帮助按钮
        document.getElementById('helpBtn').addEventListener('click', () => {
            document.getElementById('helpModal').style.display = 'flex';
        });
        
        // 关闭帮助
        document.getElementById('closeHelp').addEventListener('click', () => {
            document.getElementById('helpModal').style.display = 'none';
        });
        
        // 点击模态框背景关闭
        document.getElementById('helpModal').addEventListener('click', (e) => {
            if (e.target === e.currentTarget) {
                document.getElementById('helpModal').style.display = 'none';
            }
        });
        
        // 清空数据
        document.getElementById('clearBtn').addEventListener('click', () => {
            this.clearData();
        });
        
        // 重新播放
        document.getElementById('playAgainBtn').addEventListener('click', () => {
            const resultAudio = document.getElementById('resultAudio');
            resultAudio.currentTime = 0;
            resultAudio.play().catch(e => {
                ToastManager.error('播放失败');
            });
        });
        
        // ESC键关闭模态框
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                document.getElementById('helpModal').style.display = 'none';
            }
        });
    }
    
    clearData() {
        if (confirm('确定要清空所有数据吗？')) {
            // 重置状态
            this.appState.uploadedFileId = null;
            this.appState.currentAudioUrl = null;
            
            // 清空UI
            document.getElementById('inputText').value = '';
            document.getElementById('charCount').textContent = '0';
            document.getElementById('audioInfo').style.display = 'none';
            document.getElementById('resultSection').style.display = 'none';
            document.getElementById('audioFile').value = '';
            document.getElementById('languageSelect').value = 'zh';
            
            // 重置按钮状态
            this.appState.updateSynthesizeButton();
            
            ToastManager.success('数据已清空');
        }
    }
}

// 应用初始化
class App {
    constructor() {
        this.state = new AppState();
        this.fileManager = new FileUploadManager(this.state);
        this.textManager = new TextInputManager(this.state);
        this.synthesisManager = new SynthesisManager(this.state);
        this.utilityManager = new UtilityManager(this.state);
        
        this.init();
    }
    
    init() {
        console.log('Index-TTS Web App initialized');
        
        // 检查服务器状态
        this.checkServerHealth();
        
        // 初始化UI状态
        this.state.updateSynthesizeButton();
    }
    
    async checkServerHealth() {
        try {
            const response = await fetch('/api/health');
            const result = await response.json();
            
            if (result.status === 'healthy') {
                console.log('Server is healthy:', result);
                if (!result.model_loaded) {
                    ToastManager.warning('TTS模型正在加载中，请稍候...');
                }
            }
        } catch (error) {
            console.error('Health check failed:', error);
            ToastManager.error('服务器连接异常，请检查服务是否正常运行');
        }
    }
}

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', () => {
    new App();
});