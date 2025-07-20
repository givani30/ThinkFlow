"""
Essential voice capture tests for ThinkFlow.

Focus on core functionality rather than exhaustive edge cases.
"""
import tempfile
import wave
import numpy as np
from unittest.mock import Mock, patch
from pathlib import Path

from thinkflow.capture.voice.common import VoiceCommon


class TestVoiceCaptureCore:
    """Test core voice capture functionality."""
    
    def setup_method(self):
        self.provider = VoiceCommon()
    
    def create_test_audio_file(self, duration: float = 1.0) -> str:
        """Create a test audio file."""
        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        sample_rate = 16000
        frames = int(duration * sample_rate)
        audio_data = np.sin(2 * np.pi * 440 * np.linspace(0, duration, frames))
        audio_data = (audio_data * 32767).astype(np.int16)
        
        with wave.open(temp_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(audio_data.tobytes())
        
        return temp_path
    
    def test_capture_from_file_success(self):
        """Test successful capture from audio file."""
        audio_path = self.create_test_audio_file()
        
        try:
            mock_transcriber = Mock()
            mock_transcriber.transcribe_audio.return_value = {
                "text": "Hello world",
                "language": "en",
                "language_probability": 0.95,
                "duration": 1.0,
                "transcription_time": 0.1,
                "speed_ratio": 10.0,
                "model": "small",
                "device": "cpu"
            }
            
            with patch.object(self.provider, '_get_transcriber', return_value=mock_transcriber):
                result = self.provider.capture_from_file(audio_path)
                
                assert result.success is True
                assert result.thought.content == "Hello world"
                assert result.thought.source == "voice"
                assert result.metadata["capture_method"] == "audio_file"
                assert result.metadata["language"] == "en"
            
        finally:
            Path(audio_path).unlink()
    
    def test_capture_from_file_empty_transcription(self):
        """Test capture from file with empty transcription."""
        audio_path = self.create_test_audio_file()
        
        try:
            mock_transcriber = Mock()
            mock_transcriber.transcribe_audio.return_value = {
                "text": "",  # Empty transcription
                "language": "en",
                "language_probability": 0.95,
                "duration": 1.0,
                "transcription_time": 0.1,
                "speed_ratio": 10.0,
                "model": "small",
                "device": "cpu"
            }
            
            with patch.object(self.provider, '_get_transcriber', return_value=mock_transcriber):
                result = self.provider.capture_from_file(audio_path)
                
                assert result.success is False
                assert result.error and "no valid transcription content found" in result.error.lower()
            
        finally:
            Path(audio_path).unlink()
    
    def test_capture_from_nonexistent_file(self):
        """Test capture from nonexistent file."""
        result = self.provider.capture_from_file("nonexistent.wav")
        assert result.success is False
        assert "not found" in result.error.lower()
    
    def test_metadata_completeness(self):
        """Test that capture results include expected metadata."""
        audio_path = self.create_test_audio_file()
        
        try:
            mock_transcriber = Mock()
            mock_transcriber.transcribe_audio.return_value = {
                "text": "Test transcription",
                "language": "en",
                "language_probability": 0.95,
                "duration": 2.0,
                "transcription_time": 0.2,
                "speed_ratio": 10.0,
                "model": "small",
                "device": "cpu"
            }
            
            with patch.object(self.provider, '_get_transcriber', return_value=mock_transcriber):
                result = self.provider.capture_from_file(audio_path)
                
                # Check key metadata fields
                expected_fields = [
                    "capture_method", "source_file", "processing_time",
                    "speed_ratio", "language", "language_confidence",
                    "model_used", "device_used", "audio_duration"
                ]
                
                for field in expected_fields:
                    assert field in result.metadata, f"Missing metadata field: {field}"
                
        finally:
            Path(audio_path).unlink()


class TestVoiceIntegration:
    """Integration tests for voice functionality."""
    
    def test_voice_provider_model_info(self):
        """Test getting voice provider model info."""
        provider = VoiceCaptureProvider()
        
        try:
            model_info = provider.get_model_info()
            assert isinstance(model_info, dict)
            # Should have some basic info
            assert len(model_info) > 0
        except Exception as e:
            # If voice dependencies aren't available, that's okay
            assert "dependencies" in str(e).lower() or "model" in str(e).lower()
