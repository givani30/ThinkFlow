"""
Voice transcription module using faster-whisper with GPU/CPU optimization.

This module provides high-performance voice transcription with automatic
hardware detection and model selection for optimal performance.
"""

import os
import time
import logging
from pathlib import Path
from typing import Optional, Dict, Any

try:
    import pynvml
    PYNVML_AVAILABLE = True
except ImportError:
    PYNVML_AVAILABLE = False
    pynvml = None

try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    FASTER_WHISPER_AVAILABLE = False
    WhisperModel = None

from .config import get_config

# Configure logging
logger = logging.getLogger(__name__)


def is_gpu_available() -> bool:
    """Check if an NVIDIA GPU is available and usable."""
    if not PYNVML_AVAILABLE:
        return False
    try:
        pynvml.nvmlInit()
        device_count = pynvml.nvmlDeviceGetCount()
        return device_count > 0
    except pynvml.NVMLError:
        return False
    finally:
        if PYNVML_AVAILABLE:
            try:
                pynvml.nvmlShutdown()
            except pynvml.NVMLError:
                pass


def get_transcription_config():
    """Get transcription configuration from centralized config"""
    config = get_config()
    return config.voice


class VoiceTranscriber:
    """
    High-performance voice transcription with automatic hardware optimization.

    Features:
    - Automatic GPU/CPU detection and model selection
    - Optimized performance settings from playground testing
    - Support for Dutch/English multilingual detection
    - Performance monitoring and metrics
    """

    def __init__(self, force_cpu: bool = False, model_size: Optional[str] = None, use_live_models: bool = False):
        """
        Initialize the transcriber with optimal settings.

        Args:
            force_cpu: Force CPU usage even if GPU is available
            model_size: Override model size (e.g., "medium", "small", "large-v3-turbo")
            use_live_models: Use live models (medium/tiny) instead of standard models (large/small)
        """
        self.force_cpu = force_cpu
        self.model_size_override = model_size
        self.use_live_models = use_live_models
        self.model = None
        self.device = None
        self.model_name = None
        self.compute_type = None
        self._check_dependencies()
        self._setup_hardware()

    def _check_dependencies(self) -> None:
        """Check if required dependencies are available"""
        if not FASTER_WHISPER_AVAILABLE:
            raise ImportError(
                "faster-whisper is not installed. "
                "Install with: uv add faster-whisper"
            )
        logger.info("faster-whisper is available")

        if not PYNVML_AVAILABLE:
            logger.warning("pynvml not available - GPU detection will be disabled.")

    def _setup_hardware(self) -> None:
        """Setup optimal hardware configuration based on availability"""
        config = get_transcription_config()
        
        # Determine device and model
        if not self.force_cpu and not config.models.force_cpu and is_gpu_available():
            self.device = "cuda"
            if self.model_size_override:
                self.model_name = self.model_size_override
            elif self.use_live_models:
                self.model_name = config.models.live_gpu_model
            else:
                self.model_name = config.models.gpu_model
            self.compute_type = config.performance.compute_type_gpu
            try:
                pynvml.nvmlInit()
                handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                gpu_name = pynvml.nvmlDeviceGetName(handle)
                if isinstance(gpu_name, bytes):
                    gpu_name = gpu_name.decode('utf-8')
                logger.info(f"GPU detected: {gpu_name}")
            except pynvml.NVMLError as e:
                logger.warning(f"Could not get GPU name: {e}")
            finally:
                if PYNVML_AVAILABLE:
                    try:
                        pynvml.nvmlShutdown()
                    except pynvml.NVMLError:
                        pass
            logger.info(f"Using GPU model: {self.model_name} with {self.compute_type}")
        else:
            self.device = "cpu"
            if self.model_size_override:
                self.model_name = self.model_size_override
            elif self.use_live_models:
                self.model_name = config.models.live_cpu_model
            else:
                self.model_name = config.models.cpu_model
            self.compute_type = config.performance.compute_type_cpu
            logger.info("Using CPU mode")
            logger.info(f"Using CPU model: {self.model_name} with {self.compute_type}")

    def _load_model(self) -> None:
        """Load the Whisper model with optimal settings"""
        if self.model is not None:
            return

        logger.info(f"Loading {self.model_name} model...")
        start_time = time.time()

        try:
            self.model = WhisperModel(
                self.model_name,
                device=self.device,
                compute_type=self.compute_type
            )
            load_time = time.time() - start_time
            logger.info(f"Model loaded in {load_time:.2f}s")

        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            # Fallback to CPU if GPU loading fails
            if self.device == "cuda":
                logger.warning("Falling back to CPU mode")
                config = get_transcription_config()
                self.device = "cpu"
                self.model_name = config.models.cpu_model
                self.compute_type = config.performance.compute_type_cpu
                self.model = WhisperModel(
                    self.model_name,
                    device=self.device,
                    compute_type=self.compute_type
                )
            else:
                raise

    def transcribe_audio(
        self,
        audio_path: str | Path,
        language: Optional[str] = None,
        beam_size: Optional[int] = None,
        temperature: Optional[float] = None,
        best_of: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Transcribe audio file with optimal performance settings.

        Args:
            audio_path: Path to audio file
            language: Language code (None for auto-detection)

        Returns:
            Dictionary containing:
            - text: Transcribed text
            - language: Detected language
            - language_probability: Confidence score
            - duration: Audio duration in seconds
            - transcription_time: Processing time in seconds
            - speed_ratio: Real-time factor (duration/transcription_time)
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        # Load model if needed
        self._load_model()

        logger.info(f"Transcribing: {audio_path.name}")
        start_time = time.time()

        try:
            # Get configuration
            config = get_transcription_config()
            
            # Perform transcription with optimized settings
            # For mixed language: omit language parameter to let model detect per segment
            transcribe_params = {
                "beam_size": beam_size if beam_size is not None else config.performance.beam_size,
                "temperature": temperature if temperature is not None else config.performance.temperature,
                "vad_filter": config.performance.vad_filter,
            }
            
            # Add best_of parameter if specified (for high-quality transcription)
            if best_of is not None:
                transcribe_params["best_of"] = best_of

            # Apply centralized multilingual configuration if available
            if hasattr(self, '_multilingual_config'):
                transcribe_params.update(self._multilingual_config)
            else:
                # Fallback to default multilingual settings
                transcribe_params.update({
                    "task": config.performance.task,
                    "multilingual": config.performance.multilingual
                })

            # Only add language if explicitly specified (not auto-detect)
            if language:
                transcribe_params["language"] = language
            elif config.language:
                transcribe_params["language"] = config.language

            segments, info = self.model.transcribe(str(audio_path), **transcribe_params)

            # Extract text from segments - preserve each segment's detected language
            segments_list = list(segments)
            text = " ".join([segment.text for segment in segments_list]).strip()
            transcription_time = time.time() - start_time

            # Debug: log segment languages (can be removed later)
            if len(segments_list) > 1:
                logger.info(f"Segments detected: {len(segments_list)} segments")
                for i, seg in enumerate(segments_list[:3]):  # Log first 3 segments
                    logger.info(f"Segment {i}: lang={getattr(seg, 'language', 'unknown')} text={seg.text[:50]}...")

            # Calculate performance metrics
            duration = info.duration
            speed_ratio = duration / transcription_time if transcription_time > 0 else 0

            result = {
                "text": text,
                "language": info.language,
                "language_probability": info.language_probability,
                "duration": duration,
                "transcription_time": transcription_time,
                "speed_ratio": speed_ratio,
                "model": self.model_name,
                "device": self.device
            }

            logger.info(f"Transcription complete: {transcription_time:.2f}s")
            logger.info(f"Speed ratio: {speed_ratio:.2f}x real-time")
            logger.info(f"Language: {info.language} ({info.language_probability:.3f})")

            return result

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise

    def get_model_info(self) -> Dict[str, str]:
        """Get current model configuration information"""
        return {
            "model": self.model_name,
            "device": self.device,
            "compute_type": self.compute_type,
            "loaded": self.model is not None
        }


# Convenience function for simple usage
def transcribe_audio(
    audio_path: str | Path,
    language: Optional[str] = None,
    force_cpu: bool = False
) -> Dict[str, Any]:
    """
    Simple transcription function for quick usage.

    Args:
        audio_path: Path to audio file
        language: Language code (None for auto-detection)
        force_cpu: Force CPU usage even if GPU is available

    Returns:
        Transcription result dictionary
    """
    transcriber = VoiceTranscriber(force_cpu=force_cpu)
    return transcriber.transcribe_audio(audio_path, language)


# Example usage and testing
if __name__ == "__main__":
    import sys

    # Configure logging for direct execution
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Simple CLI for testing
    if len(sys.argv) > 1:
        audio_file = sys.argv[1]
        print(f"Transcribing: {audio_file}")

        try:
            result = transcribe_audio(audio_file)
            print(f'Text: "{result["text"]}"')
            print(f"Language: {result['language']} ({result['language_probability']:.3f})")
            print(f"Duration: {result['duration']:.1f}s")
            print(f"Processing: {result['transcription_time']:.2f}s")
            print(f"Speed: {result['speed_ratio']:.2f}x real-time")
            print(f"Model: {result['model']} on {result['device']}")

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        print("Usage: python voice.py <audio_file>")

        # Show current configuration
        transcriber = VoiceTranscriber()
        info = transcriber.get_model_info()
        print(f"Ready with {info['model']} on {info['device']}")
