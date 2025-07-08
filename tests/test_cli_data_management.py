"""
Tests for the new data management CLI commands (list, search, edit, delete).
Tests the integration of the new repository pattern with CLI commands.
"""

import pytest
import tempfile
import os
from unittest.mock import patch, MagicMock
from typer.testing import CliRunner
from sqlmodel import SQLModel, create_engine, Session

from src.thinkflow.cli import app
from src.thinkflow.storage.models import Thought
from src.thinkflow.storage.repository import ThoughtRepository


class TestDataManagementCLI:
    """Test cases for the new data management CLI commands"""
    
    def setup_method(self):
        """Set up test fixtures with temporary database"""
        # Create temporary database
        self.db_fd, self.db_path = tempfile.mkstemp(suffix='.db')
        os.close(self.db_fd)
        self.engine = create_engine(f"sqlite:///{self.db_path}", echo=False)
        SQLModel.metadata.create_all(self.engine)
        
        # Set up test data
        self.repo = ThoughtRepository()
        self.runner = CliRunner()
        
        # Add some test thoughts
        with Session(self.engine) as session:
            self.repo.add_thought(session, "First test thought", "text", "desktop")
            self.repo.add_thought(session, "Python programming tips", "voice", "mobile")
            self.repo.add_thought(session, "Machine learning notes", "text", "desktop")
            self.repo.add_thought(session, "JavaScript best practices", "voice", "desktop")
            session.commit()
    
    def teardown_method(self):
        """Clean up test database"""
        os.unlink(self.db_path)
    
    @patch('src.thinkflow.cli.get_db_session')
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
            with patch('src.thinkflow.cli.thought_repo', self.repo):
                result = self.runner.invoke(app, ["list"])
        
        assert result.exit_code == 0
        assert "[2024-01-01 10:30] [text] Short thought" in result.stdout
        assert "[2024-01-01 11:00] [voice] This is a very long thought that should be truncated because it exceeds..." in result.stdout
    
    @patch('src.thinkflow.cli.get_db_session')
    def test_list_command_empty_database(self, mock_get_session):
        """Test list command with empty database"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        with patch.object(self.repo, 'get_all_thoughts', return_value=[]):
            with patch('src.thinkflow.cli.thought_repo', self.repo):
                result = self.runner.invoke(app, ["list"])
        
        assert result.exit_code == 0
        assert "No thoughts found" in result.stdout
    
    @patch('src.thinkflow.cli.get_db_session')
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
            with patch('src.thinkflow.cli.thought_repo', self.repo):
                result = self.runner.invoke(app, ["search", "Python"])
        
        assert result.exit_code == 0
        assert "[2024-01-01 10:30] [text] Python programming guide" in result.stdout
    
    @patch('src.thinkflow.cli.get_db_session')
    def test_search_command_no_results(self, mock_get_session):
        """Test search command with no matching results"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        with patch.object(self.repo, 'search_thoughts', return_value=[]):
            with patch('src.thinkflow.cli.thought_repo', self.repo):
                result = self.runner.invoke(app, ["search", "nonexistent"])
        
        assert result.exit_code == 0
        assert "No thoughts found matching 'nonexistent'" in result.stdout
    
    @patch('subprocess.run')
    @patch('src.thinkflow.cli.get_db_session')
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
            with patch('src.thinkflow.cli.thought_repo', self.repo):
                from src.thinkflow.cli import _select_thought_with_fzf
                thought_id = _select_thought_with_fzf()
        
        assert thought_id == "test-id-123"
        mock_subprocess.assert_called_once()
    
    @patch('subprocess.run')
    @patch('src.thinkflow.cli.get_db_session')
    def test_fzf_selection_cancelled(self, mock_get_session, mock_subprocess):
        """Test fzf selection when user cancels"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        mock_thoughts = [MagicMock(id="test-id", timestamp=MagicMock(), source="text", content="Test")]
        
        # Mock subprocess to simulate cancelled selection
        mock_subprocess.return_value = MagicMock(returncode=1)
        
        with patch.object(self.repo, 'get_all_thoughts', return_value=mock_thoughts):
            with patch('src.thinkflow.cli.thought_repo', self.repo):
                from src.thinkflow.cli import _select_thought_with_fzf
                with pytest.raises(SystemExit):  # typer.Abort() raises SystemExit
                    _select_thought_with_fzf()
    
    @patch('subprocess.run')
    @patch('os.getenv')
    @patch('tempfile.NamedTemporaryFile')
    @patch('builtins.open')
    @patch('os.unlink')
    @patch('src.thinkflow.cli._select_thought_with_fzf')
    @patch('src.thinkflow.cli.get_db_session')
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
                with patch('src.thinkflow.cli.thought_repo', self.repo):
                    result = self.runner.invoke(app, ["edit"])
        
        assert result.exit_code == 0
        assert "Thought updated successfully" in result.stdout
    
    @patch('src.thinkflow.cli._select_thought_with_fzf')
    @patch('src.thinkflow.cli.get_db_session')
    def test_delete_command_confirmed(self, mock_get_session, mock_select):
        """Test delete command with user confirmation"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        mock_select.return_value = "test-id-123"
        
        # Mock thought
        mock_thought = MagicMock(
            content="Test thought to delete",
            timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
            source="text"
        )
        
        with patch.object(self.repo, 'get_thought_by_id', return_value=mock_thought):
            with patch.object(self.repo, 'delete_thought', return_value=True):
                with patch('src.thinkflow.cli.thought_repo', self.repo):
                    with patch('typer.confirm', return_value=True):
                        result = self.runner.invoke(app, ["delete"])
        
        assert result.exit_code == 0
        assert "Thought deleted successfully" in result.stdout
    
    @patch('src.thinkflow.cli._select_thought_with_fzf')
    @patch('src.thinkflow.cli.get_db_session')
    def test_delete_command_cancelled(self, mock_get_session, mock_select):
        """Test delete command when user cancels"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        mock_select.return_value = "test-id-123"
        
        mock_thought = MagicMock(
            content="Test thought",
            timestamp=MagicMock(strftime=MagicMock(return_value="2024-01-01 10:30")),
            source="text"
        )
        
        with patch.object(self.repo, 'get_thought_by_id', return_value=mock_thought):
            with patch('src.thinkflow.cli.thought_repo', self.repo):
                with patch('typer.confirm', return_value=False):
                    result = self.runner.invoke(app, ["delete"])
        
        assert result.exit_code == 0
        assert "Deletion cancelled" in result.stdout


class TestCLIErrorHandling:
    """Test error handling in CLI commands"""
    
    def setup_method(self):
        """Set up test runner"""
        self.runner = CliRunner()
        self.repo = ThoughtRepository()
    
    @patch('src.thinkflow.cli.get_db_session')
    def test_list_command_database_error(self, mock_get_session):
        """Test list command when database error occurs"""
        # Mock database session to raise an exception
        mock_get_session.side_effect = Exception("Database connection failed")
        
        with patch('src.thinkflow.cli.thought_repo', self.repo):
            result = self.runner.invoke(app, ["list"])
        
        assert result.exit_code == 1  # Should exit with error
        assert "Failed to list thoughts" in result.stdout
    
    @patch('src.thinkflow.cli.get_db_session')
    def test_search_command_database_error(self, mock_get_session):
        """Test search command when database error occurs"""
        mock_get_session.side_effect = Exception("Database error")
        
        with patch('src.thinkflow.cli.thought_repo', self.repo):
            result = self.runner.invoke(app, ["search", "test"])
        
        assert result.exit_code == 1
        assert "Failed to search thoughts" in result.stdout
    
    @patch('subprocess.run')
    @patch('src.thinkflow.cli.get_db_session')
    def test_fzf_not_found_error(self, mock_get_session, mock_subprocess):
        """Test error when fzf command is not found"""
        mock_session = MagicMock()
        mock_get_session.return_value.__enter__.return_value = mock_session
        
        mock_thoughts = [MagicMock(id="test", timestamp=MagicMock(), source="text", content="Test")]
        mock_subprocess.side_effect = FileNotFoundError("fzf not found")
        
        with patch.object(self.repo, 'get_all_thoughts', return_value=mock_thoughts):
            with patch('src.thinkflow.cli.thought_repo', self.repo):
                from src.thinkflow.cli import _select_thought_with_fzf
                with pytest.raises(SystemExit):
                    _select_thought_with_fzf()


@pytest.mark.parametrize("command,args", [
    ("list", []),
    ("search", ["test"]),
])
def test_data_management_commands_exist(command, args):
    """Parametrized test to verify all data management commands exist and are callable"""
    runner = CliRunner()
    
    # Mock the database session to avoid actual database calls
    with patch('src.thinkflow.cli.get_db_session'):
        with patch('src.thinkflow.cli.thought_repo'):
            result = runner.invoke(app, [command] + args)
            
    # Commands should exist (not return "No such command" error)
    assert "No such command" not in result.stdout


def test_cli_help_includes_new_commands():
    """Test that CLI help includes the new data management commands"""
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])
    
    assert result.exit_code == 0
    assert "list" in result.stdout
    assert "search" in result.stdout
    assert "edit" in result.stdout
    assert "delete" in result.stdout