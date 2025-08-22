#!/usr/bin/env python3
"""
Coqui-TTS集成模块 - 使用开源TTS模型实现真实语音合成
使用前需要安装: pip install TTS
"""

import os
import uuid
import numpy as np
import soundfile as sf
import tempfile
import logging
from typing import Optional, List, Dict
import torch

logger = logging.getLogger(__name__)

class CoquiTTSService:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.sample_rate = 22050
        self.model_loaded = False
        self.tts_model = None
        self.vocoder = None
        
        # 尝试导入Coqui TTS
        try:
            from TTS.api import TTS
            self.TTS = TTS
            self.available = True
        except ImportError:
            self.TTS = None
            self.available = False
            logger.warning("Coqui TTS not installed. Run: pip install TTS")
    
    def load_model(self, model_name: str = "tts_models/multilingual/multi-dataset/xtts_v2"):
        """加载Coqui TTS模型"""
        if not self.available:
            logger.error("Coqui TTS not available")
            return False
            
        try:
            # 加载多语言XTTS模型 (支持声音克隆)
            self.tts_model = self.TTS(model_name).to(self.device)
            self.model_loaded = True
            logger.info(f"Coqui TTS model '{model_name}' loaded successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to load Coqui TTS model: {e}")
            self.model_loaded = False
            return False
    
    def list_available_models(self) -> List[str]:
        """列出可用的TTS模型"""
        if not self.available:
            return []
        
        try:
            return self.TTS.list_models()
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []
    
    def synthesize_with_voice_cloning(self, 
                                     text: str,
                                     reference_audio: str,
                                     language: str = "zh",
                                     output_dir: str = "outputs") -> str:
        """使用声音克隆进行语音合成"""
        if not self.model_loaded:
            raise Exception("Coqui TTS model not loaded")
        
        try:
            # 生成输出文件路径
            output_filename = f"coqui_tts_{uuid.uuid4().hex}.wav"
            output_path = os.path.join(output_dir, output_filename)
            os.makedirs(output_dir, exist_ok=True)
            
            # 使用XTTS进行声音克隆合成
            self.tts_model.tts_to_file(
                text=text,
                file_path=output_path,
                speaker_wav=reference_audio,
                language=language,
                split_sentences=True
            )
            
            logger.info(f"Coqui TTS synthesis completed: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Coqui TTS synthesis failed: {e}")
            raise Exception(f"Coqui TTS synthesis failed: {e}")
    
    def synthesize_with_preset_voice(self, 
                                   text: str,
                                   speaker_name: str,
                                   language: str = "zh",
                                   output_dir: str = "outputs") -> str:
        """使用预设声音进行语音合成"""
        if not self.model_loaded:
            raise Exception("Coqui TTS model not loaded")
        
        try:
            # 生成输出文件路径
            output_filename = f"coqui_preset_{uuid.uuid4().hex}.wav"
            output_path = os.path.join(output_dir, output_filename)
            os.makedirs(output_dir, exist_ok=True)
            
            # 使用预设说话人合成
            self.tts_model.tts_to_file(
                text=text,
                file_path=output_path,
                speaker=speaker_name,
                language=language
            )
            
            logger.info(f"Coqui TTS preset synthesis completed: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Coqui TTS preset synthesis failed: {e}")
            raise Exception(f"Coqui TTS preset synthesis failed: {e}")
    
    def get_available_speakers(self) -> List[str]:
        """获取可用的说话人列表"""
        if not self.model_loaded:
            return []
        
        try:
            if hasattr(self.tts_model, 'speakers'):
                return self.tts_model.speakers
            else:
                return []
        except Exception:
            return []
    
    def get_available_languages(self) -> List[str]:
        """获取支持的语言列表"""
        if not self.model_loaded:
            return ["en", "zh", "ja", "de", "fr"]  # 默认支持的语言
        
        try:
            if hasattr(self.tts_model, 'languages'):
                return self.tts_model.languages
            else:
                return ["en", "zh", "ja", "de", "fr", "ko", "pt", "tr", "ru", "nl", "cs", "ar", "es", "hu", "hi"]
        except Exception:
            return ["en", "zh", "ja", "de", "fr"]

def install_coqui_tts():
    """安装Coqui TTS的辅助函数"""
    import subprocess
    import sys
    
    try:
        print("安装Coqui TTS...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "TTS", 
            "--extra-index-url", "https://download.pytorch.org/whl/cpu"
        ])
        print("✅ Coqui TTS安装成功!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Coqui TTS安装失败: {e}")
        return False

# 使用示例
if __name__ == "__main__":
    # 创建TTS服务
    tts_service = CoquiTTSService()
    
    if not tts_service.available:
        print("Coqui TTS未安装，尝试安装...")
        if install_coqui_tts():
            print("请重新运行脚本")
        exit(1)
    
    # 加载模型
    if tts_service.load_model():
        print("✅ 模型加载成功")
        
        # 列出可用语言
        languages = tts_service.get_available_languages()
        print(f"支持的语言: {languages}")
        
        # 测试合成 (需要参考音频文件)
        # tts_service.synthesize_with_voice_cloning(
        #     "你好，这是Coqui TTS的测试。",
        #     "path/to/reference.wav",
        #     language="zh"
        # )
    else:
        print("❌ 模型加载失败")