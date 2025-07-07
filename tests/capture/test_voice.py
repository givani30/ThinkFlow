"""
Unit tests for voice capture provider functionality.
"""

import pytest
import tempfile
import wave
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.thinkflow.capture.voice import VoiceCaptureProvider


class TestVoiceCaptureProvider:
    """Test cases for VoiceCaptureProvider"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.provider = VoiceCaptureProvider(force_cpu=True)  # Force CPU for testing
    
    def test_provider_initialization(self):
        """Test provider initialization"""
        assert self.provider.source_name == "voice"
        assert self.provider.name == "voice"
        assert self.provider.force_cpu is True
    
    def test_get_model_info(self):
        """Test getting model information"""
        info = self.provider.get_model_info()
        
        assert "model" in info
        assert "device" in info
        assert "compute_type" in info
        assert "loaded" in info
        
        # Should use CPU model when force_cpu=True
        assert "cpu" in info["device"].lower()
    
    def create_test_audio_file(self, duration: float = 1.0, sample_rate: int = 16000) -> str:
        """Create a test audio file with sine wave"""
        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        # Generate sine wave test audio
        frames = int(duration * sample_rate)
        frequency = 440  # A4 note
        audio_data = np.sin(2 * np.pi * frequency * np.linspace(0, duration, frames))
        audio_data = (audio_data * 32767).astype(np.int16)
        
        # Write to WAV file
        with wave.open(temp_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(audio_data.tobytes())
        
        return temp_path
    
    def test_capture_from_file_nonexistent(self):
        """Test capturing from nonexistent file"""
        result = self.provider.capture_from_file("nonexistent.wav")
        
        assert result.success is False
        assert "not found" in result.error.lower()
    
    @patch('src.thinkflow.capture.voice.VoiceTranscriber')
    def test_capture_from_file_success(self, mock_transcriber_class):
        """Test successful capture from audio file"""
        # Create test audio file
        audio_path = self.create_test_audio_file()
        
        try:
            # Mock transcriber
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
            mock_transcriber_class.return_value = mock_transcriber
            
            # Test capture
            result = self.provider.capture_from_file(audio_path)
            
            assert result.success is True
            assert result.thought.content == "Hello world"
            assert result.thought.source == "voice"
            assert result.metadata["capture_method"] == "audio_file"
            assert result.metadata["detected_language"] == "en"
            assert result.metadata["speed_ratio"] == 10.0
            
        finally:
            # Cleanup
            Path(audio_path).unlink()
    
    @patch('src.thinkflow.capture.voice.VoiceTranscriber')
    def test_capture_from_file_empty_transcription(self, mock_transcriber_class):
        """Test capture from file with empty transcription"""
        audio_path = self.create_test_audio_file()
        
        try:
            # Mock transcriber returning empty text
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
            mock_transcriber_class.return_value = mock_transcriber
            
            result = self.provider.capture_from_file(audio_path)
            
            assert result.success is False
            assert "no speech detected" in result.error.lower()
            
        finally:
            Path(audio_path).unlink()
    
    @patch('src.thinkflow.capture.voice.VoiceTranscriber')
    def test_capture_from_file_transcription_error(self, mock_transcriber_class):
        """Test capture from file with transcription error"""
        audio_path = self.create_test_audio_file()
        
        try:
            # Mock transcriber raising exception
            mock_transcriber = Mock()
            mock_transcriber.transcribe_audio.side_effect = Exception("Transcription failed")
            mock_transcriber_class.return_value = mock_transcriber
            
            result = self.provider.capture_from_file(audio_path)
            
            assert result.success is False
            assert "transcription failed" in result.error.lower()
            
        finally:
            Path(audio_path).unlink()
    
    def test_detect_speech_volume_threshold(self):
        """Test speech detection based on volume"""
        # Test with loud audio (should detect speech)
        loud_audio = (np.random.normal(0, 1000, 1024) * 32767).astype(np.int16).tobytes()
        assert self.provider._detect_speech(loud_audio) == True
        
        # Test with quiet audio (should not detect speech)
        quiet_audio = (np.random.normal(0, 100, 1024)).astype(np.int16).tobytes()
        assert self.provider._detect_speech(quiet_audio) == False
        
        # Test with silence (should not detect speech)
        silence = (np.zeros(1024)).astype(np.int16).tobytes()
        assert self.provider._detect_speech(silence) == False
    
    @patch('builtins.input')
    def test_get_user_confirmation_yes(self, mock_input):
        """Test user confirmation with 'yes' response"""
        mock_input.return_value = "y"
        
        result = self.provider._get_user_confirmation("Test text")
        
        assert result == "Test text"
    
    @patch('builtins.input')
    def test_get_user_confirmation_no(self, mock_input):
        """Test user confirmation with 'no' response"""
        mock_input.return_value = "n"
        
        result = self.provider._get_user_confirmation("Test text")
        
        assert result is None
    
    @patch('builtins.input')
    def test_get_user_confirmation_edit(self, mock_input):
        """Test user confirmation with edit option"""
        mock_input.side_effect = ["e", "Edited text"]
        
        result = self.provider._get_user_confirmation("Original text")
        
        assert result == "Edited text"
    
    @patch('builtins.input')
    def test_get_user_confirmation_invalid_then_yes(self, mock_input):
        """Test user confirmation with invalid input then yes"""
        mock_input.side_effect = ["invalid", "y"]
        
        result = self.provider._get_user_confirmation("Test text")
        
        assert result == "Test text"
    
    @patch('builtins.input')
    def test_get_user_confirmation_keyboard_interrupt(self, mock_input):
        """Test user confirmation with keyboard interrupt"""
        mock_input.side_effect = KeyboardInterrupt()
        
        result = self.provider._get_user_confirmation("Test text")
        
        assert result is None


class TestVoiceCaptureProviderDependencies:
    """Test dependency checking and error handling"""
    
    @patch('src.thinkflow.capture.voice.PYAUDIO_AVAILABLE', False)
    def test_missing_pyaudio_dependency(self):
        """Test error when PyAudio is not available"""
        with pytest.raises(ImportError, match="PyAudio is not installed"):
            VoiceCaptureProvider()
    
    def test_force_cpu_mode(self):
        """Test forcing CPU mode"""
        provider = VoiceCaptureProvider(force_cpu=True)
        info = provider.get_model_info()
        
        # Should use CPU regardless of GPU availability
        assert "cpu" in info["device"].lower()


class TestVoiceCaptureProviderIntegration:
    """Integration tests for voice capture functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.provider = VoiceCaptureProvider(force_cpu=True)
    
    def test_audio_file_formats(self):
        """Test that different audio file formats are handled appropriately"""
        # This would test various audio formats if we had test files
        # For now, we test the error handling
        result = self.provider.capture_from_file("test.mp3")
        assert result.success is False
        
        result = self.provider.capture_from_file("test.flac")
        assert result.success is False
    
    def test_metadata_completeness(self):
        """Test that capture results include complete metadata"""
        audio_path = self.create_test_audio_file()
        
        try:
            with patch('src.thinkflow.capture.voice.VoiceTranscriber') as mock_transcriber_class:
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
                mock_transcriber_class.return_value = mock_transcriber
                
                result = self.provider.capture_from_file(audio_path)
                
                # Check all expected metadata fields
                expected_fields = [
                    "capture_method", "source_file", "transcription_time",
                    "speed_ratio", "detected_language", "language_confidence",
                    "model_used", "device_used", "audio_duration"
                ]
                
                for field in expected_fields:
                    assert field in result.metadata, f"Missing metadata field: {field}"
                
        finally:
            Path(audio_path).unlink()
    
    def create_test_audio_file(self, duration: float = 1.0, sample_rate: int = 16000) -> str:
        """Create a test audio file with sine wave"""
        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        # Generate sine wave test audio
        frames = int(duration * sample_rate)
        frequency = 440  # A4 note
        audio_data = np.sin(2 * np.pi * frequency * np.linspace(0, duration, frames))
        audio_data = (audio_data * 32767).astype(np.int16)
        
        # Write to WAV file
        with wave.open(temp_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(audio_data.tobytes())
        
        return temp_path


@pytest.mark.parametrize("force_cpu", [True, False])
def test_voice_provider_initialization_modes(force_cpu):
    """Test voice provider initialization in different modes"""
    provider = VoiceCaptureProvider(force_cpu=force_cpu)
    assert provider.force_cpu == force_cpu
    
    info = provider.get_model_info()
    if force_cpu:
        assert "cpu" in info["device"].lower()
    # Note: GPU test would require actual GPU hardware