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

from thinkflow.cli.main import app
from thinkflow.storage.repository import ThoughtRepository


class TestCLIIntegration:
    """Test CLI integration with capture providers"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.runner = CliRunner()
    
    def test_cli_capture_text_success(self):
        """Test successful text capture via CLI"""
        with patch('thinkflow.cli.text_commands.get_db_session') as mock_session,             patch('thinkflow.cli.text_commands.thought_repo') as mock_repo:
            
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
            with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session,                 patch('thinkflow.cli.voice_commands.thought_repo') as mock_thought_repo,                 patch('thinkflow.cli.voice_commands.VoiceCaptureProvider') as mock_provider_class:
                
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
                assert "✅ Voice_File thought captured: Transcribed text" in result.stdout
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
            with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session,                 patch('thinkflow.cli.voice_commands.thought_repo') as mock_thought_repo,                 patch('thinkflow.cli.voice_commands.VoiceCaptureProvider') as mock_provider_class:
                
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
        with patch('thinkflow.cli.text_commands.get_db_session') as mock_session,             patch('thinkflow.cli.text_commands.thought_repo') as mock_thought_repo:
            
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
        with patch('thinkflow.cli.text_commands.get_db_session') as mock_session:
            mock_session.side_effect = Exception("Database connection failed")
            
            result = self.runner.invoke(app, ["capture", "Test"])
            
            # CLI should handle the exception gracefully
            assert result.exit_code == 1
            assert "Error" in result.stdout or "Exception" in result.stdout


@pytest.mark.integration
class TestCLIFullWorkflow:
    """Full workflow integration tests"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.runner = CliRunner()
    
    def test_complete_text_workflow(self):
        """Test complete text capture workflow"""
        with patch('thinkflow.cli.text_commands.get_db_session') as mock_session,             patch('thinkflow.cli.text_commands.thought_repo') as mock_thought_repo:
            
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

