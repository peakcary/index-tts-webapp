#!/usr/bin/env python3
"""
真实TTS引擎 - 使用成熟的TTS库实现真正的语音合成
"""

import os
import uuid
import numpy as np
import librosa
import soundfile as sf
from typing import Optional
import tempfile
import subprocess

class RealTTSEngine:
    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
        self.tts_method = self._detect_available_tts()
        print(f"🎯 Selected TTS method: {self.tts_method}")
        
    def _detect_available_tts(self) -> str:
        """检测可用的TTS方法"""
        try:
            # 尝试导入 Coqui TTS
            from TTS.api import TTS
            print("✅ Coqui TTS available")
            return "coqui"
        except ImportError:
            pass
        
        try:
            # 尝试导入 edge-tts
            import edge_tts
            print("✅ Edge TTS available") 
            return "edge"
        except ImportError:
            pass
        
        try:
            # 尝试导入 gTTS
            from gtts import gTTS
            print("✅ gTTS available")
            return "gtts"
        except ImportError:
            pass
        
        print("⚠️ No TTS library available, using system TTS")
        return "system"
    
    def synthesize_speech(self, text: str, reference_audio: str, language: str = "zh", output_dir: str = "outputs") -> str:
        """使用真实TTS合成语音"""
        print(f"🎤 Starting real TTS synthesis: {self.tts_method}")
        
        output_filename = f"real_tts_{uuid.uuid4().hex}.wav"
        output_path = os.path.join(output_dir, output_filename)
        os.makedirs(output_dir, exist_ok=True)
        
        if self.tts_method == "coqui":
            return self._synthesize_with_coqui(text, reference_audio, output_path, language)
        elif self.tts_method == "edge":
            return self._synthesize_with_edge(text, output_path, language)
        elif self.tts_method == "gtts":
            return self._synthesize_with_gtts(text, output_path, language)
        else:
            return self._synthesize_with_system(text, output_path)
    
    def _synthesize_with_coqui(self, text: str, reference_audio: str, output_path: str, language: str) -> str:
        """使用Coqui TTS进行语音克隆"""
        try:
            from TTS.api import TTS
            
            # 选择适合的模型
            if language.startswith("zh"):
                # 中文语音克隆模型
                model_names = [
                    "tts_models/zh-CN/baker/tacotron2-DDC-GST",
                    "tts_models/multilingual/multi-dataset/your_tts",
                    "tts_models/multilingual/multi-dataset/xtts_v2"
                ]
            else:
                # 英文语音克隆模型
                model_names = [
                    "tts_models/en/vctk/vits",
                    "tts_models/multilingual/multi-dataset/xtts_v2"
                ]
            
            tts = None
            for model_name in model_names:
                try:
                    print(f"🔄 Trying model: {model_name}")
                    tts = TTS(model_name)
                    print(f"✅ Model loaded: {model_name}")
                    break
                except Exception as e:
                    print(f"❌ Model failed: {model_name} - {e}")
                    continue
            
            if tts is None:
                raise Exception("No suitable Coqui TTS model available")
            
            # 使用语音克隆功能
            if hasattr(tts, 'tts_to_file') and reference_audio:
                print("🎯 Using voice cloning mode")
                tts.tts_to_file(
                    text=text,
                    speaker_wav=reference_audio,
                    file_path=output_path,
                    language=language if language.startswith("en") else None
                )
            else:
                print("🎯 Using standard TTS mode")
                tts.tts_to_file(text=text, file_path=output_path)
            
            print(f"✅ Coqui TTS synthesis completed: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"❌ Coqui TTS failed: {e}")
            raise e
    
    def _synthesize_with_edge(self, text: str, output_path: str, language: str) -> str:
        """使用Edge TTS合成"""
        try:
            import edge_tts
            import asyncio
            
            # 选择合适的语音
            if language.startswith("zh"):
                voices = [
                    "zh-CN-XiaoxiaoNeural",  # 女性，自然
                    "zh-CN-YunxiNeural",     # 男性，自然
                    "zh-CN-XiaoyiNeural",    # 女性，活泼
                    "zh-CN-YunjianNeural"    # 男性，沉稳
                ]
            else:
                voices = [
                    "en-US-AriaNeural",      # 女性，自然
                    "en-US-GuyNeural",       # 男性，自然
                    "en-US-JennyNeural",     # 女性，友好
                    "en-US-DavisNeural"      # 男性，清晰
                ]
            
            async def _synthesize():
                voice = voices[0]  # 使用第一个可用语音
                communicate = edge_tts.Communicate(text, voice)
                await communicate.save(output_path)
            
            # 运行异步合成
            asyncio.run(_synthesize())
            
            print(f"✅ Edge TTS synthesis completed: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"❌ Edge TTS failed: {e}")
            raise e
    
    def _synthesize_with_gtts(self, text: str, output_path: str, language: str) -> str:
        """使用gTTS合成"""
        try:
            from gtts import gTTS
            
            # 设置语言
            lang_code = "zh" if language.startswith("zh") else "en"
            
            # 创建gTTS对象
            tts = gTTS(text=text, lang=lang_code, slow=False)
            
            # 保存为临时MP3文件
            temp_mp3 = output_path.replace('.wav', '.mp3')
            tts.save(temp_mp3)
            
            # 转换为WAV格式
            self._convert_to_wav(temp_mp3, output_path)
            
            # 删除临时文件
            if os.path.exists(temp_mp3):
                os.remove(temp_mp3)
            
            print(f"✅ gTTS synthesis completed: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"❌ gTTS failed: {e}")
            raise e
    
    def _synthesize_with_system(self, text: str, output_path: str) -> str:
        """使用系统TTS（macOS say命令）"""
        try:
            print("🔄 Using system TTS (macOS say)")
            
            # 使用macOS的say命令
            temp_aiff = output_path.replace('.wav', '.aiff')
            
            # 执行say命令
            cmd = ["say", "-o", temp_aiff, text]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"say command failed: {result.stderr}")
            
            # 转换为WAV格式
            self._convert_to_wav(temp_aiff, output_path)
            
            # 删除临时文件
            if os.path.exists(temp_aiff):
                os.remove(temp_aiff)
            
            print(f"✅ System TTS synthesis completed: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"❌ System TTS failed: {e}")
            raise e
    
    def _convert_to_wav(self, input_path: str, output_path: str) -> None:
        """转换音频格式为WAV"""
        try:
            # 使用librosa加载和转换
            audio, sr = librosa.load(input_path, sr=self.sample_rate)
            sf.write(output_path, audio, self.sample_rate)
        except Exception as e:
            try:
                # 备用方案：使用ffmpeg
                cmd = ["ffmpeg", "-i", input_path, "-ar", str(self.sample_rate), "-ac", "1", "-y", output_path]
                subprocess.run(cmd, capture_output=True, check=True)
            except:
                # 最后备用：复制文件
                import shutil
                shutil.copy2(input_path, output_path)

class FallbackTTSEngine:
    """备用TTS引擎"""
    
    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
    
    def synthesize_speech(self, text: str, reference_audio: str, language: str = "zh", output_dir: str = "outputs") -> str:
        """备用合成方法"""
        print("🔄 Using fallback TTS engine")
        
        output_filename = f"fallback_tts_{uuid.uuid4().hex}.wav"
        output_path = os.path.join(output_dir, output_filename)
        os.makedirs(output_dir, exist_ok=True)
        
        # 生成基于文本长度的音频
        duration = max(2.0, len(text) / 3.0)  # 3字/秒
        samples = int(duration * self.sample_rate)
        
        # 生成更自然的合成音频
        t = np.linspace(0, duration, samples, False)
        
        # 基础频率（模拟人声）
        base_freq = 150.0
        
        # 创建多谐波信号
        audio = np.zeros(samples)
        harmonics = [1, 2, 3, 4, 5]
        amplitudes = [1.0, 0.6, 0.4, 0.2, 0.1]
        
        for harmonic, amp in zip(harmonics, amplitudes):
            freq = base_freq * harmonic
            # 添加轻微的频率调制（模拟语调变化）
            freq_mod = freq * (1 + 0.1 * np.sin(2 * np.pi * 0.5 * t))
            wave = np.sin(2 * np.pi * freq_mod * t) * amp
            audio += wave
        
        # 添加包络
        fade_len = int(0.1 * self.sample_rate)
        if len(audio) > 2 * fade_len:
            audio[:fade_len] *= np.linspace(0, 1, fade_len)
            audio[-fade_len:] *= np.linspace(1, 0, fade_len)
        
        # 归一化
        if np.max(np.abs(audio)) > 0:
            audio = audio / np.max(np.abs(audio)) * 0.8
        
        # 保存音频
        sf.write(output_path, audio, self.sample_rate)
        
        print(f"✅ Fallback TTS completed: {output_path}")
        return output_path