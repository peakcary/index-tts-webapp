#!/usr/bin/env python3
"""
自然语音合成引擎 - 生成真正接近人声的音频
"""

import numpy as np
import librosa
import soundfile as sf
from scipy import signal as scipy_signal
from typing import List, Tuple
import re

class NaturalSpeechEngine:
    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
        self.nyquist = sample_rate / 2
        
    def synthesize_natural_speech(self, text: str, ref_audio: np.ndarray, duration: float) -> np.ndarray:
        """生成自然的语音"""
        print(f"开始自然语音合成: 文本长度={len(text)}, 时长={duration:.1f}s")
        
        # 1. 分析参考音频
        voice_profile = self._analyze_voice_profile(ref_audio)
        
        # 2. 文本分析和分段
        segments = self._segment_text(text)
        
        # 3. 为每个分段生成音频
        audio_segments = []
        segment_durations = self._calculate_segment_durations(segments, duration)
        
        for i, (segment, seg_duration) in enumerate(zip(segments, segment_durations)):
            print(f"合成分段 {i+1}/{len(segments)}: '{segment}' ({seg_duration:.1f}s)")
            seg_audio = self._synthesize_segment(segment, voice_profile, seg_duration)
            audio_segments.append(seg_audio)
        
        # 4. 连接所有分段
        final_audio = self._concatenate_segments(audio_segments)
        
        # 5. 后处理
        final_audio = self._post_process_speech(final_audio, voice_profile)
        
        return final_audio
    
    def _analyze_voice_profile(self, audio: np.ndarray) -> dict:
        """分析声音特征档案"""
        profile = {}
        
        try:
            # 基频分析
            f0, voiced_flag, voiced_probs = librosa.pyin(
                audio, 
                fmin=librosa.note_to_hz('C2'), 
                fmax=librosa.note_to_hz('C7'),
                sr=self.sample_rate
            )
            
            valid_f0 = f0[~np.isnan(f0)]
            if len(valid_f0) > 5:
                profile['f0_mean'] = np.mean(valid_f0)
                profile['f0_std'] = np.std(valid_f0)
                profile['f0_min'] = np.percentile(valid_f0, 10)
                profile['f0_max'] = np.percentile(valid_f0, 90)
            else:
                profile.update({'f0_mean': 160, 'f0_std': 15, 'f0_min': 120, 'f0_max': 200})
            # 音色分析
            spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=self.sample_rate)
            profile['spectral_centroid'] = np.mean(spectral_centroid)
            
            # 声音粗糙度
            zcr = librosa.feature.zero_crossing_rate(audio)
            profile['roughness'] = np.mean(zcr)
            
            # RMS能量
            rms = librosa.feature.rms(y=audio)
            profile['energy_level'] = np.mean(rms)
            
        except Exception as e:
            print(f"声音分析失败: {e}, 使用默认值")
            profile = {
                'f0_mean': 160, 'f0_std': 15, 'f0_min': 120, 'f0_max': 200,
                'spectral_centroid': 2000, 'roughness': 0.1, 'energy_level': 0.15
            }
        
        return profile
    
    def _segment_text(self, text: str) -> List[str]:
        """智能分割文本为语音段"""
        # 按标点符号分割
        segments = re.split(r'[，。！？；,!?;]', text)
        segments = [seg.strip() for seg in segments if seg.strip()]
        
        # 如果段落太长，进一步分割
        final_segments = []
        for seg in segments:
            if len(seg) <= 15:  # 短段落直接使用
                final_segments.append(seg)
            else:
                # 长段落按词汇边界分割
                words = re.findall(r'\\S+', seg)
                current_chunk = []
                for word in words:
                    current_chunk.append(word)
                    if len(''.join(current_chunk)) >= 12:
                        final_segments.append(''.join(current_chunk))
                        current_chunk = []
                if current_chunk:
                    final_segments.append(''.join(current_chunk))
        
        return final_segments
    
    def _calculate_segment_durations(self, segments: List[str], total_duration: float) -> List[float]:
        """计算每个分段的时长"""
        total_chars = sum(len(seg) for seg in segments)
        durations = []
        
        for seg in segments:
            # 基于字符数按比例分配时长
            char_ratio = len(seg) / total_chars
            seg_duration = total_duration * char_ratio
            
            # 限制最小和最大时长
            seg_duration = max(0.5, min(4.0, seg_duration))
            durations.append(seg_duration)
        
        # 如果总时长不匹配，按比例调整
        actual_total = sum(durations)
        if actual_total != total_duration:
            scale_factor = total_duration / actual_total
            durations = [d * scale_factor for d in durations]
        
        return durations
    
    def _synthesize_segment(self, text: str, voice_profile: dict, duration: float) -> np.ndarray:
        """合成单个文本段"""
        samples = int(duration * self.sample_rate)
        
        # 1. 生成基础韵律
        prosody_curve = self._generate_prosody_curve(text, samples, voice_profile)
        
        # 2. 生成声带振动
        vocal_signal = self._generate_vocal_fold_vibration(prosody_curve, voice_profile)
        
        # 3. 添加语音动态
        dynamic_signal = self._add_speech_dynamics(vocal_signal, text, voice_profile)
        
        # 4. 声道建模
        vocal_tract_signal = self._apply_vocal_tract_model(dynamic_signal, voice_profile)
        
        return vocal_tract_signal
    
    def _generate_prosody_curve(self, text: str, samples: int, voice_profile: dict) -> np.ndarray:
        """生成韵律曲线"""
        # 估算音节数量
        syllable_count = max(1, len(text) // 2)
        
        # 为每个音节分配时间
        syllable_samples = samples // syllable_count
        
        prosody = np.zeros(samples)
        base_f0 = voice_profile['f0_mean']
        f0_range = voice_profile['f0_max'] - voice_profile['f0_min']
        
        for i in range(syllable_count):
            start_idx = i * syllable_samples
            end_idx = min((i + 1) * syllable_samples, samples)
            
            if start_idx < end_idx:
                syl_length = end_idx - start_idx
                syl_t = np.linspace(0, 1, syl_length)
                
                # 中文声调模式（四声）
                tone_type = i % 4
                if tone_type == 0:  # 阴平 - 高平调
                    tone_curve = base_f0 + 0.2 * f0_range * (1 + 0.05 * np.sin(4 * np.pi * syl_t))
                elif tone_type == 1:  # 阳平 - 上升调
                    tone_curve = base_f0 + f0_range * (0.1 + 0.3 * syl_t + 0.05 * np.sin(6 * np.pi * syl_t))
                elif tone_type == 2:  # 上声 - 降升调
                    tone_curve = base_f0 + f0_range * (0.3 - 0.4 * syl_t + 0.3 * syl_t**2 + 0.03 * np.sin(8 * np.pi * syl_t))
                else:  # 去声 - 下降调
                    tone_curve = base_f0 + f0_range * (0.4 - 0.35 * syl_t + 0.02 * np.sin(5 * np.pi * syl_t))
                
                # 句子级别调整（句末下降）
                sentence_pos = i / syllable_count
                sentence_mod = 1.0 - 0.15 * sentence_pos
                tone_curve *= sentence_mod
                
                # 添加自然抖动
                jitter = np.random.normal(0, voice_profile['f0_std'] * 0.1, syl_length)
                tone_curve += jitter
                
                prosody[start_idx:end_idx] = tone_curve
        
        return prosody
    
    def _generate_vocal_fold_vibration(self, f0_curve: np.ndarray, voice_profile: dict) -> np.ndarray:
        """生成声带振动信号"""
        samples = len(f0_curve)
        
        # 积分相位
        phase = np.cumsum(2 * np.pi * f0_curve / self.sample_rate)
        
        # 多次谐波合成
        signal = np.zeros(samples)
        
        # 谐波结构（更丰富的谐波）
        harmonics = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        amplitudes = [1.0, 0.8, 0.6, 0.4, 0.3, 0.2, 0.15, 0.1, 0.08, 0.05]
        
        for harmonic, amp in zip(harmonics, amplitudes):
            harmonic_phase = phase * harmonic
            
            # 不同谐波使用不同的波形
            if harmonic == 1:
                # 基频：复合脉冲波形
                wave = self._generate_glottal_pulse_train(harmonic_phase, voice_profile)
            elif harmonic <= 4:
                # 低次谐波：带轻微非线性失真
                wave = np.sin(harmonic_phase)
                wave += 0.1 * np.sin(2 * harmonic_phase)  # 二次失真
                wave += 0.05 * np.sin(3 * harmonic_phase)  # 三次失真
            else:
                # 高次谐波：衰减的正弦波
                decay = np.exp(-harmonic_phase * 0.00001)
                wave = np.sin(harmonic_phase) * decay
            
            # 根据声音特征调整谐波权重
            roughness_factor = voice_profile.get('roughness', 0.1)
            adjusted_amp = amp * (1 + roughness_factor * (harmonic - 1) * 0.1)
            
            signal += wave * adjusted_amp
        
        return signal
    
    def _generate_glottal_pulse_train(self, phase: np.ndarray, voice_profile: dict) -> np.ndarray:
        """生成声门脉冲序列"""
        # 使用Liljencrants-Fant脉冲模型的简化版本
        pulse_signal = np.sin(phase)
        
        # 添加脉冲形状调制
        pulse_shape = 1 + 0.3 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)
        pulse_signal *= pulse_shape
        
        # 添加基于音色的调制
        spectral_tilt = voice_profile.get('spectral_centroid', 2000) / 2000.0
        if spectral_tilt > 1.0:
            # 明亮的声音
            pulse_signal += 0.2 * np.sin(4 * phase)
        else:
            # 温暖的声音
            pulse_signal *= (1 + 0.1 * np.sin(0.5 * phase))
        
        return pulse_signal
    
    def _add_speech_dynamics(self, signal: np.ndarray, text: str, voice_profile: dict) -> np.ndarray:
        """添加语音动态特性"""
        dynamic_signal = signal.copy()
        
        # 1. 音节级别的能量包络
        syllable_count = max(1, len(text) // 2)
        syllable_length = len(signal) // syllable_count
        
        for i in range(syllable_count):
            start_idx = i * syllable_length
            end_idx = min((i + 1) * syllable_length, len(signal))
            
            if start_idx < end_idx:
                seg_length = end_idx - start_idx
                
                # 创建自然的音节包络
                envelope = self._create_syllable_envelope(seg_length, text[i:i+2] if i*2 < len(text) else text[-1])
                dynamic_signal[start_idx:end_idx] *= envelope
        
        # 2. 添加语音噪声
        # 气息音
        breath_noise = np.random.normal(0, 1, len(signal))
        breath_filtered = self._high_pass_filter(breath_noise, 1500) * voice_profile.get('roughness', 0.1) * 0.05
        dynamic_signal += breath_filtered
        
        # 3. 添加微观变化（声带不规则性）
        micro_variations = np.random.normal(0, 1, len(signal)) * 0.02
        micro_filtered = self._low_pass_filter(micro_variations, 50)  # 很低频的变化
        dynamic_signal += micro_filtered
        
        return dynamic_signal
    
    def _create_syllable_envelope(self, length: int, syllable_text: str) -> np.ndarray:
        """创建音节包络"""
        envelope = np.ones(length)
        
        # 根据音节类型调整包络
        if any(char in syllable_text for char in 'aeiouAEIOU'):
            # 元音：相对平稳
            attack_len = max(1, length // 15)
            decay_len = max(1, length // 10)
        else:
            # 辅音：更快的攻击和衰减
            attack_len = max(1, length // 25)
            decay_len = max(1, length // 8)
        
        # 攻击阶段
        if attack_len < length:
            envelope[:attack_len] = np.power(np.linspace(0, 1, attack_len), 0.7)
        
        # 衰减阶段
        if decay_len < length:
            envelope[-decay_len:] = np.power(np.linspace(1, 0.4, decay_len), 0.5)
        
        # 添加轻微的随机变化
        micro_env = 1 + 0.05 * np.random.normal(0, 1, length)
        envelope *= np.clip(micro_env, 0.8, 1.2)
        
        return envelope
    
    def _apply_vocal_tract_model(self, signal: np.ndarray, voice_profile: dict) -> np.ndarray:
        """应用声道模型"""
        processed = signal.copy()
        
        # 简化的声道共振峰模拟
        formant_freqs = [730, 1090, 2440, 3200]  # 典型中文共振峰
        formant_bws = [130, 90, 160, 200]       # 带宽
        formant_gains = [1.0, 0.8, 0.5, 0.3]   # 增益
        
        for freq, bw, gain in zip(formant_freqs, formant_bws, formant_gains):
            if freq < self.nyquist * 0.9:
                try:
                    # 创建共振峰滤波器
                    formant_signal = self._band_pass_filter(processed, freq - bw/2, freq + bw/2)
                    processed += formant_signal * gain * 0.2
                except:
                    continue
        
        return processed
    
    def _concatenate_segments(self, segments: List[np.ndarray]) -> np.ndarray:
        """连接音频段落并添加自然过渡"""
        if not segments:
            return np.array([])
        
        if len(segments) == 1:
            return segments[0]
        
        # 计算交叉淡化长度
        crossfade_len = int(0.02 * self.sample_rate)  # 20ms交叉淡化
        
        result = segments[0].copy()
        
        for i in range(1, len(segments)):
            current_segment = segments[i].copy()
            
            # 添加短暂停顿
            pause_len = int(0.05 * self.sample_rate)  # 50ms停顿
            pause = np.zeros(pause_len)
            
            # 交叉淡化
            if len(result) >= crossfade_len and len(current_segment) >= crossfade_len:
                # 前一段的结尾淡出
                fade_out = np.linspace(1, 0, crossfade_len)
                result[-crossfade_len:] *= fade_out
                
                # 当前段的开头淡入
                fade_in = np.linspace(0, 1, crossfade_len)
                current_segment[:crossfade_len] *= fade_in
                
                # 重叠相加
                overlap_sum = result[-crossfade_len:] + current_segment[:crossfade_len]
                result = np.concatenate([result[:-crossfade_len], overlap_sum, current_segment[crossfade_len:]])\n            else:\n                # 如果段落太短，直接连接\n                result = np.concatenate([result, pause, current_segment])\n        \n        return result\n    \n    def _post_process_speech(self, audio: np.ndarray, voice_profile: dict) -> np.ndarray:\n        \"\"\"语音后处理\"\"\"\n        processed = audio.copy()\n        \n        # 1. 动态范围压缩\n        processed = self._apply_compressor(processed, threshold=0.6, ratio=2.0)\n        \n        # 2. 去除DC分量\n        processed = processed - np.mean(processed)\n        \n        # 3. 频率整形\n        # 轻微的高频滚降（模拟自然人声）\n        cutoff_freq = min(7000, voice_profile.get('spectral_centroid', 2000) * 3)\n        processed = self._low_pass_filter(processed, cutoff_freq)\n        \n        # 4. 轻微的低频增强（温暖感）\n        low_enhanced = self._low_pass_filter(processed, 300)\n        processed += low_enhanced * 0.1\n        \n        # 5. 全局淡入淡出\n        fade_len = int(0.05 * self.sample_rate)\n        if len(processed) > 2 * fade_len:\n            processed[:fade_len] *= np.power(np.linspace(0, 1, fade_len), 0.5)\n            processed[-fade_len:] *= np.power(np.linspace(1, 0, fade_len), 0.5)\n        \n        # 6. 最终归一化\n        target_rms = voice_profile.get('energy_level', 0.15)\n        current_rms = np.sqrt(np.mean(processed ** 2))\n        if current_rms > 0:\n            processed *= target_rms / current_rms\n        \n        # 7. 防削波\n        processed = np.clip(processed, -0.9, 0.9)\n        \n        return processed\n    \n    def _apply_compressor(self, signal: np.ndarray, threshold: float, ratio: float) -> np.ndarray:\n        \"\"\"音频压缩器\"\"\"\n        compressed = signal.copy()\n        signal_abs = np.abs(compressed)\n        above_threshold = signal_abs > threshold\n        \n        if np.any(above_threshold):\n            compress_factor = (threshold + (signal_abs[above_threshold] - threshold) / ratio) / signal_abs[above_threshold]\n            compressed[above_threshold] *= compress_factor\n        \n        return compressed\n    \n    def _high_pass_filter(self, signal: np.ndarray, cutoff: float) -> np.ndarray:\n        \"\"\"高通滤波器\"\"\"\n        try:\n            nyquist = self.sample_rate / 2\n            normal_cutoff = cutoff / nyquist\n            b, a = scipy_signal.butter(4, normal_cutoff, btype='high')\n            return scipy_signal.filtfilt(b, a, signal)\n        except:\n            return signal * 0.1\n    \n    def _low_pass_filter(self, signal: np.ndarray, cutoff: float) -> np.ndarray:\n        \"\"\"低通滤波器\"\"\"\n        try:\n            nyquist = self.sample_rate / 2\n            normal_cutoff = cutoff / nyquist\n            b, a = scipy_signal.butter(4, normal_cutoff, btype='low')\n            return scipy_signal.filtfilt(b, a, signal)\n        except:\n            return signal * 0.9\n    \n    def _band_pass_filter(self, signal: np.ndarray, low_freq: float, high_freq: float) -> np.ndarray:\n        \"\"\"带通滤波器\"\"\"\n        try:\n            nyquist = self.sample_rate / 2\n            low_norm = low_freq / nyquist\n            high_norm = high_freq / nyquist\n            b, a = scipy_signal.butter(4, [low_norm, high_norm], btype='band')\n            return scipy_signal.filtfilt(b, a, signal)\n        except:\n            return signal * 0.1