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

# 导入声音克隆TTS服务
from voice_cloning_tts import VoiceCloningTTSService
from real_tts_service import RealTTSService

app = FastAPI(title="Voice Cloning TTS Application", version="4.0.0")

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化TTS服务
voice_cloning_tts = VoiceCloningTTSService()
real_tts = RealTTSService()  # 作为无参考音频时的备用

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
    logger.info("🎤 Loading Voice Cloning TTS Service...")
    
    # 声音克隆引擎
    vc_engines = voice_cloning_tts.get_available_engines()
    logger.info(f"✅ 发现 {len(vc_engines)} 个声音克隆引擎")
    
    for engine_id, engine_info in vc_engines.items():
        logger.info(f"   🎤 {engine_info['name']} - 质量: {engine_info['quality']}")
    
    # 备用引擎
    backup_engines = real_tts.get_available_engines()
    logger.info(f"✅ 发现 {len(backup_engines)} 个备用TTS引擎")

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
    """上传参考音频文件 - 用于声音克隆"""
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
        
        # 分析音频文件
        audio_info = analyze_reference_audio(file_path)
        
        logger.info(f"Reference audio uploaded: {unique_filename}")
        
        return {
            "success": True,
            "file_id": unique_filename,
            "filename": file.filename,
            "audio_info": audio_info,
            "message": "参考音频已上传，现在输入文本即可生成相似声音的语音"
        }
        
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/api/synthesize")
async def synthesize_speech(
    text: str = Form(...),
    file_id: str = Form(default=""),
    language: str = Form(default="zh"),
    tts_engine: str = Form(default="auto"),  # "auto", "coqui_xtts", "enhanced_matching", "no_cloning"
    voice_style: str = Form(default="natural")
):
    """声音克隆语音合成 - 核心功能"""
    try:
        # 检查参数
        if not text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if len(text) > 2000:
            raise HTTPException(status_code=400, detail="Text too long (max 2000 characters)")
        
        logger.info(f"🎤 Processing voice synthesis:")
        logger.info(f"   Text: '{text[:50]}...'")
        logger.info(f"   Language: {language}")
        logger.info(f"   Engine: {tts_engine}")
        logger.info(f"   File ID: {file_id}")
        
        output_path = None
        engine_used = None
        synthesis_type = None
        
        # 判断合成类型
        if file_id and file_id.strip():
            # 有参考音频 - 进行声音克隆
            reference_audio_path = os.path.join(UPLOAD_DIR, file_id)
            
            if not os.path.exists(reference_audio_path):
                raise HTTPException(status_code=404, detail="Reference audio not found")
            
            logger.info(f"🎯 Voice Cloning Mode: Using reference audio")
            synthesis_type = "voice_cloning"
            
            # 选择声音克隆引擎
            if tts_engine == "auto":
                selected_engine = voice_cloning_tts.default_engine
            elif tts_engine in voice_cloning_tts.get_available_engines():
                selected_engine = tts_engine
            else:
                selected_engine = voice_cloning_tts.default_engine
                logger.warning(f"Engine {tts_engine} not available, using {selected_engine}")
            
            try:
                output_path = await voice_cloning_tts.synthesize_with_voice_cloning(
                    text=text,
                    reference_audio_path=reference_audio_path,
                    language=language,
                    engine=selected_engine,
                    output_dir=OUTPUT_DIR
                )
                engine_used = selected_engine
                
            except Exception as e:
                logger.error(f"Voice cloning failed: {e}")
                raise HTTPException(status_code=500, detail=f"Voice cloning failed: {str(e)}")
        
        else:
            # 无参考音频 - 使用普通TTS
            if tts_engine == "no_cloning" or not file_id:
                logger.info(f"🎵 Standard TTS Mode: No reference audio")
                synthesis_type = "standard_tts"
                
                try:
                    output_path = await real_tts.synthesize(
                        text=text,
                        language=language,
                        engine=None,  # 使用默认引擎
                        output_dir=OUTPUT_DIR
                    )
                    engine_used = real_tts.default_engine
                    
                except Exception as e:
                    logger.error(f"Standard TTS failed: {e}")
                    raise HTTPException(status_code=500, detail=f"Standard TTS failed: {str(e)}")
            else:
                raise HTTPException(status_code=400, detail="Please upload reference audio for voice cloning, or select 'no_cloning' mode")
        
        # 验证输出
        if not output_path or not os.path.exists(output_path):
            raise HTTPException(status_code=500, detail="Synthesis failed to produce output")
        
        # 获取生成音频的信息
        output_filename = os.path.basename(output_path)
        audio_info = analyze_generated_audio(output_path)
        
        # 根据合成类型提供不同的反馈信息
        if synthesis_type == "voice_cloning":
            quality_message = f"✅ 声音克隆完成！生成了模仿参考音频声音特征的语音"
            technical_info = f"使用 {voice_cloning_tts.available_engines.get(engine_used, {}).get('name', engine_used)} 引擎"
        else:
            quality_message = f"✅ 标准语音合成完成"
            technical_info = f"使用 {real_tts.available_engines.get(engine_used, {}).get('name', engine_used)} 引擎"
        
        logger.info(f"✅ Synthesis completed: {output_filename} ({synthesis_type})")
        
        return {
            "success": True,
            "audio_url": f"/outputs/{output_filename}",
            "filename": output_filename,
            "audio_info": audio_info,
            "text": text,
            "language": language,
            "synthesis_type": synthesis_type,
            "engine_used": engine_used,
            "engine_name": voice_cloning_tts.available_engines.get(engine_used, real_tts.available_engines.get(engine_used, {})).get('name', engine_used),
            "quality_message": quality_message,
            "technical_info": technical_info,
            "has_reference_audio": bool(file_id)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Synthesis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")

@app.get("/api/tts-engines")
async def get_available_engines():
    """获取可用的TTS引擎"""
    engines = {}
    
    # 声音克隆引擎
    vc_engines = voice_cloning_tts.get_available_engines()
    for engine_id, engine_info in vc_engines.items():
        engines[engine_id] = {
            "name": engine_info['name'],
            "description": f"声音克隆引擎 - 质量: {engine_info['quality']}",
            "available": True,
            "quality": engine_info['quality'],
            "voice_cloning": True,
            "free": engine_info.get('free', True),
            "offline": engine_info.get('offline', False),
            "features": ["voice_cloning", "reference_audio_required"],
            "languages": engine_info.get('languages', ['zh', 'en'])
        }
    
    # 标准TTS引擎
    standard_engines = real_tts.get_available_engines()
    for engine_id, engine_info in standard_engines.items():
        engines[f"standard_{engine_id}"] = {
            "name": f"{engine_info['name']} (标准)",
            "description": f"标准TTS引擎 - 质量: {engine_info['quality']}",
            "available": True,
            "quality": engine_info['quality'],
            "voice_cloning": False,
            "free": engine_info.get('free', True),
            "offline": engine_info.get('offline', False),
            "features": ["standard_tts", "no_reference_audio"],
            "languages": engine_info.get('languages', ['zh', 'en'])
        }
    
    # 自动选择
    engines["auto"] = {
        "name": "智能选择",
        "description": "根据是否有参考音频自动选择最佳引擎",
        "available": True,
        "quality": "excellent",
        "recommended": True,
        "voice_cloning": True
    }
    
    # 无克隆模式
    engines["no_cloning"] = {
        "name": "标准模式",
        "description": "使用标准TTS，不需要参考音频",
        "available": True,
        "quality": "good",
        "voice_cloning": False,
        "features": ["no_reference_audio_needed"]
    }
    
    return {"engines": engines}

@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    vc_engines = voice_cloning_tts.get_available_engines()
    standard_engines = real_tts.get_available_engines()
    
    return {
        "status": "healthy",
        "version": "4.0.0 (Voice Cloning TTS)",
        "voice_cloning_engines": len(vc_engines),
        "standard_tts_engines": len(standard_engines),
        "available_vc_engines": list(vc_engines.keys()),
        "available_standard_engines": list(standard_engines.keys()),
        "default_vc_engine": voice_cloning_tts.default_engine,
        "default_standard_engine": real_tts.default_engine
    }

@app.post("/api/analyze-audio")
async def analyze_uploaded_audio(file_id: str = Form(...)):
    """分析上传的参考音频"""
    try:
        reference_audio_path = os.path.join(UPLOAD_DIR, file_id)
        
        if not os.path.exists(reference_audio_path):
            raise HTTPException(status_code=404, detail="Audio file not found")
        
        analysis = analyze_reference_audio(reference_audio_path)
        
        return {
            "success": True,
            "file_id": file_id,
            "analysis": analysis,
            "recommendations": get_voice_cloning_recommendations(analysis)
        }
        
    except Exception as e:
        logger.error(f"Audio analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Audio analysis failed: {str(e)}")

def analyze_reference_audio(audio_path: str) -> dict:
    """分析参考音频的特征"""
    try:
        import soundfile as sf
        import numpy as np
        
        # 基本文件信息
        file_size = os.path.getsize(audio_path)
        
        try:
            audio, sr = sf.read(audio_path)
            
            duration = len(audio) / sr
            rms = np.sqrt(np.mean(audio**2))
            peak = np.max(np.abs(audio))
            
            # 语音质量评估
            if rms > 0.1 and duration > 2.0:
                quality = "excellent"
                suitability = "非常适合声音克隆"
            elif rms > 0.05 and duration > 1.0:
                quality = "good"
                suitability = "适合声音克隆"
            else:
                quality = "fair"
                suitability = "可能影响克隆效果"
            
            return {
                "duration": float(duration),
                "sample_rate": int(sr),
                "rms_level": float(rms),
                "peak_level": float(peak),
                "file_size": file_size,
                "quality": quality,
                "suitability": suitability,
                "channels": 1 if len(audio.shape) == 1 else audio.shape[1]
            }
            
        except Exception:
            return {
                "file_size": file_size,
                "quality": "unknown",
                "suitability": "无法分析，将尝试处理",
                "note": "文件格式可能需要转换"
            }
            
    except Exception as e:
        return {
            "error": str(e),
            "quality": "error",
            "suitability": "分析失败"
        }

def analyze_generated_audio(audio_path: str) -> dict:
    """分析生成的音频"""
    try:
        import soundfile as sf
        import numpy as np
        
        audio, sr = sf.read(audio_path)
        
        return {
            "duration": float(len(audio) / sr),
            "sample_rate": int(sr),
            "file_size": os.path.getsize(audio_path),
            "peak_level": float(np.max(np.abs(audio))),
            "rms_level": float(np.sqrt(np.mean(audio**2))),
            "channels": 1 if len(audio.shape) == 1 else audio.shape[1]
        }
        
    except Exception:
        return {
            "file_size": os.path.getsize(audio_path) if os.path.exists(audio_path) else 0,
            "note": "Generated audio info not available"
        }

def get_voice_cloning_recommendations(analysis: dict) -> list:
    """根据音频分析提供声音克隆建议"""
    recommendations = []
    
    if analysis.get("duration", 0) < 2.0:
        recommendations.append("⚠️ 音频时长较短，建议使用3-10秒的音频获得更好效果")
    
    if analysis.get("rms_level", 0) < 0.05:
        recommendations.append("⚠️ 音频音量较低，建议提高音量或使用更清晰的录音")
    
    if analysis.get("quality") == "excellent":
        recommendations.append("✅ 音频质量优秀，预期可获得很好的声音克隆效果")
    elif analysis.get("quality") == "good":
        recommendations.append("✅ 音频质量良好，可获得不错的声音克隆效果")
    
    if not recommendations:
        recommendations.append("✅ 音频已准备就绪，可以开始声音克隆")
    
    return recommendations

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

if __name__ == "__main__":
    print("🎤 启动声音克隆TTS Web应用...")
    print("")
    print("🎯 功能说明:")
    print("  1. 上传参考音频文件")
    print("  2. 输入要合成的文本")
    print("  3. 系统生成模仿参考音频声音的语音")
    print("")
    print("🏆 支持的声音克隆引擎:")
    
    # 显示可用引擎
    vc_engines = voice_cloning_tts.get_available_engines()
    if vc_engines:
        for engine_id, engine_info in vc_engines.items():
            quality_emoji = {"excellent": "🏆", "very_good": "🥇", "good": "✅"}.get(engine_info['quality'], "📢")
            free_text = "免费" if engine_info.get('free') else "付费"
            offline_text = " | 离线" if engine_info.get('offline') else ""
            print(f"  {quality_emoji} {engine_info['name']} ({engine_id}) - {free_text}{offline_text}")
    else:
        print("  ⚠️ 暂无高级声音克隆引擎，使用增强匹配模式")
    
    print("=" * 60)
    print("💡 使用提示:")
    print("  • 上传3-10秒清晰的音频效果最佳")
    print("  • 支持多种音频格式 (WAV, MP3, WebM等)")
    print("  • 文本长度建议20-200字符")
    print("  • 中文和英文都有很好的支持")
    print("=" * 60)
    print("🌐 访问地址: http://localhost:8890")
    
    uvicorn.run(app, host="0.0.0.0", port=8890)