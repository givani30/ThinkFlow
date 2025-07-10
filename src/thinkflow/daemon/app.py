"""
FastAPI application setup for ThinkFlow daemon
"""

import tempfile
import os
import logging
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any
from datetime import datetime

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .daemon import ThinkFlowDaemon
from ..ai import get_ai_response, get_preset_names, get_preset_description


# Setup logging
logger = logging.getLogger(__name__)

# Global daemon instance
daemon = ThinkFlowDaemon()


# Pydantic models for request/response
class TranscribeResponse(BaseModel):
    text: str
    language: Optional[str] = None
    confidence: Optional[float] = None
    processing_time: float
    model_info: Dict[str, Any]
    live_mode: Optional[bool] = None


class StatusResponse(BaseModel):
    daemon_started: bool
    model_loaded: bool
    uptime_seconds: Optional[float] = None
    model_info: Optional[Dict[str, Any]] = None


class MetricsResponse(BaseModel):
    requests_total: int
    transcription_requests: int
    ai_enhancement_requests: int
    average_processing_time: Optional[float] = None
    model_load_count: int
    uptime_seconds: float


class AIEnhanceRequest(BaseModel):
    text: str
    preset: Optional[str] = "enhance"
    provider: Optional[str] = "gemini"


class AIEnhanceResponse(BaseModel):
    original_text: str
    enhanced_text: str
    preset: str
    provider: str
    processing_time: float


