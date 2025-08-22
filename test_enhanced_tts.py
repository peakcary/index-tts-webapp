#!/usr/bin/env python3
"""
增强版TTS测试脚本
测试新的语音合成质量和功能
"""

import os
import sys
import subprocess
import numpy as np
import soundfile as sf
from pathlib import Path
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def install_dependencies():
    """安装必需的依赖"""
    dependencies = [
        "pydub",
        "scipy", 
        "torch",
        "torchaudio"
    ]
    
    for dep in dependencies:
        try:
            __import__(dep)
            logger.info(f"✅ {dep} already installed")
        except ImportError:
            logger.info(f"📦 Installing {dep}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", dep])

def test_enhanced_tts():
    """测试增强版TTS功能"""
    try:
        # 确保在正确的目录
        backend_dir = os.path.join(os.path.dirname(__file__), "backend")
        if backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)
        
        # 导入增强版TTS服务
        from enhanced_tts_service import EnhancedTTSService
        
        logger.info("🚀 开始测试增强版TTS...")
        
        # 创建TTS服务
        tts = EnhancedTTSService()
        tts.load_model()
        
        # 测试用例
        test_cases = [
            {
                "text": "你好世界，这是增强版TTS测试。",
                "language": "zh",
                "voice_style": "natural",
                "description": "中文基础测试"
            },
            {
                "text": "北京天气真好，今天阳光明媚，温度适宜，很适合出门游玩。",
                "language": "zh", 
                "voice_style": "natural",
                "description": "中文长句测试"
            },
            {
                "text": "Hello world, this is an enhanced TTS test.",
                "language": "en",
                "voice_style": "natural", 
                "description": "英文测试"
            },
            {
                "text": "语音合成技术发展迅速，人工智能让声音更加自然。",
                "language": "zh",
                "voice_style": "expressive",
                "description": "中文表现力测试"
            }
        ]
        
        # 创建测试参考音频
        test_ref_audio = create_test_reference_audio()
        
        results = []
        
        for i, case in enumerate(test_cases, 1):
            logger.info(f"\n📝 测试 {i}: {case['description']}")
            logger.info(f"   文本: {case['text'][:50]}...")
            
            try:
                # 进行语音合成
                output_path = tts.synthesize_speech(
                    text=case['text'],
                    reference_audio=test_ref_audio,
                    language=case['language'],
                    output_dir="outputs",
                    voice_style=case['voice_style']
                )
                
                # 分析生成的音频
                audio_analysis = analyze_generated_audio(output_path)
                
                result = {
                    "test_case": i,
                    "description": case['description'],
                    "output_file": output_path,
                    "success": True,
                    "analysis": audio_analysis
                }
                
                logger.info(f"✅ 测试 {i} 成功:")
                logger.info(f"   输出文件: {output_path}")
                logger.info(f"   音频时长: {audio_analysis['duration']:.2f}秒")
                logger.info(f"   动态范围: {audio_analysis['dynamic_range']:.3f}")
                logger.info(f"   质量评估: {audio_analysis['quality']}")
                
            except Exception as e:
                logger.error(f"❌ 测试 {i} 失败: {e}")
                result = {
                    "test_case": i,
                    "description": case['description'],
                    "success": False,
                    "error": str(e)
                }
            
            results.append(result)
        
        # 生成测试报告
        generate_test_report(results)
        
        # 清理测试文件
        if os.path.exists(test_ref_audio):
            os.remove(test_ref_audio)
        
        return results
        
    except Exception as e:
        logger.error(f"❌ 测试过程中发生错误: {e}")
        return None

def create_test_reference_audio() -> str:
    """创建测试用的参考音频"""
    try:
        # 生成3秒的测试音频
        duration = 3.0
        sample_rate = 22050
        t = np.linspace(0, duration, int(duration * sample_rate), False)
        
        # 创建更接近人声的波形
        base_freq = 150  # 基频
        audio = np.zeros_like(t)
        
        # 添加谐波
        for harmonic in [1, 2, 3, 4]:
            amplitude = 1.0 / harmonic
            audio += amplitude * np.sin(2 * np.pi * base_freq * harmonic * t)
        
        # 添加轻微的频率调制
        modulation = 1 + 0.1 * np.sin(2 * np.pi * 2 * t)
        audio = audio * modulation
        
        # 标准化
        audio = audio / np.max(np.abs(audio)) * 0.8
        
        # 保存测试音频
        test_audio_path = "test_reference.wav"
        sf.write(test_audio_path, audio, sample_rate)
        
        logger.info(f"📱 创建测试参考音频: {test_audio_path}")
        return test_audio_path
        
    except Exception as e:
        logger.error(f"创建测试音频失败: {e}")
        raise

def analyze_generated_audio(audio_path: str) -> dict:
    """分析生成的音频质量"""
    try:
        audio, sr = sf.read(audio_path)
        
        # 基本指标
        duration = len(audio) / sr
        rms = np.sqrt(np.mean(audio**2))
        peak = np.max(np.abs(audio))
        dynamic_range = np.max(audio) - np.min(audio)
        
        # 零穿越率 (语音特征指标)
        zero_crossings = np.sum(np.abs(np.diff(np.sign(audio))))
        zcr = zero_crossings / len(audio)
        
        # 频谱质心
        try:
            import librosa
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr))
        except:
            spectral_centroid = 0
        
        # 质量评估
        quality = "good"
        if rms < 0.01 or zcr < 0.01 or zcr > 0.2:
            quality = "poor"
        elif rms < 0.05 or peak < 0.1:
            quality = "fair"
        
        return {
            "duration": duration,
            "rms": float(rms),
            "peak": float(peak), 
            "dynamic_range": float(dynamic_range),
            "zero_crossing_rate": float(zcr),
            "spectral_centroid": float(spectral_centroid),
            "quality": quality,
            "file_size": os.path.getsize(audio_path)
        }
        
    except Exception as e:
        logger.error(f"音频分析失败: {e}")
        return {"error": str(e)}

