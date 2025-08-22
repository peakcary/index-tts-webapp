#!/usr/bin/env python3
"""
真实TTS质量测试和对比脚本
比较各种TTS引擎的语音质量
"""

import os
import sys
import asyncio
import logging
import subprocess
from pathlib import Path
import tempfile

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def install_real_tts_dependencies():
    """安装真实TTS的依赖"""
    dependencies = [
        "edge-tts",
        "pyttsx3",
        "gtts",
        "requests"
    ]
    
    logger.info("📦 检查并安装TTS依赖...")
    
    for dep in dependencies:
        try:
            import_name = dep.replace('-', '_')
            __import__(import_name)
            logger.info(f"✅ {dep} already installed")
        except ImportError:
            try:
                logger.info(f"📦 Installing {dep}...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
                logger.info(f"✅ {dep} installed successfully")
            except Exception as e:
                logger.warning(f"⚠️ Failed to install {dep}: {e}")

async def test_real_tts():
    """测试真实TTS服务"""
    try:
        # 确保路径正确
        backend_dir = os.path.join(os.path.dirname(__file__), "backend")
        if backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)
        
        from real_tts_service import RealTTSService
        
        logger.info("🎵 开始测试真实TTS服务...")
        
        # 创建TTS服务
        real_tts = RealTTSService()
        
        available_engines = real_tts.get_available_engines()
        logger.info(f"🔍 发现 {len(available_engines)} 个TTS引擎")
        
        if not available_engines:
            logger.error("❌ 没有可用的TTS引擎")
            return None
        
        # 测试用例
        test_cases = [
            {
                "text": "你好，这是真实TTS引擎测试。",
                "language": "zh",
                "description": "中文基础测试"
            },
            {
                "text": "今天天气很好，阳光明媚，适合出门散步。",
                "language": "zh",
                "description": "中文长句测试"
            },
            {
                "text": "Hello, this is a real TTS engine test.",
                "language": "en",
                "description": "英文基础测试"
            },
            {
                "text": "人工智能技术发展迅速，语音合成质量越来越高。",
                "language": "zh",
                "description": "中文技术文本测试"
            }
        ]
        
        results = []
        
        # 测试每个引擎
        for engine_id, engine_info in available_engines.items():
            logger.info(f"\n🧪 测试引擎: {engine_info['name']} ({engine_id})")
            engine_results = []
            
            for i, case in enumerate(test_cases, 1):
                logger.info(f"  📝 测试用例 {i}: {case['description']}")
                logger.info(f"     文本: {case['text'][:30]}...")
                
                try:
                    # 进行语音合成
                    output_path = await real_tts.synthesize(
                        text=case['text'],
                        language=case['language'],
                        engine=engine_id,
                        output_dir="outputs"
                    )
                    
                    # 分析生成的音频
                    audio_analysis = analyze_audio_file(output_path)
                    
                    result = {
                        "test_case": i,
                        "description": case['description'],
                        "text": case['text'],
                        "output_file": output_path,
                        "success": True,
                        "analysis": audio_analysis,
                        "engine": engine_id,
                        "engine_name": engine_info['name']
                    }
                    
                    logger.info(f"     ✅ 成功 - 时长: {audio_analysis.get('duration', 0):.2f}秒")
                    
                except Exception as e:
                    logger.error(f"     ❌ 失败: {e}")
                    result = {
                        "test_case": i,
                        "description": case['description'],
                        "text": case['text'],
                        "success": False,
                        "error": str(e),
                        "engine": engine_id,
                        "engine_name": engine_info['name']
                    }
                
                engine_results.append(result)
            
            results.append({
                "engine": engine_id,
                "engine_name": engine_info['name'],
                "engine_info": engine_info,
                "results": engine_results
            })
        
        # 生成对比报告
        generate_comparison_report(results)
        
        return results
        
    except Exception as e:
        logger.error(f"❌ 真实TTS测试失败: {e}")
        return None

def analyze_audio_file(audio_path: str) -> dict:
    """分析音频文件质量"""
    try:
        # 检查文件是否存在
        if not os.path.exists(audio_path):
            return {"error": "File not found"}
        
        file_size = os.path.getsize(audio_path)
        
        # 尝试用soundfile分析
        try:
            import soundfile as sf
            audio, sr = sf.read(audio_path)
            
            import numpy as np
            
            duration = len(audio) / sr
            rms = np.sqrt(np.mean(audio**2))
            peak = np.max(np.abs(audio))
            dynamic_range = np.max(audio) - np.min(audio)
            
            # 零穿越率
            zero_crossings = np.sum(np.abs(np.diff(np.sign(audio))))
            zcr = zero_crossings / len(audio)
            
            # 质量评估
            quality = "excellent"
            if rms < 0.01 or zcr < 0.005:
                quality = "poor"
            elif rms < 0.05 or zcr < 0.02:
                quality = "fair"
            elif rms < 0.15:
                quality = "good"
            
            return {
                "duration": float(duration),
                "sample_rate": int(sr),
                "rms": float(rms),
                "peak": float(peak),
                "dynamic_range": float(dynamic_range),
                "zero_crossing_rate": float(zcr),
                "quality": quality,
                "file_size": file_size,
                "channels": 1 if len(audio.shape) == 1 else audio.shape[1]
            }
            
        except Exception:
            # 如果soundfile失败，尝试基础分析
            return {
                "file_size": file_size,
                "exists": True,
                "quality": "unknown",
                "note": "Could not analyze audio content"
            }
            
    except Exception as e:
        return {"error": str(e)}

