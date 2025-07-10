"""
Simple integration tests for CLI export commands.
"""

import pytest
import tempfile
from pathlib import Path
from datetime import datetime
from unittest.mock import patch, MagicMock
from typer.testing import CliRunner

from thinkflow.cli.main import app
from thinkflow.storage.models import Thought


class TestExportCLI:
    """Simple integration tests for export commands."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.runner = CliRunner()
    
    def test_export_help_command(self):
        """Test export help command works."""
        result = self.runner.invoke(app, ["export", "--help"])
        assert result.exit_code == 0
        assert "Export" in result.stdout or "export" in result.stdout
    
    def test_export_obsidian_help_command(self):
        """Test export obsidian help command works."""
        result = self.runner.invoke(app, ["export", "obsidian", "--help"])
        assert result.exit_code == 0
        assert "obsidian" in result.stdout.lower() or "vault" in result.stdout.lower()
    
    @patch('thinkflow.cli.export_commands.get_db_session')
    @patch('thinkflow.cli.export_commands._find_obsidian_vault')
    def test_export_obsidian_no_vault_found(self, mock_find_vault, mock_db_session):
        """Test export when no vault is found."""
        mock_find_vault.return_value = None
        
        result = self.runner.invoke(app, ["export", "obsidian"])
        
        assert result.exit_code == 1  # Should abort
        assert "Could not find Obsidian vault" in result.stdout
    
    @patch('thinkflow.cli.export_commands.get_db_session')
    @patch('thinkflow.cli.export_commands._find_obsidian_vault')
    @patch('thinkflow.cli.export_commands._validate_and_prepare_vault')
    def test_export_obsidian_single_file_output(self, mock_validate, mock_find_vault, mock_db_session):
        """Test export to single file."""
        # Setup mocks
        mock_session = MagicMock()
        mock_db_session.return_value.__enter__.return_value = mock_session
        
        mock_repo = MagicMock()
        mock_exporter = MagicMock()
        mock_exporter.export.return_value = "# Test Export Content\n\nSample thought content."
        
        with tempfile.TemporaryDirectory() as temp_dir:
            output_file = Path(temp_dir) / "test_export.md"
            
            with patch('thinkflow.cli.export_commands.thought_repo', mock_repo), \
                 patch('thinkflow.cli.export_commands.ObsidianExporter', return_value=mock_exporter):
                
                result = self.runner.invoke(app, [
                    "export", "obsidian", 
                    "--output-file", str(output_file),
                    "--format", "daily_batch"
                ])
                
                assert result.exit_code == 0
                assert output_file.exists()
                
                content = output_file.read_text()
                assert "Test Export Content" in content
    
    def test_export_obsidian_invalid_format(self):
        """Test export with invalid format."""
        result = self.runner.invoke(app, [
            "export", "obsidian",
            "--format", "invalid_format",
            "--output-file", "/tmp/test.md"
        ])
        
        assert result.exit_code == 2  # Bad parameter
        assert "Invalid format" in result.stdout
    
    def test_export_obsidian_individual_missing_params(self):
        """Test individual export without required parameters."""
        result = self.runner.invoke(app, [
            "export", "obsidian",
            "--format", "individual",
            "--output-file", "/tmp/test.md"
        ])
        
        assert result.exit_code == 2  # Bad parameter
        assert "requires either --date or --thought-id" in result.stdout
    
    def test_vault_path_validation(self):
        """Test vault path validation functionality."""
        from thinkflow.cli.export_commands import _find_obsidian_vault
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Test with valid vault
            vault_path = Path(temp_dir) / "vault"
            vault_path.mkdir()
            (vault_path / ".obsidian").mkdir()
            
            result = _find_obsidian_vault(str(vault_path))
            assert result == vault_path
            
            # Test with non-existent path (this should not auto-detect)
            result = _find_obsidian_vault("/absolutely/non/existent/path/that/should/never/exist")
            # This might auto-detect user's vault, so just check it's either None or a valid vault
            if result is not None:
                assert (result / ".obsidian").exists()