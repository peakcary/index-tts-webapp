from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
import os
import uuid
import shutil
from typing import Optional
import uvicorn

from tts_service_simple import TTSService

app = FastAPI(title="Index-TTS Web Application", version="1.0.0")

# 初始化TTS服务
tts_service = TTSService()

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
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

@app.on_event("startup")
async def startup_event():
    """应用启动时加载TTS模型"""
    print("🚀 启动 Index-TTS Web 应用...")
    tts_service.load_model()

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
    """上传参考音频文件"""
    try:
        # 检查文件类型
        if not file.content_type or not file.content_type.startswith("audio/"):
            raise HTTPException(status_code=400, detail="请上传音频文件")
        
        # 生成唯一文件名
        file_extension = os.path.splitext(file.filename or "audio.wav")[1]
        if not file_extension:
            file_extension = ".wav"
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # 保存文件
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # 获取音频信息
        audio_info = tts_service.get_audio_info(file_path)
        
        return {
            "success": True,
            "file_id": unique_filename,
            "filename": file.filename,
            "audio_info": audio_info
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")

@app.post("/api/synthesize")
async def synthesize_speech(
    text: str = Form(...),
    file_id: str = Form(...),
    language: str = Form(default="zh")
):
    """合成语音"""
    try:
        # 检查参数
        if not text.strip():
            raise HTTPException(status_code=400, detail="文本不能为空")
        
        if len(text) > 1000:
            raise HTTPException(status_code=400, detail="文本过长 (最大1000字符)")
        
        # 检查参考音频文件
        reference_audio_path = os.path.join(UPLOAD_DIR, file_id)
        if not os.path.exists(reference_audio_path):
            raise HTTPException(status_code=404, detail="参考音频未找到")
        
        # 预处理音频
        processed_audio = tts_service.preprocess_audio(reference_audio_path)
        
        # 合成语音
        output_path = tts_service.synthesize_speech(
            text=text,
            reference_audio=processed_audio,
            language=language,
            output_dir=OUTPUT_DIR
        )
        
        # 获取生成音频的信息
        output_filename = os.path.basename(output_path)
        audio_info = tts_service.get_audio_info(output_path)
        
        return {
            "success": True,
            "audio_url": f"/outputs/{output_filename}",
            "filename": output_filename,
            "audio_info": audio_info,
            "text": text,
            "language": language
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"合成失败: {str(e)}")

@app.get("/api/download/{filename}")
async def download_audio(filename: str):
    """下载生成的音频文件"""
    file_path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="音频文件未找到")
    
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
        "model_loaded": tts_service.model_loaded,
        "device": tts_service.device,
        "mode": "demo" if not tts_service.model_loaded else "full"
    }

@app.delete("/api/cleanup")
async def cleanup_files():
    """清理临时文件"""
    try:
        # 清理上传文件
        for filename in os.listdir(UPLOAD_DIR):
            if filename != '.gitkeep':
                file_path = os.path.join(UPLOAD_DIR, filename)
                os.remove(file_path)
        
        # 清理输出文件
        for filename in os.listdir(OUTPUT_DIR):
            if filename != '.gitkeep':
                file_path = os.path.join(OUTPUT_DIR, filename)
                os.remove(file_path)
        
        return {"success": True, "message": "文件清理成功"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清理失败: {str(e)}")

if __name__ == "__main__":
    print("🎵 Index-TTS Web应用启动")
    print("=" * 40)
    print("📝 当前运行模式: 演示模式")
    print("🔄 语音合成将使用参考音频作为输出")
    print("🌐 访问地址: http://localhost:8890")
    print("📋 按 Ctrl+C 停止服务")
    print("=" * 40)
    uvicorn.run(app, host="0.0.0.0", port=8890)