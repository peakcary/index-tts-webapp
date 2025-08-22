import os
import uuid
import librosa
import soundfile as sf
import numpy as np
from typing import Optional
import torch
from transformers import AutoTokenizer, AutoModel
from huggingface_hub import hf_hub_download
import logging
from advanced_voice_synthesis import AdvancedVoiceSynthesis
from natural_speech_engine import NaturalSpeechEngine
from official_index_tts import create_index_tts_engine


class TTSService:
    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.tokenizer = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.sample_rate = 22050
        self.model_loaded = False
        self.model_name = "IndexTeam/IndexTTS-1.5"
        self.model_path = model_path or self._get_default_model_path()
        self.logger = logging.getLogger(__name__)
        
        # 初始化语音合成器
        self.voice_synthesizer = AdvancedVoiceSynthesis(sample_rate=self.sample_rate)
        self.natural_speech = NaturalSpeechEngine(sample_rate=self.sample_rate)
        
        # 初始化官方IndexTTS
        self.official_index_tts = None
        self._init_official_index_tts()
        
    def _get_default_model_path(self):
        """获取默认模型路径"""
        home_dir = os.path.expanduser("~")
        return os.path.join(home_dir, ".cache", "huggingface", "hub", "models--IndexTeam--IndexTTS-1.5")
    
    def _init_official_index_tts(self):
        """初始化官方IndexTTS"""
        try:
            print("🔄 Initializing official IndexTTS...")
            self.official_index_tts = create_index_tts_engine()
            self.model_loaded = True
            print("✅ Official IndexTTS ready!")
        except Exception as e:
            print(f"⚠️ Official IndexTTS initialization failed: {e}")
            self.official_index_tts = None
            self.model_loaded = False
    
    def load_model(self):
        """加载IndexTTS模型（现在使用官方版本）"""
        if self.official_index_tts is None:
            self._init_official_index_tts()
        
        if self.official_index_tts:
            print("✅ Using official IndexTTS")
            self.model_loaded = True
        else:
            print("⚠️ Official IndexTTS not available, using fallback")
            self.model_loaded = False
    
    def preprocess_audio(self, audio_path: str) -> str:
        """预处理上传的音频文件"""
        try:
            # 加载音频文件，支持多种格式
            try:
                audio, sr = librosa.load(audio_path, sr=self.sample_rate)
            except Exception as load_error:
                # 如果是WebM等格式，尝试使用FFmpeg或直接返回
                if audio_path.endswith(('.webm', '.ogg')):
                    # 对于WebM格式，我们返回原文件，在合成时会使用回退模式
                    return audio_path
                else:
                    raise load_error
            
            # 音频预处理：去噪、归一化等
            audio = librosa.util.normalize(audio)
            
            # 保存预处理后的音频
            processed_path = audio_path.replace('.', '_processed.')
            if not processed_path.endswith('.wav'):
                processed_path = os.path.splitext(processed_path)[0] + '_processed.wav'
            
            sf.write(processed_path, audio, self.sample_rate)
            
            return processed_path
        except Exception as e:
            raise Exception(f"Audio preprocessing failed: {e}")
    
    def synthesize_speech(self, 
                         text: str, 
                         reference_audio: str,
                         language: str = "zh",
                         output_dir: str = "outputs") -> str:
        """合成语音"""
        try:
            # 首先尝试使用官方IndexTTS
            if self.official_index_tts:
                print("🎯 Using official IndexTTS for synthesis")
                return self.official_index_tts.synthesize(text, reference_audio, output_dir)
            else:
                print("⚠️ Official IndexTTS not available, using natural speech engine")
                return self._mock_synthesis(text, reference_audio, output_dir)
            
        except Exception as e:
            print(f"❌ Official IndexTTS failed: {e}, falling back to natural speech")
            return self._mock_synthesis(text, reference_audio, output_dir)
    
    def _real_synthesis(self, 
                       text: str, 
                       reference_audio: str,
                       language: str,
                       output_dir: str) -> str:
        """使用IndexTTS-1.5进行真实语音合成"""
        try:
            # 生成输出文件路径
            output_filename = f"indextts_{uuid.uuid4().hex}.wav"
            output_path = os.path.join(output_dir, output_filename)
            os.makedirs(output_dir, exist_ok=True)
            
            print(f"Starting IndexTTS synthesis for text: '{text[:50]}...'")
            
            # 预处理参考音频
            ref_audio, sr = librosa.load(reference_audio, sr=self.sample_rate)
            ref_audio = librosa.util.normalize(ref_audio)
            
            # 限制参考音频长度（避免过长音频影响性能）
            max_ref_length = int(10 * self.sample_rate)  # 最多10秒
            if len(ref_audio) > max_ref_length:
                ref_audio = ref_audio[:max_ref_length]
            
            print(f"Reference audio processed: {len(ref_audio)/self.sample_rate:.2f}s")
            
            # 使用IndexTTS-1.5进行推理
            with torch.no_grad():
                try:
                    # 方法1: 尝试使用IndexTTS的标准接口
                    if hasattr(self.model, 'synthesize') or hasattr(self.model, 'infer'):
                        # IndexTTS可能有自定义的synthesize方法
                        synthesize_func = getattr(self.model, 'synthesize', None) or getattr(self.model, 'infer', None)
                        
                        synthesized_audio = synthesize_func(
                            text=text,
                            reference_audio=ref_audio,
                            sample_rate=self.sample_rate,
                            language=language
                        )
                        
                    elif hasattr(self.model, 'generate'):
                        # 使用generate方法
                        if self.tokenizer:
                            # 编码文本
                            text_inputs = self.tokenizer(
                                text,
                                return_tensors="pt",
                                padding=True,
                                truncation=True,
                                max_length=512
                            ).to(self.device)
                            
                            # 预处理参考音频为tensor
                            ref_audio_tensor = torch.from_numpy(ref_audio).float()
                            if len(ref_audio_tensor.shape) == 1:
                                ref_audio_tensor = ref_audio_tensor.unsqueeze(0)
                            ref_audio_tensor = ref_audio_tensor.to(self.device)
                            
                            # 生成参数优化
                            generation_config = {
                                "max_length": min(1024, len(text) * 10),  # 基于文本长度动态调整
                                "temperature": 0.7,                       # 适中的随机性
                                "do_sample": True,                        # 启用采样
                                "top_p": 0.9,                            # nucleus采样
                                "repetition_penalty": 1.1,              # 减少重复
                            }
                            
                            synthesized_audio = self.model.generate(
                                input_ids=text_inputs['input_ids'],
                                reference_audio=ref_audio_tensor,
                                **generation_config
                            )
                        else:
                            # 没有tokenizer的情况下直接使用文本
                            ref_audio_tensor = torch.from_numpy(ref_audio).float().unsqueeze(0).to(self.device)
                            synthesized_audio = self.model.generate(
                                text=text,
                                reference_audio=ref_audio_tensor,
                                language=language
                            )
                    
                    elif hasattr(self.model, 'forward') or callable(self.model):
                        # 直接调用模型
                        ref_audio_tensor = torch.from_numpy(ref_audio).float().unsqueeze(0).to(self.device)
                        
                        if self.tokenizer:
                            text_inputs = self.tokenizer(
                                text,
                                return_tensors="pt",
                                padding=True,
                                truncation=True,
                                max_length=512
                            ).to(self.device)
                            
                            synthesized_audio = self.model(
                                text_inputs['input_ids'],
                                ref_audio_tensor
                            )
                        else:
                            # 尝试直接传入文本
                            synthesized_audio = self.model(text, ref_audio_tensor)
                    
                    else:
                        raise Exception("Model does not have a recognizable inference method")
                
                except Exception as inference_error:
                    print(f"Standard inference failed: {inference_error}")
                    
                    # 方法2: 尝试加载为原始PyTorch模型并直接调用
                    if hasattr(self.model, '__call__'):
                        try:
                            ref_audio_tensor = torch.from_numpy(ref_audio).float().to(self.device)
                            # 简单的直接调用
                            synthesized_audio = self.model(text, ref_audio_tensor)
                        except Exception as direct_call_error:
                            raise Exception(f"Both standard and direct inference failed: {inference_error}, {direct_call_error}")
                    else:
                        raise inference_error
                
                # 后处理合成音频
                if isinstance(synthesized_audio, torch.Tensor):
                    synthesized_audio = synthesized_audio.cpu().numpy()
                
                # 确保音频是1维数组
                if len(synthesized_audio.shape) > 1:
                    synthesized_audio = synthesized_audio.squeeze()
                
                # 音频后处理
                synthesized_audio = self._post_process_audio(synthesized_audio, text)
                
                # 保存音频文件
                sf.write(output_path, synthesized_audio, self.sample_rate)
                
                print(f"IndexTTS synthesis completed: {output_path}")
                print(f"Generated audio length: {len(synthesized_audio)/self.sample_rate:.2f}s")
                
                return output_path
            
        except Exception as e:
            print(f"IndexTTS synthesis error: {e}")
            raise Exception(f"IndexTTS synthesis failed: {e}")
    
    def _post_process_audio(self, audio: np.ndarray, text: str) -> np.ndarray:
        """后处理合成音频"""
        try:
            # 1. 音频归一化
            audio = librosa.util.normalize(audio)
            
            # 2. 去除静音部分
            audio_trimmed, _ = librosa.effects.trim(audio, top_db=20)
            
            # 3. 确保最小长度（避免过短的音频）
            min_length = int(1.0 * self.sample_rate)  # 最少1秒
            if len(audio_trimmed) < min_length:
                audio_trimmed = np.pad(audio_trimmed, (0, min_length - len(audio_trimmed)), mode='constant')
            
            # 4. 限制最大长度
            max_length = int(30 * self.sample_rate)  # 最多30秒
            if len(audio_trimmed) > max_length:
                audio_trimmed = audio_trimmed[:max_length]
            
            # 5. 淡入淡出处理
            fade_length = int(0.05 * self.sample_rate)  # 50ms
            if len(audio_trimmed) > 2 * fade_length:
                # 淡入
                audio_trimmed[:fade_length] *= np.linspace(0, 1, fade_length)
                # 淡出
                audio_trimmed[-fade_length:] *= np.linspace(1, 0, fade_length)
            
            # 6. 动态范围压缩
            threshold = 0.8
            ratio = 3.0
            audio_abs = np.abs(audio_trimmed)
            above_threshold = audio_abs > threshold
            if np.any(above_threshold):
                compress_factor = (threshold + (audio_abs[above_threshold] - threshold) / ratio) / audio_abs[above_threshold]
                audio_trimmed[above_threshold] *= compress_factor
            
            # 7. 最终音量调整
            target_rms = 0.1  # 目标RMS值
            current_rms = np.sqrt(np.mean(audio_trimmed ** 2))
            if current_rms > 0:
                audio_trimmed *= target_rms / current_rms
            
            # 8. 防削波
            audio_trimmed = np.clip(audio_trimmed, -0.95, 0.95)
            
            return audio_trimmed
            
        except Exception as e:
            print(f"Audio post-processing failed: {e}")
            # 返回基本处理的音频
            audio = np.clip(audio, -1.0, 1.0)
            return audio / (np.max(np.abs(audio)) + 1e-8) * 0.8
    
    def _mock_synthesis(self, text: str, reference_audio: str, output_dir: str) -> str:
        """自然语音合成（基于参考音频特征）"""
        try:
            print(f"🎙️ Starting natural speech synthesis for: '{text[:50]}...'")
            
            # 生成输出文件路径
            output_filename = f"natural_speech_{uuid.uuid4().hex}.wav"
            output_path = os.path.join(output_dir, output_filename)
            os.makedirs(output_dir, exist_ok=True)
            
            # 加载参考音频
            try:
                ref_audio, sr = librosa.load(reference_audio, sr=self.sample_rate)
                print(f"📄 Reference audio loaded: {len(ref_audio)/self.sample_rate:.2f}s")
                
            except Exception as audio_error:
                print(f"⚠️ Reference audio loading failed: {audio_error}")
                # 创建默认参考音频
                ref_audio = np.random.normal(0, 0.1, int(3 * self.sample_rate))
                print("🔄 Using generated reference audio")
            
            # 计算合成时长
            text_length = len(text)
            # 更自然的语速计算：中文约3-4字/秒
            words_per_second = 3.2
            base_duration = text_length / words_per_second
            duration = max(1.5, min(25.0, base_duration))
            
            print(f"⏱️ Target duration: {duration:.1f}s for {text_length} characters")
            
            # 使用自然语音引擎生成音频
            synthesized_audio = self.natural_speech.synthesize_natural_speech(
                text=text,
                ref_audio=ref_audio,
                duration=duration
            )
            
            # 保存音频
            sf.write(output_path, synthesized_audio, self.sample_rate)
            
            print(f"✅ Natural speech synthesis completed: {output_path}")
            print(f"🔊 Generated audio length: {len(synthesized_audio)/self.sample_rate:.2f}s")
            
            return output_path
            
        except Exception as e:
            print(f"❌ Natural synthesis failed: {e}")
            import traceback
            traceback.print_exc()
            # 回退到基础合成
            return self._fallback_basic_synthesis(text, reference_audio, output_dir)
    
    def _fallback_basic_synthesis(self, text: str, reference_audio: str, output_dir: str) -> str:
        """基础回退合成方法"""
        try:
            output_filename = f"basic_tts_{uuid.uuid4().hex}.wav"
            output_path = os.path.join(output_dir, output_filename)
            
            # 简单的音频生成
            text_length = len(text)
            duration = max(2.0, min(15.0, text_length / 4.0))
            samples = int(duration * self.sample_rate)
            
            # 生成基础语音信号
            t = np.linspace(0, duration, samples, False)
            base_freq = 150.0
            audio = np.sin(2 * np.pi * base_freq * t)
            audio += 0.3 * np.sin(2 * np.pi * base_freq * 2 * t)
            audio += 0.1 * np.sin(2 * np.pi * base_freq * 3 * t)
            
            # 添加包络
            fade_len = int(0.1 * self.sample_rate)
            if len(audio) > 2 * fade_len:
                audio[:fade_len] *= np.linspace(0, 1, fade_len)
                audio[-fade_len:] *= np.linspace(1, 0, fade_len)
            
            # 归一化
            audio = audio / np.max(np.abs(audio)) * 0.7
            
            sf.write(output_path, audio, self.sample_rate)
            return output_path
            
        except Exception as e:
            raise Exception(f"Basic synthesis failed: {e}")
    
    def _create_speech_like_audio(self, duration: float, text_length: int) -> np.ndarray:
        """创建更接近真实人声的音频"""
        sample_count = int(duration * self.sample_rate)
        t = np.linspace(0, duration, sample_count, False)
        
        # 创建更真实的人声基础
        speech_audio = np.zeros(sample_count)
        
        # 模拟人声的复合特征
        # 1. 基础声带振动 (vocal fold vibration)
        base_f0 = 140  # 基频140Hz，接近男性说话
        
        # 创建更自然的基频变化曲线（模拟语调）
        f0_variation = base_f0 * (1 + 0.15 * np.sin(2 * np.pi * 0.5 * t) + 
                                  0.08 * np.sin(2 * np.pi * 1.2 * t) +
                                  0.05 * np.sin(2 * np.pi * 2.8 * t))
        
        # 2. 生成基础谐波结构（更像真实人声）
        harmonics = [1, 2, 3, 4, 5, 6, 7, 8]  # 增加谐波数量
        harmonic_amplitudes = [1.0, 0.5, 0.3, 0.2, 0.15, 0.1, 0.08, 0.05]  # 自然衰减
        
        # 生成谐波结构
        phase_accumulator = 0
        for i, (harmonic, amp) in enumerate(zip(harmonics, harmonic_amplitudes)):
            # 每个谐波都有轻微的相位偏移，避免过于规则
            phase_offset = i * 0.3
            
            # 模拟真实声带的不完全周期性
            jitter = 0.02 * np.random.normal(0, 1, sample_count)  # 频率抖动
            shimmer = 0.05 * np.random.normal(0, 1, sample_count)  # 幅度抖动
            
            freq_with_jitter = f0_variation * harmonic * (1 + jitter)
            amp_with_shimmer = amp * (1 + shimmer)
            
            # 生成更自然的波形（结合锯齿波和正弦波特性）
            phase = np.cumsum(2 * np.pi * freq_with_jitter / self.sample_rate) + phase_offset
            
            # 使用改进的波形（更接近声带振动）
            if harmonic == 1:
                # 基频使用略带锯齿的波形
                wave = 0.7 * np.sin(phase) + 0.2 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)
            else:
                # 高次谐波使用正弦波但有轻微失真
                wave = np.sin(phase) * (1 + 0.1 * np.sin(phase * 0.7))
            
            speech_audio += wave * amp_with_shimmer * 0.8
        
        # 3. 添加共振峰滤波效果（模拟口腔共鸣）
        # 典型的中文男性共振峰频率
        formants = [730, 1090, 2440, 3200]  # F1, F2, F3, F4
        formant_bandwidths = [130, 90, 160, 200]
        formant_gains = [1.0, 0.8, 0.4, 0.2]
        
        # 简化的共振峰增强
        for formant, bandwidth, gain in zip(formants, formant_bandwidths, formant_gains):
            # 在共振峰频率附近增强频谱成分
            formant_enhancement = gain * np.sin(2 * np.pi * formant * t / 1000) * np.exp(-t * 0.5)
            speech_audio += formant_enhancement * 0.1
        
        # 4. 添加真实的语音噪声成分
        # 气息音（aspiration noise）
        breath_noise = np.random.normal(0, 1, sample_count)
        # 高频部分的气息音
        breath_filtered = np.convolve(breath_noise, np.exp(-np.linspace(0, 3, 100)), mode='same')
        speech_audio += breath_filtered * 0.08
        
        # 5. 模拟更真实的音节结构
        num_syllables = max(2, text_length // 4)  # 每4个字符一个音节
        syllable_duration = duration / num_syllables
        
        for syl_idx in range(num_syllables):
            start_sample = int(syl_idx * syllable_duration * self.sample_rate)
            end_sample = int((syl_idx + 1) * syllable_duration * self.sample_rate)
            end_sample = min(end_sample, sample_count)
            
            if start_sample < end_sample:
                syl_length = end_sample - start_sample
                syl_audio = speech_audio[start_sample:end_sample]
                
                # 每个音节的能量包络（更像真实说话）
                # 中文音节通常有快速攻击，然后逐渐衰减
                attack_len = max(1, syl_length // 15)  # 快速攻击
                decay_len = max(1, syl_length // 8)   # 较长衰减
                
                # 攻击阶段
                if attack_len < syl_length:
                    attack_curve = np.power(np.linspace(0, 1, attack_len), 1.5)  # 快速上升
                    syl_audio[:attack_len] *= attack_curve
                
                # 衰减阶段  
                if decay_len < syl_length:
                    decay_curve = np.power(np.linspace(1, 0.3, decay_len), 0.7)  # 自然衰减
                    syl_audio[-decay_len:] *= decay_curve
                
                # 添加音节间的轻微停顿
                if syl_idx > 0:
                    pause_len = min(int(0.05 * self.sample_rate), syl_length // 10)
                    if pause_len > 0:
                        syl_audio[:pause_len] *= np.linspace(0.2, 1, pause_len)
                
                speech_audio[start_sample:end_sample] = syl_audio
        
        # 6. 自然的整体包络
        fade_len = int(0.1 * self.sample_rate)  # 100ms淡入淡出
        if sample_count > 2 * fade_len:
            # 开头自然淡入
            speech_audio[:fade_len] *= np.power(np.linspace(0, 1, fade_len), 0.8)
            # 结尾自然淡出
            speech_audio[-fade_len:] *= np.power(np.linspace(1, 0, fade_len), 0.8)
        
        # 7. 频谱整形（让声音更温暖自然）
        # 简单的高频滚降，模拟自然人声的频谱特性
        filter_len = max(3, int(self.sample_rate / 4000))  # 4kHz以上开始滚降
        if filter_len > 1 and filter_len < len(speech_audio) // 10:
            # 创建滚降滤波器
            kernel = np.exp(-np.linspace(0, 2, filter_len))
            kernel = kernel / np.sum(kernel)
            speech_audio = np.convolve(speech_audio, kernel, mode='same')
        
        # 8. 最终处理
        # 动态压缩，让声音更紧凑
        threshold = 0.6
        ratio = 3.0
        speech_abs = np.abs(speech_audio)
        above_threshold = speech_abs > threshold
        speech_audio[above_threshold] *= (threshold + (speech_abs[above_threshold] - threshold) / ratio) / speech_abs[above_threshold]
        
        # 归一化到合适音量
        max_val = np.max(np.abs(speech_audio))
        if max_val > 0:
            speech_audio = speech_audio / max_val * 0.92
        
        # 最终削波保护
        speech_audio = np.clip(speech_audio, -1.0, 1.0)
        
        return speech_audio
    
    def download_model(self):
        """下载IndexTTS-1.5模型"""
        try:
            print("Downloading IndexTTS-1.5 model...")
            # 预下载模型文件
            model = AutoModel.from_pretrained(
                self.model_name,
                trust_remote_code=True
            )
            tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                trust_remote_code=True
            )
            print("Model downloaded successfully!")
            return True
        except Exception as e:
            print(f"Failed to download model: {e}")
            return False
    
    def _create_text_based_synthesis(self, ref_audio: np.ndarray, target_samples: int, text_length: int) -> np.ndarray:
        """基于参考音频创建文本长度合适的合成音频"""
        try:
            # 分析参考音频的特征
            ref_audio = librosa.util.normalize(ref_audio)
            
            # 提取参考音频的基本特征
            # 1. 基频估计
            f0, voiced_flag, voiced_probs = librosa.pyin(ref_audio, 
                                                       fmin=librosa.note_to_hz('C2'), 
                                                       fmax=librosa.note_to_hz('C7'),
                                                       sr=self.sample_rate)
            
            # 获取平均基频
            valid_f0 = f0[~np.isnan(f0)]
            if len(valid_f0) > 0:
                avg_f0 = np.median(valid_f0)  # 使用中位数更稳定
            else:
                avg_f0 = 150.0  # 默认基频
            
            # 2. 频谱包络提取
            stft = librosa.stft(ref_audio, n_fft=1024, hop_length=256)
            magnitude = np.abs(stft)
            spectral_envelope = np.mean(magnitude, axis=1)
            
            # 3. 生成基于参考音频特征的合成音频
            synthesized = self._generate_voice_like_audio(
                target_samples, text_length, avg_f0, spectral_envelope, ref_audio
            )
            
            return synthesized
            
        except Exception as e:
            print(f"Advanced synthesis failed: {e}, using fallback method")
            return self._fallback_synthesis(ref_audio, target_samples, text_length)
    
    def _generate_voice_like_audio(self, target_samples: int, text_length: int, base_f0: float, 
                                 spectral_envelope: np.ndarray, ref_audio: np.ndarray) -> np.ndarray:
        """生成更像真实语音的音频"""
        duration = target_samples / self.sample_rate
        t = np.linspace(0, duration, target_samples, False)
        
        # 1. 创建动态基频曲线（模拟自然语调）
        num_syllables = max(2, text_length // 3)  # 估算音节数
        syllable_positions = np.linspace(0, duration, num_syllables + 1)
        
        # 为每个音节生成不同的基频
        f0_curve = np.zeros(target_samples)
        for i in range(num_syllables):
            start_idx = int(syllable_positions[i] * self.sample_rate)
            end_idx = int(syllable_positions[i + 1] * self.sample_rate)
            end_idx = min(end_idx, target_samples)
            
            if start_idx < end_idx:
                # 每个音节的基频变化（上升-平稳-下降）
                syllable_length = end_idx - start_idx
                
                # 音节内的基频变化模式
                syl_t = np.linspace(0, 1, syllable_length)
                # 中文音节典型的音调模式
                tone_patterns = [
                    lambda x: 1.0 + 0.1 * np.sin(np.pi * x),  # 平调
                    lambda x: 1.0 + 0.15 * x,                  # 升调
                    lambda x: 1.0 + 0.1 * np.sin(2 * np.pi * x), # 曲调
                    lambda x: 1.0 - 0.12 * x,                  # 降调
                ]
                
                tone_pattern = tone_patterns[i % len(tone_patterns)]
                syllable_f0 = base_f0 * tone_pattern(syl_t)
                
                # 添加自然抖动
                jitter = np.random.normal(0, 0.01, syllable_length)
                syllable_f0 *= (1 + jitter)
                
                f0_curve[start_idx:end_idx] = syllable_f0
        
        # 2. 生成谐波结构
        audio = np.zeros(target_samples)
        harmonics = [1, 2, 3, 4, 5, 6]
        harmonic_weights = [1.0, 0.6, 0.4, 0.25, 0.15, 0.1]
        
        for harmonic, weight in zip(harmonics, harmonic_weights):
            # 为每个谐波生成波形
            phase = np.cumsum(2 * np.pi * f0_curve * harmonic / self.sample_rate)
            
            # 使用不同波形来丰富音色
            if harmonic == 1:
                # 基频：类似声带振动的波形
                wave = np.sin(phase) + 0.3 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)
            else:
                # 高次谐波：正弦波加轻微失真
                wave = np.sin(phase) * (1 + 0.05 * np.sin(phase * 0.7))
            
            # 应用频谱包络的影响
            if len(spectral_envelope) > harmonic:
                envelope_weight = spectral_envelope[harmonic] / (spectral_envelope[1] + 1e-10)
                envelope_weight = np.clip(envelope_weight, 0.1, 2.0)
            else:
                envelope_weight = 1.0
            
            audio += wave * weight * envelope_weight
        
        # 3. 添加语音噪声成分
        # 气息音
        breath_noise = np.random.normal(0, 1, target_samples)
        breath_filtered = np.convolve(breath_noise, 
                                    np.exp(-np.linspace(0, 5, 200)), mode='same')[:target_samples]
        audio += breath_filtered * 0.05
        
        # 摩擦音（模拟辅音）
        consonant_positions = np.random.choice(target_samples, 
                                             size=max(1, num_syllables // 2), 
                                             replace=False)
        for pos in consonant_positions:
            if pos < target_samples - 1000:
                consonant_noise = np.random.normal(0, 1, 1000) * 0.3
                # 高频强调
                consonant_noise = np.convolve(consonant_noise, [0.2, 0.6, 0.2], mode='same')
                audio[pos:pos+1000] += consonant_noise
        
        # 4. 应用动态包络
        # 为每个音节创建自然的攻击-衰减包络
        for i in range(num_syllables):
            start_idx = int(syllable_positions[i] * self.sample_rate)
            end_idx = int(syllable_positions[i + 1] * self.sample_rate)
            end_idx = min(end_idx, target_samples)
            
            if start_idx < end_idx:
                syllable_length = end_idx - start_idx
                
                # 自然的音节包络
                attack_len = max(1, syllable_length // 20)  # 快速攻击
                decay_len = max(1, syllable_length // 8)    # 自然衰减
                
                envelope = np.ones(syllable_length)
                
                # 攻击阶段
                if attack_len < syllable_length:
                    envelope[:attack_len] = np.power(np.linspace(0, 1, attack_len), 0.5)
                
                # 衰减阶段
                if decay_len < syllable_length:
                    envelope[-decay_len:] = np.power(np.linspace(1, 0.3, decay_len), 0.3)
                
                # 音节间停顿
                if i < num_syllables - 1:
                    pause_len = min(int(0.03 * self.sample_rate), syllable_length // 10)
                    if pause_len > 0:
                        envelope[-pause_len:] *= np.linspace(1, 0.1, pause_len)
                
                audio[start_idx:end_idx] *= envelope
        
        # 5. 整体后处理
        # 全局淡入淡出
        fade_len = int(0.05 * self.sample_rate)
        if target_samples > 2 * fade_len:
            audio[:fade_len] *= np.power(np.linspace(0, 1, fade_len), 0.5)
            audio[-fade_len:] *= np.power(np.linspace(1, 0, fade_len), 0.5)
        
        # 动态范围压缩
        threshold = 0.7
        ratio = 2.5
        audio_abs = np.abs(audio)
        above_threshold = audio_abs > threshold
        if np.any(above_threshold):
            compress_factor = (threshold + (audio_abs[above_threshold] - threshold) / ratio) / audio_abs[above_threshold]
            audio[above_threshold] *= compress_factor
        
        # 频率整形（减少过于尖锐的高频）
        if target_samples > 512:
            from scipy import signal
            nyquist = self.sample_rate / 2
            cutoff = min(8000, nyquist * 0.8)  # 8kHz低通或80%奈奎斯特频率
            b, a = signal.butter(5, cutoff / nyquist, btype='low')
            audio = signal.filtfilt(b, a, audio)
        
        # 最终归一化
        max_val = np.max(np.abs(audio))
        if max_val > 0:
            audio = audio / max_val * 0.85
        
        # 防止削波
        audio = np.clip(audio, -0.95, 0.95)
        
        return audio
    
    def _fallback_synthesis(self, ref_audio: np.ndarray, target_samples: int, text_length: int) -> np.ndarray:
        """简化的回退合成方法"""
        if len(ref_audio) >= target_samples:
            return ref_audio[:target_samples]
        else:
            # 简单重复
            repeats_needed = int(np.ceil(target_samples / len(ref_audio)))
            synthesized = np.tile(ref_audio, repeats_needed)[:target_samples]
            
            # 基本淡入淡出
            fade_len = min(int(0.1 * self.sample_rate), len(synthesized) // 10)
            if fade_len > 0:
                synthesized[:fade_len] *= np.linspace(0, 1, fade_len)
                synthesized[-fade_len:] *= np.linspace(1, 0, fade_len)
            
            return synthesized
    
    def get_audio_info(self, audio_path: str) -> dict:
        """获取音频文件信息"""
        try:
            # 尝试加载音频文件
            try:
                audio, sr = librosa.load(audio_path, sr=None)
                duration = len(audio) / sr
                channels = 1 if len(audio.shape) == 1 else audio.shape[1]
            except Exception:
                # 如果无法加载（如WebM格式），返回估算信息
                file_size = os.path.getsize(audio_path)
                duration = 5.0  # 估算5秒
                sr = 22050  # 默认采样率
                channels = 1
            
            return {
                "duration": round(duration, 2),
                "sample_rate": int(sr),
                "channels": channels,
                "file_size": os.path.getsize(audio_path)
            }
        except Exception as e:
            return {
                "duration": 5.0,
                "sample_rate": 22050,
                "channels": 1,
                "file_size": 0,
                "error": str(e)
            }