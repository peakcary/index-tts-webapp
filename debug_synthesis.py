#!/usr/bin/env python3
"""
语音合成调试工具
用于测试TTS服务的各个组件
"""

import os
import sys
import requests
import json
from pathlib import Path

def test_server_health():
    """测试服务器健康状态"""
    try:
        response = requests.get('http://localhost:8890/api/health')
        result = response.json()
        print(f"✅ 服务器状态: {result}")
        return True
    except Exception as e:
        print(f"❌ 服务器连接失败: {e}")
        return False

def test_file_upload(file_path):
    """测试文件上传"""
    if not os.path.exists(file_path):
        print(f"❌ 测试文件不存在: {file_path}")
        return None
    
    try:
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post('http://localhost:8890/api/upload-audio', files=files)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 文件上传成功: {result}")
            return result.get('file_id')
        else:
            print(f"❌ 文件上传失败: {response.status_code}, {response.text}")
            return None
    except Exception as e:
        print(f"❌ 文件上传异常: {e}")
        return None

def test_synthesis(file_id, text, language='zh'):
    """测试语音合成"""
    try:
        data = {
            'text': text,
            'file_id': file_id,
            'language': language
        }
        response = requests.post('http://localhost:8890/api/synthesize', data=data)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ 语音合成成功: {result}")
            return result
        else:
            print(f"❌ 语音合成失败: {response.status_code}")
            try:
                error_detail = response.json()
                print(f"   错误详情: {error_detail}")
            except:
                print(f"   响应内容: {response.text}")
            return None
    except Exception as e:
        print(f"❌ 语音合成异常: {e}")
        return None

def create_test_audio():
    """创建测试音频文件"""
    try:
        import numpy as np
        import soundfile as sf
        
        # 创建一个简单的测试音频（1秒，440Hz正弦波）
        duration = 2.0
        sample_rate = 22050
        t = np.linspace(0, duration, int(duration * sample_rate), False)
        audio = 0.3 * np.sin(2 * np.pi * 440 * t)
        
        test_file = 'test_audio.wav'
        sf.write(test_file, audio, sample_rate)
        print(f"✅ 创建测试音频文件: {test_file}")
        return test_file
    except Exception as e:
        print(f"❌ 创建测试音频失败: {e}")
        return None

def main():
    print("🔧 Index-TTS 语音合成调试工具")
    print("=" * 50)
    
    # 1. 测试服务器健康状态
    print("\n1. 测试服务器连接...")
    if not test_server_health():
        print("请先启动服务器: python startup.py")
        return
    
    # 2. 准备测试音频
    print("\n2. 准备测试音频...")
    test_audio_path = None
    
    # 检查是否有现有的音频文件
    audio_extensions = ['.wav', '.mp3', '.flac']
    for ext in audio_extensions:
        for file_path in Path('.').glob(f'*{ext}'):
            if file_path.is_file():
                test_audio_path = str(file_path)
                print(f"✅ 找到测试音频: {test_audio_path}")
                break
        if test_audio_path:
            break
    
    # 如果没有找到，创建一个
    if not test_audio_path:
        test_audio_path = create_test_audio()
    
    if not test_audio_path:
        print("❌ 无法准备测试音频")
        return
    
    # 3. 测试文件上传
    print("\n3. 测试文件上传...")
    file_id = test_file_upload(test_audio_path)
    if not file_id:
        return
    
    # 4. 测试语音合成
    print("\n4. 测试语音合成...")
    test_texts = [
        "你好，这是一个测试。",
        "Hello, this is a test.",
        "语音合成功能测试"
    ]
    
    for i, text in enumerate(test_texts, 1):
        print(f"\n4.{i} 测试文本: '{text}'")
        result = test_synthesis(file_id, text)
        
        if result and result.get('success'):
            audio_url = result.get('audio_url')
            print(f"   🎵 合成音频URL: http://localhost:8890{audio_url}")
        else:
            print(f"   ❌ 合成失败")
    
    # 清理测试文件
    if test_audio_path and test_audio_path.startswith('test_audio'):
        try:
            os.remove(test_audio_path)
            print(f"\n🧹 清理测试文件: {test_audio_path}")
        except:
            pass
    
    print("\n" + "=" * 50)
    print("调试完成！")
    print("如果合成成功，可以在浏览器中打开音频URL收听结果")

if __name__ == "__main__":
    main()