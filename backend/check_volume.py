#!/usr/bin/env python3
import numpy as np
import soundfile as sf
import os

def analyze_audio_volume(file_path):
    """分析音频文件的音量信息"""
    try:
        audio, sr = sf.read(file_path)
        
        # 计算音频统计信息
        max_val = np.max(np.abs(audio))
        rms = np.sqrt(np.mean(audio**2))  # RMS 值
        peak_db = 20 * np.log10(max_val) if max_val > 0 else -100
        rms_db = 20 * np.log10(rms) if rms > 0 else -100
        
        print(f"📁 文件: {os.path.basename(file_path)}")
        print(f"🔊 峰值: {max_val:.3f} ({peak_db:.1f} dB)")
        print(f"📊 RMS: {rms:.3f} ({rms_db:.1f} dB)")
        print(f"⏱️  时长: {len(audio)/sr:.1f}秒")
        print("-" * 40)
        
        return max_val, rms
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        return 0, 0

def main():
    print("🎵 音频音量分析")
    print("=" * 40)
    
    # 检查测试文件
    test_files = [
        "outputs/test_quality_1.wav",
        "outputs/test_quality_2.wav", 
        "outputs/test_quality_3.wav"
    ]
    
    for file_path in test_files:
        if os.path.exists(file_path):
            analyze_audio_volume(file_path)
        else:
            print(f"❌ 文件不存在: {file_path}")
    
    # 推荐的音量范围
    print("📋 音量参考标准:")
    print("• 峰值应该在 0.7-0.95 范围内")
    print("• RMS 应该在 0.1-0.3 范围内")
    print("• 峰值dB应该在 -1 到 -6 之间")
    print("• RMS dB应该在 -10 到 -20 之间")

if __name__ == "__main__":
    main()