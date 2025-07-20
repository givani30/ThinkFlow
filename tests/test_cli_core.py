"""
Essential CLI tests for ThinkFlow.

Focus on key workflows rather than exhaustive edge cases.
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


class TestCLICore:
    """Test core CLI functionality."""
    
    def setup_method(self):
        self.runner = CliRunner()
    
    def test_cli_help_commands(self):
        """Test CLI help for main commands."""
        commands = [
            ["--help"],
            ["capture", "--help"],
            ["voice", "--help"],
            ["search", "--help"],
            ["export", "--help"]
        ]
        
        for cmd in commands:
            result = self.runner.invoke(app, cmd)
            assert result.exit_code == 0, f"Help for {cmd} failed"
    
    def test_text_capture_success(self):
        """Test successful text capture."""
        with patch('thinkflow.cli.text_commands.get_db_session') as mock_session, \
             patch('thinkflow.cli.text_commands.thought_repo') as mock_repo:
            
            mock_session_obj = MagicMock()
            mock_session.return_value.__enter__.return_value = mock_session_obj
            mock_session.return_value.__exit__.return_value = None
            
            mock_thought = Mock()
            mock_thought.content = "Test thought"
            mock_repo.add_thought.return_value = mock_thought
            
            result = self.runner.invoke(app, ["capture", "Test thought"])
            
            assert result.exit_code == 0
            assert "✅ Thought captured: Test thought" in result.stdout
    
    def test_text_capture_empty_content(self):
        """Test text capture with empty content."""
        result = self.runner.invoke(app, ["capture", ""])
        assert result.exit_code == 0
        assert "Error: Content cannot be empty" in result.stdout
    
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
    
    def test_voice_file_capture_success(self):
        """Test successful voice file capture."""
        audio_path = self.create_test_audio_file()
        
        try:
            with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session, \
                 patch('thinkflow.cli.voice_commands.thought_repo') as mock_repo, \
                 patch('thinkflow.cli.voice_commands.VoiceCaptureProvider') as mock_provider_class:
                
                mock_session_obj = MagicMock()
                mock_session.return_value.__enter__.return_value = mock_session_obj
                mock_session.return_value.__exit__.return_value = None
                
                mock_thought = Mock()
                mock_thought.content = "Transcribed text"
                mock_repo.add_thought.return_value = mock_thought
                
                mock_provider = Mock()
                mock_result = Mock()
                mock_result.success = True
                mock_result.thought.content = "Transcribed text"
                mock_result.metadata = {"language": "en", "confidence": 0.95}
                mock_provider.capture_from_file.return_value = mock_result
                mock_provider_class.return_value = mock_provider
                
                result = self.runner.invoke(app, ["voice-file", audio_path])
                
                assert result.exit_code == 0
                assert "✅ Voice_File thought captured: Transcribed text" in result.stdout
                
        finally:
            Path(audio_path).unlink()
    
    def test_voice_file_nonexistent(self):
        """Test voice file capture with nonexistent file."""
        result = self.runner.invoke(app, ["voice-file", "nonexistent.wav"])
        assert result.exit_code == 0
        assert "Error:" in result.stdout


class TestCLIDataCommands:
    """Test CLI data management commands."""
    
    def setup_method(self):
        self.runner = CliRunner()
        self.repo = ThoughtRepository()
    
    @patch('thinkflow.cli.display_commands.get_db_session')
    def test_list_command_with_thoughts(self, mock_get_session):
        """Test list command with existing thoughts."""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        mock_thoughts = [
            MagicMock(
                timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
                source="text",
                content="Test thought"
            )
        ]
        
        with patch.object(self.repo, 'get_all_thoughts', return_value=mock_thoughts):
            with patch('thinkflow.cli.display_commands.thought_repo', self.repo):
                result = self.runner.invoke(app, ["list"])
        
        assert result.exit_code == 0
        assert "[2024-01-01 10:30] [text] Test thought" in result.stdout
    
    @patch('thinkflow.cli.display_commands.get_db_session')
    def test_search_command_with_results(self, mock_get_session):
        """Test search command with matching results."""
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


class TestCLIExport:
    """Test CLI export functionality."""
    
    def setup_method(self):
        self.runner = CliRunner()
    
    def test_export_obsidian_invalid_format(self):
        """Test export with invalid format."""
        result = self.runner.invoke(app, [
            "export", "obsidian",
            "--format", "invalid_format",
            "--output-file", "/tmp/test.md"
        ])
        
        assert result.exit_code == 2  # Bad parameter
    
    def test_export_obsidian_individual_missing_params(self):
        """Test individual export without required parameters."""
        result = self.runner.invoke(app, [
            "export", "obsidian",
            "--format", "individual",
            "--output-file", "/tmp/test.md"
        ])
        
        assert result.exit_code == 2  # Bad parameter
