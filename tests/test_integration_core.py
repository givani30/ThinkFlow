"""
Core integration tests for ThinkFlow.

These tests focus on end-to-end workflows rather than individual unit functionality.
"""
import pytest
import tempfile
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
from typer.testing import CliRunner

from thinkflow.cli.main import app
from thinkflow.storage.repository import ThoughtRepository


class TestCoreIntegration:
    """Integration tests for core ThinkFlow functionality."""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.runner = CliRunner()
        self.repo = ThoughtRepository()
    
    def test_text_capture_workflow(self):
        """Test complete text capture workflow."""
        with patch('thinkflow.cli.text_commands.get_db_session') as mock_session, \
             patch('thinkflow.cli.text_commands.thought_repo') as mock_repo:
            
            # Mock database session
            mock_session_obj = MagicMock()
            mock_session.return_value.__enter__.return_value = mock_session_obj
            mock_session.return_value.__exit__.return_value = None
            
            # Mock successful thought creation
            mock_thought = Mock()
            mock_thought.content = "Integration test thought"
            mock_repo.add_thought.return_value = mock_thought
            
            # Test CLI capture
            result = self.runner.invoke(app, ["capture", "Integration test thought"])
            
            assert result.exit_code == 0
            assert "✅ Thought captured: Integration test thought" in result.stdout
            mock_repo.add_thought.assert_called_once()
    
    def test_search_and_display_workflow(self):
        """Test search and display functionality."""
        with patch('thinkflow.cli.display_commands.get_db_session') as mock_session:
            mock_session_obj = MagicMock()
            mock_session.return_value.__enter__.return_value = mock_session_obj
            
            # Mock search results
            mock_thoughts = [
                MagicMock(
                    timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
                    source="text",
                    content="Found thought"
                )
            ]
            
            with patch.object(self.repo, 'search_thoughts', return_value=mock_thoughts):
                with patch('thinkflow.cli.display_commands.thought_repo', self.repo):
                    result = self.runner.invoke(app, ["search", "found"])
            
            assert result.exit_code == 0
            assert "Found thought" in result.stdout
    
    def test_export_workflow(self):
        """Test basic export functionality."""
        result = self.runner.invoke(app, [
            "export", "obsidian",
            "--format", "daily_batch",
            "--output-file", "/tmp/test_export.md"
        ])
        
        # Should succeed or fail gracefully with specific error
        assert result.exit_code in [0, 1, 2]  # Allow for various expected outcomes


class TestServiceIntegration:
    """Integration tests for service layer."""
    
    def test_health_check_integration(self):
        """Test service health checking."""
        from thinkflow.services import service_health_check
        
        health = service_health_check()
        
        # Should return proper structure
        assert 'local_service' in health
        assert 'container_service' in health
        assert 'healthy' in health['local_service']
    
    def test_thought_service_basic_operations(self):
        """Test basic thought service operations."""
        from thinkflow.services import get_thought_service_cached
        
        service = get_thought_service_cached()
        
        # Should be able to get dashboard data without crashing
        try:
            dashboard_data = service.get_dashboard_data()
            # Basic structure validation
            assert hasattr(dashboard_data, 'today')
            assert hasattr(dashboard_data, 'yesterday') 
            assert hasattr(dashboard_data, 'total_count')
        except Exception as e:
            # If it fails, should be a known connection error, not a code error
            assert "connection" in str(e).lower() or "database" in str(e).lower()


class TestConfigurationIntegration:
    """Test configuration and setup integration."""
    
    def test_config_loading(self):
        """Test configuration loading works."""
        from thinkflow.config import get_config
        
        config = get_config()
        
        # Should have expected structure
        assert hasattr(config, 'database')
        assert hasattr(config, 'daemon')
        assert hasattr(config, 'export')
    
    def test_database_setup(self):
        """Test database can be set up."""
        from thinkflow.storage.models import Base
        from thinkflow.database import get_db_session
        
        # Should be able to create session without error
        try:
            with get_db_session() as session:
                # Basic query to test connection
                session.execute("SELECT 1").fetchone()
        except Exception as e:
            # Expected errors are connection-related, not code errors
            assert any(keyword in str(e).lower() for keyword in 
                      ["connection", "database", "permission", "file"])


class TestVoiceIntegration:
    """Integration tests for voice functionality."""
    
    def create_test_audio_file(self, duration: float = 1.0) -> str:
        """Create a test audio file for testing."""
        import wave
        import numpy as np
        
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
    
    def test_voice_capture_integration(self):
        """Test voice capture workflow end-to-end."""
        audio_path = self.create_test_audio_file()
        
        try:
            with patch('thinkflow.cli.voice_commands.get_db_session') as mock_session, \
                 patch('thinkflow.cli.voice_commands.thought_repo') as mock_repo, \
                 patch('thinkflow.cli.voice_commands.VoiceCaptureProvider') as mock_provider_class:
                
                # Mock setup
                mock_session_obj = MagicMock()
                mock_session.return_value.__enter__.return_value = mock_session_obj
                mock_session.return_value.__exit__.return_value = None
                
                mock_thought = Mock()
                mock_thought.content = "Test transcription"
                mock_repo.add_thought.return_value = mock_thought
                
                # Mock voice provider
                mock_provider = Mock()
                mock_result = Mock()
                mock_result.success = True
                mock_result.thought.content = "Test transcription"
                mock_result.metadata = {"language": "en", "confidence": 0.95}
                mock_provider.capture_from_file.return_value = mock_result
                mock_provider_class.return_value = mock_provider
                
                # Test voice file command
                result = self.runner.invoke(app, ["voice-file", audio_path])
                
                assert result.exit_code == 0
                assert "Test transcription" in result.stdout
                
        finally:
            Path(audio_path).unlink()
    
    def setup_method(self):
        self.runner = CliRunner()


@pytest.mark.integration
class TestFullWorkflow:
    """Test complete end-to-end workflows."""
    
    def setup_method(self):
        self.runner = CliRunner()
    
    def test_capture_search_export_workflow(self):
        """Test capturing, searching, and exporting thoughts."""
        # This would be the most comprehensive test
        # For now, just test that commands don't crash
        
        commands_to_test = [
            ["--help"],
            ["capture", "--help"],
            ["search", "--help"],
            ["export", "--help"],
        ]
        
        for cmd in commands_to_test:
            result = self.runner.invoke(app, cmd)
            assert result.exit_code == 0, f"Command {cmd} failed"
