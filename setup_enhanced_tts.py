#!/usr/bin/env python3
"""
增强版TTS设置脚本
自动安装依赖和配置环境
"""

import os
import sys
import subprocess
import platform
import shutil
from pathlib import Path

def check_python_version():
    """检查Python版本"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ 错误: 需要Python 3.8或更高版本")
        print(f"   当前版本: {sys.version}")
        return False
    print(f"✅ Python版本检查通过: {sys.version}")
    return True

def install_system_dependencies():
    """安装系统依赖"""
    print("\n📦 检查系统依赖...")
    
    system = platform.system().lower()
    
    if system == "darwin":  # macOS
        print("🍎 检测到macOS系统")
        
        # 检查Homebrew
        if shutil.which("brew") is None:
            print("⚠️ 未检测到Homebrew，请先安装Homebrew:")
            print("   /bin/bash -c \"$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"")
            return False
        
        # 安装ffmpeg
        try:
            result = subprocess.run(["brew", "list", "ffmpeg"], capture_output=True)
            if result.returncode != 0:
                print("📥 安装FFmpeg...")
                subprocess.check_call(["brew", "install", "ffmpeg"])
            else:
                print("✅ FFmpeg已安装")
        except Exception as e:
            print(f"⚠️ FFmpeg安装失败: {e}")
            print("   请手动安装: brew install ffmpeg")
    
    elif system == "linux":
        print("🐧 检测到Linux系统")
        
        # 尝试使用apt安装 (Ubuntu/Debian)
        if shutil.which("apt"):
            try:
                print("📥 安装FFmpeg (apt)...")
                subprocess.check_call(["sudo", "apt", "update"])
                subprocess.check_call(["sudo", "apt", "install", "-y", "ffmpeg"])
                print("✅ FFmpeg安装完成")
            except Exception as e:
                print(f"⚠️ apt安装失败: {e}")
        
        # 尝试使用yum安装 (CentOS/RHEL)
        elif shutil.which("yum"):
            try:
                print("📥 安装FFmpeg (yum)...")
                subprocess.check_call(["sudo", "yum", "install", "-y", "ffmpeg"])
                print("✅ FFmpeg安装完成")
            except Exception as e:
                print(f"⚠️ yum安装失败: {e}")
    
    elif system == "windows":
        print("🪟 检测到Windows系统")
        print("⚠️ 请手动安装FFmpeg:")
        print("   1. 访问 https://ffmpeg.org/download.html")
        print("   2. 下载Windows版本")
        print("   3. 添加到系统PATH")
    
    return True

def install_python_dependencies():
    """安装Python依赖"""
    print("\n📦 安装Python依赖...")
    
    # 基础依赖
    basic_deps = [
        "fastapi",
        "uvicorn[standard]", 
        "python-multipart",
        "aiofiles",
        "librosa",
        "soundfile", 
        "numpy",
        "pydub",
        "scipy",
        "torch",
        "torchaudio"
    ]
    
    try:
        for dep in basic_deps:
            print(f"📥 安装 {dep}...")
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", dep
            ])
        
        print("✅ 基础依赖安装完成")
        
        # 可选的Coqui TTS
        print("\n🎤 安装Coqui TTS (可选，用于高质量语音合成)...")
        choice = input("是否安装Coqui TTS? (y/N): ").lower().strip()
        
        if choice in ['y', 'yes']:
            print("📥 安装Coqui TTS...")
            try:
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install", "TTS"
                ])
                print("✅ Coqui TTS安装成功")
                return True
            except Exception as e:
                print(f"⚠️ Coqui TTS安装失败: {e}")
                print("   应用仍可使用增强版TTS功能")
        else:
            print("⏭️ 跳过Coqui TTS安装")
        
        return True
        
    except Exception as e:
        print(f"❌ Python依赖安装失败: {e}")
        return False

def setup_directories():
    """创建必要的目录"""
    print("\n📁 创建目录结构...")
    
    directories = [
        "backend/uploads",
        "backend/outputs", 
        "logs"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        print(f"✅ 创建目录: {dir_path}")

def create_run_scripts():
    """创建运行脚本"""
    print("\n📝 创建运行脚本...")
    
    # 创建增强版运行脚本
    enhanced_script = """#!/bin/bash
# 增强版TTS服务启动脚本

echo "🚀 启动增强版Index-TTS服务..."
echo "新功能包括:"
echo "  • WebM格式支持"
echo "  • 高级降噪处理"
echo "  • 中文声调优化"
echo "  • 声音克隆模拟"
echo "  • Coqui TTS集成"
echo ""

