#!/usr/bin/env python3
"""
完整的声音克隆工作流程测试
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

def create_unique_test_audio():
    """创建独特的测试音频（与之前的不同）"""
    print("📱 创建独特的测试音频...")
    
    duration = 3.0
    sample_rate = 22050
    t = np.linspace(0, duration, int(duration * sample_rate), False)
    
    # 创建独特的复合音频信号
    current_time = time.time()
    unique_freq = 200 + (current_time % 100) * 2  # 基于时间的独特频率
    
    # 多层复合波形
    audio = (
        0.4 * np.sin(2 * np.pi * unique_freq * t) +           # 基频
        0.2 * np.sin(2 * np.pi * unique_freq * 2 * t) +       # 二次谐波
        0.1 * np.sin(2 * np.pi * unique_freq * 3 * t) +       # 三次谐波
        0.05 * np.random.normal(0, 1, len(t))                 # 轻微噪音
    )
    
    # 添加独特的包络
    envelope = np.exp(-t * 0.3) * (1 + 0.5 * np.sin(2 * np.pi * 1.5 * t))
    audio = audio * envelope
    
    # 标准化
    audio = audio / np.max(np.abs(audio)) * 0.8
    
    temp_file = tempfile.mktemp(suffix='.wav')
    sf.write(temp_file, audio, sample_rate)
    
    file_size = os.path.getsize(temp_file)
    print(f"   ✅ 创建完成: {temp_file}")
    print(f"   📊 文件大小: {file_size} bytes")
    print(f"   🎵 基频: {unique_freq:.1f} Hz")
    
    return temp_file, file_size, unique_freq

def test_complete_voice_cloning_workflow():
    """测试完整的声音克隆工作流程"""
    print("🎤 完整声音克隆工作流程测试")
    print("=" * 60)
    
    test_audio = None
    try:
        # 步骤1: 创建独特的测试音频
        test_audio, original_size, original_freq = create_unique_test_audio()
        
        # 步骤2: 上传测试音频
        print("\n📤 步骤2: 上传测试音频...")
        with open(test_audio, 'rb') as f:
            files = {'file': ('unique_test.wav', f, 'audio/wav')}
            upload_response = requests.post('http://localhost:8890/api/upload-audio', files=files)
        
        upload_data = upload_response.json()
        if not upload_data.get('success'):
            print(f"❌ 上传失败: {upload_data}")
            return False
        
        file_id = upload_data['file_id']
        print(f"   ✅ 上传成功")
        print(f"   📁 文件ID: {file_id}")
        print(f"   💬 消息: {upload_data.get('message', 'N/A')}")
        
        # 步骤3: 执行声音克隆合成
        print("\n🎯 步骤3: 执行声音克隆合成...")
        synthesis_data = {
            'text': f'这是声音克隆测试文本，时间戳：{datetime.now().strftime("%H:%M:%S")}',
            'file_id': file_id,
            'language': 'zh',
            'tts_engine': 'auto'
        }
        
        print(f"   📝 合成文本: {synthesis_data['text']}")
        
        synthesis_response = requests.post('http://localhost:8890/api/synthesize', data=synthesis_data)
        synthesis_result = synthesis_response.json()
        
        if not synthesis_result.get('success'):
            print(f"❌ 合成失败: {synthesis_result}")
            return False
        
        print(f"   ✅ 合成成功!")
        print(f"   🎵 音频URL: {synthesis_result.get('audio_url')}")
        print(f"   🔧 使用引擎: {synthesis_result.get('engine_name')}")
        print(f"   📋 合成类型: {synthesis_result.get('synthesis_type')}")
        print(f"   💬 质量消息: {synthesis_result.get('quality_message')}")
        
        # 步骤4: 验证生成的文件
        print("\n🔍 步骤4: 验证生成的文件...")
        audio_url = synthesis_result.get('audio_url', '')
        generated_file_path = audio_url.replace('/outputs/', 'backend/outputs/')
        
        if os.path.exists(generated_file_path):
            generated_size = os.path.getsize(generated_file_path)
            print(f"   ✅ 生成文件存在: {os.path.basename(generated_file_path)}")
            print(f"   📊 生成文件大小: {generated_size} bytes")
            print(f"   📊 原始文件大小: {original_size} bytes")
            
            # 检查文件是否真的不同
            if abs(generated_size - original_size) > 1000:  # 大小差异超过1KB
                print(f"   ✅ 文件大小显著不同 -> 这是新生成的文件！")
                file_is_new = True
            else:
                print(f"   ⚠️ 文件大小相似 -> 可能是原文件")
                file_is_new = False
            
            # 检查文件创建时间
            file_mtime = os.path.getmtime(generated_file_path)
            file_age = time.time() - file_mtime
            print(f"   ⏰ 文件创建时间: {datetime.fromtimestamp(file_mtime).strftime('%H:%M:%S')}")
            print(f"   ⏱️ 文件年龄: {file_age:.1f} 秒")
            
            if file_age < 30:  # 如果文件是30秒内创建的
                print(f"   ✅ 文件是新创建的！")
                file_is_fresh = True
            else:
                print(f"   ⚠️ 文件不是刚创建的")
                file_is_fresh = False
            
        else:
            print(f"   ❌ 生成文件不存在: {generated_file_path}")
            return False
        
        # 步骤5: 分析音频内容
        print("\n🎧 步骤5: 分析音频内容...")
        
        try:
            # 读取生成的音频
            generated_audio, generated_sr = sf.read(generated_file_path)
            generated_duration = len(generated_audio) / generated_sr
            generated_rms = np.sqrt(np.mean(generated_audio**2))
            
            # 读取原始音频 
            original_audio, original_sr = sf.read(test_audio)
            original_duration = len(original_audio) / original_sr
            original_rms = np.sqrt(np.mean(original_audio**2))
            
            print(f"   📊 生成音频时长: {generated_duration:.2f}秒 (原始: {original_duration:.2f}秒)")
            print(f"   📊 生成音频RMS: {generated_rms:.4f} (原始: {original_rms:.4f})")
            print(f"   📊 生成音频采样率: {generated_sr}Hz (原始: {original_sr}Hz)")
            
            # 判断是否是新音频
            duration_diff = abs(generated_duration - original_duration)
            content_is_different = duration_diff > 0.5  # 时长差异超过0.5秒
            
            if content_is_different:
                print(f"   ✅ 音频时长不同 -> 这是新的合成内容！")
            else:
                print(f"   ⚠️ 音频时长相似 -> 可能是原音频")
            
        except Exception as e:
            print(f"   ❌ 音频分析失败: {e}")
            content_is_different = False
        
        # 步骤6: 最终判断
        print("\n🏁 步骤6: 最终判断...")
        
        success_indicators = {
            "API响应成功": synthesis_result.get('success', False),
            "文件确实生成": os.path.exists(generated_file_path),
            "文件是新创建的": file_is_fresh,
            "文件大小不同": file_is_new,
            "音频内容不同": content_is_different,
            "使用了声音克隆": synthesis_result.get('synthesis_type') == 'voice_cloning'
        }
        
        print("   📋 成功指标:")
        for indicator, status in success_indicators.items():
            status_icon = "✅" if status else "❌"
            print(f"     {status_icon} {indicator}")
        
        success_count = sum(success_indicators.values())
        total_indicators = len(success_indicators)
        
        print(f"\n   📊 总体评估: {success_count}/{total_indicators} 项指标成功")
        
        if success_count >= 4:
            print("   🎉 声音克隆工作流程正常工作！")
            print("   💡 现在播放的应该是新生成的合成语音，不是上传的原音频")
            return True
        else:
            print("   ⚠️ 声音克隆工作流程可能有问题")
            print("   🔧 建议检查后端日志或引擎配置")
            return False
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False
    
    finally:
        # 清理测试文件
        if test_audio and os.path.exists(test_audio):
            os.remove(test_audio)

def main():
    print("🔬 声音克隆问题诊断测试")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 检查服务状态
    try:
        health_response = requests.get('http://localhost:8890/api/health')
        health_data = health_response.json()
        print("🏥 服务健康状态:")
        print(f"   状态: {health_data.get('status')}")
        print(f"   版本: {health_data.get('version')}")
        print(f"   声音克隆引擎数: {health_data.get('voice_cloning_engines')}")
        
        if "Voice Cloning" not in health_data.get('version', ''):
            print("❌ 错误: 服务版本不是声音克隆版本！")
            return
            
    except Exception as e:
        print(f"❌ 无法连接到服务: {e}")
        print("💡 请确保声音克隆服务正在运行：")
        print("   cd backend && python app_voice_cloning.py")
        return
    
    # 执行完整测试
    success = test_complete_voice_cloning_workflow()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 测试结论: 声音克隆功能正常工作！")
        print("💡 如果你仍然听到上传的原音频，可能的原因:")
        print("   1. 浏览器缓存了旧的音频文件")
        print("   2. 前端没有刷新音频播放器")
        print("   3. 需要硬刷新页面 (Ctrl+F5)")
    else:
        print("❌ 测试结论: 声音克隆功能有问题")
        print("🔧 建议的修复步骤:")
        print("   1. 检查后端日志")
        print("   2. 验证声音克隆引擎是否正常加载")
        print("   3. 确认音频处理库是否正确安装")

if __name__ == "__main__":
    main()