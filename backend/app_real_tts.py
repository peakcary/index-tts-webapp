from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
import os
import uuid
import shutil
from typing import Optional
import uvicorn
import logging
import asyncio

# 导入真正的TTS服务
from real_tts_service import RealTTSService
from enhanced_tts_service import EnhancedTTSService

app = FastAPI(title="Real TTS Web Application", version="3.0.0")

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化TTS服务
real_tts = RealTTSService()
enhanced_tts = EnhancedTTSService()  # 保留增强版作为备用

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
    logger.info("🚀 Loading Real TTS models...")
    
    # 真正的TTS服务已经在初始化时检测了可用引擎
    available_engines = real_tts.get_available_engines()
    logger.info(f"✅ 发现 {len(available_engines)} 个真正的TTS引擎")
    
    for engine_id, engine_info in available_engines.items():
        logger.info(f"   • {engine_info['name']} - 质量: {engine_info['quality']}")
    
    # 加载增强版TTS作为备用
    enhanced_tts.load_model()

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
    """上传参考音频文件 - 真正的TTS通常不需要参考音频"""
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
        
        # 获取音频信息
        audio_info = enhanced_tts.get_audio_info(file_path)
        
        logger.info(f"Audio uploaded: {unique_filename}")
        
        return {
            "success": True,
            "file_id": unique_filename,
            "filename": file.filename,
            "audio_info": audio_info,
            "note": "真正的TTS通常不需要参考音频，但已保存供增强版TTS使用"
        }
        
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/api/synthesize")
async def synthesize_speech(
    text: str = Form(...),
    file_id: str = Form(default=""),
    language: str = Form(default="zh"),
    tts_engine: str = Form(default="auto"),  # "auto", "edge_tts", "gtts", "pyttsx3", "system", "enhanced"
    voice: str = Form(default=""),
    quality: str = Form(default="high")  # "high", "medium", "low"
):
    """真正的高质量语音合成"""
    try:
        # 检查参数
        if not text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if len(text) > 2000:
            raise HTTPException(status_code=400, detail="Text too long (max 2000 characters)")
        
        logger.info(f"🎵 Processing synthesis: engine={tts_engine}, text='{text[:50]}...', language={language}")
        
        output_path = None
        engine_used = None
        
        # 智能选择TTS引擎
        if tts_engine == "auto" or tts_engine not in ["enhanced"]:
            # 使用真正的TTS引擎
            try:
                # 如果指定了具体引擎，使用该引擎；否则使用默认引擎
                selected_engine = None if tts_engine == "auto" else tts_engine
                
                output_path = await real_tts.synthesize(
                    text=text,
                    language=language,
                    engine=selected_engine,
                    voice=voice if voice else None,
                    output_dir=OUTPUT_DIR
                )
                engine_used = selected_engine or real_tts.default_engine
                
            except Exception as e:
                logger.warning(f"真实TTS失败: {e}, 回退到增强版TTS")
                # 回退到增强版TTS
                if file_id:
                    reference_audio_path = os.path.join(UPLOAD_DIR, file_id)
                    if os.path.exists(reference_audio_path):
                        processed_audio = enhanced_tts.preprocess_audio(reference_audio_path)
                        output_path = enhanced_tts.synthesize_speech(
                            text=text,
                            reference_audio=processed_audio,
                            language=language,
                            output_dir=OUTPUT_DIR,
                            voice_style="natural"
                        )
                        engine_used = "enhanced (fallback)"
                    else:
                        raise HTTPException(status_code=404, detail="Reference audio required for enhanced TTS")
                else:
                    raise HTTPException(status_code=500, detail="No reference audio for fallback TTS")
        
        else:
            # 使用增强版TTS
            if not file_id:
                raise HTTPException(status_code=400, detail="Reference audio required for enhanced TTS")
            
            reference_audio_path = os.path.join(UPLOAD_DIR, file_id)
            if not os.path.exists(reference_audio_path):
                raise HTTPException(status_code=404, detail="Reference audio not found")
            
            processed_audio = enhanced_tts.preprocess_audio(reference_audio_path)
            output_path = enhanced_tts.synthesize_speech(
                text=text,
                reference_audio=processed_audio,
                language=language,
                output_dir=OUTPUT_DIR,
                voice_style="natural"
            )
            engine_used = "enhanced"
        
        if not output_path or not os.path.exists(output_path):
            raise HTTPException(status_code=500, detail="Synthesis failed to produce output")
        
        # 获取生成音频的信息
        output_filename = os.path.basename(output_path)
        audio_info = enhanced_tts.get_audio_info(output_path)
        
        logger.info(f"✅ Synthesis completed: {output_filename} using {engine_used}")
        
        return {
            "success": True,
            "audio_url": f"/outputs/{output_filename}",
            "filename": output_filename,
            "audio_info": audio_info,
            "text": text,
            "language": language,
            "tts_engine": engine_used,
            "quality": "真实TTS引擎" if engine_used != "enhanced" else "增强版模拟"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Synthesis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")

@app.get("/api/tts-engines")
async def get_available_engines():
    """获取可用的TTS引擎"""
    real_engines = real_tts.get_available_engines()
    
    engines = {}
    
    # 添加真实TTS引擎
    for engine_id, engine_info in real_engines.items():
        engines[engine_id] = {
            "name": engine_info['name'],
            "description": f"真实TTS引擎 - 质量: {engine_info['quality']}",
            "available": True,
            "quality": engine_info['quality'],
            "free": engine_info.get('free', True),
            "offline": engine_info.get('offline', False),
            "features": ["high_quality", "natural_voice", "multiple_languages"],
            "languages": engine_info.get('languages', ['zh', 'en']),
            "voices": engine_info.get('voices', [])
        }
    
    # 添加增强版TTS作为备用
    engines["enhanced"] = {
        "name": "Enhanced TTS",
        "description": "增强版语音合成（备用）",
        "available": True,
        "quality": "good",
        "free": True,
        "offline": True,
        "features": ["voice_cloning_simulation", "chinese_optimization"],
        "languages": ["zh", "en"],
        "note": "需要参考音频"
    }
    
    # 添加自动选择
    engines["auto"] = {
        "name": "智能选择",
        "description": "自动选择最佳可用TTS引擎",
        "available": True,
        "quality": "excellent",
        "recommended": True
    }
    
    return {"engines": engines}

@app.get("/api/voices/{engine}")
async def get_voices(engine: str):
    """获取指定引擎的可用声音"""
    if engine in real_tts.get_available_engines():
        voices = real_tts.get_available_voices(engine)
        return {"voices": voices}
    else:
        return {"voices": []}

@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    real_engines = real_tts.get_available_engines()
    return {
        "status": "healthy",
        "version": "3.0.0 (Real TTS)",
        "real_tts_engines": len(real_engines),
        "available_engines": list(real_engines.keys()),
        "default_engine": real_tts.default_engine,
        "enhanced_tts_available": True
    }

@app.post("/api/test-synthesis")
async def test_synthesis(engine: str = Form(...)):
    """测试指定TTS引擎"""
    try:
        test_text = "这是一个语音合成测试。Hello, this is a TTS test."
        
        if engine == "enhanced":
            # 创建测试参考音频
            import numpy as np
            import soundfile as sf
            test_audio = np.sin(2 * np.pi * 440 * np.linspace(0, 2, 44100))
            test_ref_path = os.path.join(UPLOAD_DIR, "test_ref.wav")
            sf.write(test_ref_path, test_audio, 22050)
            
            processed_audio = enhanced_tts.preprocess_audio(test_ref_path)
            output_path = enhanced_tts.synthesize_speech(
                text=test_text,
                reference_audio=processed_audio,
                language="zh",
                output_dir=OUTPUT_DIR
            )
        else:
            output_path = await real_tts.synthesize(
                text=test_text,
                language="zh",
                engine=engine,
                output_dir=OUTPUT_DIR
            )
        
        output_filename = os.path.basename(output_path)
        
        return {
            "success": True,
            "message": f"引擎 {engine} 测试成功",
            "audio_url": f"/outputs/{output_filename}",
            "filename": output_filename
        }
        
    except Exception as e:
        logger.error(f"Engine test failed: {e}")
        return {
            "success": False,
            "message": f"引擎 {engine} 测试失败: {str(e)}"
        }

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
        
        for filename in upload_files[10:]:
            file_path = os.path.join(UPLOAD_DIR, filename)
            os.remove(file_path)
            cleaned_files += 1
        
        # 清理输出文件 (保留最近的20个)
        output_files = sorted(
            [f for f in os.listdir(OUTPUT_DIR) if os.path.isfile(os.path.join(OUTPUT_DIR, f))],
            key=lambda x: os.path.getmtime(os.path.join(OUTPUT_DIR, x)),
            reverse=True
        )
        
        for filename in output_files[20:]:
            file_path = os.path.join(OUTPUT_DIR, filename)
            os.remove(file_path)
            cleaned_files += 1
        
        logger.info(f"Cleaned up {cleaned_files} old files")
        return {"success": True, "message": f"Cleaned up {cleaned_files} files"}
        
    except Exception as e:
        logger.error(f"Cleanup failed: {e}")
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")

if __name__ == "__main__":
    print("🎵 启动真正的TTS Web应用...")
    print("🚀 真实TTS引擎:")
    
    # 显示可用引擎
    available = real_tts.get_available_engines()
    if available:
        for engine_id, engine_info in available.items():
            quality_emoji = {"excellent": "🏆", "very_good": "🥇", "good": "✅"}.get(engine_info['quality'], "📢")
            free_text = "免费" if engine_info.get('free') else "付费"
            offline_text = " | 离线" if engine_info.get('offline') else ""
            print(f"  {quality_emoji} {engine_info['name']} ({engine_id}) - {free_text}{offline_text}")
    else:
        print("  ⚠️ 未发现真实TTS引擎，将使用增强版TTS")
    
    print("=" * 60)
    print("💡 推荐引擎:")
    print("  • Edge-TTS: 微软免费高质量TTS，支持多种中文声音")
    print("  • gTTS: 谷歌TTS，质量优秀，需要网络连接")
    print("  • Pyttsx3: 本地离线TTS，适合无网络环境")
    print("=" * 60)
    print("访问地址: http://localhost:8890")
    
    uvicorn.run(app, host="0.0.0.0", port=8890)