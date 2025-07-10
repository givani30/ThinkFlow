"""
Daemon client for ThinkFlow CLI integration.

This module provides a client interface for the CLI to communicate with the 
ThinkFlow JIT caching daemon. It handles daemon status checking, automatic 
startup, and fallback to direct processing.
"""

import asyncio
import logging
import subprocess
import time
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import httpx
import numpy as np

from .config import get_config

logger = logging.getLogger(__name__)


class DaemonClient:
    """Client for communicating with the ThinkFlow daemon."""
    
    def __init__(self, daemon_url: str = "http://127.0.0.1:8000"):
        """
        Initialize the daemon client.
        
        Args:
            daemon_url: Base URL for the daemon API
        """
        self.daemon_url = daemon_url
        self.timeout = 30.0
        self.startup_timeout = 60.0
        self.daemon_process = None
        
    async def check_daemon_status(self) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        Check if the daemon is running and responsive.
        
        Returns:
            Tuple of (is_running, status_info)
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.daemon_url}/health")
                if response.status_code == 200:
                    status_data = response.json()
                    return True, status_data
                else:
                    return False, None
        except (httpx.RequestError, httpx.TimeoutException):
            return False, None
    
    async def start_daemon(self) -> bool:
        """
        Start the daemon process if it's not already running.
        
        Returns:
            True if daemon started successfully, False otherwise
        """
        try:
            # Check if daemon is already running
            is_running, _ = await self.check_daemon_status()
            if is_running:
                logger.info("Daemon already running")
                return True
            
            # Start daemon process
            logger.info("Starting daemon process...")
            self.daemon_process = subprocess.Popen(
                ["python", "-m", "thinkflow.daemon.main"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=Path.cwd()
            )
            
            # Wait for daemon to become ready
            start_time = time.time()
            while time.time() - start_time < self.startup_timeout:
                is_running, status = await self.check_daemon_status()
                if is_running:
                    logger.info("Daemon started successfully")
                    return True
                
                await asyncio.sleep(1.0)
            
            # Timeout - kill the process
            if self.daemon_process:
                self.daemon_process.terminate()
                self.daemon_process.wait(timeout=5.0)
                self.daemon_process = None
            
            logger.error("Daemon failed to start within timeout")
            return False
            
        except Exception as e:
            logger.error(f"Failed to start daemon: {e}")
            return False
    
    async def transcribe_audio(self, audio_path: str, language: Optional[str] = None, use_standard_model: bool = False) -> Optional[Dict[str, Any]]:
        """
        Transcribe audio file using the daemon.
        
        Args:
            audio_path: Path to the audio file
            language: Optional language code
            use_standard_model: Whether to request the standard model
            
        Returns:
            Transcription result or None if failed
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Prepare the request
                files = {"audio_file": open(audio_path, "rb")}
                data = {"use_standard_model": str(use_standard_model).lower()}
                if language:
                    data["language"] = language
                
                # Make the request
                response = await client.post(
                    f"{self.daemon_url}/transcribe",
                    files=files,
                    data=data
                )
                
                files["audio_file"].close()
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Transcription failed: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error calling daemon transcribe: {e}")
            return None
    
    async def enhance_with_ai(self, text: str, preset: str = "enhance", provider: str = "gemini") -> Optional[Dict[str, Any]]:
        """
        Enhance text using AI via the daemon.
        
        Args:
            text: Text to enhance
            preset: AI preset to use
            provider: AI provider to use
            
        Returns:
            Enhancement result or None if failed
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                request_data = {
                    "text": text,
                    "preset": preset,
                    "provider": provider
                }
                
                response = await client.post(
                    f"{self.daemon_url}/ai-enhance",
                    json=request_data
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"AI enhancement failed: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error calling daemon ai-enhance: {e}")
            return None
    
    async def get_status(self) -> Optional[Dict[str, Any]]:
        """
        Get detailed daemon status.
        
        Returns:
            Status information or None if failed
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.daemon_url}/status")
                if response.status_code == 200:
                    return response.json()
                else:
                    return None
        except Exception as e:
            logger.error(f"Error getting daemon status: {e}")
            return None
    
    async def get_metrics(self) -> Optional[Dict[str, Any]]:
        """
        Get daemon performance metrics.
        
        Returns:
            Metrics information or None if failed
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.daemon_url}/metrics")
                if response.status_code == 200:
                    return response.json()
                else:
                    return None
        except Exception as e:
            logger.error(f"Error getting daemon metrics: {e}")
            return None
    
    async def get_ai_presets(self) -> Optional[Dict[str, Any]]:
        """
        Get available AI presets from daemon.
        
        Returns:
            Presets information or None if failed
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.daemon_url}/ai-presets")
                if response.status_code == 200:
                    return response.json()
                else:
                    return None
        except Exception as e:
            logger.error(f"Error getting daemon AI presets: {e}")
            return None
    
    async def transcribe_live_chunk(self, audio_data: np.ndarray, samplerate: int, language: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Optimized transcription for live audio chunks.
        
        Args:
            audio_data: NumPy array of audio samples
            samplerate: Audio sample rate
            language: Optional language hint
            
        Returns:
            Transcription result optimized for live feedback
        """
        try:
            # Convert numpy array to temporary WAV file
            import tempfile
            import soundfile as sf
            
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_path = temp_file.name
                sf.write(temp_path, audio_data, samplerate)
                temp_file.flush()
                
                try:
                    # Use optimized settings for live transcription
                    async with httpx.AsyncClient(timeout=10.0) as client:  # Shorter timeout for live
                        files = {"audio_file": open(temp_path, "rb")}
                        data = {
                            "live_mode": "true",  # Signal to daemon this is a live chunk
                            "beam_size": "1",     # Faster processing for live feedback
                        }
                        
                        # Only add language if it's a valid language code (not "auto")
                        if language and language != "auto":
                            data["language"] = language
                        
                        response = await client.post(
                            f"{self.daemon_url}/transcribe",
                            files=files,
                            data=data
                        )
                        
                        files["audio_file"].close()
                        
                        if response.status_code == 200:
                            result = response.json()
                            # Return in format expected by live.py
                            return {
                                "text": result.get("text", ""),
                                "language": result.get("language", "unknown"),
                                "confidence": result.get("confidence", 0.0)
                            }
                        else:
                            logger.error(f"Live transcription failed: {response.status_code}")
                            return None
                            
                except Exception as e:
                    logger.error(f"Error in live transcription: {e}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error preparing live transcription: {e}")
            return None
            
        finally:
            # Clean up temp file
            try:
                import os
                if 'temp_path' in locals():
                    os.unlink(temp_path)
            except:
                pass
    
    async def transcribe_with_standard_model(self, audio_data: np.ndarray, samplerate: int, language: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Enhanced transcription using standard model for best quality.
        
        Args:
            audio_data: NumPy array of audio samples
            samplerate: Audio sample rate
            language: Optional language hint
            
        Returns:
            High-quality transcription result
        """
        try:
            # Convert numpy array to temporary WAV file
            import tempfile
            import soundfile as sf
            
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_path = temp_file.name
                sf.write(temp_path, audio_data, samplerate)
                temp_file.flush()
                
                try:
                    # Use standard model settings for high quality
                    async with httpx.AsyncClient(timeout=60.0) as client:  # Longer timeout for quality
                        files = {"audio_file": open(temp_path, "rb")}
                        data = {
                            "live_mode": "false",  # Use standard model for quality
                            "beam_size": "5",      # High quality settings
                        }
                        
                        # Only add language if it's a valid language code (not "auto")
                        if language and language != "auto":
                            data["language"] = language
                        
                        response = await client.post(
                            f"{self.daemon_url}/transcribe",
                            files=files,
                            data=data
                        )
                        
                        files["audio_file"].close()
                        
                        if response.status_code == 200:
                            result = response.json()
                            # Return in format expected by caller
                            return {
                                "text": result.get("text", ""),
                                "language": result.get("language", "unknown"),
                                "confidence": result.get("confidence", 0.0),
                                "processing_time": result.get("processing_time", 0.0),
                                "model_type": "standard"
                            }
                        else:
                            logger.error(f"Standard transcription failed: {response.status_code}")
                            return None
                            
                except Exception as e:
                    logger.error(f"Error in standard transcription: {e}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error preparing standard transcription: {e}")
            return None
            
        finally:
            # Clean up temp file
            try:
                import os
                if 'temp_path' in locals():
                    os.unlink(temp_path)
            except:
                pass
    
    async def check_enhancement_available(self) -> bool:
        """
        Check if background enhancement is available.
        
        Returns:
            True if daemon supports background enhancement
        """
        try:
            status = await self.get_status()
            if status:
                # Check if daemon has enhancement capabilities
                return status.get("live_model_loaded", False)
            return False
        except Exception as e:
            logger.error(f"Error checking enhancement availability: {e}")
            return False
    
    def stop_daemon(self):
        """Stop the daemon process if we started it."""
        if self.daemon_process:
            try:
                self.daemon_process.terminate()
                self.daemon_process.wait(timeout=10.0)
                logger.info("Daemon process stopped")
            except subprocess.TimeoutExpired:
                self.daemon_process.kill()
                self.daemon_process.wait()
                logger.info("Daemon process killed")
            except Exception as e:
                logger.error(f"Error stopping daemon: {e}")
            finally:
                self.daemon_process = None


# Global daemon client instance
_daemon_client = None


def get_daemon_client() -> DaemonClient:
    """Get the global daemon client instance."""
    global _daemon_client
    if _daemon_client is None:
        config = get_config()
        daemon_url = f"http://127.0.0.1:{config.daemon.port}"
        _daemon_client = DaemonClient(daemon_url)
    return _daemon_client


async def try_daemon_transcribe(
    audio_path: str, 
    language: Optional[str] = None,
    use_standard_model: bool = False
) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Try to transcribe audio using the daemon with automatic startup.
    
    Args:
        audio_path: Path to audio file
        language: Optional language code
        use_standard_model: Whether to request the standard (high-quality) model
        
    Returns:
        Tuple of (success, result_data)
    """
    client = get_daemon_client()
    
    # Check if daemon is running
    is_running, _ = await client.check_daemon_status()
    
    # Try to start daemon if not running
    if not is_running:
        logger.info("Daemon not running, attempting to start...")
        started = await client.start_daemon()
        if not started:
            logger.warning("Failed to start daemon, falling back to direct processing")
            return False, None
    
    # Try transcription
    result = await client.transcribe_audio(audio_path, language, use_standard_model)
        
    if result:
        return True, result
    else:
        logger.warning("Daemon transcription failed, falling back to direct processing")
        return False, None


async def try_daemon_ai_enhance(text: str, preset: str = "enhance", provider: str = "gemini") -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Try to enhance text using the daemon with automatic startup.
    
    Args:
        text: Text to enhance
        preset: AI preset to use
        provider: AI provider to use
        
    Returns:
        Tuple of (success, result_data)
    """
    client = get_daemon_client()
    
    # Check if daemon is running
    is_running, _ = await client.check_daemon_status()
    
    # Try to start daemon if not running
    if not is_running:
        logger.info("Daemon not running, attempting to start...")
        started = await client.start_daemon()
        if not started:
            logger.warning("Failed to start daemon, falling back to direct processing")
            return False, None
    
    # Try AI enhancement
    result = await client.enhance_with_ai(text, preset, provider)
    if result:
        return True, result
    else:
        logger.warning("Daemon AI enhancement failed, falling back to direct processing")
        return False, None


async def try_daemon_live_transcribe(audio_data: np.ndarray, samplerate: int, language: Optional[str] = None) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Try to transcribe audio using live model with daemon.
    
    Args:
        audio_data: Audio data as numpy array
        samplerate: Sample rate
        language: Optional language code
        
    Returns:
        Tuple of (success, result_data)
    """
    client = get_daemon_client()
    
    # Check if daemon is running
    is_running, _ = await client.check_daemon_status()
    
    # Try to start daemon if not running
    if not is_running:
        logger.info("Daemon not running, attempting to start...")
        started = await client.start_daemon()
        if not started:
            logger.warning("Failed to start daemon for live transcription")
            return False, None
    
    # Try live transcription
    result = await client.transcribe_live_chunk(audio_data, samplerate, language)
    if result:
        return True, result
    else:
        logger.warning("Daemon live transcription failed")
        return False, None


async def try_daemon_enhance_transcription(
    audio_data: np.ndarray, 
    samplerate: int, 
    original_text: str,
    language: Optional[str] = None
) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Try to enhance transcription using standard model with daemon.
    
    Args:
        audio_data: Audio data as numpy array
        samplerate: Sample rate
        original_text: Original transcription from live model
        language: Optional language code
        
    Returns:
        Tuple of (success, enhanced_result_data)
    """
    client = get_daemon_client()
    
    # Check if enhancement is available
    enhancement_available = await client.check_enhancement_available()
    if not enhancement_available:
        logger.debug("Enhancement not available")
        return False, None
    
    # Try enhanced transcription
    result = await client.transcribe_with_standard_model(audio_data, samplerate, language)
    if result:
        enhanced_text = result.get("text", "").strip()
        original_clean = original_text.strip()
        
        # Only return success if there's meaningful improvement
        if enhanced_text and enhanced_text != original_clean:
            logger.info(f"Enhanced transcription: {len(original_clean)} -> {len(enhanced_text)} chars")
            return True, result
        else:
            logger.debug("Enhanced transcription same as original")
            return False, None
    else:
        logger.warning("Daemon enhancement failed")
        return False, None