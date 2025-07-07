"""
ThinkFlow Voice Capture Module.

Provides both standard and live voice capture functionality with beautiful Rich UI,
multilingual support, and backward compatibility.

This module has been refactored into separate components:
- common.py: Shared utilities and base functionality
- standard.py: Traditional voice recording with manual stop
- live.py: Real-time capture with VAD and live transcription

The main VoiceCaptureProvider class maintains full backward compatibility
while providing access to the new modular architecture.
"""

from .common import VoiceCommon
from .standard import StandardVoiceCaptureProvider
from .live import LiveVoiceCaptureProvider

# Export individual components for advanced usage
__all__ = [
    'VoiceCaptureProvider',
    'VoiceCommon', 
    'StandardVoiceCaptureProvider',
    'LiveVoiceCaptureProvider'
]


class VoiceCaptureProvider(StandardVoiceCaptureProvider, LiveVoiceCaptureProvider):
    """
    Unified voice capture provider with backward compatibility.
    
    Combines both standard and live voice capture functionality in a single class
    to maintain compatibility with existing code while providing access to new features.
    
    Features:
    - Standard voice recording (capture, capture_from_file)
    - Live voice capture with VAD (capture_live)
    - Beautiful Rich UI for all modes
    - Multilingual support with session language detection
    - Centralized configuration management
    
    Usage:
        # Standard recording (manual stop)
        provider = VoiceCaptureProvider()
        result = provider.capture(max_duration=60)
        
        # Live recording (auto-stop on silence)
        result = provider.capture_live(silence_timeout=2.0)
        
        # File transcription
        result = provider.capture_from_file("audio.wav")
    """
    
    def __init__(self, force_cpu: bool = False):
        """
        Initialize the unified voice capture provider.
        
        Args:
            force_cpu: Force CPU usage even if GPU available
        """
        # Initialize the base common functionality
        VoiceCommon.__init__(self, force_cpu)
        
        # Note: We don't call super().__init__() because StandardVoiceCaptureProvider
        # and LiveVoiceCaptureProvider both inherit from VoiceCommon, and we want
        # to avoid multiple initialization of the base class.
    
    def get_available_modes(self) -> dict:
        """
        Get information about available capture modes.
        
        Returns:
            Dictionary with mode information and availability
        """
        from .standard import PYAUDIO_AVAILABLE
        from .live import SOUNDDEVICE_AVAILABLE
        
        return {
            "standard": {
                "available": PYAUDIO_AVAILABLE,
                "description": "Traditional voice recording with manual stop control",
                "ui": "Rich progress display with beautiful confirmation",
                "dependencies": ["pyaudio"]
            },
            "live": {
                "available": SOUNDDEVICE_AVAILABLE,
                "description": "Real-time capture with VAD and live transcription",
                "ui": "Rich live display with growing sentences",
                "dependencies": ["sounddevice", "soundfile"],
                "fallback": PYAUDIO_AVAILABLE
            },
            "file": {
                "available": True,
                "description": "Transcribe existing audio files",
                "ui": "Rich progress display with file information",
                "dependencies": []
            }
        }
    
    def get_recommended_mode(self) -> str:
        """
        Get the recommended capture mode based on available dependencies.
        
        Returns:
            Recommended mode name ("live", "standard", or "file")
        """
        modes = self.get_available_modes()
        
        if modes["live"]["available"]:
            return "live"
        elif modes["standard"]["available"]:
            return "standard"
        else:
            return "file"


# Backward compatibility aliases
VoiceCapture = VoiceCaptureProvider  # Alternative name
Voice = VoiceCaptureProvider         # Short name