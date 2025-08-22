from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
import os
import uuid
import shutil
from typing import Optional
import uvicorn
import logging

# 导入增强版TTS服务
from enhanced_tts_service import EnhancedTTSService
from coqui_tts_integration import CoquiTTSService

app = FastAPI(title="Enhanced Index-TTS Web Application", version="2.0.0")

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化TTS服务
enhanced_tts = EnhancedTTSService()
coqui_tts = CoquiTTSService()

# 配置目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
FRONTEND_DIR = os.path.join(BASE_DIR, "../frontend")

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
    logger.info("Loading Enhanced TTS models...")
    
    # 加载增强版TTS
    enhanced_tts.load_model()
    
    # 尝试加载Coqui TTS
    if coqui_tts.available:
        logger.info("Attempting to load Coqui TTS...")
        coqui_tts.load_model()
    else:
        logger.warning("Coqui TTS not available. Install with: pip install TTS")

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
    """上传参考音频文件 - 支持更多格式"""
    try:
        # 支持的音频格式
        allowed_extensions = {'.wav', '.mp3', '.flac', '.webm', '.ogg', '.m4a', '.aac'}
        file_extension = os.path.splitext(file.filename.lower())[1] if file.filename else ''
        
        if not file.content_type.startswith("audio/") and file_extension not in allowed_extensions:
            logger.warning(f"File rejection: content_type={file.content_type}, extension={file_extension}")
            raise HTTPException(status_code=400, detail="Please upload a valid audio file")
        
        # 生成唯一文件名
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # 保存文件
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # 获取音频信息 (使用增强版)
        audio_info = enhanced_tts.get_audio_info(file_path)
        
        logger.info(f"Audio uploaded: {unique_filename}, info: {audio_info}")
        
        return {
            "success": True,
            "file_id": unique_filename,
            "filename": file.filename,
            "audio_info": audio_info
        }
        
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/api/synthesize")
async def synthesize_speech(
    text: str = Form(...),
    file_id: str = Form(...),
    language: str = Form(default="zh"),
    tts_engine: str = Form(default="enhanced"),  # "enhanced" 或 "coqui"
    voice_style: str = Form(default="natural")
):
    """增强版语音合成 - 支持多种TTS引擎"""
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
        
        logger.info(f"Processing synthesis: engine={tts_engine}, text='{text[:50]}...', language={language}")
        
        output_path = None
        
        # 根据选择的引擎进行合成
        if tts_engine == "coqui" and coqui_tts.model_loaded:
            # 使用Coqui TTS进行声音克隆
            logger.info("Using Coqui TTS for synthesis")
            output_path = coqui_tts.synthesize_with_voice_cloning(
                text=text,
                reference_audio=reference_audio_path,
                language=language,
                output_dir=OUTPUT_DIR
            )
        else:
            # 使用增强版TTS
            logger.info("Using Enhanced TTS for synthesis")
            
            # 预处理音频
            processed_audio = enhanced_tts.preprocess_audio(reference_audio_path)
            
            # 合成语音
            output_path = enhanced_tts.synthesize_speech(
                text=text,
                reference_audio=processed_audio,
                language=language,
                output_dir=OUTPUT_DIR,
                voice_style=voice_style
            )
        
        if not output_path or not os.path.exists(output_path):
            raise HTTPException(status_code=500, detail="Synthesis failed to produce output")
        
        # 获取生成音频的信息
        output_filename = os.path.basename(output_path)
        audio_info = enhanced_tts.get_audio_info(output_path)
        
        logger.info(f"Synthesis completed: {output_filename}")
        
        return {
            "success": True,
            "audio_url": f"/outputs/{output_filename}",
            "filename": output_filename,
            "audio_info": audio_info,
            "text": text,
            "language": language,
            "tts_engine": tts_engine,
            "voice_style": voice_style
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Synthesis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")

@app.get("/api/tts-engines")
async def get_available_engines():
    """获取可用的TTS引擎"""
    engines = {
        "enhanced": {
            "name": "Enhanced TTS",
            "description": "增强版语音合成，支持中文优化",
            "available": True,
            "features": ["webm_support", "noise_reduction", "chinese_tones", "voice_cloning_simulation"]
        }
    }
    
    if coqui_tts.available:
        engines["coqui"] = {
            "name": "Coqui TTS",
            "description": "开源TTS引擎，支持多语言声音克隆",
            "available": coqui_tts.model_loaded,
            "features": ["voice_cloning", "multilingual", "high_quality"],
            "languages": coqui_tts.get_available_languages(),
            "speakers": coqui_tts.get_available_speakers()
        }
    
    return {"engines": engines}

@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "enhanced_tts_loaded": enhanced_tts.model_loaded,
        "coqui_tts_available": coqui_tts.available,
        "coqui_tts_loaded": coqui_tts.model_loaded if coqui_tts.available else False,
        "device": enhanced_tts.device
    }

@app.post("/api/install-coqui")
async def install_coqui_tts():
    """安装Coqui TTS"""
    try:
        from coqui_tts_integration import install_coqui_tts
        success = install_coqui_tts()
        
        if success:
            # 重新初始化Coqui TTS
            global coqui_tts
            coqui_tts = CoquiTTSService()
            if coqui_tts.available:
                coqui_tts.load_model()
            
            return {"success": True, "message": "Coqui TTS installed successfully"}
        else:
            return {"success": False, "message": "Coqui TTS installation failed"}
            
    except Exception as e:
        logger.error(f"Coqui TTS installation error: {e}")
        raise HTTPException(status_code=500, detail=f"Installation failed: {str(e)}")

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

@app.delete("/api/cleanup")
async def cleanup_files():
    """清理临时文件"""
    try:
        cleaned_files = 0
        
        # 清理上传文件 (保留最近的10个)
        upload_files = sorted(
            [f for f in os.listdir(UPLOAD_DIR) if os.path.isfile(os.path.join(UPLOAD_DIR, f))],
            key=lambda x: os.path.getmtime(os.path.join(UPLOAD_DIR, x)),
            reverse=True
        )
        
        for filename in upload_files[10:]:  # 删除超过10个的旧文件
            file_path = os.path.join(UPLOAD_DIR, filename)
            os.remove(file_path)
            cleaned_files += 1
        
        # 清理输出文件 (保留最近的20个)
        output_files = sorted(
            [f for f in os.listdir(OUTPUT_DIR) if os.path.isfile(os.path.join(OUTPUT_DIR, f))],
            key=lambda x: os.path.getmtime(os.path.join(OUTPUT_DIR, x)),
            reverse=True
        )
        
        for filename in output_files[20:]:  # 删除超过20个的旧文件
            file_path = os.path.join(OUTPUT_DIR, filename)
            os.remove(file_path)
            cleaned_files += 1
        
        logger.info(f"Cleaned up {cleaned_files} old files")
        return {"success": True, "message": f"Cleaned up {cleaned_files} files"}
        
    except Exception as e:
        logger.error(f"Cleanup failed: {e}")
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")

if __name__ == "__main__":
    print("Starting Enhanced Index-TTS Web Application...")
    print("🚀 New features:")
    print("  • WebM format support")
    print("  • Advanced noise reduction") 
    print("  • Chinese tone optimization")
    print("  • Voice cloning simulation")
    print("  • Coqui TTS integration (if installed)")
    print("=" * 60)
    print("Access the application at: http://localhost:8890")
    uvicorn.run(app, host="0.0.0.0", port=8890)