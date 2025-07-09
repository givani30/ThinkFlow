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
    
    This handles the case where we might already be in an event loop
    by running the coroutine in a separate thread.
    """
    try:
        # Try to run normally first
        return asyncio.run(coro)
    except RuntimeError as e:
        if "asyncio.run() cannot be called from a running event loop" in str(e):
            # We're already in an event loop, run in a thread
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, coro)
                return future.result()
        else:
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
        print(f"[DEBUG] Writing {len(audio_array)} samples to {temp_path}")
        sf.write(temp_path, audio_array, sample_rate)
        
        # Try daemon transcription
        print(f"[DEBUG] Calling try_daemon_transcribe with {temp_path}")
        success, result = await try_daemon_transcribe(temp_path, language)
        
        print(f"[DEBUG] try_daemon_transcribe returned: success={success}, result={result}")
        return success, result
        
    except Exception as e:
        print(f"[DEBUG] Exception in transcribe_audio_array_with_daemon: {e}")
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


async def ensure_daemon_available() -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Ensure daemon is available, attempting to start if necessary.
    
    Returns:
        Tuple of (is_available, model_info)
    """
    from ...daemon_client import get_daemon_client
    
    try:
        client = get_daemon_client()
        
        # Check if daemon is running
        is_running, status = await client.check_daemon_status()
        
        if not is_running:
            # Try to start daemon
            started = await client.start_daemon()
            if not started:
                return False, None
            
            # Wait a moment for daemon to initialize
            await asyncio.sleep(2.0)
        
        # Get model info
        model_info = await get_daemon_model_info()
        return True, model_info
        
    except Exception:
        return False, None


class DaemonTranscriptionHelper:
    """
    Helper class for managing daemon transcription in live capture.
    """
    
    def __init__(self):
        self.daemon_available = False
        self.model_info = None
        self._daemon_checked = False
    
    async def initialize(self) -> bool:
        """
        Initialize daemon connection and check availability.
        
        Returns:
            True if daemon is available and ready
        """
        if self._daemon_checked:
            return self.daemon_available
        
        self.daemon_available, self.model_info = await ensure_daemon_available()
        self._daemon_checked = True
        
        return self.daemon_available
    
    def initialize_sync(self) -> bool:
        """
        Initialize daemon connection and check availability (synchronous version).
        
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
            # Add timeout for live transcription to prevent lag
            print(f"[DEBUG] Daemon helper: transcribing {len(audio_array)} samples at {sample_rate}Hz")
            success, result = await asyncio.wait_for(
                transcribe_audio_array_with_daemon(audio_array, sample_rate, language),
                timeout=2.0  # 2 second timeout for live chunks
            )
            
            print(f"[DEBUG] Daemon helper: success={success}, result={result}")
            
            if success and result:
                text = result.get('text', '').strip()
                detected_lang = result.get('language', 'unknown')
                
                print(f"[DEBUG] Daemon helper: text='{text}', len={len(text) if text else 0}")
                
                if text and len(text) > 3:  # Only return meaningful text
                    return (text, detected_lang)
                else:
                    print(f"[DEBUG] Daemon helper: text too short or empty")
            else:
                print(f"[DEBUG] Daemon helper: unsuccessful or no result")
        except asyncio.TimeoutError:
            # Skip this live update if daemon is too slow
            print(f"[DEBUG] Daemon helper: timeout after 2 seconds")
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
        
        success, result = await transcribe_audio_array_with_daemon(
            audio_array, sample_rate, language
        )
        
        if success and result:
            text = result.get('text', '').strip()
            metadata = {
                'language': result.get('language', 'unknown'),
                'language_probability': result.get('confidence', 0.0),
                'speed_ratio': result.get('processing_time', 0.0),
                'daemon_used': True
            }
            
            return (text, metadata)
        
        return None
    
    def get_model_display_info(self) -> str:
        """
        Get model info string for display.
        
        Returns:
            Model info string
        """
        if not self.daemon_available or not self.model_info:
            return "daemon unavailable"
        
        model_name = self.model_info.get('model_name', 'unknown')
        device = self.model_info.get('device', 'unknown')
        
        return f"{model_name} on {device} (daemon)"