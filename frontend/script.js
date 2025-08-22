// 全局状态管理
class AppState {
    constructor() {
        this.uploadedFileId = null;
        this.currentAudioUrl = null;
        this.isProcessing = false;
        this.recordedBlob = null;
        this.inputMode = 'upload'; // 'upload' 或 'record'
    }
    
    setUploadedFile(fileId) {
        this.uploadedFileId = fileId;
        this.updateSynthesizeButton();
    }
    
    setRecordedAudio(blob) {
        this.recordedBlob = blob;
        this.updateSynthesizeButton();
    }
    
    setInputMode(mode) {
        this.inputMode = mode;
        this.updateSynthesizeButton();
    }
    
    setProcessing(processing) {
        this.isProcessing = processing;
        this.updateSynthesizeButton();
    }
    
    updateSynthesizeButton() {
        const btn = document.getElementById('synthesizeBtn');
        const text = document.getElementById('inputText').value.trim();
        
        const hasAudio = this.inputMode === 'upload' ? this.uploadedFileId : this.recordedBlob;
        const canSynthesize = hasAudio && text && !this.isProcessing;
        
        btn.disabled = !canSynthesize;
    }
    
    reset() {
        this.uploadedFileId = null;
        this.recordedBlob = null;
        this.currentAudioUrl = null;
        this.updateSynthesizeButton();
    }
}

// 录音管理器
class AudioRecorder {
    constructor(appState) {
        this.appState = appState;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.stream = null;
        this.isRecording = false;
        this.startTime = null;
        this.timerInterval = null;
        this.audioContext = null;
        this.analyser = null;
        this.dataArray = null;
        this.visualizerInterval = null;
        
        this.initEventListeners();
    }
    
    initEventListeners() {
        const recordBtn = document.getElementById('recordBtn');
        const useRecordingBtn = document.getElementById('useRecording');
        const reRecordBtn = document.getElementById('reRecord');
        
        recordBtn.addEventListener('click', () => {
            if (!this.isRecording) {
                this.startRecording();
            } else {
                this.stopRecording();
            }
        });
        
        useRecordingBtn.addEventListener('click', () => {
            this.useCurrentRecording();
        });
        
        reRecordBtn.addEventListener('click', () => {
            this.resetRecording();
        });
    }
    
