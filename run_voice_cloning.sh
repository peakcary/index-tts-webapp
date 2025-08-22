#!/bin/bash
# 声音克隆TTS服务启动脚本

echo "🎤 启动声音克隆TTS服务..."
echo ""
echo "🎯 正确的使用流程:"
echo "  1. 📤 上传参考音频文件 (3-10秒清晰录音)"
echo "  2. ✏️  输入要合成的文本"
echo "  3. 🎵 系统生成模仿参考音频声音的语音"
echo ""
echo "💡 支持的功能:"
echo "  • 🎤 声音克隆 - 模仿上传音频的声音特征"
echo "  • 🌍 多语言支持 - 中文、英文等"
echo "  • 🔄 智能回退 - 确保总能生成语音"
echo "  • 📊 音频分析 - 评估参考音频质量"
echo ""
echo "⚠️  重要说明:"
echo "  现在上传音频文件是用来克隆声音的！"
echo "  不是简单的TTS，而是真正的声音克隆功能"
echo ""

cd backend
python app_voice_cloning.py