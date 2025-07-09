"""
Integration tests for CLI capture commands.
"""

import pytest
import tempfile
import wave
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
from typer.testing import CliRunner

from thinkflow.cli import app


class TestCLIIntegration:
    """Test CLI integration with capture providers"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.runner = CliRunner()
    
    def test_cli_capture_text_success(self):
        """Test successful text capture via CLI"""
        with patch('thinkflow.cli.text_commands.get_db_session') as mock_session, \
             patch('thinkflow.cli.text_commands.thought_repo') as mock_repo:
            
            # Mock database session context manager
            mock_session_obj = MagicMock()
            mock_session.return_value.__enter__.return_value = mock_session_obj
            mock_session.return_value.__exit__.return_value = None
            
            # Mock repository response
            mock_thought = Mock()
            mock_thought.content = "Test thought"
            mock_repo.add_thought.return_value = mock_thought
            
            # Run CLI command
            result = self.runner.invoke(app, ["capture", "Test thought"])
            
            # Verify success
            assert result.exit_code == 0
            assert "✅ Thought captured: Test thought" in result.stdout
            mock_repo.add_thought.assert_called_once_with(
                mock_session_obj, content="Test thought", source="text", device="desktop"
            )
    
    def test_cli_capture_empty_text(self):
        """Test text capture with empty content"""
        result = self.runner.invoke(app, ["capture", ""])
        
        assert result.exit_code == 0
        assert "Error: Content cannot be empty" in result.stdout
    
    def create_test_audio_file(self, duration: float = 1.0) -> str:
        """Create a test audio file"""
        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        # Generate test audio
        sample_rate = 16000
        frames = int(duration * sample_rate)
        audio_data = np.sin(2 * np.pi * 440 * np.linspace(0, duration, frames))
        audio_data = (audio_data * 32767).astype(np.int16)
        
        # Write to WAV file
        with wave.open(temp_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(audio_data.tobytes())
        
        return temp_path
    
    def test_cli_voice_file_success(self):
        """Test successful voice file capture via CLI"""
        audio_path = self.create_test_audio_file()
        
        try:
            with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session, \
                 patch('thinkflow.cli.voice_commands.thought_repo') as mock_thought_repo, \
                 patch('thinkflow.cli.voice_commands.VoiceCaptureProvider') as mock_provider_class:
                
                # Mock database session context manager
                mock_session_obj = MagicMock()
                mock_session.return_value.__enter__.return_value = mock_session_obj
                mock_session.return_value.__exit__.return_value = None
                
                # Mock repository response
                mock_thought = Mock()
                mock_thought.content = "Transcribed text"
                mock_thought_repo.add_thought.return_value = mock_thought
                
                # Mock voice provider
                mock_provider = Mock()
                mock_capture_result = Mock()
                mock_capture_result.success = True
                mock_capture_result.thought.content = "Transcribed text"
                mock_capture_result.metadata = {
                    "detected_language": "en",
                    "language_confidence": 0.95,
                    "audio_duration": 1.0,
                    "transcription_time": 0.1,
                    "speed_ratio": 10.0,
                    "model_used": "small",
                    "device_used": "cpu",
                    "capture_method": "audio_file"
                }
                mock_provider.capture_from_file.return_value = mock_capture_result
                mock_provider_class.return_value = mock_provider
                
                # Run CLI command
                result = self.runner.invoke(app, ["voice-file", audio_path])
                
                assert result.exit_code == 0
                assert "✅ Audio file thought captured: Transcribed text" in result.stdout
                assert "Language: en" in result.stdout
                mock_thought_repo.add_thought.assert_called_once()
                
        finally:
            Path(audio_path).unlink()
    
    def test_cli_voice_file_nonexistent(self):
        """Test voice file capture with nonexistent file"""
        result = self.runner.invoke(app, ["voice-file", "nonexistent.wav"])
        
        assert result.exit_code == 0
        assert "Error:" in result.stdout
    
    def test_cli_voice_missing_dependencies(self):
        """Test voice commands with missing dependencies"""
        # Mock the VoiceCaptureProvider to simulate missing dependencies
        with patch('thinkflow.cli.voice_commands.VoiceCaptureProvider') as mock_provider_class:
            mock_provider = Mock()
            
            # Mock get_model_info to return basic info
            mock_provider.get_model_info.return_value = {
                "model": "small",
                "device": "cpu"
            }
            
            # Mock capture to simulate missing dependencies
            mock_capture_result = Mock()
            mock_capture_result.success = False
            mock_capture_result.error = "Missing voice capture dependencies. Install with: uv add faster-whisper pyaudio"
            mock_provider.capture.return_value = mock_capture_result
            mock_provider_class.return_value = mock_provider
            
            result = self.runner.invoke(app, ["voice", "--max-duration", "10"])
            
            # Command should handle missing dependencies gracefully  
            assert result.exit_code == 0
            assert "Missing" in result.stdout or "dependencies" in result.stdout or "failed" in result.stdout
    
    def test_cli_voice_file_options(self):
        """Test voice file command with various options"""
        audio_path = self.create_test_audio_file()
        
        try:
            with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session, \
                 patch('thinkflow.cli.voice_commands.thought_repo') as mock_thought_repo, \
                 patch('thinkflow.cli.voice_commands.VoiceCaptureProvider') as mock_provider_class:
                
                # Mock setup
                mock_session_obj = MagicMock()
                mock_session.return_value.__enter__.return_value = mock_session_obj
                mock_session.return_value.__exit__.return_value = None
                mock_thought = Mock()
                mock_thought.content = "Dutch text"
                mock_thought_repo.add_thought.return_value = mock_thought
                
                # Mock voice provider
                mock_provider = Mock()
                mock_capture_result = Mock()
                mock_capture_result.success = True
                mock_capture_result.thought.content = "Dutch text"
                mock_capture_result.metadata = {
                    "detected_language": "nl",
                    "language_confidence": 0.95,
                    "audio_duration": 1.0,
                    "transcription_time": 0.1,
                    "speed_ratio": 10.0,
                    "model_used": "small",
                    "device_used": "cpu",
                    "capture_method": "audio_file"
                }
                mock_provider.capture_from_file.return_value = mock_capture_result
                mock_provider_class.return_value = mock_provider
                
                # Test with language and force-cpu options
                result = self.runner.invoke(app, [
                    "voice-file", 
                    audio_path,
                    "--language", "nl",
                    "--force-cpu"
                ])
                
                assert result.exit_code == 0
                assert "Language: nl" in result.stdout
                
        finally:
            Path(audio_path).unlink()
    
    def test_cli_help_commands(self):
        """Test CLI help for various commands"""
        # Test main help
        result = self.runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "capture" in result.stdout
        assert "voice" in result.stdout
        
        # Test capture command help
        result = self.runner.invoke(app, ["capture", "--help"])
        assert result.exit_code == 0
        assert "Capture a thought as text" in result.stdout
        
        # Test voice command help
        result = self.runner.invoke(app, ["voice", "--help"])
        assert result.exit_code == 0
        assert "Capture a thought from voice recording" in result.stdout
        
        # Test voice-file command help
        result = self.runner.invoke(app, ["voice-file", "--help"])
        assert result.exit_code == 0
        assert "Capture a thought from an audio file" in result.stdout
    
    def test_cli_live_command_help(self):
        """Test live command help and options"""
        result = self.runner.invoke(app, ["live", "--help"])
        assert result.exit_code == 0
        assert "Live voice capture" in result.stdout
        assert "silence-timeout" in result.stdout
        assert "chunk-duration" in result.stdout
        assert "max-duration" in result.stdout


class TestCLIEdgeCases:
    """Test CLI edge cases and error handling"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.runner = CliRunner()
    
    def test_cli_no_command(self):
        """Test CLI with no command shows help"""
        result = self.runner.invoke(app, [])
        assert result.exit_code == 0
        assert "Usage:" in result.stdout
    
    def test_cli_invalid_command(self):
        """Test CLI with invalid command"""
        result = self.runner.invoke(app, ["invalid-command"])
        assert result.exit_code != 0
    
    def test_cli_capture_special_characters(self):
        """Test text capture with special characters"""
        with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session, \
             patch('thinkflow.cli.voice_commands.thought_repo') as mock_thought_repo:
            
            mock_session_obj = MagicMock()
            mock_session.return_value.__enter__.return_value = mock_session_obj
            mock_session.return_value.__exit__.return_value = None
            
            mock_thought = Mock()
            special_text = "Test with émojis 🎤 and spëcial chars àáâã"
            mock_thought.content = special_text
            mock_thought_repo.add_thought.return_value = mock_thought
            
            result = self.runner.invoke(app, ["capture", special_text])
            
            assert result.exit_code == 0
            mock_thought_repo.add_thought.assert_called_once_with(
                mock_session_obj, content=special_text, source="text", device="desktop"
            )
    
    def test_cli_database_error_handling(self):
        """Test CLI handling of database errors"""
        with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session:
            mock_session.side_effect = Exception("Database connection failed")
            
            result = self.runner.invoke(app, ["capture", "Test"])
            
            # CLI should handle the exception gracefully
            assert result.exit_code != 0 or "Error" in result.stdout or "Exception" in result.stdout


@pytest.mark.integration
class TestCLIFullWorkflow:
    """Full workflow integration tests"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.runner = CliRunner()
    
    def test_complete_text_workflow(self):
        """Test complete text capture workflow"""
        with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session, \
             patch('thinkflow.cli.voice_commands.thought_repo') as mock_thought_repo:
            
            # Mock successful database operations
            mock_session_obj = MagicMock()
            mock_session.return_value.__enter__.return_value = mock_session_obj
            mock_session.return_value.__exit__.return_value = None
            
            mock_thought = Mock()
            mock_thought.content = "Complete workflow test"
            mock_thought.id = "test-id-123"
            mock_thought_repo.add_thought.return_value = mock_thought
            
            # Run command
            result = self.runner.invoke(app, ["capture", "Complete workflow test"])
            
            # Verify success
            assert result.exit_code == 0
            assert "✅ Thought captured: Complete workflow test" in result.stdout
            
            # Verify database interaction
            mock_thought_repo.add_thought.assert_called_once_with(
                mock_session_obj, 
                content="Complete workflow test", 
                source="text", 
                device="desktop"
            )