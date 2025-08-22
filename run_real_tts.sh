#!/bin/bash
# 真正的高质量TTS服务启动脚本

echo "🎵 启动真正的高质量TTS服务..."
echo ""
echo "🏆 可用的TTS引擎:"
echo "  • Google TTS (gTTS) - 优秀质量，免费"
echo "  • 系统TTS (macOS) - 良好质量，离线可用"
echo "  • Edge TTS - 极佳质量 (可能需要网络)"
echo ""
echo "💡 推荐使用: Google TTS 获得最佳语音质量"
echo "📶 网络环境差时: 使用系统TTS离线合成"
echo ""

cd backend
python app_real_tts.py