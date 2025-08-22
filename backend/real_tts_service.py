#!/usr/bin/env python3
"""
真正的TTS服务集成 - 使用高质量的TTS引擎
支持Edge-TTS (微软)、Pyttsx3 (本地)、gTTS (谷歌) 等
"""

import os
import uuid
import asyncio
import tempfile
import logging
from typing import Optional, Dict, List
import subprocess
import sys

logger = logging.getLogger(__name__)

class RealTTSService:
    def __init__(self):
        self.available_engines = {}
        self.default_engine = None
        self.sample_rate = 22050
        
        # 检测并初始化可用的TTS引擎
        self._detect_engines()
        
    def _detect_engines(self):
        """检测可用的TTS引擎"""
        logger.info("🔍 检测可用的TTS引擎...")
        
        # 1. Edge-TTS (微软免费高质量TTS)
        if self._check_edge_tts():
            self.available_engines['edge_tts'] = {
                'name': 'Microsoft Edge TTS',
                'quality': 'excellent',
                'free': True,
                'languages': ['zh-CN', 'en-US', 'ja-JP', 'ko-KR', 'fr-FR', 'de-DE', 'es-ES'],
                'voices': self._get_edge_voices()
            }
            if not self.default_engine:
                self.default_engine = 'edge_tts'
        
        # 2. pyttsx3 (本地离线TTS)
        if self._check_pyttsx3():
            self.available_engines['pyttsx3'] = {
                'name': 'Pyttsx3 (本地)',
                'quality': 'good',
                'free': True,
                'offline': True,
                'languages': ['zh', 'en']
            }
            if not self.default_engine:
                self.default_engine = 'pyttsx3'
        
        # 3. gTTS (Google Text-to-Speech)
        if self._check_gtts():
            self.available_engines['gtts'] = {
                'name': 'Google Text-to-Speech',
                'quality': 'very_good',
                'free': True,
                'languages': ['zh', 'en', 'ja', 'ko', 'fr', 'de', 'es']
            }
            if not self.default_engine:
                self.default_engine = 'gtts'
        
        # 4. 系统TTS (macOS say命令)
        if self._check_system_tts():
            self.available_engines['system'] = {
                'name': '系统TTS',
                'quality': 'good',
                'free': True,
                'offline': True,
                'languages': ['zh', 'en']
            }
            if not self.default_engine:
                self.default_engine = 'system'
        
        logger.info(f"✅ 发现 {len(self.available_engines)} 个可用TTS引擎")
        for engine, info in self.available_engines.items():
            logger.info(f"   • {info['name']} ({engine})")
    
    def _check_edge_tts(self) -> bool:
        """检查Edge-TTS是否可用"""
        try:
            import edge_tts
            return True
        except ImportError:
            try:
                logger.info("📦 安装Edge-TTS...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", "edge-tts"])
                import edge_tts
                return True
            except Exception:
                logger.warning("Edge-TTS安装失败")
                return False
    
    def _check_pyttsx3(self) -> bool:
        """检查pyttsx3是否可用"""
        try:
            import pyttsx3
            return True
        except ImportError:
            try:
                logger.info("📦 安装pyttsx3...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", "pyttsx3"])
                import pyttsx3
                return True
            except Exception:
                logger.warning("pyttsx3安装失败")
                return False
    
    def _check_gtts(self) -> bool:
        """检查gTTS是否可用"""
        try:
            import gtts
            return True
        except ImportError:
            try:
                logger.info("📦 安装gTTS...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", "gtts"])
                import gtts
                return True
            except Exception:
                logger.warning("gTTS安装失败")
                return False
    
    def _check_system_tts(self) -> bool:
        """检查系统TTS是否可用"""
        import platform
        if platform.system() == "Darwin":  # macOS
            return subprocess.run(["which", "say"], capture_output=True).returncode == 0
        elif platform.system() == "Windows":
            return True  # Windows有内置TTS
        return False
    
    def _get_edge_voices(self) -> List[Dict]:
        """获取Edge-TTS可用声音列表"""
        try:
            import edge_tts
            import asyncio
            
            async def get_voices():
                voices = await edge_tts.list_voices()
                return voices
            
            # 获取中文和英文声音
            all_voices = asyncio.run(get_voices())
            supported_voices = []
            
            for voice in all_voices:
                if voice['Locale'].startswith(('zh-CN', 'en-US')):
                    supported_voices.append({
                        'name': voice['FriendlyName'],
                        'short_name': voice['ShortName'],
                        'gender': voice['Gender'],
                        'locale': voice['Locale']
                    })
            
            return supported_voices[:10]  # 返回前10个
        except Exception as e:
            logger.warning(f"获取Edge-TTS声音列表失败: {e}")
            return []
    
    async def synthesize_with_edge_tts(self, text: str, language: str = "zh-CN", 
                                      voice: Optional[str] = None, output_path: Optional[str] = None) -> str:
        """使用Edge-TTS合成语音"""
        try:
            import edge_tts
            
            # 选择合适的声音
            if not voice:
                if language.startswith('zh'):
                    voice = "zh-CN-XiaoxiaoNeural"  # 中文女声
                elif language.startswith('en'):
                    voice = "en-US-AriaNeural"      # 英文女声
                else:
                    voice = "zh-CN-XiaoxiaoNeural"
            
            # 生成输出路径
            if not output_path:
                output_filename = f"edge_tts_{uuid.uuid4().hex}.wav"
                output_path = os.path.join("outputs", output_filename)
                os.makedirs("outputs", exist_ok=True)
            
            # 合成语音
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(output_path)
            
            logger.info(f"Edge-TTS合成完成: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Edge-TTS合成失败: {e}")
            raise Exception(f"Edge-TTS synthesis failed: {e}")
    
    def synthesize_with_pyttsx3(self, text: str, language: str = "zh", 
                               rate: int = 200, output_path: Optional[str] = None) -> str:
        """使用pyttsx3合成语音"""
        try:
            import pyttsx3
            
            # 初始化TTS引擎
            engine = pyttsx3.init()
            
            # 设置语速
            engine.setProperty('rate', rate)
            
            # 设置音量
            engine.setProperty('volume', 0.9)
            
            # 尝试设置中文声音
            voices = engine.getProperty('voices')
            for voice in voices:
                if language.startswith('zh') and 'zh' in voice.id.lower():
                    engine.setProperty('voice', voice.id)
                    break
                elif language.startswith('en') and 'en' in voice.id.lower():
                    engine.setProperty('voice', voice.id)
                    break
            
            # 生成输出路径
            if not output_path:
                output_filename = f"pyttsx3_{uuid.uuid4().hex}.wav"
                output_path = os.path.join("outputs", output_filename)
                os.makedirs("outputs", exist_ok=True)
            
            # 保存到文件
            engine.save_to_file(text, output_path)
            engine.runAndWait()
            
            logger.info(f"Pyttsx3合成完成: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Pyttsx3合成失败: {e}")
            raise Exception(f"Pyttsx3 synthesis failed: {e}")
    
    def synthesize_with_gtts(self, text: str, language: str = "zh", 
                           slow: bool = False, output_path: Optional[str] = None) -> str:
        """使用gTTS合成语音"""
        try:
            from gtts import gTTS
            
            # 语言映射
            lang_map = {
                'zh': 'zh-cn',
                'zh-CN': 'zh-cn', 
                'zh-cn': 'zh-cn',
                'en': 'en',
                'en-US': 'en',
                'ja': 'ja',
                'ko': 'ko'
            }
            
            lang_code = lang_map.get(language, 'zh-cn')
            
            # 生成输出路径
            if not output_path:
                output_filename = f"gtts_{uuid.uuid4().hex}.mp3"
                output_path = os.path.join("outputs", output_filename)
                os.makedirs("outputs", exist_ok=True)
            
            # 合成语音
            tts = gTTS(text=text, lang=lang_code, slow=slow)
            tts.save(output_path)
            
            # 转换为WAV格式
            if output_path.endswith('.mp3'):
                wav_path = output_path.replace('.mp3', '.wav')
                try:
                    from pydub import AudioSegment
                    audio = AudioSegment.from_mp3(output_path)
                    audio.export(wav_path, format="wav")
                    os.remove(output_path)  # 删除临时MP3文件
                    output_path = wav_path
                except Exception:
                    pass  # 如果转换失败，保持MP3格式
            
            logger.info(f"gTTS合成完成: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"gTTS合成失败: {e}")
            raise Exception(f"gTTS synthesis failed: {e}")
    
    def synthesize_with_system_tts(self, text: str, language: str = "zh", 
                                  output_path: Optional[str] = None) -> str:
        """使用系统TTS合成语音"""
        try:
            import platform
            
            # 生成输出路径
            if not output_path:
                output_filename = f"system_tts_{uuid.uuid4().hex}.wav"
                output_path = os.path.join("outputs", output_filename)
                os.makedirs("outputs", exist_ok=True)
            
            system = platform.system()
            
            if system == "Darwin":  # macOS
                # 使用say命令
                voice = "Ting-Ting" if language.startswith('zh') else "Alex"
                cmd = ["say", "-v", voice, "-o", output_path, "--data-format=LEI16@22050", text]
                
                try:
                    subprocess.run(cmd, check=True, capture_output=True)
                except subprocess.CalledProcessError:
                    # 回退到默认声音
                    cmd = ["say", "-o", output_path, "--data-format=LEI16@22050", text]
                    subprocess.run(cmd, check=True, capture_output=True)
                
                logger.info(f"macOS系统TTS合成完成: {output_path}")
                return output_path
                
            elif system == "Windows":
                # Windows SAPI TTS (需要额外实现)
                logger.warning("Windows系统TTS暂未实现")
                raise Exception("Windows system TTS not implemented")
            
            else:
                raise Exception(f"Unsupported system: {system}")
                
        except Exception as e:
            logger.error(f"系统TTS合成失败: {e}")
            raise Exception(f"System TTS synthesis failed: {e}")
    
    async def synthesize(self, text: str, language: str = "zh", 
                        engine: Optional[str] = None, 
                        voice: Optional[str] = None,
                        output_dir: str = "outputs") -> str:
        """智能选择最佳TTS引擎进行合成"""
        
        if not engine:
            engine = self.default_engine
        
        if not engine or engine not in self.available_engines:
            raise Exception("No available TTS engine")
        
        logger.info(f"使用 {self.available_engines[engine]['name']} 进行语音合成")
        
        try:
            if engine == 'edge_tts':
                return await self.synthesize_with_edge_tts(text, language, voice)
            elif engine == 'pyttsx3':
                return self.synthesize_with_pyttsx3(text, language)
            elif engine == 'gtts':
                return self.synthesize_with_gtts(text, language)
            elif engine == 'system':
                return self.synthesize_with_system_tts(text, language)
            else:
                raise Exception(f"Unknown engine: {engine}")
                
        except Exception as e:
            logger.error(f"TTS引擎 {engine} 合成失败: {e}")
            
            # 尝试回退到其他引擎
            for fallback_engine in self.available_engines.keys():
                if fallback_engine != engine:
                    logger.info(f"尝试回退到 {fallback_engine}")
                    try:
                        if fallback_engine == 'edge_tts':
                            return await self.synthesize_with_edge_tts(text, language)
                        elif fallback_engine == 'pyttsx3':
                            return self.synthesize_with_pyttsx3(text, language)
                        elif fallback_engine == 'gtts':
                            return self.synthesize_with_gtts(text, language)
                        elif fallback_engine == 'system':
                            return self.synthesize_with_system_tts(text, language)
                    except Exception:
                        continue
            
            raise Exception("All TTS engines failed")
    
    def get_available_engines(self) -> Dict:
        """获取可用TTS引擎信息"""
        return self.available_engines
    
    def get_available_voices(self, engine: str) -> List:
        """获取指定引擎的可用声音"""
        if engine in self.available_engines:
            return self.available_engines[engine].get('voices', [])
        return []


# 辅助函数
def install_tts_dependencies():
    """安装TTS相关依赖"""
    dependencies = [
        "edge-tts",
        "pyttsx3", 
        "gtts",
        "pydub"
    ]
    
    for dep in dependencies:
        try:
            __import__(dep.replace('-', '_'))
            logger.info(f"✅ {dep} already installed")
        except ImportError:
            try:
                logger.info(f"📦 Installing {dep}...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
            except Exception as e:
                logger.warning(f"Failed to install {dep}: {e}")


# 使用示例
if __name__ == "__main__":
    async def test_real_tts():
        # 安装依赖
        install_tts_dependencies()
        
        # 创建TTS服务
        tts = RealTTSService()
        
        print("🎵 可用的TTS引擎:")
        for engine, info in tts.get_available_engines().items():
            print(f"  • {info['name']} ({engine}) - 质量: {info['quality']}")
        
        # 测试合成
        if tts.available_engines:
            test_text = "你好，这是真正的TTS语音合成测试。"
            try:
                output_path = await tts.synthesize(test_text, language="zh")
                print(f"✅ 测试合成完成: {output_path}")
            except Exception as e:
                print(f"❌ 测试失败: {e}")
    
    # 运行测试
    asyncio.run(test_real_tts())