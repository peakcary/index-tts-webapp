#!/usr/bin/env python3
"""
高级语音合成模块 - 生成接近真实人声的音频
"""

import numpy as np
import librosa
import soundfile as sf
from typing import Tuple
from scipy import signal, fft
import os

class AdvancedVoiceSynthesis:
    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
        self.nyquist = sample_rate / 2
        
    def analyze_reference_voice(self, audio: np.ndarray) -> dict:
        """深度分析参考音频的声学特征"""
        features = {}
        
        # 1. 基频分析
        f0, voiced_flag, voiced_probs = librosa.pyin(
            audio, 
            fmin=librosa.note_to_hz('C2'), 
            fmax=librosa.note_to_hz('C7'),
            sr=self.sample_rate,
            frame_length=2048
        )
        
        valid_f0 = f0[~np.isnan(f0)]
        if len(valid_f0) > 0:
            features['base_f0'] = np.median(valid_f0)
            features['f0_range'] = np.ptp(valid_f0)  # peak-to-peak range
            features['f0_std'] = np.std(valid_f0)
        else:
            features['base_f0'] = 150.0
            features['f0_range'] = 50.0
            features['f0_std'] = 10.0
        
        # 2. 频谱分析
        stft = librosa.stft(audio, n_fft=2048, hop_length=512)
        magnitude = np.abs(stft)
        power_spectrum = np.mean(magnitude ** 2, axis=1)
        
        # 提取共振峰信息
        formants = self._extract_formants(power_spectrum)
        features['formants'] = formants
        
        # 3. 声音纹理分析
        # 频谱质心
        features['spectral_centroid'] = np.mean(librosa.feature.spectral_centroid(
            y=audio, sr=self.sample_rate
        ))
        
        # 频谱带宽
        features['spectral_bandwidth'] = np.mean(librosa.feature.spectral_bandwidth(
            y=audio, sr=self.sample_rate
        ))
        
        # 频谱滚降
        features['spectral_rolloff'] = np.mean(librosa.feature.spectral_rolloff(
            y=audio, sr=self.sample_rate
        ))
        
        # MFCC特征
        mfcc = librosa.feature.mfcc(y=audio, sr=self.sample_rate, n_mfcc=13)
        features['mfcc_mean'] = np.mean(mfcc, axis=1)
        features['mfcc_std'] = np.std(mfcc, axis=1)
        
        # 4. 时域特性
        # 零交叉率
        features['zcr'] = np.mean(librosa.feature.zero_crossing_rate(audio))
        
        # RMS能量
        features['rms'] = np.mean(librosa.feature.rms(y=audio))
        
        # 音色粗糙度（通过高频能量比例估算）
        high_freq_energy = np.sum(power_spectrum[len(power_spectrum)//2:])
        total_energy = np.sum(power_spectrum)
        features['roughness'] = high_freq_energy / (total_energy + 1e-10)
        
        return features
    
    def _extract_formants(self, power_spectrum: np.ndarray) -> list:
        """提取共振峰频率"""
        # 寻找功率谱的峰值作为共振峰
        from scipy.signal import find_peaks
        
        # 平滑功率谱
        smoothed = signal.savgol_filter(power_spectrum, 21, 3)
        
        # 寻找峰值
        peaks, properties = find_peaks(smoothed, height=np.max(smoothed) * 0.1, distance=20)
        
        # 转换为频率
        freqs = peaks * self.nyquist / len(power_spectrum)
        
        # 按能量排序，取前4个共振峰
        peak_energies = smoothed[peaks]
        sorted_indices = np.argsort(peak_energies)[::-1]
        
        formants = freqs[sorted_indices[:4]].tolist()
        
        # 如果共振峰不足，使用典型值补充
        default_formants = [730, 1090, 2440, 3200]
        while len(formants) < 4:
            formants.append(default_formants[len(formants)])
        
        return sorted(formants)
    
    def synthesize_voice(self, text: str, voice_features: dict, duration: float) -> np.ndarray:
        """基于声音特征合成语音"""
        target_samples = int(duration * self.sample_rate)
        t = np.linspace(0, duration, target_samples, False)
        
        # 1. 生成基础音调轮廓
        f0_curve = self._generate_prosody(text, duration, voice_features)
        
        # 2. 生成声带振动信号
        glottal_signal = self._generate_glottal_signal(t, f0_curve, voice_features)
        
        # 3. 应用声道滤波（共振峰）
        vocal_tract_signal = self._apply_vocal_tract_filtering(glottal_signal, voice_features)
        
        # 4. 添加语音噪声和纹理
        textured_signal = self._add_voice_texture(vocal_tract_signal, voice_features)
        
        # 5. 应用韵律和音节结构
        prosodic_signal = self._apply_prosodic_structure(textured_signal, text, duration)
        
        # 6. 最终处理
        final_signal = self._final_processing(prosodic_signal, voice_features)
        
        return final_signal
    
    def _generate_prosody(self, text: str, duration: float, features: dict) -> np.ndarray:
        """生成韵律音调轮廓"""
        samples = int(duration * self.sample_rate)
        base_f0 = features['base_f0']
        f0_range = features.get('f0_range', 50.0)
        
        # 估算音节数
        syllable_count = max(1, len(text.replace(' ', '')) // 2)
        syllable_duration = duration / syllable_count
        
        f0_curve = np.zeros(samples)
        
        for i in range(syllable_count):
            start_idx = int(i * syllable_duration * self.sample_rate)
            end_idx = int((i + 1) * syllable_duration * self.sample_rate)
            end_idx = min(end_idx, samples)
            
            if start_idx < end_idx:
                syllable_samples = end_idx - start_idx
                syl_t = np.linspace(0, 1, syllable_samples)
                
                # 中文声调模式
                tone_patterns = [
                    lambda x: 1.0 + 0.05 * np.sin(np.pi * x),                    # 阴平
                    lambda x: 1.0 + 0.2 * x,                                     # 阳平  
                    lambda x: 1.0 + 0.1 * np.sin(2 * np.pi * x - np.pi/2),     # 上声
                    lambda x: 1.0 - 0.25 * x,                                   # 去声
                ]
                
                pattern = tone_patterns[i % len(tone_patterns)]
                
                # 基础音调 + 音调模式 + 自然抖动
                syllable_f0 = base_f0 * pattern(syl_t)
                syllable_f0 += np.random.normal(0, features.get('f0_std', 5), syllable_samples)
                
                # 句子级别的音调变化（句末下降）
                sentence_curve = 1.0 - 0.15 * (i / syllable_count)
                syllable_f0 *= sentence_curve
                
                f0_curve[start_idx:end_idx] = syllable_f0
        
        return f0_curve
    
    def _generate_glottal_signal(self, t: np.ndarray, f0_curve: np.ndarray, features: dict) -> np.ndarray:
        """生成声带振动信号"""
        signal_length = len(t)
        glottal_signal = np.zeros(signal_length)
        
        # 积分相位
        phase = np.cumsum(2 * np.pi * f0_curve / self.sample_rate)
        
        # 生成类似声带的脉冲序列
        # 使用Liljencrants-Fant模型的简化版本
        glottal_pulse = np.exp(-50 * t[:int(0.01 * self.sample_rate)]) * np.sin(2 * np.pi * 300 * t[:int(0.01 * self.sample_rate)])
        
        # 基础声带振动
        base_vibration = np.sin(phase)
        
        # 添加谐波结构
        harmonics = [1, 2, 3, 4, 5, 6, 7, 8]
        harmonic_weights = [1.0, 0.7, 0.5, 0.3, 0.2, 0.15, 0.1, 0.08]
        
        for harmonic, weight in zip(harmonics, harmonic_weights):
            harmonic_phase = phase * harmonic
            
            # 不同谐波使用不同的波形
            if harmonic == 1:
                # 基频：复合波形
                wave = (np.sin(harmonic_phase) + 
                       0.3 * np.sin(2 * harmonic_phase) + 
                       0.1 * np.sin(3 * harmonic_phase))
            elif harmonic <= 3:
                # 低次谐波：带有轻微失真的正弦波
                wave = np.sin(harmonic_phase) * (1 + 0.1 * np.sin(harmonic_phase * 0.3))
            else:
                # 高次谐波：加入更多复杂性
                wave = np.sin(harmonic_phase) * np.exp(-harmonic_phase * 0.0001)
            
            # 根据声音特征调整谐波权重
            roughness_factor = features.get('roughness', 0.1)
            adjusted_weight = weight * (1 + roughness_factor * (harmonic - 1) * 0.1)
            
            glottal_signal += wave * adjusted_weight
        
        # 添加自然的抖动和不规则性
        jitter = np.random.normal(0, 0.02, signal_length)
        shimmer = np.random.normal(0, 0.05, signal_length)
        
        glottal_signal *= (1 + shimmer)
        glottal_signal += jitter * np.max(np.abs(glottal_signal)) * 0.1
        
        return glottal_signal
    
    def _apply_vocal_tract_filtering(self, signal: np.ndarray, features: dict) -> np.ndarray:
        """应用声道共振峰滤波"""
        filtered_signal = signal.copy()
        formants = features.get('formants', [730, 1090, 2440, 3200])
        
        # 为每个共振峰应用带通滤波器
        for i, formant_freq in enumerate(formants[:4]):
            if formant_freq > 20 and formant_freq < self.nyquist * 0.95:
                # 共振峰带宽（频率越高带宽越大）
                bandwidth = max(50, formant_freq * 0.1)
                
                # 共振峰增益（第一、二共振峰最重要）
                gains = [1.0, 0.8, 0.4, 0.2]
                gain = gains[i] if i < len(gains) else 0.1
                
                try:
                    # 创建带通滤波器
                    low_freq = max(20, formant_freq - bandwidth/2)
                    high_freq = min(self.nyquist * 0.95, formant_freq + bandwidth/2)
                    
                    # 归一化频率
                    low_norm = low_freq / self.nyquist
                    high_norm = high_freq / self.nyquist
                    
                    # 设计滤波器
                    from scipy import signal as scipy_signal
                    b, a = scipy_signal.butter(4, [low_norm, high_norm], btype='band')
                    
                    # 应用滤波器
                    formant_component = scipy_signal.filtfilt(b, a, signal)
                    filtered_signal += formant_component * gain * 0.3
                    
                except Exception as e:
                    print(f"共振峰滤波器设计失败 {formant_freq}Hz: {e}")
                    continue
        
        return filtered_signal
    
    def _add_voice_texture(self, signal: np.ndarray, features: dict) -> np.ndarray:
        """添加语音纹理和噪声"""
        textured_signal = signal.copy()
        
        # 1. 气息音（aspiration noise）
        breath_noise = np.random.normal(0, 1, len(signal))
        # 高频滤波
        breath_filtered = self._high_pass_filter(breath_noise, 2000)
        breath_amplitude = features.get('roughness', 0.1) * 0.08
        textured_signal += breath_filtered * breath_amplitude
        
        # 2. 摩擦音（fricative noise）
        friction_noise = np.random.normal(0, 1, len(signal))
        friction_filtered = self._band_pass_filter(friction_noise, 3000, 8000)
        
        # 在随机位置添加摩擦音（模拟辅音）
        num_consonants = max(1, len(signal) // (self.sample_rate * 2))  # 每2秒一个辅音
        consonant_positions = np.random.choice(len(signal) - 1000, num_consonants, replace=False)
        
        for pos in consonant_positions:
            if pos + 1000 < len(signal):
                consonant_length = np.random.randint(200, 800)  # 0.2-0.8秒
                consonant_end = min(pos + consonant_length, len(signal))
                
                # 摩擦音包络
                consonant_env = np.exp(-np.linspace(0, 3, consonant_end - pos))
                textured_signal[pos:consonant_end] += (
                    friction_filtered[pos:consonant_end] * consonant_env * 0.15
                )
        
        # 3. 低频噪声（模拟声带不完全闭合）
        low_freq_noise = np.random.normal(0, 1, len(signal))
        low_freq_filtered = self._low_pass_filter(low_freq_noise, 200)
        textured_signal += low_freq_filtered * 0.03
        
        # 4. 基于MFCC特征的纹理调整
        if 'mfcc_mean' in features:
            mfcc_based_texture = self._generate_mfcc_texture(signal, features['mfcc_mean'])
            textured_signal += mfcc_based_texture * 0.1
        
        return textured_signal
    
    def _generate_mfcc_texture(self, signal: np.ndarray, mfcc_mean: np.ndarray) -> np.ndarray:
        """基于MFCC特征生成纹理"""
        # 简化的MFCC逆变换来添加纹理
        texture = np.zeros_like(signal)
        
        # 使用MFCC均值来调制噪声
        for i, coeff in enumerate(mfcc_mean[:8]):  # 使用前8个MFCC系数
            freq = 200 + i * 300  # 对应不同频率
            modulation = np.sin(2 * np.pi * freq * np.arange(len(signal)) / self.sample_rate)
            modulation *= coeff * 0.01  # 调整幅度
            texture += modulation
        
        return texture
    
    def _high_pass_filter(self, signal: np.ndarray, cutoff: float) -> np.ndarray:
        """高通滤波器"""
        try:
            from scipy import signal as scipy_signal
            nyquist = self.sample_rate / 2
            normal_cutoff = cutoff / nyquist
            b, a = scipy_signal.butter(4, normal_cutoff, btype='high')
            return scipy_signal.filtfilt(b, a, signal)
        except:
            return signal * 0.1  # 失败时返回衰减信号
    
    def _low_pass_filter(self, signal: np.ndarray, cutoff: float) -> np.ndarray:
        """低通滤波器"""
        try:
            from scipy import signal as scipy_signal
            nyquist = self.sample_rate / 2
            normal_cutoff = cutoff / nyquist
            b, a = scipy_signal.butter(4, normal_cutoff, btype='low')
            return scipy_signal.filtfilt(b, a, signal)
        except:
            return signal * 0.1
    
    def _band_pass_filter(self, signal: np.ndarray, low_freq: float, high_freq: float) -> np.ndarray:
        """带通滤波器"""
        try:
            from scipy import signal as scipy_signal
            nyquist = self.sample_rate / 2
            low_norm = low_freq / nyquist
            high_norm = high_freq / nyquist
            b, a = scipy_signal.butter(4, [low_norm, high_norm], btype='band')
            return scipy_signal.filtfilt(b, a, signal)
        except:
            return signal * 0.1
    
    def _apply_prosodic_structure(self, signal: np.ndarray, text: str, duration: float) -> np.ndarray:
        """应用韵律结构"""
        # 估算音节和词汇边界
        syllable_count = max(1, len(text.replace(' ', '')) // 2)
        syllable_duration = duration / syllable_count
        
        prosodic_signal = signal.copy()
        
        for i in range(syllable_count):
            start_idx = int(i * syllable_duration * self.sample_rate)
            end_idx = int((i + 1) * syllable_duration * self.sample_rate)
            end_idx = min(end_idx, len(signal))
            
            if start_idx < end_idx:
                syllable_length = end_idx - start_idx
                
                # 音节包络（快速攻击，自然衰减）
                attack_len = max(1, syllable_length // 20)
                decay_len = max(1, syllable_length // 8)
                
                envelope = np.ones(syllable_length)
                
                # 攻击阶段
                if attack_len < syllable_length:
                    envelope[:attack_len] = np.power(np.linspace(0, 1, attack_len), 0.5)
                
                # 衰减阶段
                if decay_len < syllable_length:
                    envelope[-decay_len:] = np.power(np.linspace(1, 0.4, decay_len), 0.3)
                
                # 音节间停顿
                if i < syllable_count - 1:
                    pause_len = min(int(0.05 * self.sample_rate), syllable_length // 10)
                    if pause_len > 0:
                        envelope[-pause_len:] *= np.linspace(1, 0.2, pause_len)
                
                prosodic_signal[start_idx:end_idx] *= envelope
        
        return prosodic_signal
    
    def _final_processing(self, signal: np.ndarray, features: dict) -> np.ndarray:
        """最终音频处理"""
        processed = signal.copy()
        
        # 1. 动态范围压缩
        threshold = 0.7
        ratio = 2.5
        processed = self._apply_compression(processed, threshold, ratio)
        
        # 2. 去除DC偏移
        processed = processed - np.mean(processed)
        
        # 3. 高频滚降（模拟自然人声特性）
        cutoff_freq = min(8000, features.get('spectral_rolloff', 6000))
        processed = self._low_pass_filter(processed, cutoff_freq)
        
        # 4. 淡入淡出
        fade_len = int(0.05 * self.sample_rate)  # 50ms
        if len(processed) > 2 * fade_len:
            processed[:fade_len] *= np.power(np.linspace(0, 1, fade_len), 0.5)
            processed[-fade_len:] *= np.power(np.linspace(1, 0, fade_len), 0.5)
        
        # 5. 最终归一化
        target_rms = features.get('rms', 0.1)
        current_rms = np.sqrt(np.mean(processed ** 2))
        if current_rms > 0:
            processed *= target_rms / current_rms
        
        # 6. 防削波
        processed = np.clip(processed, -0.95, 0.95)
        
        return processed
    
    def _apply_compression(self, signal: np.ndarray, threshold: float, ratio: float) -> np.ndarray:
        """动态范围压缩"""
        compressed = signal.copy()
        signal_abs = np.abs(compressed)
        above_threshold = signal_abs > threshold
        
        if np.any(above_threshold):
            compress_factor = (threshold + (signal_abs[above_threshold] - threshold) / ratio) / signal_abs[above_threshold]
            compressed[above_threshold] *= compress_factor
        
        return compressed