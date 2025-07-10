"""
Common voice capture utilities and shared logic for ThinkFlow.

Contains shared functionality used by both standard and live voice capture modes.
"""

import tempfile
import time
import wave
import threading
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import numpy as np

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    pyaudio = None

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False
    sf = None

from ..base import BaseCaptureProvider, CaptureResult
from ...voice import VoiceTranscriber, is_gpu_available
from ...config import get_config


class VoiceCommon(BaseCaptureProvider):
    """
    Base class with common voice capture functionality.
    
    Contains shared utilities, configuration, and methods used by both
    standard and live voice capture implementations.
    """
    
    def __init__(self, force_cpu: bool = False):
        super().__init__("voice")
        self.force_cpu = force_cpu
        self.transcriber = None
        self._check_dependencies()
    
    @property
    def audio_config(self):
        """Get audio configuration from centralized config"""
        config = get_config()
        return config.audio
    
    @property
    def CHUNK(self):
        return self.audio_config.chunk_size
    
    @property
    def FORMAT(self):
        return pyaudio.paInt16 if PYAUDIO_AVAILABLE else None
    
    @property
    def CHANNELS(self):
        return self.audio_config.channels
    
    @property
    def RATE(self):
        return self.audio_config.sample_rate
    
    def _check_dependencies(self) -> None:
        """Check if required dependencies are available"""
        if not PYAUDIO_AVAILABLE:
            raise ImportError(
                "PyAudio is not installed. "
                "Install with: uv add pyaudio"
            )
        
        if not SOUNDFILE_AVAILABLE:
            print("[WARNING] soundfile not available - some features may be limited")
    
    def _get_transcriber(self) -> VoiceTranscriber:
        """Get or create the voice transcriber with centralized multilingual config"""
        if self.transcriber is None:
            self.transcriber = VoiceTranscriber(force_cpu=self.force_cpu)
            # Apply centralized multilingual configuration
            self._apply_multilingual_config(self.transcriber)
        return self.transcriber
    
    def _apply_multilingual_config(self, transcriber: VoiceTranscriber) -> None:
        """Apply consistent multilingual configuration to any transcriber"""
        # This ensures both live and final transcribers use identical settings
        # The configuration will be applied in the transcribe_audio method
        transcriber._multilingual_config = {
            "task": "transcribe",  # Always transcribe, never translate
            "multilingual": True   # Enable proper mixed-language handling
        }
    
    def _create_live_transcriber(self, model_size: str = None) -> VoiceTranscriber:
        """Create a transcriber optimized for live transcription"""
        config = get_config()
        if model_size is None:
            # Choose appropriate live model based on actual hardware availability
            if self.force_cpu or config.voice.models.force_cpu or not is_gpu_available():
                model_size = config.voice.models.live_cpu_model
            else:
                model_size = config.voice.models.live_gpu_model
        
        live_transcriber = VoiceTranscriber(force_cpu=self.force_cpu, model_size=model_size)
        # Apply the same multilingual configuration as final transcriber
        self._apply_multilingual_config(live_transcriber)
        return live_transcriber
    
    def _perform_final_transcription_from_array(
        self,
        audio_array: np.ndarray,
        samplerate: int,
        transcriber: VoiceTranscriber,
        language: Optional[str]
    ) -> Optional[Tuple[str, Dict[str, Any]]]:
        """Perform final transcription on audio numpy array"""
        try:
            # Save audio array to temporary file
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Write audio using soundfile
            if SOUNDFILE_AVAILABLE:
                sf.write(temp_path, audio_array, samplerate)
            else:
                # Fallback to wave module
                with wave.open(temp_path, 'wb') as wf:
                    wf.setnchannels(self.CHANNELS)
                    wf.setsampwidth(2)  # 16-bit
                    wf.setframerate(samplerate)
                    # Convert float32 to int16
                    audio_int16 = (audio_array * 32767).astype(np.int16)
                    wf.writeframes(audio_int16.tobytes())
            
            # Final transcription
            result = transcriber.transcribe_audio(temp_path, language)
            
            # Cleanup
            Path(temp_path).unlink()
            
            return result["text"].strip(), result
            
        except Exception as e:
            print(f"[ERROR] Final transcription failed: {e}")
            return None
    
    
    def _create_transcription_metadata(
        self, 
        result: Dict[str, Any], 
        capture_method: str,
        **additional_metadata
    ) -> Dict[str, Any]:
        """Create standardized metadata for transcription results."""
        result = result or {}
        
        metadata = {
            "capture_method": capture_method,
            "processing_time": result.get("processing_time", result.get("transcription_time", 0.0)) or 0.0,
            "speed_ratio": result.get("speed_ratio", 0.0) or 0.0,
            "language": result.get("language", "unknown") or "unknown",
            "language_confidence": result.get("language_probability", result.get("confidence", 0.0)) or 0.0,
            "model_used": result.get("model", result.get("model_name", "unknown")) or "unknown",
            "device_used": result.get("device", "unknown") or "unknown",
            "audio_duration": result.get("duration", 0.0) or 0.0,
        }
        
        metadata.update(additional_metadata)
        return metadata
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current transcription model"""
        if self.transcriber is None:
            self.transcriber = VoiceTranscriber(force_cpu=self.force_cpu)
        return self.transcriber.get_model_info()
    
    def _create_audio_stream(self):
        """Create and configure audio stream for recording."""
        if not PYAUDIO_AVAILABLE:
            raise RuntimeError("PyAudio is not available for audio recording")
        
        try:
            audio = pyaudio.PyAudio()
            stream = audio.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                frames_per_buffer=self.CHUNK
            )
            return audio, stream
        except Exception as e:
            raise RuntimeError(f"Failed to initialize audio stream: {e}")
    
    def _save_frames_to_file(self, frames: list, audio_instance) -> str:
        """Save recorded audio frames to temporary WAV file."""
        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        try:
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(self.CHANNELS)
                wf.setsampwidth(audio_instance.get_sample_size(self.FORMAT))
                wf.setframerate(self.RATE)
                wf.writeframes(b''.join(frames))
            return temp_path
        except Exception as e:
            # Cleanup on error
            if Path(temp_path).exists():
                Path(temp_path).unlink()
            raise RuntimeError(f"Failed to save audio file: {e}")
    
    def _cleanup_audio_resources(self, audio_instance, stream, temp_files: list = None):
        """Clean up audio resources and temporary files."""
        try:
            if stream:
                stream.stop_stream()
                stream.close()
        except:
            pass
        
        try:
            if audio_instance:
                audio_instance.terminate()
        except:
            pass
        
        # Clean up temporary files
        if temp_files:
            for temp_file in temp_files:
                try:
                    if temp_file and Path(temp_file).exists():
                        Path(temp_file).unlink()
                except:
                    pass
    
    def _record_with_manual_stop(self, max_duration: float, on_duration_update=None) -> Optional[str]:
        """Record audio with manual stop control (press ENTER to stop)."""
        audio, stream = self._create_audio_stream()
        
        frames = []
        recording = True
        start_time = None
        
        def listen_for_stop():
            nonlocal recording
            input()  # Wait for Enter key
            recording = False
        
        # Start listening for key press in separate thread
        stop_thread = threading.Thread(target=listen_for_stop)
        stop_thread.daemon = True
        stop_thread.start()
        
        try:
            start_time = time.time()
            
            while recording:
                try:
                    data = stream.read(self.CHUNK, exception_on_overflow=False)
                    frames.append(data)
                    
                    # Check max duration
                    duration = time.time() - start_time
                    if duration >= max_duration:
                        recording = False
                        break
                    
                    # Call duration update callback if provided
                    if on_duration_update:
                        on_duration_update(duration, len(frames))
                        
                except Exception as e:
                    recording = False
                    break
            
            if not frames:
                return None
            
            # Save frames to file
            temp_path = self._save_frames_to_file(frames, audio)
            return temp_path
            
        except Exception as e:
            raise RuntimeError(f"Recording failed: {e}")
        finally:
            self._cleanup_audio_resources(audio, stream)
    
    def _validate_transcription_result(self, result: Dict[str, Any]) -> bool:
        """Validate that transcription result contains meaningful content."""
        if not result:
            return False
        
        text = result.get("text", "").strip()
        return bool(text)
    
    def _process_transcription_result(
        self,
        result: Dict[str, Any],
        capture_method: str,
        additional_metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, Dict[str, Any]]:
        """Process and standardize transcription results."""
        if not self._validate_transcription_result(result):
            raise ValueError("No valid transcription content found")
        
        text = result["text"].strip()
        
        # Create standardized metadata
        metadata = self._create_transcription_metadata(
            result, 
            capture_method,
            **(additional_metadata or {})
        )
        
        return text, metadata