cd backend
python app_enhanced.py
"""
    
    with open("run_enhanced.sh", "w") as f:
        f.write(enhanced_script)
    
    # 在Unix系统上添加执行权限
    if platform.system() != "Windows":
        os.chmod("run_enhanced.sh", 0o755)
    
    # Windows批处理文件
    windows_script = """@echo off
echo 🚀 启动增强版Index-TTS服务...
echo 新功能包括:
echo   • WebM格式支持
echo   • 高级降噪处理  
echo   • 中文声调优化
echo   • 声音克隆模拟
echo   • Coqui TTS集成
echo.

cd backend
python app_enhanced.py
pause
"""
    
    with open("run_enhanced.bat", "w") as f:
        f.write(windows_script)
    
    print("✅ 运行脚本已创建:")
    print("   • run_enhanced.sh (Linux/macOS)")
    print("   • run_enhanced.bat (Windows)")

def update_requirements():
    """更新requirements.txt"""
    print("\n📝 更新requirements.txt...")
    
    requirements_content = """# 增强版TTS依赖
fastapi
uvicorn[standard]
python-multipart
aiofiles
librosa
soundfile
numpy
pydub
scipy
torch
torchaudio

# 可选依赖 (用于最佳语音质量)
# TTS>=0.20.0  # Coqui TTS - 取消注释以启用
"""
    
    with open("backend/requirements.txt", "w") as f:
        f.write(requirements_content)
    
    print("✅ requirements.txt已更新")

def create_configuration():
    """创建配置文件"""
    print("\n⚙️ 创建配置文件...")
    
    config_content = """{
    "tts_settings": {
        "default_engine": "enhanced",
        "sample_rate": 22050,
        "chinese_optimization": true,
        "noise_reduction": true,
        "voice_cloning": true
    },
    "audio_processing": {
        "supported_formats": [".wav", ".mp3", ".flac", ".webm", ".ogg", ".m4a", ".aac"],
        "max_file_size": "50MB",
        "max_text_length": 1000
    },
    "server": {
        "host": "0.0.0.0",
        "port": 8890,
        "debug": false
    },
    "cleanup": {
        "auto_cleanup": true,
        "keep_uploads": 10,
        "keep_outputs": 20
    }
}"""
    
    with open("config.json", "w") as f:
        f.write(config_content)
    
    print("✅ 配置文件已创建: config.json")

def run_tests():
    """运行测试"""
    print("\n🧪 运行测试...")
    
    choice = input("是否运行测试验证安装? (Y/n): ").lower().strip()
    
    if choice not in ['n', 'no']:
        try:
            subprocess.check_call([sys.executable, "test_enhanced_tts.py"])
            print("✅ 测试完成")
        except Exception as e:
            print(f"⚠️ 测试运行失败: {e}")
            print("   请检查安装是否正确")

def print_success_message():
    """打印成功消息"""
    print("\n" + "🎉" * 20)
    print("✅ 增强版TTS设置完成!")
    print("🎉" * 20)
    print()
    print("📋 下一步:")
    print("1. 启动服务:")
    
    system = platform.system()
    if system == "Windows":
        print("   双击 run_enhanced.bat")
        print("   或运行: cd backend && python app_enhanced.py")
    else:
        print("   运行: ./run_enhanced.sh")  
        print("   或运行: cd backend && python app_enhanced.py")
    
    print()
    print("2. 打开浏览器访问: http://localhost:8890")
    print()
    print("🎵 新功能:")
    print("  • 支持WebM/OGG等更多音频格式")
    print("  • 智能降噪和音频预处理")
    print("  • 中文语音声调优化")
    print("  • 声音克隆和情感控制")
    print("  • Coqui TTS高质量合成 (如已安装)")
    print()
    print("📖 查看 enhanced_tts_test_report.md 了解性能测试结果")
    print()

def main():
    """主安装函数"""
    print("🎵 增强版Index-TTS设置向导")
    print("=" * 50)
    
    try:
        # 1. 检查Python版本
        if not check_python_version():
            return
        
        # 2. 安装系统依赖
        install_system_dependencies()
        
        # 3. 安装Python依赖
        if not install_python_dependencies():
            return
        
        # 4. 创建目录结构
        setup_directories()
        
        # 5. 更新requirements
        update_requirements()
        
        # 6. 创建运行脚本
        create_run_scripts()
        
        # 7. 创建配置文件
        create_configuration()
        
        # 8. 运行测试
        run_tests()
        
        # 9. 显示成功消息
        print_success_message()
        
    except KeyboardInterrupt:
        print("\n❌ 安装被用户取消")
    except Exception as e:
        print(f"\n❌ 安装过程中发生错误: {e}")
        print("请检查错误信息并重试")

if __name__ == "__main__":
    main()