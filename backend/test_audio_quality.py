#!/usr/bin/env python3
import numpy as np
import soundfile as sf
from tts_service import TTSService

def test_audio_quality():
    """测试新的音频生成质量"""
    print("🎵 测试新的音频合成质量...")
    
    tts = TTSService()
    
    # 测试不同长度的文本
    test_cases = [
        "测试短文本",
        "这是一个中等长度的测试文本，用来验证语音合成的效果和质量。",
        "这是一个更长的测试文本，包含了更多的内容来测试语音合成系统在处理较长文本时的表现。我们希望生成的音频能够更加自然，听起来更像真实的人类语音，而不是机械的电子音。"
    ]
    
    for i, text in enumerate(test_cases):
        print(f"\n📝 测试文本 {i+1}: {text[:30]}...")
        
        # 计算时长
        text_length = len(text)
        words_per_second = 4.0
        base_duration = text_length / words_per_second
        duration = max(2.5, min(15.0, base_duration))
        
        print(f"📊 文本长度: {text_length} 字符")
        print(f"⏱️  计算时长: {duration:.1f} 秒")
        
        # 生成音频
        audio = tts._create_speech_like_audio(duration, text_length)
        
        # 保存测试文件
        output_file = f"outputs/test_quality_{i+1}.wav"
        sf.write(output_file, audio, tts.sample_rate)
        print(f"💾 保存到: {output_file}")
        print(f"🎶 音频长度: {len(audio)/tts.sample_rate:.1f} 秒")
    
    print("\n✅ 音频质量测试完成！请检查 outputs/ 目录中的测试文件")

if __name__ == "__main__":
    test_audio_quality()