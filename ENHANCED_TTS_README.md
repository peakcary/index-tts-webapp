# 🎵 增强版Index-TTS Web应用

## 🚀 新功能概览

这个增强版TTS应用在原有基础上添加了多项重要改进，显著提升了语音合成质量和用户体验。

### ✨ 主要改进

#### 1. 🎧 多格式音频支持
- ✅ **WebM格式** - 完美支持浏览器录音文件
- ✅ **多种格式** - WAV, MP3, FLAC, OGG, M4A, AAC
- ✅ **自动转换** - 使用pydub智能处理各种格式

#### 2. 🔊 高级音频处理
- ✅ **智能降噪** - 频谱减法降噪算法
- ✅ **语音增强** - 突出语音频段 (80Hz-8000Hz)
- ✅ **动态压缩** - 让声音更紧凑自然
- ✅ **音量标准化** - 统一输出音量

#### 3. 🇨🇳 中文语音优化
- ✅ **声调模拟** - 支持中文四声调变化
- ✅ **共振峰优化** - 中文语音特征共振峰 (730/1090/2440/3200Hz)
- ✅ **音节结构** - 中文音节的快攻击慢衰减特性
- ✅ **韵律控制** - 自然的语调和节奏变化

#### 4. 🎭 声音克隆与情感
- ✅ **参考音频分析** - 提取基频、频谱质心等特征
- ✅ **声音特征匹配** - 根据参考音频调整合成参数
- ✅ **情感风格** - 支持不同的语音风格
- ✅ **自然变化** - 避免机械重复的音频生成

#### 5. 🤖 Coqui-TTS集成
- ✅ **真实TTS模型** - 可选集成开源Coqui TTS引擎
- ✅ **多语言支持** - 支持20+种语言
- ✅ **声音克隆** - 真正的声音克隆技术
- ✅ **高质量合成** - 接近真人语音的效果

## 📦 快速开始

### 方式1: 自动安装 (推荐)

```bash
# 运行安装向导
python setup_enhanced_tts.py
```

### 方式2: 手动安装

```bash
# 1. 安装基础依赖
pip install -r backend/requirements.txt

# 2. 安装FFmpeg (macOS)
brew install ffmpeg

# 3. 安装FFmpeg (Ubuntu/Debian)
sudo apt update && sudo apt install ffmpeg

# 4. 可选: 安装Coqui TTS
pip install TTS

# 5. 启动服务
cd backend
python app_enhanced.py
```

### 🌐 访问应用

浏览器打开: **http://localhost:8890**

## 🎛️ 使用指南

### 基础功能

1. **上传参考音频**
   - 支持多种格式: WAV, MP3, FLAC, WebM, OGG, M4A等
   - 系统自动转换和优化音频质量

2. **输入要合成的文本**
   - 支持中文和英文
   - 建议长度: 20-100字符效果最佳

3. **选择TTS引擎**
   - **Enhanced TTS**: 增强版合成，优化中文效果
   - **Coqui TTS**: 开源TTS模型，支持真实声音克隆

4. **调整语音风格**
   - **Natural**: 自然风格
   - **Expressive**: 表现力丰富

### 高级功能

#### 🎤 录音功能
- 浏览器直接录音，自动处理WebM格式
- 智能音频预处理，去除背景噪音
- 支持录音质量分析和优化建议

#### 🔧 API接口
```bash
# 健康检查
GET /api/health

# 获取可用引擎
GET /api/tts-engines

# 上传音频
POST /api/upload-audio

# 语音合成
POST /api/synthesize
```

## 🧪 测试和验证

### 运行测试脚本
```bash
python test_enhanced_tts.py
```

测试内容包括:
- ✅ 增强版TTS功能测试
- ✅ 多种文本长度测试
- ✅ 中英文语音合成测试
- ✅ Coqui TTS集成测试
- ✅ 音频质量分析

### 查看测试报告
测试完成后会生成 `enhanced_tts_test_report.md` 详细报告。

## 📊 性能对比

| 功能 | 原版 | 增强版 |
|------|------|---------|
| WebM支持 | ❌ | ✅ |
| 降噪处理 | ❌ | ✅ |
| 中文优化 | ❌ | ✅ |
| 声音克隆 | ❌ | ✅ |
| 真实TTS | ❌ | ✅ (可选) |
| 多语言 | 基础 | 20+语言 |

## 🔧 故障排除

### 常见问题

#### 1. WebM文件处理失败
```bash
# 确保安装了pydub和ffmpeg
pip install pydub
brew install ffmpeg  # macOS
```

#### 2. Coqui TTS加载失败
```bash
# 安装Coqui TTS
pip install TTS

# 可能需要更多内存和GPU支持
```

#### 3. 音频质量不佳
- 使用高质量的参考音频 (清晰、无噪音)
- 选择合适的文本长度
- 尝试不同的语音风格

#### 4. 服务启动失败
```bash
# 检查端口占用
lsof -i :8890

# 使用不同端口
python app_enhanced.py --port 8891
```

## 📁 项目结构

```
index-tts-webapp/
├── backend/
│   ├── app_enhanced.py          # 增强版主应用
│   ├── enhanced_tts_service.py  # 增强版TTS服务
│   ├── coqui_tts_integration.py # Coqui TTS集成
│   ├── requirements.txt         # 依赖列表
│   └── outputs/                 # 输出音频文件
├── setup_enhanced_tts.py        # 自动安装脚本
├── test_enhanced_tts.py         # 测试脚本
├── run_enhanced.sh              # Linux/macOS启动脚本
├── run_enhanced.bat             # Windows启动脚本
└── ENHANCED_TTS_README.md       # 本文档
```

## 🛠️ 技术细节

### 音频处理算法
- **频谱减法降噪**: 智能识别和减少背景噪音
- **共振峰建模**: 模拟真实人声的频谱特征
- **动态压缩**: 3.5:1压缩比优化音频动态范围
- **高频滚降**: 4kHz以上自然衰减模拟真人声

### 中文语音优化
- **基频建模**: 140Hz基础频率适合中文男性声音
- **声调生成**: 支持四种基础声调模式
- **音节分割**: 智能识别中文音节边界
- **韵律控制**: Jitter和Shimmer模拟自然语音变化

### Coqui TTS集成
- **XTTS v2模型**: 支持22种语言的声音克隆
- **多说话人**: 内置多个预设说话人
- **实时合成**: 高效的语音生成流程

## 📈 未来改进

- [ ] 添加更多语言的语音优化
- [ ] 实时语音合成流
- [ ] 语音情感分类和合成
- [ ] 批量文本处理
- [ ] 云端部署支持
- [ ] 移动端适配

## 📄 许可证

本项目继承原项目许可证。增强功能基于开源库实现，遵循相应开源协议。

## 🤝 贡献

欢迎提交Issues和Pull Requests来改进这个项目！

---

**🎵 享受更自然的语音合成体验！**