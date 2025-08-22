#!/usr/bin/env python3
"""
IndexTTS-1.5 推理接口修复脚本
"""

import torch
import os
from huggingface_hub import hf_hub_download
import yaml

def analyze_indextts_model():
    """分析IndexTTS模型结构"""
    model_name = "IndexTeam/IndexTTS-1.5"
    
    print("分析IndexTTS-1.5模型结构...")
    
    # 下载配置文件
    try:
        config_path = hf_hub_download(repo_id=model_name, filename="config.yaml")
        print(f"配置文件下载到: {config_path}")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        print("模型配置:")
        for key, value in config.items():
            print(f"  {key}: {value}")
        
    except Exception as e:
        print(f"配置文件读取失败: {e}")
    
    # 下载模型文件并分析
    model_files = ['gpt.pth', 'dvae.pth', 'bigvgan_generator.pth', 'bigvgan_discriminator.pth']
    
    for model_file in model_files:
        try:
            print(f"\n分析 {model_file}...")
            model_path = hf_hub_download(repo_id=model_name, filename=model_file)
            
            # 加载模型
            model = torch.load(model_path, map_location='cpu', weights_only=False)
            
            print(f"模型类型: {type(model)}")
            
            if hasattr(model, '__dict__'):
                print("模型属性:")
                for attr in dir(model):
                    if not attr.startswith('_'):
                        print(f"  {attr}")
            
            if isinstance(model, dict):
                print("模型字典键:")
                for key in model.keys():
                    print(f"  {key}: {type(model[key])}")
        
        except Exception as e:
            print(f"分析 {model_file} 失败: {e}")

if __name__ == "__main__":
    analyze_indextts_model()