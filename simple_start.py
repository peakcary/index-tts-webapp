#!/usr/bin/env python3
"""
简化版启动脚本 - 不依赖外部库
"""

import os
import sys
import subprocess
from pathlib import Path

def create_simple_backend():
    """创建一个简化的后端，不依赖复杂的库"""
    simple_app = '''
import os
import json
import uuid
import shutil
from pathlib import Path

try:
    from fastapi import FastAPI, File, UploadFile, Form, HTTPException
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import HTMLResponse, FileResponse
    import uvicorn
except ImportError:
    print("❌ FastAPI 未安装。请运行:")
    print("pip install fastapi uvicorn python-multipart")
    sys.exit(1)

app = FastAPI(title="Index-TTS Web Application (Simple Mode)", version="1.0.0")

# 配置目录
UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"
FRONTEND_DIR = "../frontend"

# 确保目录存在
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 挂载静态文件
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """返回主页面"""
    try:
        with open(os.path.join(FRONTEND_DIR, "index.html"), "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Frontend not found</h1>", status_code=404)

@app.post("/api/upload-audio")
async def upload_audio(file: UploadFile = File(...)):
    """上传参考音频文件（简化版）"""
    try:
        if not file.content_type.startswith("audio/"):
            raise HTTPException(status_code=400, detail="Please upload an audio file")
        
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = os.path.getsize(file_path)
        
        return {
            "success": True,
            "file_id": unique_filename,
            "filename": file.filename,
            "audio_info": {
                "duration": 5.0,  # 模拟数据
                "sample_rate": 22050,
                "file_size": file_size
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/api/synthesize")
async def synthesize_speech(
    text: str = Form(...),
    file_id: str = Form(...),
    language: str = Form(default="zh")
):
    """合成语音（演示模式）"""
    try:
        if not text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        reference_audio_path = os.path.join(UPLOAD_DIR, file_id)
        if not os.path.exists(reference_audio_path):
            raise HTTPException(status_code=404, detail="Reference audio not found")
        
        # 创建一个演示用的"合成"音频（复制原文件）
        output_filename = f"tts_{uuid.uuid4().hex}.wav"
        output_path = os.path.join(OUTPUT_DIR, output_filename)
        shutil.copy2(reference_audio_path, output_path)
        
        return {
            "success": True,
            "audio_url": f"/outputs/{output_filename}",
            "filename": output_filename,
            "audio_info": {
                "duration": 5.0,
                "sample_rate": 22050,
                "file_size": os.path.getsize(output_path)
            },
            "text": text,
            "language": language
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")

@app.get("/api/download/{filename}")
async def download_audio(filename: str):
    """下载生成的音频文件"""
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Audio file not found")
    
    return FileResponse(
        file_path,
        media_type="audio/wav",
        filename=filename,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "model_loaded": False,  # 演示模式
        "device": "cpu",
        "mode": "demo"
    }

if __name__ == "__main__":
    print("🎵 Index-TTS Web应用 (演示模式)")
    print("=" * 40)
    print("📝 当前运行在演示模式")
    print("🔄 语音合成功能会返回原始音频文件")
    print("🚀 启动地址: http://localhost:8890")
    print("📋 按Ctrl+C停止服务")
    print("=" * 40)
    
    uvicorn.run(app, host="0.0.0.0", port=8890)
'''
    
    # 写入简化后端文件
    simple_path = Path("backend/simple_app.py")
    with open(simple_path, 'w', encoding='utf-8') as f:
        f.write(simple_app)
    
    return simple_path

def main():
    print("🎵 Index-TTS 简化启动器")
    print("=" * 30)
    
    # 检查基本依赖
    try:
        import sys
        if sys.version_info < (3, 8):
            print("❌ 需要Python 3.8+")
            return
        print(f"✅ Python: {sys.version.split()[0]}")
    except Exception as e:
        print(f"❌ Python检查失败: {e}")
        return
    
    # 检查FastAPI是否可用
    try:
        subprocess.check_output([sys.executable, "-c", "import fastapi"], 
                              stderr=subprocess.STDOUT)
        print("✅ FastAPI 已安装")
        use_full_backend = True
    except subprocess.CalledProcessError:
        print("⚠️  FastAPI 未安装，将创建简化版")
        print("💡 如需完整功能，请运行:")
        print("   pip install fastapi uvicorn python-multipart")
        use_full_backend = False
    
    # 切换到backend目录
    try:
        os.chdir("backend")
        print("✅ 切换到backend目录")
    except FileNotFoundError:
        print("❌ backend目录不存在")
        return
    
    # 运行服务
    try:
        if use_full_backend and Path("app.py").exists():
            print("🚀 启动完整版后端...")
            subprocess.call([sys.executable, "app.py"])
        else:
            # 创建并运行简化版
            print("🚀 启动演示版后端...")
            simple_path = create_simple_backend()
            subprocess.call([sys.executable, str(simple_path)])
            
    except KeyboardInterrupt:
        print("\n👋 服务已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

if __name__ == "__main__":
    main()