# Global metrics tracking
_metrics = {
    "requests_total": 0,
    "transcription_requests": 0,
    "ai_enhancement_requests": 0,
    "processing_times": [],
    "model_load_count": 0,
    "start_time": None
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage the daemon lifecycle during FastAPI startup and shutdown
    """
    # Startup
    _metrics["start_time"] = datetime.now()
    await daemon.start()
    logger.info("ThinkFlow daemon API is ready")
    
    yield
    
    # Shutdown
    await daemon.stop()
    logger.info("ThinkFlow daemon API shutdown complete")


# Create FastAPI application with lifespan management
app = FastAPI(
    title="ThinkFlow JIT Caching Daemon",
    description="Just-In-Time caching daemon for AI model lifecycle management",
    version="0.1.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """
    Root endpoint for basic health check
    """
    return {"message": "ThinkFlow JIT Caching Daemon is running"}


@app.get("/health")
async def health():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "daemon_started": daemon.is_started,
        "model_loaded": daemon.is_loaded,
        "model_info": daemon.get_model_info() if daemon.is_loaded else None
    }


@app.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    audio_file: UploadFile = File(...),
    language: Optional[str] = Form(None),
    live_mode: str = Form("false"),
    beam_size: str = Form("5"),
    use_standard_model: str = Form("false")
):
    """
    Transcribe uploaded audio file
    
    Args:
        audio_file: Audio file to transcribe (WAV, MP3, etc.)
        language: Optional language code (e.g., 'en', 'nl')
        live_mode: "true" for fast live transcription, "false" for high-quality
        beam_size: Beam search size (1 for fast, 5 for quality)
        use_standard_model: "true" to force use of the standard (high-quality) model
    
    Returns:
        TranscribeResponse with transcription results
    """
    _metrics["requests_total"] += 1
    _metrics["transcription_requests"] += 1
    
    start_time = datetime.now()
    
    try:
        # Determine which model to use
        if use_standard_model.lower() == "true":
            voice_transcriber = await daemon.ensure_standard_model_loaded()
        else:
            voice_transcriber = await daemon.ensure_live_model_loaded()

        if not voice_transcriber:
            raise HTTPException(status_code=503, detail="Voice transcriber not available")
        
        # Save uploaded file to temporary location
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(audio_file.filename or "audio.wav")[1]) as temp_file:
            content = await audio_file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Prepare language parameter (None for auto-detection)
            lang_param = language if language and language.lower() != "auto" else None
            
            # Optimize processing for live mode
            if live_mode.lower() == "true":
                # Use faster settings for live feedback
                result = voice_transcriber.transcribe_audio(
                    temp_file_path, 
                    language=lang_param,
                    beam_size=int(beam_size) if beam_size != "5" else 1,  # Faster beam search
                    temperature=0.0,    # Deterministic
                    best_of=1          # Single pass
                )
            else:
                # Use high-quality settings for final transcription
                result = voice_transcriber.transcribe_audio(
                    temp_file_path, 
                    language=lang_param,
                    beam_size=int(beam_size),  # Use provided beam_size or default
                    best_of=5          # Multiple passes for accuracy
                )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            _metrics["processing_times"].append(processing_time)
            
            # Keep only last 1000 processing times for metrics
            if len(_metrics["processing_times"]) > 1000:
                _metrics["processing_times"] = _metrics["processing_times"][-1000:]
            
            model_info = (
                daemon.get_standard_model_info() if use_standard_model.lower() == "true" 
                else daemon.get_live_model_info()
            )

            response_data = {
                "text": result["text"],
                "language": result.get("language"),
                "confidence": result.get("confidence"),
                "processing_time": processing_time,
                "model_info": model_info
            }
            
            # Add live_mode flag for debugging
            response_data["live_mode"] = live_mode.lower() == "true"
            
            return TranscribeResponse(**response_data)
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file_path)
            except OSError:
                logger.warning(f"Failed to delete temporary file: {temp_file_path}")
        
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


@app.get("/status", response_model=StatusResponse)
async def get_status():
    """
    Get detailed daemon status
    """
    _metrics["requests_total"] += 1
    
    uptime = None
    if _metrics["start_time"]:
        uptime = (datetime.now() - _metrics["start_time"]).total_seconds()
    
    return StatusResponse(
        daemon_started=daemon.is_started,
        model_loaded=daemon.is_loaded,
        uptime_seconds=uptime,
        model_info=daemon.get_model_info() if daemon.is_loaded else None
    )


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    """
    Get performance and usage metrics
    """
    _metrics["requests_total"] += 1
    
    uptime = 0.0
    if _metrics["start_time"]:
        uptime = (datetime.now() - _metrics["start_time"]).total_seconds()
    
    avg_processing_time = None
    if _metrics["processing_times"]:
        avg_processing_time = sum(_metrics["processing_times"]) / len(_metrics["processing_times"])
    
    return MetricsResponse(
        requests_total=_metrics["requests_total"],
        transcription_requests=_metrics["transcription_requests"],
        ai_enhancement_requests=_metrics["ai_enhancement_requests"],
        average_processing_time=avg_processing_time,
        model_load_count=_metrics["model_load_count"],
        uptime_seconds=uptime
    )


@app.post("/ai-enhance", response_model=AIEnhanceResponse)
async def enhance_with_ai(request: AIEnhanceRequest):
    """
    Enhance text using AI with various presets
    
    Args:
        request: AIEnhanceRequest containing text, preset, and provider
    
    Returns:
        AIEnhanceResponse with enhanced text and metadata
    """
    _metrics["requests_total"] += 1
    _metrics["ai_enhancement_requests"] += 1
    
    start_time = datetime.now()
    
    try:
        # Validate preset
        available_presets = get_preset_names()
        if request.preset not in available_presets:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid preset '{request.preset}'. Available: {available_presets}"
            )
        
        # Run AI enhancement in thread pool to avoid blocking
        import asyncio
        loop = asyncio.get_event_loop()
        enhanced_text = await loop.run_in_executor(
            None, 
            get_ai_response, 
            request.text, 
            request.provider, 
            request.preset
        )
        
        if enhanced_text is None:
            raise HTTPException(
                status_code=503, 
                detail=f"AI enhancement failed with provider '{request.provider}'"
            )
        
        processing_time = (datetime.now() - start_time).total_seconds()
        _metrics["processing_times"].append(processing_time)
        
        # Keep only last 1000 processing times for metrics
        if len(_metrics["processing_times"]) > 1000:
            _metrics["processing_times"] = _metrics["processing_times"][-1000:]
        
        return AIEnhanceResponse(
            original_text=request.text,
            enhanced_text=enhanced_text,
            preset=request.preset,
            provider=request.provider,
            processing_time=processing_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI enhancement failed: {e}")
        raise HTTPException(status_code=500, detail=f"AI enhancement failed: {str(e)}")


@app.get("/ai-presets")
async def get_ai_presets():
    """
    Get available AI enhancement presets
    
    Returns:
        Dictionary of preset names and descriptions
    """
    _metrics["requests_total"] += 1
    
    presets = {}
    for preset_name in get_preset_names():
        presets[preset_name] = get_preset_description(preset_name)
    
    return {"presets": presets}


@app.post("/shutdown")
async def shutdown_daemon():
    """
    Gracefully shutdown the daemon
    
    Returns:
        Confirmation message
    """
    import asyncio
    import os
    import signal
    
    logger.info("Shutdown requested via API")
    
    # Schedule shutdown after sending response
    def delayed_shutdown():
        logger.info("Initiating graceful shutdown...")
        os.kill(os.getpid(), signal.SIGTERM)
    
    # Use asyncio to delay shutdown so we can return a response
    asyncio.get_event_loop().call_later(0.5, delayed_shutdown)
    
    return {"message": "Daemon shutdown initiated"}