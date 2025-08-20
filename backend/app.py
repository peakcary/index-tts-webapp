from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
import os
import uuid
import shutil
from typing import Optional
import uvicorn

from tts_service import TTSService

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

@app.on_event("startup")
async def startup_event():
    """应用启动时加载TTS模型"""
    print("Loading Index-TTS model...")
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
        if not file.content_type.startswith("audio/"):
            raise HTTPException(status_code=400, detail="Please upload an audio file")
        
        # 生成唯一文件名
        file_extension = os.path.splitext(file.filename)[1]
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
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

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
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if len(text) > 1000:
            raise HTTPException(status_code=400, detail="Text too long (max 1000 characters)")
        
        # 检查参考音频文件
        reference_audio_path = os.path.join(UPLOAD_DIR, file_id)
        if not os.path.exists(reference_audio_path):
            raise HTTPException(status_code=404, detail="Reference audio not found")
        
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
        "model_loaded": tts_service.model_loaded,
        "device": tts_service.device
    }

@app.delete("/api/cleanup")
async def cleanup_files():
    """清理临时文件"""
    try:
        # 清理上传文件
        for filename in os.listdir(UPLOAD_DIR):
            file_path = os.path.join(UPLOAD_DIR, filename)
            os.remove(file_path)
        
        # 清理输出文件
        for filename in os.listdir(OUTPUT_DIR):
            file_path = os.path.join(OUTPUT_DIR, filename)
            os.remove(file_path)
        
        return {"success": True, "message": "Files cleaned up successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")

if __name__ == "__main__":
    print("Starting Index-TTS Web Application...")
    print("Access the application at: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)