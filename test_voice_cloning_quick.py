#!/usr/bin/env python3
"""
快速测试声音克隆工作流程
验证上传->合成->播放的完整流程
"""

import requests
import json
import tempfile
import numpy as np
import soundfile as sf
import os
import time
from datetime import datetime

def create_test_audio():
    """创建测试音频"""
    print("📱 创建测试音频...")
    
    duration = 2.5
    sample_rate = 22050
    t = np.linspace(0, duration, int(duration * sample_rate), False)
    
    # 创建独特的复合音频信号
    current_time = time.time()
    unique_freq = 250 + (current_time % 50) * 3  # 基于时间的独特频率
    
    # 多层复合波形
    audio = (
        0.5 * np.sin(2 * np.pi * unique_freq * t) +           # 基频
        0.3 * np.sin(2 * np.pi * unique_freq * 2 * t) +       # 二次谐波
        0.15 * np.sin(2 * np.pi * unique_freq * 3 * t) +      # 三次谐波
        0.03 * np.random.normal(0, 1, len(t))                 # 轻微噪音
    )
    
    # 添加包络
    envelope = np.exp(-t * 0.2) * (1 + 0.3 * np.sin(2 * np.pi * 2 * t))
    audio = audio * envelope
    
    # 标准化
    audio = audio / np.max(np.abs(audio)) * 0.9
    
    temp_file = tempfile.mktemp(suffix='.wav')
    sf.write(temp_file, audio, sample_rate)
    
    file_size = os.path.getsize(temp_file)
    print(f"   ✅ 测试音频创建完成: {temp_file}")
    print(f"   📊 文件大小: {file_size} bytes")
    print(f"   🎵 基频: {unique_freq:.1f} Hz")
    
    return temp_file, file_size, unique_freq

def test_voice_cloning():
    """测试声音克隆功能"""
    print("🎤 测试声音克隆功能")
    print("=" * 50)
    
    test_audio = None
    try:
        # 步骤1: 创建测试音频
        test_audio, original_size, original_freq = create_test_audio()
        
        # 步骤2: 上传音频
        print("\n📤 步骤2: 上传参考音频...")
        with open(test_audio, 'rb') as f:
            files = {'file': ('test_voice.wav', f, 'audio/wav')}
            upload_response = requests.post('http://127.0.0.1:8890/api/upload-audio', files=files)
        
        upload_data = upload_response.json()
        if not upload_data.get('success'):
            print(f"❌ 上传失败: {upload_data}")
            return False
        
        file_id = upload_data['file_id']
        audio_info = upload_data.get('audio_info', {})
        
        print(f"   ✅ 上传成功")
        print(f"   📁 文件ID: {file_id}")
        print(f"   🎵 分析的F0: {audio_info.get('base_f0', 'N/A')} Hz")
        print(f"   📊 频谱质心: {audio_info.get('spectral_centroid', 'N/A')} Hz")
        print(f"   💡 消息: {upload_data.get('message', 'N/A')}")
        
        # 步骤3: 声音克隆合成
        print("\n🎯 步骤3: 执行声音克隆合成...")
        synthesis_data = {
            'text': f'这是声音克隆测试，时间{datetime.now().strftime("%H:%M:%S")}，应该生成新的语音文件',
            'file_id': file_id,
            'language': 'zh',
            'tts_engine': 'voice_cloning'
        }
        
        print(f"   📝 合成文本: {synthesis_data['text']}")
        
        synthesis_response = requests.post('http://127.0.0.1:8890/api/synthesize', data=synthesis_data)
        synthesis_result = synthesis_response.json()
        
        if not synthesis_result.get('success'):
            print(f"❌ 合成失败: {synthesis_result}")
            return False
        
        print(f"   ✅ 合成成功!")
        print(f"   🎵 音频URL: {synthesis_result.get('audio_url')}")
        print(f"   🔧 使用引擎: {synthesis_result.get('engine_name')}")
        print(f"   💬 质量消息: {synthesis_result.get('quality_message')}")
        
        # 步骤4: 验证生成的文件
        print("\n🔍 步骤4: 验证生成的音频文件...")
        audio_url = synthesis_result.get('audio_url', '')
        generated_file_path = audio_url.replace('/outputs/', 'backend/outputs/')
        
        if os.path.exists(generated_file_path):
            generated_size = os.path.getsize(generated_file_path)
            file_mtime = os.path.getmtime(generated_file_path)
            file_age = time.time() - file_mtime
            
            print(f"   ✅ 生成文件存在: {os.path.basename(generated_file_path)}")
            print(f"   📊 生成文件大小: {generated_size} bytes (原始: {original_size} bytes)")
            print(f"   ⏰ 文件创建时间: {datetime.fromtimestamp(file_mtime).strftime('%H:%M:%S')}")
            print(f"   ⏱️ 文件年龄: {file_age:.1f} 秒")
            
            # 检查是否是新生成的文件
            is_new_file = file_age < 10  # 10秒内创建的
            size_different = abs(generated_size - original_size) > 500  # 大小差异超过500字节
            
            print(f"   {'✅' if is_new_file else '⚠️'} 文件是新创建的: {is_new_file}")
            print(f"   {'✅' if size_different else '⚠️'} 文件大小不同: {size_different}")
            
            if is_new_file and size_different:
                print(f"   🎉 SUCCESS: 这是新生成的声音克隆音频！")
                return True
            else:
                print(f"   ⚠️ WARNING: 可能不是新生成的音频")
                return False
            
        else:
            print(f"   ❌ 生成文件不存在: {generated_file_path}")
            return False
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # 清理测试文件
        if test_audio and os.path.exists(test_audio):
            os.remove(test_audio)

def main():
    print("🔬 快速声音克隆测试")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    # 检查服务状态
    try:
        health_response = requests.get('http://127.0.0.1:8890/api/health')
        health_data = health_response.json()
        print("🏥 服务健康状态:")
        print(f"   状态: {health_data.get('status')}")
        print(f"   版本: {health_data.get('version')}")
        print(f"   声音克隆: {health_data.get('voice_cloning')}")
        print(f"   引擎: {health_data.get('engines')}")
        
        if not health_data.get('voice_cloning'):
            print("❌ 错误: 服务不支持声音克隆！")
            return
            
    except Exception as e:
        print(f"❌ 无法连接到服务: {e}")
        print("💡 请确保声音克隆服务正在运行")
        return
    
    # 执行测试
    success = test_voice_cloning()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 测试结论: 声音克隆功能正常工作！")
        print("💡 现在播放的应该是新生成的合成语音，不是上传的原音频")
        print("🌐 访问 http://localhost:8890 测试完整功能")
    else:
        print("❌ 测试结论: 声音克隆功能可能有问题")
        print("🔧 建议检查后端日志或配置")

if __name__ == "__main__":
    main()