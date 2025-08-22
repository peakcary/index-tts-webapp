#!/usr/bin/env python3
"""
测试IndexTTS API调用
"""

import sys
import os

# 添加IndexTTS路径
INDEX_TTS_PATH = "/Users/peakom/workmy/index-tts"
if INDEX_TTS_PATH not in sys.path:
    sys.path.insert(0, INDEX_TTS_PATH)

try:
    from indextts.infer import IndexTTS
    
    print("✅ IndexTTS 导入成功")
    
    # 初始化
    tts = IndexTTS(
        model_dir="/Users/peakom/workmy/index-tts/checkpoints",
        cfg_path="/Users/peakom/workmy/index-tts/checkpoints/config.yaml"
    )
    
    print("✅ IndexTTS 初始化成功")
    
    # 测试合成
    test_audio = "/Users/peakom/workmy/index-tts-webapp/backend/uploads/f346d72236024f2cbe871585efe2981b_processed_processed.wav"
    test_text = "这是一个测试"
    output_path = "/Users/peakom/workmy/index-tts-webapp/test_output.wav"
    
    print(f"测试参数:")
    print(f"  音频文件: {test_audio}")
    print(f"  文本: {test_text}")
    print(f"  输出: {output_path}")
    
    # 检查API签名
    import inspect
    sig = inspect.signature(tts.infer)
    print(f"infer方法签名: {sig}")
    
    # 尝试调用
    result = tts.infer(test_audio, test_text, output_path)
    print(f"✅ 合成成功: {result}")
    
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()