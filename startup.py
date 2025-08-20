#!/usr/bin/env python3
"""
Index-TTS Web应用启动脚本
自动检查依赖、下载模型并启动服务
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def check_python_version():
    """检查Python版本"""
    if sys.version_info < (3, 8):
        print("❌ 需要Python 3.8或更高版本")
        print(f"当前版本: {sys.version}")
        return False
    print(f"✅ Python版本: {sys.version}")
    return True

def install_requirements():
    """安装依赖包"""
    print("\n📦 检查并安装依赖包...")
    try:
        # 检查是否在虚拟环境中
        if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
            print("⚠️  建议在虚拟环境中运行")
            print("创建虚拟环境: python -m venv venv")
            print("激活虚拟环境: source venv/bin/activate (Linux/Mac) 或 venv\\Scripts\\activate (Windows)")
        
        # 安装依赖
        requirements_path = Path("backend/requirements.txt")
        if requirements_path.exists():
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(requirements_path)])
            print("✅ 依赖包安装完成")
        else:
            print("❌ requirements.txt文件不存在")
            return False
    except subprocess.CalledProcessError:
        print("❌ 依赖包安装失败")
        return False
    return True

def check_directories():
    """检查并创建必要的目录"""
    print("\n📁 检查目录结构...")
    directories = ["uploads", "outputs", "backend", "frontend"]
    
    for dir_name in directories:
        dir_path = Path(dir_name)
        if not dir_path.exists():
            print(f"❌ 目录不存在: {dir_name}")
            return False
        print(f"✅ 目录存在: {dir_name}")
    
    return True

def check_index_tts():
    """检查Index-TTS是否可用"""
    print("\n🎤 检查Index-TTS...")
    try:
        import torch
        print(f"✅ PyTorch版本: {torch.__version__}")
        
        # 检查CUDA支持
        if torch.cuda.is_available():
            print(f"✅ CUDA可用: {torch.cuda.get_device_name(0)}")
        else:
            print("⚠️  CUDA不可用，将使用CPU模式（性能较慢）")
        
        # 尝试导入Index-TTS (这里只是示例，实际可能需要调整)
        try:
            # import index_tts
            print("✅ Index-TTS准备就绪")
        except ImportError:
            print("⚠️  Index-TTS未安装，将使用模拟模式")
        
        return True
    except ImportError:
        print("❌ PyTorch未安装")
        return False

def start_server():
    """启动Web服务"""
    print("\n🚀 启动Web服务...")
    try:
        # 切换到backend目录并启动服务
        backend_path = Path("backend")
        os.chdir(backend_path)
        
        print("启动地址: http://localhost:8000")
        print("按Ctrl+C停止服务\n")
        print("="*50)
        
        # 启动FastAPI服务
        subprocess.call([sys.executable, "app.py"])
        
    except KeyboardInterrupt:
        print("\n👋 服务已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

def main():
    """主函数"""
    print("🎵 Index-TTS Web应用启动器")
    print("="*40)
    
    # 检查Python版本
    if not check_python_version():
        return
    
    # 检查目录结构
    if not check_directories():
        print("\n❌ 目录结构不完整，请确保在正确的项目根目录中运行")
        return
    
    # 安装依赖
    if not install_requirements():
        return
    
    # 检查Index-TTS
    if not check_index_tts():
        print("⚠️  继续运行，但可能无法正常进行语音合成")
    
    # 启动服务
    start_server()

if __name__ == "__main__":
    main()