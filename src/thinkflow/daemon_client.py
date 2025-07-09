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
    
    async def transcribe_audio(self, audio_path: str, language: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Transcribe audio file using the daemon.
        
        Args:
            audio_path: Path to the audio file
            language: Optional language code
            
        Returns:
            Transcription result or None if failed
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Prepare the request
                files = {"audio_file": open(audio_path, "rb")}
                data = {}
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


async def try_daemon_transcribe(audio_path: str, language: Optional[str] = None) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Try to transcribe audio using the daemon with automatic startup.
    
    Args:
        audio_path: Path to audio file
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
            logger.warning("Failed to start daemon, falling back to direct processing")
            return False, None
    
    # Try transcription
    result = await client.transcribe_audio(audio_path, language)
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