    async startRecording() {
        try {
            // 请求麦克风权限
            this.stream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true,
                    sampleRate: 44100
                } 
            });
            
            // 初始化音频上下文
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const source = this.audioContext.createMediaStreamSource(this.stream);
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 256;
            source.connect(this.analyser);
            
            this.dataArray = new Uint8Array(this.analyser.frequencyBinCount);
            
            // 初始化MediaRecorder
            this.mediaRecorder = new MediaRecorder(this.stream, {
                mimeType: 'audio/webm;codecs=opus'
            });
            
            this.audioChunks = [];
            
            this.mediaRecorder.ondataavailable = (event) => {
                this.audioChunks.push(event.data);
            };
            
            this.mediaRecorder.onstop = () => {
                const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
                this.showRecordingPreview(audioBlob);
            };
            
            // 开始录音
            this.mediaRecorder.start();
            this.isRecording = true;
            this.startTime = Date.now();
            
            this.updateRecordingUI();
            this.startTimer();
            this.startVisualizer();
            
            ToastManager.success('录音开始...');
            
        } catch (error) {
            console.error('录音失败:', error);
            ToastManager.error('无法访问麦克风，请检查权限设置');
        }
    }
    
    stopRecording() {
        if (this.mediaRecorder && this.isRecording) {
            this.mediaRecorder.stop();
            this.isRecording = false;
            
            // 停止所有辅助功能
            this.stopTimer();
            this.stopVisualizer();
            
            // 清理资源
            if (this.stream) {
                this.stream.getTracks().forEach(track => track.stop());
            }
            if (this.audioContext) {
                this.audioContext.close();
            }
            
            this.updateRecordingUI();
            ToastManager.success('录音完成');
        }
    }
    
    showRecordingPreview(blob) {
        const preview = document.getElementById('recordingPreview');
        const audio = document.getElementById('recordedAudio');
        
        // 创建音频URL
        const audioUrl = URL.createObjectURL(blob);
        audio.src = audioUrl;
        
        // 保存录音数据
        this.currentRecordingBlob = blob;
        
        // 显示预览
        preview.style.display = 'block';
    }
    
    useCurrentRecording() {
        if (this.currentRecordingBlob) {
            this.appState.setRecordedAudio(this.currentRecordingBlob);
            
            // 显示音频信息
            this.displayRecordingInfo();
            
            ToastManager.success('录音已设置为参考音频');
        }
    }
    
    displayRecordingInfo() {
        const audioInfo = document.getElementById('audioInfo');
        const duration = document.getElementById('audioDuration');
        const sampleRate = document.getElementById('audioSampleRate');
        const fileSize = document.getElementById('audioFileSize');
        const referenceAudio = document.getElementById('referenceAudio');
        
        // 显示录音信息
        duration.textContent = '约 5.0s'; // 模拟数据
        sampleRate.textContent = '44100 Hz';
        fileSize.textContent = this.formatFileSize(this.currentRecordingBlob.size);
        
        // 设置参考音频
        referenceAudio.src = URL.createObjectURL(this.currentRecordingBlob);
        
        audioInfo.style.display = 'block';
    }
    
    resetRecording() {
        const preview = document.getElementById('recordingPreview');
        preview.style.display = 'none';
        
        this.currentRecordingBlob = null;
        this.appState.setRecordedAudio(null);
        
        // 重置录音UI
        this.updateRecordingUI();
    }
    
    startTimer() {
        this.timerInterval = setInterval(() => {
            if (this.startTime) {
                const elapsed = Date.now() - this.startTime;
                const seconds = Math.floor(elapsed / 1000);
                const minutes = Math.floor(seconds / 60);
                const remainingSeconds = seconds % 60;
                
                document.getElementById('recordingTimer').textContent = 
                    `${minutes.toString().padStart(2, '0')}:${remainingSeconds.toString().padStart(2, '0')}`;
            }
        }, 100);
    }
    
    stopTimer() {
        if (this.timerInterval) {
            clearInterval(this.timerInterval);
            this.timerInterval = null;
        }
    }
    
    startVisualizer() {
        const visualizer = document.getElementById('audioVisualizer');
        visualizer.style.display = 'block';
        
        // 创建音频条
        visualizer.innerHTML = '';
        for (let i = 0; i < 32; i++) {
            const bar = document.createElement('div');
            bar.className = 'visualizer-bar';
            bar.style.height = '10px';
            visualizer.appendChild(bar);
        }
        
        const bars = visualizer.querySelectorAll('.visualizer-bar');
        
        this.visualizerInterval = setInterval(() => {
            if (this.analyser && this.dataArray) {
                this.analyser.getByteFrequencyData(this.dataArray);
                
                bars.forEach((bar, index) => {
                    const value = this.dataArray[index * 4] || 0;
                    const height = Math.max(5, (value / 255) * 50);
                    bar.style.height = height + 'px';
                });
            }
        }, 50);
    }
    
    stopVisualizer() {
        if (this.visualizerInterval) {
            clearInterval(this.visualizerInterval);
            this.visualizerInterval = null;
        }
        
        document.getElementById('audioVisualizer').style.display = 'none';
    }
    
    updateRecordingUI() {
        const recordBtn = document.getElementById('recordBtn');
        const status = document.getElementById('recordingStatus');
        
        if (this.isRecording) {
            recordBtn.className = 'record-btn stop';
            recordBtn.textContent = '⏹️';
            status.textContent = '录音中...';
            status.className = 'recording-status active';
        } else {
            recordBtn.className = 'record-btn start';
            recordBtn.textContent = '🎤';
            status.textContent = '准备就绪';
            status.className = 'recording-status';
            document.getElementById('recordingTimer').textContent = '00:00';
        }
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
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
        referenceAudio.src = `/uploads/${result.file_id}`;
        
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
            
            // 检查输入模式和对应的音频数据
            if (this.appState.inputMode === 'upload' && !this.appState.uploadedFileId) {
                ToastManager.warning('请先上传参考音频');
                return;
            }
            
            if (this.appState.inputMode === 'record' && !this.appState.recordedBlob) {
                ToastManager.warning('请先录制参考音频');
                return;
            }
            
            this.appState.setProcessing(true);
            this.updateButtonState(true);
            LoadingManager.show();
            
            const formData = new FormData();
            formData.append('text', text);
            formData.append('language', language);
            
            if (this.appState.inputMode === 'upload') {
                formData.append('file_id', this.appState.uploadedFileId);
            } else if (this.appState.inputMode === 'record') {
                // 为录音数据创建临时文件
                const recordingFile = new File([this.appState.recordedBlob], 'recording.webm', { 
                    type: 'audio/webm' 
                });
                const uploadResponse = await this.uploadRecording(recordingFile);
                if (uploadResponse.success) {
                    formData.append('file_id', uploadResponse.file_id);
                } else {
                    throw new Error('录音上传失败');
                }
            }
            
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
    
    async uploadRecording(recordingFile) {
        try {
            const formData = new FormData();
            formData.append('file', recordingFile);
            
            const response = await fetch('/api/upload-audio', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.detail || '录音上传失败');
            }
            
            return result;
        } catch (error) {
            console.error('Recording upload error:', error);
            throw error;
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

// 输入模式切换管理器
class InputToggleManager {
    constructor(appState, audioRecorder) {
        this.appState = appState;
        this.audioRecorder = audioRecorder;
        this.initEventListeners();
    }
    
    initEventListeners() {
        const uploadToggle = document.getElementById('uploadToggle');
        const recordToggle = document.getElementById('recordToggle');
        
        uploadToggle.addEventListener('click', () => {
            this.switchToUpload();
        });
        
        recordToggle.addEventListener('click', () => {
            this.switchToRecord();
        });
    }
    
    switchToUpload() {
        const uploadToggle = document.getElementById('uploadToggle');
        const recordToggle = document.getElementById('recordToggle');
        const uploadArea = document.getElementById('uploadArea');
        const recordingSection = document.getElementById('recordingSection');
        
        // 更新按钮状态
        uploadToggle.classList.add('active');
        recordToggle.classList.remove('active');
        
        // 切换显示区域
        uploadArea.style.display = 'block';
        recordingSection.style.display = 'none';
        
        // 重置录音状态
        this.audioRecorder.resetRecording();
        
        // 更新应用状态
        this.appState.setInputMode('upload');
        
        ToastManager.success('已切换到文件上传模式');
    }
    
    switchToRecord() {
        const uploadToggle = document.getElementById('uploadToggle');
        const recordToggle = document.getElementById('recordToggle');
        const uploadArea = document.getElementById('uploadArea');
        const recordingSection = document.getElementById('recordingSection');
        
        // 更新按钮状态
        uploadToggle.classList.remove('active');
        recordToggle.classList.add('active');
        
        // 切换显示区域
        uploadArea.style.display = 'none';
        recordingSection.style.display = 'block';
        
        // 重置上传状态
        this.appState.setUploadedFile(null);
        document.getElementById('audioInfo').style.display = 'none';
        
        // 更新应用状态
        this.appState.setInputMode('record');
        
        ToastManager.success('已切换到实时录音模式');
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
        this.audioRecorder = new AudioRecorder(this.state);
        this.inputToggleManager = new InputToggleManager(this.state, this.audioRecorder);
        
        this.init();
        this.initMobileOptimizations();
    }
    
    init() {
        console.log('Index-TTS Web App initialized');
        
        // 检查服务器状态
        this.checkServerHealth();
        
        // 初始化UI状态
        this.state.updateSynthesizeButton();
    }
    
    initMobileOptimizations() {
        // 防止iOS Safari双击缩放
        let lastTouchEnd = 0;
        document.addEventListener('touchend', function (event) {
            const now = (new Date()).getTime();
            if (now - lastTouchEnd <= 300) {
                event.preventDefault();
            }
            lastTouchEnd = now;
        }, false);
        
        // 检测移动端设备
        this.isMobile = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
        
        if (this.isMobile) {
            this.optimizeForMobile();
        }
    }
    
    optimizeForMobile() {
        // 添加移动端专用样式类
        document.body.classList.add('mobile-device');
        
        // 优化输入框获焦体验
        const inputText = document.getElementById('inputText');
        inputText.addEventListener('focus', () => {
            setTimeout(() => {
                inputText.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }, 300);
        });
        
        // 优化按钮点击反馈
        const buttons = document.querySelectorAll('.btn');
        buttons.forEach(btn => {
            btn.addEventListener('touchstart', () => {
                btn.style.transform = 'scale(0.95)';
            });
            
            btn.addEventListener('touchend', () => {
                setTimeout(() => {
                    btn.style.transform = '';
                }, 100);
            });
        });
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