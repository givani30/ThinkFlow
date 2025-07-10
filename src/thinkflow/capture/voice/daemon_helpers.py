"""
Daemon integration helpers for voice capture.

This module provides helper functions for integrating voice capture with the
ThinkFlow daemon for optimized transcription processing.
"""

import asyncio
import tempfile
import os
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
import numpy as np
import concurrent.futures

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False
    sf = None

from ...daemon_client import try_daemon_transcribe


def run_async_in_sync_context(coro):
    """
    Run an async coroutine from a synchronous context.
    
    Simplified version that handles event loop conflicts.
    """
    try:
        return asyncio.run(coro)
    except RuntimeError as e:
        if "cannot be called from a running event loop" in str(e):
            # Run in a thread to avoid event loop conflicts
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, coro)
                return future.result()
        raise


async def transcribe_audio_array_with_daemon(
    audio_array: np.ndarray,
    sample_rate: int,
    language: Optional[str] = None
) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Transcribe audio array using daemon with automatic fallback.
    
    Args:
        audio_array: Audio data as numpy array
        sample_rate: Sample rate of the audio
        language: Optional language code
        
    Returns:
        Tuple of (success, result_dict)
    """
    if not SOUNDFILE_AVAILABLE:
        return False, None
    
    # Create temporary audio file
    temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    temp_path = temp_file.name
    temp_file.close()
    
    try:
        # Write audio array to temporary file
        sf.write(temp_path, audio_array, sample_rate)
        
        # Try daemon transcription
        success, result = await try_daemon_transcribe(temp_path, language)
        return success, result
        
    except Exception as e:
        # Audio processing failed
        return False, None
        
    finally:
        # Clean up temporary file
        try:
            os.unlink(temp_path)
        except OSError:
            pass


def save_audio_array_to_temp_file(audio_array: np.ndarray, sample_rate: int) -> Optional[str]:
    """
    Save audio array to temporary WAV file.
    
    Args:
        audio_array: Audio data as numpy array
        sample_rate: Sample rate of the audio
        
    Returns:
        Path to temporary file or None if failed
    """
    if not SOUNDFILE_AVAILABLE:
        return None
    
    try:
        temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        sf.write(temp_path, audio_array, sample_rate)
        return temp_path
        
    except Exception:
        return None


async def get_daemon_model_info() -> Optional[Dict[str, Any]]:
    """
    Get daemon model info if daemon is available.
    
    Returns:
        Model info dict or None if daemon unavailable
    """
    from ...daemon_client import get_daemon_client
    
    try:
        client = get_daemon_client()
        is_running, status = await client.check_daemon_status()
        
        if is_running:
            # Get more detailed status
            status_info = await client.get_status()
            if status_info and status_info.get('model_loaded'):
                return status_info.get('model_info')
        
        return None
        
    except Exception:
        return None


async def check_daemon_status_only() -> Tuple[bool, bool, Optional[Dict[str, Any]]]:
    """
    Check daemon status without attempting to start it.
    
    Returns:
        Tuple of (daemon_running, model_loaded, model_info)
    """
    from ...daemon_client import get_daemon_client
    
    try:
        client = get_daemon_client()
        
        # Check daemon with timeout
        is_running, _ = await asyncio.wait_for(
            client.check_daemon_status(), timeout=3.0
        )
        
        if not is_running:
            return False, False, None
        
        # Get detailed status
        status_info = await asyncio.wait_for(
            client.get_status(), timeout=3.0
        )
        
        if status_info:
            model_loaded = status_info.get('model_loaded', False)
            model_info = status_info.get('model_info')
            return True, model_loaded, model_info
        
        return True, False, None
        
    except (asyncio.TimeoutError, Exception):
        return False, False, None


async def trigger_daemon_model_load() -> bool:
    """
    Trigger daemon model loading with a dummy transcription request.
    
    Returns:
        True if model loading was triggered successfully
    """
    try:
        from ...daemon_client import get_daemon_client
        import numpy as np
        
        client = get_daemon_client()
        
        # Create 0.1 seconds of silence
        dummy_audio = np.zeros(int(16000 * 0.1), dtype=np.float32)
        
        temp_path = save_audio_array_to_temp_file(dummy_audio, 16000)
        if not temp_path:
            return False
        
        try:
            result = await asyncio.wait_for(
                client.transcribe_audio(temp_path, None), timeout=5.0
            )
            return result is not None
        finally:
            os.unlink(temp_path)
        
    except Exception:
        return False


async def wait_for_daemon_model(max_wait_time: float = 30.0) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Wait for daemon model to be loaded.
    
    Args:
        max_wait_time: Maximum time to wait in seconds
        
    Returns:
        Tuple of (model_loaded, model_info)
    """
    from ...daemon_client import get_daemon_client
    
    start_time = asyncio.get_event_loop().time()
    
    while (asyncio.get_event_loop().time() - start_time) < max_wait_time:
        try:
            client = get_daemon_client()
            status_info = await asyncio.wait_for(
                client.get_status(), timeout=2.0
            )
            
            if status_info and status_info.get('model_loaded', False):
                return True, status_info.get('model_info')
            
        except (asyncio.TimeoutError, Exception):
            pass
        
        await asyncio.sleep(1.0)
    
    return False, None