def generate_comparison_report(results: list):
    """生成TTS引擎对比报告"""
    try:
        report_path = "tts_comparison_report.md"
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("# 🎵 TTS引擎质量对比报告\n\n")
            f.write(f"测试时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # 引擎概览
            f.write("## 🏆 引擎概览\n\n")
            f.write("| 引擎 | 名称 | 质量 | 免费 | 离线 | 成功率 |\n")
            f.write("|------|------|------|------|------|--------|\n")
            
            for engine_result in results:
                engine_info = engine_result['engine_info']
                success_count = sum(1 for r in engine_result['results'] if r.get('success', False))
                total_count = len(engine_result['results'])
                success_rate = f"{success_count}/{total_count} ({success_count/total_count*100:.0f}%)"
                
                free_icon = "✅" if engine_info.get('free', True) else "❌"
                offline_icon = "✅" if engine_info.get('offline', False) else "❌"
                
                f.write(f"| {engine_result['engine']} | {engine_result['engine_name']} | {engine_info.get('quality', 'unknown')} | {free_icon} | {offline_icon} | {success_rate} |\n")
            
            f.write("\n")
            
            # 详细测试结果
            f.write("## 📊 详细测试结果\n\n")
            
            for engine_result in results:
                f.write(f"### {engine_result['engine_name']} ({engine_result['engine']})\n\n")
                
                engine_info = engine_result['engine_info']
                f.write(f"**引擎信息**:\n")
                f.write(f"- 质量等级: {engine_info.get('quality', 'unknown')}\n")
                f.write(f"- 免费使用: {'是' if engine_info.get('free', True) else '否'}\n")
                f.write(f"- 离线可用: {'是' if engine_info.get('offline', False) else '否'}\n")
                f.write(f"- 支持语言: {', '.join(engine_info.get('languages', ['未知']))}\n\n")
                
                f.write("**测试结果**:\n\n")
                
                for result in engine_result['results']:
                    f.write(f"#### 测试 {result['test_case']}: {result['description']}\n\n")
                    f.write(f"**文本**: {result['text']}\n\n")
                    
                    if result['success']:
                        analysis = result['analysis']
                        f.write(f"✅ **状态**: 成功\n\n")
                        f.write(f"**音频文件**: `{result['output_file']}`\n\n")
                        
                        if 'duration' in analysis:
                            f.write("**质量分析**:\n")
                            f.write(f"- 时长: {analysis.get('duration', 0):.2f}秒\n")
                            f.write(f"- 采样率: {analysis.get('sample_rate', 0)}Hz\n")
                            f.write(f"- RMS: {analysis.get('rms', 0):.4f}\n")
                            f.write(f"- 峰值: {analysis.get('peak', 0):.3f}\n")
                            f.write(f"- 零穿越率: {analysis.get('zero_crossing_rate', 0):.4f}\n")
                            f.write(f"- 质量评估: **{analysis.get('quality', 'unknown')}**\n")
                            f.write(f"- 文件大小: {analysis.get('file_size', 0)} bytes\n")
                        else:
                            f.write(f"**文件大小**: {analysis.get('file_size', 0)} bytes\n")
                    else:
                        f.write(f"❌ **状态**: 失败\n\n")
                        f.write(f"**错误**: {result.get('error', 'Unknown error')}\n")
                    
                    f.write("\n---\n\n")
            
            # 推荐建议
            f.write("## 💡 推荐建议\n\n")
            
            # 找出最好的引擎
            best_engines = []
            for engine_result in results:
                success_count = sum(1 for r in engine_result['results'] if r.get('success', False))
                total_count = len(engine_result['results'])
                success_rate = success_count / total_count if total_count > 0 else 0
                
                if success_rate >= 0.75:  # 成功率75%以上
                    quality_scores = {"excellent": 5, "very_good": 4, "good": 3, "fair": 2, "poor": 1}
                    quality_score = quality_scores.get(engine_result['engine_info'].get('quality', 'fair'), 2)
                    
                    best_engines.append({
                        "engine": engine_result['engine'],
                        "name": engine_result['engine_name'],
                        "success_rate": success_rate,
                        "quality_score": quality_score,
                        "free": engine_result['engine_info'].get('free', True),
                        "offline": engine_result['engine_info'].get('offline', False)
                    })
            
            # 按质量分数和成功率排序
            best_engines.sort(key=lambda x: (x['quality_score'], x['success_rate']), reverse=True)
            
            if best_engines:
                f.write("### 🏆 推荐引擎排序\n\n")
                for i, engine in enumerate(best_engines[:3], 1):  # 只显示前3个
                    emoji = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else "🏅"
                    free_text = "免费" if engine['free'] else "付费"
                    offline_text = " | 离线" if engine['offline'] else ""
                    
                    f.write(f"{emoji} **{engine['name']}** ({engine['engine']})\n")
                    f.write(f"   - 成功率: {engine['success_rate']*100:.0f}%\n")
                    f.write(f"   - 使用方式: {free_text}{offline_text}\n\n")
            
            # 使用场景建议
            f.write("### 🎯 使用场景建议\n\n")
            f.write("**高质量需求**: 优先使用Edge-TTS或gTTS\n\n")
            f.write("**离线环境**: 使用pyttsx3或系统TTS\n\n") 
            f.write("**批量处理**: Edge-TTS具有良好的稳定性\n\n")
            f.write("**快速原型**: 任何可用引擎都能满足基本需求\n\n")
        
        logger.info(f"📊 TTS对比报告已生成: {report_path}")
        
    except Exception as e:
        logger.error(f"生成对比报告失败: {e}")

async def test_installation():
    """测试TTS依赖安装"""
    logger.info("🧪 测试TTS依赖安装...")
    
    # 测试Edge-TTS
    try:
        import edge_tts
        logger.info("✅ Edge-TTS: 可用")
        
        # 简单测试
        communicate = edge_tts.Communicate("测试", "zh-CN-XiaoxiaoNeural")
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            await communicate.save(f.name)
            if os.path.exists(f.name) and os.path.getsize(f.name) > 0:
                logger.info("✅ Edge-TTS: 合成测试成功")
                os.unlink(f.name)
            else:
                logger.warning("⚠️ Edge-TTS: 合成测试失败")
    except Exception as e:
        logger.warning(f"⚠️ Edge-TTS: 不可用 - {e}")
    
    # 测试pyttsx3
    try:
        import pyttsx3
        engine = pyttsx3.init()
        logger.info("✅ pyttsx3: 可用")
        engine.stop()
    except Exception as e:
        logger.warning(f"⚠️ pyttsx3: 不可用 - {e}")
    
    # 测试gTTS
    try:
        from gtts import gTTS
        tts = gTTS("test", lang='zh')
        logger.info("✅ gTTS: 可用")
    except Exception as e:
        logger.warning(f"⚠️ gTTS: 不可用 - {e}")

async def main():
    """主测试函数"""
    logger.info("🎵 真实TTS质量测试开始")
    logger.info("=" * 60)
    
    try:
        # 1. 安装依赖
        install_real_tts_dependencies()
        
        # 2. 测试安装
        await test_installation()
        
        # 3. 测试TTS质量
        logger.info("\n🧪 开始TTS质量测试...")
        results = await test_real_tts()
        
        # 4. 总结
        logger.info("\n" + "=" * 60)
        logger.info("📊 测试总结:")
        
        if results:
            total_engines = len(results)
            working_engines = sum(1 for r in results if any(res.get('success', False) for res in r['results']))
            logger.info(f"  测试引擎: {total_engines} 个")
            logger.info(f"  可用引擎: {working_engines} 个")
            
            # 显示最佳引擎
            best_engine = None
            best_success_rate = 0
            
            for engine_result in results:
                success_count = sum(1 for r in engine_result['results'] if r.get('success', False))
                total_count = len(engine_result['results'])
                success_rate = success_count / total_count if total_count > 0 else 0
                
                if success_rate > best_success_rate:
                    best_success_rate = success_rate
                    best_engine = engine_result['engine_name']
            
            if best_engine:
                logger.info(f"  推荐引擎: {best_engine} (成功率: {best_success_rate*100:.0f}%)")
        else:
            logger.error("  ❌ 没有可用的TTS引擎")
        
        logger.info("\n🎉 测试完成！查看 tts_comparison_report.md 了解详细对比结果。")
        
    except KeyboardInterrupt:
        logger.info("\n❌ 测试被用户中断")
    except Exception as e:
        logger.error(f"❌ 测试过程中发生错误: {e}")

if __name__ == "__main__":
    asyncio.run(main())