def generate_test_report(results: list):
    """生成测试报告"""
    try:
        report_path = "enhanced_tts_test_report.md"
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("# 增强版TTS测试报告\n\n")
            f.write(f"测试时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # 统计总体结果
            total_tests = len(results)
            successful_tests = sum(1 for r in results if r.get('success', False))
            
            f.write(f"## 测试概览\n\n")
            f.write(f"- 总测试数: {total_tests}\n")
            f.write(f"- 成功测试: {successful_tests}\n")
            f.write(f"- 成功率: {successful_tests/total_tests*100:.1f}%\n\n")
            
            # 详细结果
            f.write("## 测试详情\n\n")
            
            for result in results:
                f.write(f"### 测试 {result['test_case']}: {result['description']}\n\n")
                
                if result['success']:
                    analysis = result['analysis']
                    f.write(f"✅ **状态**: 成功\n\n")
                    f.write(f"**音频文件**: `{result['output_file']}`\n\n")
                    f.write("**质量分析**:\n")
                    f.write(f"- 时长: {analysis.get('duration', 0):.2f}秒\n")
                    f.write(f"- RMS: {analysis.get('rms', 0):.4f}\n")
                    f.write(f"- 峰值: {analysis.get('peak', 0):.3f}\n")
                    f.write(f"- 动态范围: {analysis.get('dynamic_range', 0):.3f}\n")
                    f.write(f"- 零穿越率: {analysis.get('zero_crossing_rate', 0):.4f}\n")
                    f.write(f"- 质量评估: **{analysis.get('quality', 'unknown')}**\n")
                else:
                    f.write(f"❌ **状态**: 失败\n\n")
                    f.write(f"**错误**: {result.get('error', 'Unknown error')}\n")
                
                f.write("\n---\n\n")
            
            # 改进建议
            f.write("## 改进建议\n\n")
            
            poor_quality = [r for r in results if r.get('success') and r.get('analysis', {}).get('quality') == 'poor']
            if poor_quality:
                f.write("⚠️ **发现音质较差的测试**:\n")
                for r in poor_quality:
                    f.write(f"- 测试 {r['test_case']}: {r['description']}\n")
                f.write("\n建议检查音频生成参数和算法。\n\n")
            
            failed_tests = [r for r in results if not r.get('success')]
            if failed_tests:
                f.write("🔧 **失败的测试需要修复**:\n")
                for r in failed_tests:
                    f.write(f"- 测试 {r['test_case']}: {r['description']} - {r.get('error', '')}\n")
                f.write("\n")
        
        logger.info(f"📊 测试报告已生成: {report_path}")
        
    except Exception as e:
        logger.error(f"生成测试报告失败: {e}")

def test_coqui_tts():
    """测试Coqui TTS集成"""
    try:
        # 确保路径正确
        backend_dir = os.path.join(os.path.dirname(__file__), "backend")
        if backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)
        
        from coqui_tts_integration import CoquiTTSService
        
        logger.info("🧪 测试Coqui TTS集成...")
        
        coqui_tts = CoquiTTSService()
        
        if not coqui_tts.available:
            logger.warning("⚠️ Coqui TTS不可用，跳过测试")
            logger.info("💡 要安装Coqui TTS，运行: pip install TTS")
            return False
        
        # 尝试加载模型
        if coqui_tts.load_model():
            logger.info("✅ Coqui TTS模型加载成功")
            
            # 列出支持的语言
            languages = coqui_tts.get_available_languages()
            logger.info(f"📋 支持的语言: {languages[:10]}...")  # 只显示前10个
            
            return True
        else:
            logger.error("❌ Coqui TTS模型加载失败")
            return False
            
    except Exception as e:
        logger.error(f"❌ Coqui TTS测试失败: {e}")
        return False

def main():
    """主测试函数"""
    logger.info("🎵 增强版TTS系统测试开始")
    logger.info("=" * 60)
    
    try:
        # 1. 检查和安装依赖
        logger.info("📦 检查依赖...")
        install_dependencies()
        
        # 2. 测试增强版TTS
        logger.info("\n🚀 测试增强版TTS...")
        enhanced_results = test_enhanced_tts()
        
        # 3. 测试Coqui TTS集成
        logger.info("\n🧪 测试Coqui TTS...")
        coqui_available = test_coqui_tts()
        
        # 4. 总结
        logger.info("\n" + "=" * 60)
        logger.info("📊 测试总结:")
        
        if enhanced_results:
            successful = sum(1 for r in enhanced_results if r.get('success', False))
            total = len(enhanced_results)
            logger.info(f"  增强版TTS: {successful}/{total} 测试通过")
        else:
            logger.error("  增强版TTS: 测试失败")
        
        logger.info(f"  Coqui TTS: {'可用' if coqui_available else '不可用'}")
        
        logger.info("\n🎉 测试完成！检查生成的音频文件和测试报告。")
        
    except KeyboardInterrupt:
        logger.info("\n❌ 测试被用户中断")
    except Exception as e:
        logger.error(f"❌ 测试过程中发生错误: {e}")

if __name__ == "__main__":
    main()