@pytest.mark.integration
class TestCLIDataWorkflow:
    """Test cases for the new data management CLI commands"""
    
    def setup_method(self):
        """Set up test fixtures with repository"""
        self.repo = ThoughtRepository()
        self.runner = CliRunner()
        
    def teardown_method(self):
        """Clean up test database"""
        pass
    
    @patch('thinkflow.cli.display_commands.get_db_session')
    def test_list_command_with_thoughts(self, mock_get_session):
        """Test list command with existing thoughts"""
        # Mock the database session
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        # Mock repository call
        mock_thoughts = [
            MagicMock(
                timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
                source="text",
                content="Short thought"
            ),
            MagicMock(
                timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 11:00")),
                source="voice", 
                content="This is a very long thought that should be truncated because it exceeds the eighty character limit"
            )
        ]
        
        with patch.object(self.repo, 'get_all_thoughts', return_value=mock_thoughts):
            with patch('thinkflow.cli.display_commands.thought_repo', self.repo):
                result = self.runner.invoke(app, ["list"])
        
        assert result.exit_code == 0
        assert "[2024-01-01 10:30] [text] Short thought" in result.stdout
        assert "[2024-01-01 11:00] [voice] This is a very long thought that should be truncated because it exceeds" in result.stdout
    
    @patch('thinkflow.cli.display_commands.get_db_session')
    def test_list_command_empty_database(self, mock_get_session):
        """Test list command with empty database"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        with patch.object(self.repo, 'get_all_thoughts', return_value=[]):
            with patch('thinkflow.cli.display_commands.thought_repo', self.repo):
                result = self.runner.invoke(app, ["list"])
        
        assert result.exit_code == 0
        assert "No thoughts found" in result.stdout
    
    @patch('thinkflow.cli.display_commands.get_db_session')
    def test_search_command_with_results(self, mock_get_session):
        """Test search command with matching results"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        mock_thoughts = [
            MagicMock(
                timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
                source="text",
                content="Python programming guide"
            )
        ]
        
        with patch.object(self.repo, 'search_thoughts', return_value=mock_thoughts):
            with patch('thinkflow.cli.display_commands.thought_repo', self.repo):
                result = self.runner.invoke(app, ["search", "Python"])
        
        assert result.exit_code == 0
        assert "[2024-01-01 10:30] [text] Python programming guide" in result.stdout
    
    @patch('thinkflow.cli.display_commands.get_db_session')
    def test_search_command_no_results(self, mock_get_session):
        """Test search command with no matching results"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        with patch.object(self.repo, 'search_thoughts', return_value=[]):
            with patch('thinkflow.cli.display_commands.thought_repo', self.repo):
                result = self.runner.invoke(app, ["search", "nonexistent"])
        
        assert result.exit_code == 0
        assert "No thoughts found matching 'nonexistent'" in result.stdout
    
    @patch('subprocess.run')
    @patch('thinkflow.cli.data_commands.get_db_session')
    def test_fzf_selection_helper(self, mock_get_session, mock_subprocess):
        """Test the _select_thought_with_fzf helper function"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        # Mock thoughts data
        mock_thoughts = [
            MagicMock(
                id="test-id-123",
                timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
                source="text",
                content="Test thought"
            )
        ]
        
        # Mock subprocess to simulate fzf selection
        mock_subprocess.return_value = MagicMock(
            returncode=0,
            stdout="test-id-123|[2024-01-01 10:30] [text] Test thought\n"
        )
        
        with patch.object(self.repo, 'get_all_thoughts', return_value=mock_thoughts):
            with patch('thinkflow.cli.data_commands.thought_repo', self.repo):
                from thinkflow.cli.data_commands import _select_thought_with_fzf
                thought_id = _select_thought_with_fzf()
        
        assert thought_id == "test-id-123"
        mock_subprocess.assert_called_once()
    
    @patch('subprocess.run')
    @patch('thinkflow.cli.data_commands.get_db_session')
    def test_fzf_selection_cancelled(self, mock_get_session, mock_subprocess):
        """Test fzf selection when user cancels"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        mock_thoughts = [MagicMock(id="test-id", timestamp=MagicMock(), source="text", content="Test")]
        
        # Mock subprocess to simulate cancelled selection
        mock_subprocess.return_value = MagicMock(returncode=1)
        
        with patch.object(self.repo, 'get_all_thoughts', return_value=mock_thoughts):
            with patch('thinkflow.cli.data_commands.thought_repo', self.repo):
                from thinkflow.cli.data_commands import _select_thought_with_fzf
                with pytest.raises((SystemExit, Exception)):  # Handle both typer.Abort and click.Abort
                    _select_thought_with_fzf()
    
    @patch('subprocess.run')
    @patch('os.getenv')
    @patch('tempfile.NamedTemporaryFile')
    @patch('builtins.open')
    @patch('os.unlink')
    @patch('thinkflow.cli.data_commands._select_thought_with_fzf')
    @patch('thinkflow.cli.data_commands.get_db_session')
    def test_edit_command_success(self, mock_get_session, mock_select, mock_unlink, 
                                 mock_open, mock_tempfile, mock_getenv, mock_subprocess):
        """Test successful edit command"""
        # Setup mocks
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        mock_select.return_value = "test-id-123"
        mock_getenv.return_value = "nano"
        
        # Mock temporary file
        mock_temp = MagicMock()
        mock_temp.name = "/tmp/test.txt"
        mock_tempfile.return_value.__enter__.return_value = mock_temp
        
        # Mock file reading
        mock_open.return_value.__enter__.return_value.read.return_value = "Updated content"
        
        # Mock subprocess (editor)
        mock_subprocess.return_value = None
        
        # Mock thought
        mock_thought = MagicMock(content="Original content")
        
        with patch.object(self.repo, 'get_thought_by_id', return_value=mock_thought):
            with patch.object(self.repo, 'update_thought', return_value=True):
                with patch('thinkflow.cli.data_commands.thought_repo', self.repo):
                    result = self.runner.invoke(app, ["edit"])
        
        assert result.exit_code == 0
        assert "Thought updated successfully" in result.stdout
    
    @patch('thinkflow.cli.data_commands._select_multiple_thoughts_with_fzf')
    @patch('thinkflow.cli.data_commands.get_db_session')
    def test_delete_command_confirmed(self, mock_get_session, mock_select):
        """Test delete command with user confirmation"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        mock_select.return_value = ["test-id-123"]
        
        # Mock thought
        mock_thought = MagicMock(
            content="Test thought to delete",
            timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
            source="text"
        )
        
        with patch.object(self.repo, 'get_thought_by_id', return_value=mock_thought):
            with patch.object(self.repo, 'delete_multiple_thoughts', return_value={"test-id-123": True}):
                with patch('thinkflow.cli.data_commands.thought_repo', self.repo):
                    with patch('typer.confirm', return_value=True):
                        result = self.runner.invoke(app, ["delete"])
        
        assert result.exit_code == 0
        assert "Successfully deleted 1 thought(s)" in result.stdout
    
    @patch('thinkflow.cli.data_commands._select_multiple_thoughts_with_fzf')
    @patch('thinkflow.cli.data_commands.get_db_session')
    def test_delete_command_cancelled(self, mock_get_session, mock_select):
        """Test delete command when user cancels"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        mock_select.return_value = ["test-id-123"]
        
        mock_thought = MagicMock(
            content="Test thought",
            timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
            source="text"
        )
        
        with patch.object(self.repo, 'get_thought_by_id', return_value=mock_thought):
            with patch('thinkflow.cli.data_commands.thought_repo', self.repo):
                with patch('typer.confirm', return_value=False):
                    result = self.runner.invoke(app, ["delete"])
        
        assert result.exit_code == 0
        assert "Deletion cancelled" in result.stdout
