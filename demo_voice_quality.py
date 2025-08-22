#!/usr/bin/env python3
"""
语音质量演示脚本
快速对比不同TTS引擎的语音质量
"""

import asyncio
import os
import sys

# 添加backend路径
backend_dir = os.path.join(os.path.dirname(__file__), "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from real_tts_service import RealTTSService

async def demo_voice_quality():
    """演示语音质量对比"""
    print("🎵 语音质量演示")
    print("=" * 50)
    
    # 创建TTS服务
    tts_service = RealTTSService()
    available_engines = tts_service.get_available_engines()
    
    if not available_engines:
        print("❌ 没有可用的TTS引擎")
        return
    
    print(f"🔍 发现 {len(available_engines)} 个可用引擎")
    for engine, info in available_engines.items():
        quality_emoji = {"excellent": "🏆", "very_good": "🥇", "good": "✅"}.get(info.get('quality'), "📢")
        print(f"  {quality_emoji} {info['name']} - 质量: {info.get('quality')}")
    
    print("\n" + "=" * 50)
    
    # 演示文本
    demo_text = "这是一个语音质量对比测试。人工智能让语音合成变得更加自然。"
    
    print(f"📝 演示文本: {demo_text}")
    print("\n🎧 正在生成语音文件...")
    
    # 为每个可用引擎生成语音
    generated_files = []
    
    for engine_id in available_engines.keys():
        try:
            print(f"  🔄 {available_engines[engine_id]['name']} 合成中...")
            
            output_path = await tts_service.synthesize(
                text=demo_text,
                language="zh",
                engine=engine_id,
                output_dir="outputs"
            )
            
            if os.path.exists(output_path):
                file_size = os.path.getsize(output_path)
                print(f"     ✅ 完成 - 文件: {os.path.basename(output_path)} ({file_size} bytes)")
                generated_files.append({
                    "engine": available_engines[engine_id]['name'],
                    "file": output_path,
                    "quality": available_engines[engine_id].get('quality')
                })
            else:
                print(f"     ❌ 失败")
                
        except Exception as e:
            print(f"     ❌ 错误: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 语音生成完成!")
    
    if generated_files:
        print("\n📂 生成的语音文件:")
        for file_info in generated_files:
            filename = os.path.basename(file_info['file'])
            quality_badge = {"excellent": "🏆", "very_good": "🥇", "good": "✅"}.get(file_info['quality'], "📢")
            print(f"  {quality_badge} {file_info['engine']}: {filename}")
        
        print("\n💡 使用建议:")
        print("  • 在浏览器中打开 http://localhost:8890")
        print("  • 或直接播放 outputs/ 目录中的音频文件")
        print("  • 对比不同引擎的语音质量")
        
        # 推荐最佳引擎
        best_file = None
        for file_info in generated_files:
            if file_info['quality'] in ['excellent', 'very_good']:
                best_file = file_info
                break
        
        if best_file:
            print(f"\n🏆 推荐使用: {best_file['engine']} (质量: {best_file['quality']})")
    
    else:
        print("❌ 没有成功生成任何语音文件")

if __name__ == "__main__":
    asyncio.run(demo_voice_quality())