#!/usr/bin/env python3
"""
诊断TTS服务问题
确认是否在使用正确的后端服务
"""

import requests
import json
import os
import tempfile

def check_service_version():
    """检查当前运行的服务版本"""
    try:
        response = requests.get('http://localhost:8890/api/health')
        data = response.json()
        print("🔍 当前服务状态:")
        print(json.dumps(data, indent=2, ensure_ascii=False))
        
        # 检查是否是新版本
        if "version" in data:
            print(f"✅ 服务版本: {data['version']}")
            if "Voice Cloning" in data.get('version', ''):
                print("✅ 正在使用声音克隆版本")
                return True
            else:
                print("⚠️ 不是声音克隆版本")
                return False
        else:
            print("❌ 这是旧版本服务 - 存在你说的问题！")
            return False
            
    except Exception as e:
        print(f"❌ 无法连接到服务: {e}")
        return False

def test_synthesis_logic():
    """测试合成逻辑是否正确"""
    try:
        print("\n🧪 测试合成逻辑...")
        
        # 创建测试音频文件
        print("1. 创建测试音频文件...")
        test_audio = create_test_audio()
        
        # 上传测试音频
        print("2. 上传测试音频...")
        with open(test_audio, 'rb') as f:
            files = {'file': ('test.wav', f, 'audio/wav')}
            upload_response = requests.post('http://localhost:8890/api/upload-audio', files=files)
        
        upload_data = upload_response.json()
        if not upload_data.get('success'):
            print("❌ 上传失败")
            return False
        
        file_id = upload_data['file_id']
        print(f"   ✅ 上传成功: {file_id}")
        
        # 执行合成
        print("3. 执行语音合成...")
        synthesis_data = {
            'text': '这是测试文本，应该生成新的语音文件',
            'file_id': file_id,
            'language': 'zh'
        }
        
        synthesis_response = requests.post('http://localhost:8890/api/synthesize', data=synthesis_data)
        synthesis_result = synthesis_response.json()
        
        if synthesis_result.get('success'):
            audio_url = synthesis_result.get('audio_url', '')
            print(f"   ✅ 合成成功: {audio_url}")
            
            # 检查生成的文件
            generated_file = audio_url.replace('/outputs/', 'backend/outputs/')
            if os.path.exists(generated_file):
                print(f"   ✅ 生成文件存在: {generated_file}")
                
                # 检查文件大小
                original_size = os.path.getsize(test_audio)
                generated_size = os.path.getsize(generated_file)
                
                print(f"   📊 原始文件: {original_size} bytes")
                print(f"   📊 生成文件: {generated_size} bytes")
                
                if abs(original_size - generated_size) > 1000:  # 如果大小差异超过1KB
                    print("   ✅ 文件大小不同 - 可能是真正的新合成")
                    return True
                else:
                    print("   ⚠️ 文件大小相似 - 可能是原文件")
                    return False
            else:
                print(f"   ❌ 生成文件不存在: {generated_file}")
                return False
        else:
            print(f"   ❌ 合成失败: {synthesis_result}")
            return False
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False
    finally:
        # 清理测试文件
        if 'test_audio' in locals() and os.path.exists(test_audio):
            os.remove(test_audio)

def create_test_audio():
    """创建测试音频文件"""
    import numpy as np
    import soundfile as sf
    
    # 生成2秒的简单正弦波
    duration = 2.0
    sample_rate = 22050
    t = np.linspace(0, duration, int(duration * sample_rate), False)
    audio = 0.5 * np.sin(2 * np.pi * 440 * t)  # 440Hz正弦波
    
    temp_file = tempfile.mktemp(suffix='.wav')
    sf.write(temp_file, audio, sample_rate)
    return temp_file

def main():
    print("🔧 TTS服务问题诊断")
    print("=" * 50)
    
    # 检查服务版本
    is_new_version = check_service_version()
    
    if not is_new_version:
        print("\n❌ 问题确认：你正在使用旧版本的后端服务！")
        print("🔧 解决方案：")
        print("   1. 停止当前服务 (Ctrl+C)")
        print("   2. 启动新的声音克隆服务:")
        print("      ./run_voice_cloning.sh")
        print("   3. 或者手动启动:")
        print("      cd backend && python app_voice_cloning.py")
        return
    
    # 如果是新版本，测试合成逻辑
    print("\n🧪 测试合成逻辑...")
    logic_works = test_synthesis_logic()
    
    if logic_works:
        print("\n✅ 合成逻辑正常工作")
    else:
        print("\n❌ 合成逻辑仍有问题")
        print("🔧 可能的原因:")
        print("   - 声音克隆引擎没有正确工作")
        print("   - 音频处理逻辑有bug")
        print("   - 文件路径配置错误")

if __name__ == "__main__":
    main()