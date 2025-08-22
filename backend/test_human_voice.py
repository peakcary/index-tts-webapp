#!/usr/bin/env python3
import numpy as np
import soundfile as sf
from tts_service import TTSService

def create_test_voice():
    """创建专门测试人声特征的音频"""
    print("🎤 创建人声测试音频...")
    
    tts = TTSService()
    
    # 测试简单的文本，专注于声音质量
    test_text = "你好世界"  # 简单文本
    duration = 3.0  # 3秒
    
    # 生成人声音频
    audio = tts._create_speech_like_audio(duration, len(test_text))
    
    # 保存测试文件
    output_file = "outputs/human_voice_test.wav"
    sf.write(output_file, audio, tts.sample_rate)
    
    print(f"✅ 人声测试音频已保存到: {output_file}")
    print(f"🎶 时长: {len(audio)/tts.sample_rate:.1f} 秒")
    print(f"📊 峰值: {np.max(np.abs(audio)):.3f}")
    print(f"📈 RMS: {np.sqrt(np.mean(audio**2)):.3f}")
    
    # 分析音频特征
    print("\n📋 音频特征分析:")
    
    # 检查动态范围
    dynamic_range = np.max(audio) - np.min(audio)
    print(f"• 动态范围: {dynamic_range:.3f}")
    
    # 检查零穿越率（Zero Crossing Rate）- 衡量音频的"语音感"
    zero_crossings = np.sum(np.diff(np.sign(audio)) != 0)
    zcr = zero_crossings / len(audio)
    print(f"• 零穿越率: {zcr:.4f} (正常人声约0.05-0.15)")
    
    # 检查能量分布
    energy = np.sum(audio ** 2)
    print(f"• 总能量: {energy:.2f}")
    
    if zcr > 0.02 and zcr < 0.20:
        print("✅ 零穿越率正常，像语音")
    else:
        print("⚠️ 零穿越率异常，可能不像语音")

if __name__ == "__main__":
    create_test_voice()