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
        
        # Tiered model state
        self.live_transcriber: Optional[VoiceTranscriber] = None
        self.standard_transcriber: Optional[VoiceTranscriber] = None
        
        self.live_model_loaded_at: Optional[datetime] = None
        self.standard_model_loaded_at: Optional[datetime] = None
        
        self.is_started = False
        
        # Tiered timeout management
        self.live_timeout_task: Optional[asyncio.Task] = None
        self.standard_timeout_task: Optional[asyncio.Task] = None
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
            
            # Cancel timeout tasks if running
            if self.live_timeout_task and not self.live_timeout_task.done():
                self.live_timeout_task.cancel()
                try:
                    await self.live_timeout_task
                except asyncio.CancelledError:
                    pass
            
            if self.standard_timeout_task and not self.standard_timeout_task.done():
                self.standard_timeout_task.cancel()
                try:
                    await self.standard_timeout_task
                except asyncio.CancelledError:
                    pass
            
            # Unload models if loaded
            await self._unload_live_model()
            await self._unload_standard_model()
            
            self.is_started = False
            logger.info("Daemon stopped")
    
    @property
    def is_loaded(self) -> bool:
        """
        Check if at least the live model is currently loaded
        """
        return self.live_transcriber is not None and self.live_transcriber.model is not None
    
    @property
    def is_live_loaded(self) -> bool:
        """Check if live model is loaded"""
        return self.live_transcriber is not None and self.live_transcriber.model is not None
    
    @property
    def is_standard_loaded(self) -> bool:
        """Check if standard model is loaded"""
        return self.standard_transcriber is not None and self.standard_transcriber.model is not None
    
    async def load_live_model(self):
        """
        Load the live model (primary, always loaded first)
        """
        async with self.lock:
            if self.live_transcriber is not None and self.live_transcriber.model is not None:
                logger.debug("Live model already loaded")
                self._reset_live_timeout()
                return self.live_transcriber
            
            logger.info("Loading live transcriber model...")
            start_time = datetime.now()
            
            try:
                # Create VoiceTranscriber instance with live models
                self.live_transcriber = VoiceTranscriber(force_cpu=False, use_live_models=True)
                
                # Load model in thread pool to avoid blocking the event loop
                await asyncio.get_event_loop().run_in_executor(
                    None, self.live_transcriber._load_model
                )
                
                self.live_model_loaded_at = datetime.now()
                load_time = (self.live_model_loaded_at - start_time).total_seconds()
                logger.info(f"Live transcriber loaded successfully in {load_time:.2f}s")
                logger.info(f"Live model: {self.live_transcriber.model_name} on {self.live_transcriber.device}")
                
                # Start the live model timeout (1 hour)
                self._reset_live_timeout()
                
                return self.live_transcriber
                
            except Exception as e:
                logger.error(f"Failed to load live model: {e}")
                self.live_transcriber = None
                raise

    async def load_standard_model(self):
        """
        Load the standard model (secondary, on-demand for quality)
        """
        async with self.lock:
            if self.standard_transcriber is not None and self.standard_transcriber.model is not None:
                logger.debug("Standard model already loaded")
                self._reset_standard_timeout()
                return self.standard_transcriber
            
            logger.info("Loading standard transcriber model...")
            start_time = datetime.now()
            
            try:
                # Create VoiceTranscriber instance with standard models
                self.standard_transcriber = VoiceTranscriber(force_cpu=False, use_live_models=False)
                
                # Load model in thread pool to avoid blocking the event loop
                await asyncio.get_event_loop().run_in_executor(
                    None, self.standard_transcriber._load_model
                )
                
                self.standard_model_loaded_at = datetime.now()
                load_time = (self.standard_model_loaded_at - start_time).total_seconds()
                logger.info(f"Standard transcriber loaded successfully in {load_time:.2f}s")
                logger.info(f"Standard model: {self.standard_transcriber.model_name} on {self.standard_transcriber.device}")
                
                # Start the standard model timeout (5 minutes)
                self._reset_standard_timeout()
                
                return self.standard_transcriber
                
            except Exception as e:
                logger.error(f"Failed to load standard model: {e}")
                self.standard_transcriber = None
                raise

    async def load_model(self):
        """
        Load the live model (for backward compatibility)
        """
        return await self.load_live_model()
    
    async def unload_live_model(self):
        """
        Unload the live model
        """
        async with self.lock:
            await self._unload_live_model()
    
    async def unload_standard_model(self):
        """
        Unload the standard model
        """
        async with self.lock:
            await self._unload_standard_model()

    async def unload_model(self):
        """
        Unload both models (for backward compatibility)
        """
        async with self.lock:
            await self._unload_live_model()
            await self._unload_standard_model()
    
    async def _unload_live_model(self):
        """
        Internal method to unload the live model (must be called with lock held)
        """
        if self.live_transcriber is None:
            logger.debug("Live model not loaded")
            return
        
        logger.info("Unloading live transcriber model...")
        
        try:
            # Clear the model reference to free memory
            if self.live_transcriber.model is not None:
                self.live_transcriber.model = None
            
            self.live_transcriber = None
            self.live_model_loaded_at = None
            
            # Cancel timeout task
            if self.live_timeout_task and not self.live_timeout_task.done():
                self.live_timeout_task.cancel()
                self.live_timeout_task = None
            
            logger.info("Live transcriber model unloaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to unload live model: {e}")
            raise

    async def _unload_standard_model(self):
        """
        Internal method to unload the standard model (must be called with lock held)
        """
        if self.standard_transcriber is None:
            logger.debug("Standard model not loaded")
            return
        
        logger.info("Unloading standard transcriber model...")
        
        try:
            # Clear the model reference to free memory
            if self.standard_transcriber.model is not None:
                self.standard_transcriber.model = None
            
            self.standard_transcriber = None
            self.standard_model_loaded_at = None
            
            # Cancel timeout task
            if self.standard_timeout_task and not self.standard_timeout_task.done():
                self.standard_timeout_task.cancel()
                self.standard_timeout_task = None
            
            logger.info("Standard transcriber model unloaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to unload standard model: {e}")
            raise
    
    def _reset_live_timeout(self):
        """
        Reset the live model timeout timer
        """
        # Cancel existing timeout task
        if self.live_timeout_task and not self.live_timeout_task.done():
            self.live_timeout_task.cancel()
        
        # Create new timeout task
        timeout = self.config.daemon.live_model_timeout
        self.live_timeout_task = asyncio.create_task(self._timeout_unload_live())
        logger.debug(f"Live model timeout reset, will unload in {timeout}s")

    def _reset_standard_timeout(self):
        """
        Reset the standard model timeout timer
        """
        # Cancel existing timeout task
        if self.standard_timeout_task and not self.standard_timeout_task.done():
            self.standard_timeout_task.cancel()
        
        # Create new timeout task
        timeout = self.config.daemon.standard_model_timeout
        self.standard_timeout_task = asyncio.create_task(self._timeout_unload_standard())
        logger.debug(f"Standard model timeout reset, will unload in {timeout}s")

    def _reset_timeout(self):
        """
        Reset timeout (backward compatibility - resets live model)
        """
        self._reset_live_timeout()
    
    async def _timeout_unload_live(self):
        """
        Unload live model after timeout period
        """
        try:
            timeout = self.config.daemon.live_model_timeout
            await asyncio.sleep(timeout)
            logger.info(f"Live model timeout reached ({timeout}s), unloading...")
            await self.unload_live_model()
        except asyncio.CancelledError:
            logger.debug("Live timeout task cancelled")
            raise

    async def _timeout_unload_standard(self):
        """
        Unload standard model after timeout period
        """
        try:
            timeout = self.config.daemon.standard_model_timeout
            await asyncio.sleep(timeout)
            logger.info(f"Standard model timeout reached ({timeout}s), unloading...")
            await self.unload_standard_model()
        except asyncio.CancelledError:
            logger.debug("Standard timeout task cancelled")
            raise
    
    async def _timeout_unload(self):
        """
        Unload model after timeout period (backward compatibility)
        """
        await self._timeout_unload_live()
    
    async def ensure_live_model_loaded(self):
        """
        Ensure live model is loaded and reset timeout
        """
        if not self.is_live_loaded:
            await self.load_live_model()
        else:
            self._reset_live_timeout()
        
        return self.live_transcriber

    async def ensure_standard_model_loaded(self):
        """
        Ensure standard model is loaded and reset timeout
        """
        if not self.is_standard_loaded:
            await self.load_standard_model()
        else:
            self._reset_standard_timeout()
        
        return self.standard_transcriber

    async def ensure_model_loaded(self):
        """
        Ensure live model is loaded (backward compatibility)
        """
        return await self.ensure_live_model_loaded()
    
    def get_status(self) -> dict:
        """
        Get current daemon status
        """
        status = {
            "started": self.is_started,
            "model_loaded": self.is_loaded,  # True if live model is loaded
            
            # Tiered model status
            "live_model_loaded": self.is_live_loaded,
            "standard_model_loaded": self.is_standard_loaded,
            
            "live_model_loaded_at": self.live_model_loaded_at.isoformat() if self.live_model_loaded_at else None,
            "standard_model_loaded_at": self.standard_model_loaded_at.isoformat() if self.standard_model_loaded_at else None,
            
            # Timeouts
            "live_model_timeout": self.config.daemon.live_model_timeout,
            "standard_model_timeout": self.config.daemon.standard_model_timeout,
            "live_timeout_active": self.live_timeout_task is not None and not self.live_timeout_task.done(),
            "standard_timeout_active": self.standard_timeout_task is not None and not self.standard_timeout_task.done(),
            
            # Legacy compatibility
            "warm_timeout": self.config.daemon.live_model_timeout,
            "timeout_active": self.live_timeout_task is not None and not self.live_timeout_task.done()
        }
        
        # Add model details if loaded
        if self.live_transcriber is not None:
            status.update({
                "live_model_name": self.live_transcriber.model_name,
                "live_device": self.live_transcriber.device,
                "live_compute_type": self.live_transcriber.compute_type
            })
        
        if self.standard_transcriber is not None:
            status.update({
                "standard_model_name": self.standard_transcriber.model_name,
                "standard_device": self.standard_transcriber.device,
                "standard_compute_type": self.standard_transcriber.compute_type
            })
        
        # Legacy compatibility - use live model info
        if self.live_transcriber is not None:
            status.update({
                "model_name": self.live_transcriber.model_name,
                "device": self.live_transcriber.device,
                "compute_type": self.live_transcriber.compute_type
            })
        
        return status
    
    def get_live_model_info(self) -> dict:
        """
        Get information about the loaded live model
        """
        if self.live_transcriber is None:
            return {"error": "No live model loaded"}
        
        try:
            return {
                "model_name": self.live_transcriber.model_name,
                "device": self.live_transcriber.device,
                "compute_type": self.live_transcriber.compute_type,
                "model_type": "live",
                "loaded_at": self.live_model_loaded_at.isoformat() if self.live_model_loaded_at else None
            }
        except Exception as e:
            return {"error": f"Failed to get live model info: {e}"}

    def get_standard_model_info(self) -> dict:
        """
        Get information about the loaded standard model
        """
        if self.standard_transcriber is None:
            return {"error": "No standard model loaded"}
        
        try:
            return {
                "model_name": self.standard_transcriber.model_name,
                "device": self.standard_transcriber.device,
                "compute_type": self.standard_transcriber.compute_type,
                "model_type": "standard",
                "loaded_at": self.standard_model_loaded_at.isoformat() if self.standard_model_loaded_at else None
            }
        except Exception as e:
            return {"error": f"Failed to get standard model info: {e}"}

    def get_model_info(self) -> dict:
        """
        Get information about the loaded model (backward compatibility - returns live model)
        """
        if self.live_transcriber is None:
            return {"error": "No model loaded"}
        
        try:
            return {
                "model_name": self.live_transcriber.model_name,
                "device": self.live_transcriber.device,
                "compute_type": self.live_transcriber.compute_type,
                "model_loaded": self.live_transcriber.model is not None,
                "loaded_at": self.live_model_loaded_at.isoformat() if self.live_model_loaded_at else None
            }
        except Exception as e:
            return {"error": str(e)}
    
    def needs_standard_model(self) -> bool:
        """
        Check if we should use standard model for enhanced transcription
        
        Returns True if:
        1. Background enhancement is enabled
        2. Live and standard models are different
        """
        if not self.config.daemon.enable_background_enhancement:
            return False
        
        if not self.is_live_loaded:
            return False
        
        live_model = self.live_transcriber.model_name
        
        # Get what the standard model would be
        config = get_config()
        if self.live_transcriber.device == "cuda":
            standard_model = config.voice.models.gpu_model
        else:
            standard_model = config.voice.models.cpu_model
        
        # Return True if models are different
        return live_model != standard_model