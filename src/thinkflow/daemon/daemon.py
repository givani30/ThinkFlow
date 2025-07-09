"""
Core ThinkFlowDaemon class for managing AI model lifecycle
"""

import asyncio
import logging
from typing import Optional
from datetime import datetime, timedelta

from ..config import get_config
from ..voice import VoiceTranscriber


logger = logging.getLogger(__name__)


class ThinkFlowDaemon:
    """
    Manages the lifecycle of AI models with JIT caching and warm timeouts
    """
    
    def __init__(self, warm_timeout: Optional[int] = None):
        """
        Initialize the daemon
        
        Args:
            warm_timeout: Timeout in seconds to keep models warm (default from config)
        """
        self.config = get_config()
        self.warm_timeout = warm_timeout or self.config.daemon.warm_timeout
        
        # Model state
        self.voice_transcriber: Optional[VoiceTranscriber] = None
        self.model_loaded_at: Optional[datetime] = None
        self.is_started = False
        
        # Asyncio management
        self.timeout_task: Optional[asyncio.Task] = None
        self.lock = asyncio.Lock()
    
    async def start(self):
        """
        Start the daemon
        """
        async with self.lock:
            if self.is_started:
                logger.warning("Daemon already started")
                return
            
            logger.info("Starting ThinkFlow daemon")
            self.is_started = True
            
            # Note: Model is loaded on-demand, not at startup
            logger.info(f"Daemon started with warm timeout: {self.warm_timeout}s")
    
    async def stop(self):
        """
        Stop the daemon and clean up resources
        """
        async with self.lock:
            if not self.is_started:
                logger.warning("Daemon not started")
                return
            
            logger.info("Stopping ThinkFlow daemon")
            
            # Cancel timeout task if running
            if self.timeout_task and not self.timeout_task.done():
                self.timeout_task.cancel()
                try:
                    await self.timeout_task
                except asyncio.CancelledError:
                    pass
            
            # Unload model if loaded
            if self.voice_transcriber is not None:
                await self._unload_model()
            
            self.is_started = False
            logger.info("Daemon stopped")
    
    @property
    def is_loaded(self) -> bool:
        """
        Check if the model is currently loaded
        """
        return self.voice_transcriber is not None and self.voice_transcriber.model is not None
    
    async def load_model(self):
        """
        Load the AI model if not already loaded
        """
        async with self.lock:
            if self.voice_transcriber is not None and self.voice_transcriber.model is not None:
                logger.debug("Model already loaded")
                self._reset_timeout()
                return self.voice_transcriber
            
            logger.info("Loading VoiceTranscriber model...")
            start_time = datetime.now()
            
            try:
                # Create VoiceTranscriber instance
                self.voice_transcriber = VoiceTranscriber(force_cpu=False)
                
                # Load model in thread pool to avoid blocking the event loop
                await asyncio.get_event_loop().run_in_executor(
                    None, self.voice_transcriber._load_model
                )
                
                self.model_loaded_at = datetime.now()
                load_time = (self.model_loaded_at - start_time).total_seconds()
                logger.info(f"VoiceTranscriber model loaded successfully in {load_time:.2f}s")
                logger.info(f"Model: {self.voice_transcriber.model_name} on {self.voice_transcriber.device}")
                
                # Start the warm timeout
                self._reset_timeout()
                
                return self.voice_transcriber
                
            except Exception as e:
                logger.error(f"Failed to load model: {e}")
                self.voice_transcriber = None
                raise
    
    async def unload_model(self):
        """
        Unload the AI model
        """
        async with self.lock:
            await self._unload_model()
    
    async def _unload_model(self):
        """
        Internal method to unload the model (must be called with lock held)
        """
        if self.voice_transcriber is None:
            logger.debug("Model not loaded")
            return
        
        logger.info("Unloading VoiceTranscriber model...")
        
        try:
            # Clear the model reference to free memory
            if self.voice_transcriber.model is not None:
                self.voice_transcriber.model = None
            
            self.voice_transcriber = None
            self.model_loaded_at = None
            
            # Cancel timeout task
            if self.timeout_task and not self.timeout_task.done():
                self.timeout_task.cancel()
                self.timeout_task = None
            
            logger.info("VoiceTranscriber model unloaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to unload model: {e}")
            raise
    
    def _reset_timeout(self):
        """
        Reset the warm timeout timer
        """
        # Cancel existing timeout task
        if self.timeout_task and not self.timeout_task.done():
            self.timeout_task.cancel()
        
        # Create new timeout task
        self.timeout_task = asyncio.create_task(self._timeout_unload())
        logger.debug(f"Timeout reset, model will unload in {self.warm_timeout}s")
    
    async def _timeout_unload(self):
        """
        Unload model after timeout period
        """
        try:
            await asyncio.sleep(self.warm_timeout)
            logger.info(f"Model timeout reached ({self.warm_timeout}s), unloading...")
            await self.unload_model()
        except asyncio.CancelledError:
            logger.debug("Timeout task cancelled")
            raise
    
    async def ensure_model_loaded(self):
        """
        Ensure model is loaded and reset timeout
        """
        await self.load_model()
        return self.voice_transcriber
    
    def get_status(self) -> dict:
        """
        Get current daemon status
        """
        status = {
            "started": self.is_started,
            "model_loaded": self.is_loaded,
            "model_loaded_at": self.model_loaded_at.isoformat() if self.model_loaded_at else None,
            "warm_timeout": self.warm_timeout,
            "timeout_active": self.timeout_task is not None and not self.timeout_task.done()
        }
        
        # Add model details if loaded
        if self.voice_transcriber is not None:
            status.update({
                "model_name": self.voice_transcriber.model_name,
                "device": self.voice_transcriber.device,
                "compute_type": self.voice_transcriber.compute_type
            })
        
        return status
    
    def get_model_info(self) -> dict:
        """
        Get information about the loaded model
        """
        if self.voice_transcriber is None:
            return {"error": "No model loaded"}
        
        try:
            return {
                "model_name": self.voice_transcriber.model_name,
                "device": self.voice_transcriber.device,
                "compute_type": self.voice_transcriber.compute_type,
                "model_loaded": self.voice_transcriber.model is not None,
                "loaded_at": self.model_loaded_at.isoformat() if self.model_loaded_at else None
            }
        except Exception as e:
            return {"error": str(e)}