class DaemonTranscriptionHelper:
    """
    Simplified helper class for managing daemon transcription.
    """
    
    def __init__(self):
        self.daemon_available = False
        self.model_info = None
    
    async def initialize(self) -> bool:
        """
        Initialize daemon connection and check availability.
        
        Returns:
            True if daemon is available and ready
        """
        # Check daemon status
        daemon_running, model_loaded, model_info = await check_daemon_status_only()
        
        self.daemon_available = daemon_running
        self.model_info = model_info if model_loaded else None
        
        return self.daemon_available
    
    def initialize_sync(self) -> bool:
        """
        Synchronous version of initialize.
        
        Returns:
            True if daemon is available and ready
        """
        return run_async_in_sync_context(self.initialize())
    
    async def transcribe_live_chunk(
        self,
        audio_array: np.ndarray,
        sample_rate: int,
        language: Optional[str] = None
    ) -> Optional[Tuple[str, str]]:
        """
        Transcribe audio chunk for live feedback with timeout.
        
        Args:
            audio_array: Audio data as numpy array
            sample_rate: Sample rate of the audio
            language: Optional language code
            
        Returns:
            Tuple of (transcribed_text, detected_language) or None if failed
        """
        if not self.daemon_available:
            return None
        
        try:
            # Use optimized daemon client method with timeout
            from ...daemon_client import get_daemon_client
            
            client = get_daemon_client()
            result = await asyncio.wait_for(
                client.transcribe_live_chunk(audio_array, sample_rate, language),
                timeout=5.0  # 5 second timeout for live chunks
            )
            
            if result:
                text = result.get('text', '').strip()
                detected_lang = result.get('language', 'unknown')
                
                if text and len(text) > 1:  # Lower threshold for faster models
                    return (text, detected_lang)
        except asyncio.TimeoutError:
            # Skip this live update if daemon is too slow
            pass
            return None
        
        return None
    
    async def transcribe_final_audio(
        self,
        audio_array: np.ndarray,
        sample_rate: int,
        language: Optional[str] = None
    ) -> Optional[Tuple[str, Dict[str, Any]]]:
        """
        Transcribe complete audio for final result.
        
        Args:
            audio_array: Audio data as numpy array
            sample_rate: Sample rate of the audio
            language: Optional language code
            
        Returns:
            Tuple of (transcribed_text, metadata) or None if failed
        """
        if not self.daemon_available:
            return None
        
        # Save audio to a temporary file to pass to the standard model transcriber
        temp_path = save_audio_array_to_temp_file(audio_array, sample_rate)
        if not temp_path:
            return None

        try:
            # Use the standard model for final, high-quality transcription
            success, result = await try_daemon_transcribe(temp_path, language, use_standard_model=True)
            
            if success and result:
                text = result.get('text', '').strip()
                
                # Calculate audio duration for speed ratio
                audio_duration = len(audio_array) / sample_rate
                processing_time = result.get('processing_time', 0.0)
                
                metadata = {
                    'language': result.get('language', 'unknown'),
                    'language_probability': result.get('confidence', 0.0),
                    'confidence': result.get('confidence', 0.0),
                    'processing_time': processing_time,
                    'speed_ratio': audio_duration / processing_time if processing_time > 0 else 0.0,
                    'daemon_used': True,
                    'model_type': result.get('model_type', 'standard')
                }
                
                return (text, metadata)
        finally:
            # Clean up the temporary file
            try:
                os.unlink(temp_path)
            except OSError:
                pass

        return None
    
    def get_model_display_info(self) -> str:
        """
        Get model info string for display.
        
        Returns:
            Model info string
        """
        if not self.daemon_available:
            return "daemon unavailable"
        
        if not self.model_info:
            return "loading model..."
        
        model_name = self.model_info.get('model_name', 'unknown')
        device = self.model_info.get('device', 'unknown')
        
        return f"{model_name} on {device} (daemon)"
    
    async def wait_for_model_ready(self, max_wait_time: float = 30.0) -> bool:
        """
        Wait for daemon model to be ready.
        
        Args:
            max_wait_time: Maximum time to wait in seconds
            
        Returns:
            True if model is ready
        """
        if not self.daemon_available or self.model_info:
            return bool(self.model_info)
        
        # Trigger model loading and wait
        await trigger_daemon_model_load()
        model_loaded, model_info = await wait_for_daemon_model(max_wait_time)
        
        if model_loaded:
            self.model_info = model_info
        
        return model_loaded