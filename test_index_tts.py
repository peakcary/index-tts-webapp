#!/usr/bin/env python3
"""
IndexTTS-1.5 模型测试脚本
"""

import sys
import os
sys.path.append('backend')

from backend.tts_service import TTSService
import torch

def test_model_loading():
    """测试模型加载"""
    print("=" * 50)
    print("IndexTTS-1.5 Model Loading Test")
    print("=" * 50)
    
    # 检查系统信息
    print(f"Python version: {sys.version}")
    print(f"PyTorch version: {torch.__version__}")
    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"CUDA device: {torch.cuda.get_device_name(0)}")
    print()
    
    # 初始化TTS服务
    print("Initializing TTS Service...")
    tts_service = TTSService()
    
    # 检查模型是否需要下载
    print("Checking model availability...")
    try:
        # 尝试加载模型
        tts_service.load_model()
        
        if tts_service.model_loaded:
            print("✅ Model loaded successfully!")
            print(f"Device: {tts_service.device}")
            print(f"Model name: {tts_service.model_name}")
        else:
            print("❌ Model loading failed")
            print("Attempting to download model...")
            if tts_service.download_model():
                print("✅ Model downloaded, trying to load again...")
                tts_service.load_model()
            else:
                print("❌ Model download failed")
                
    except Exception as e:
        print(f"❌ Error during model loading: {e}")
    
    return tts_service

def test_synthesis(tts_service):
    """测试语音合成"""
    print("\n" + "=" * 50)
    print("Speech Synthesis Test")
    print("=" * 50)
    
    # 创建测试音频文件（如果不存在）
    test_audio_path = "backend/uploads/test_reference.wav"
    if not os.path.exists(test_audio_path):
        print("Creating test reference audio...")
        # 生成简单的测试音频
        import numpy as np
        import soundfile as sf
        
        # 创建1秒的正弦波作为测试参考音频
        sample_rate = 22050
        duration = 1.0
        frequency = 440  # A4 note
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        audio = 0.3 * np.sin(2 * np.pi * frequency * t)
        
        os.makedirs(os.path.dirname(test_audio_path), exist_ok=True)
        sf.write(test_audio_path, audio, sample_rate)
        print(f"Test audio created: {test_audio_path}")
    
    # 测试文本
    test_text = "你好，这是IndexTTS语音合成测试。"
    
    try:
        print(f"Synthesizing text: {test_text}")
        output_path = tts_service.synthesize_speech(
            text=test_text,
            reference_audio=test_audio_path,
            language="zh",
            output_dir="backend/outputs"
        )
        
        if os.path.exists(output_path):
            print(f"✅ Synthesis successful! Output: {output_path}")
            
            # 获取音频信息
            audio_info = tts_service.get_audio_info(output_path)
            print(f"Audio info: {audio_info}")
        else:
            print("❌ Synthesis failed - output file not found")
            
    except Exception as e:
        print(f"❌ Synthesis error: {e}")

def main():
    """主测试函数"""
    print("Starting IndexTTS-1.5 Configuration Test")
    print("This will test model loading and basic synthesis functionality")
    
    # 测试模型加载
    tts_service = test_model_loading()
    
    # 测试语音合成
    test_synthesis(tts_service)
    
    print("\n" + "=" * 50)
    print("Test completed!")
    print("=" * 50)

if __name__ == "__main__":
    main()