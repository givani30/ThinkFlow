"""
Tests for daemon management CLI commands.

This module tests the daemon lifecycle management commands including start, stop,
restart, and status operations.
"""

import os
import time
import tempfile
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock, MagicMock

import pytest
import httpx
from typer.testing import CliRunner

from thinkflow.cli.daemon_commands import (
    app,
    get_pid_file_pid,
    write_pid_file,
    remove_pid_file,
    is_process_running,
    check_daemon_health,
    stop_daemon_via_api,
    PID_FILE
)


@pytest.fixture
def cli_runner():
    """Provide a CLI runner for testing"""
    return CliRunner()


@pytest.fixture
def temp_pid_file(tmp_path):
    """Create a temporary PID file for testing"""
    original_pid_file = PID_FILE
    
    # Monkey patch the PID_FILE location to use temp directory
    import thinkflow.cli.daemon_commands as daemon_commands
    daemon_commands.PID_FILE = tmp_path / "test.daemon.pid"
    
    yield daemon_commands.PID_FILE
    
    # Restore original PID_FILE
    daemon_commands.PID_FILE = original_pid_file


class TestPIDFileManagement:
    """Test PID file operations"""
    
    def test_get_pid_file_pid_no_file(self, temp_pid_file):
        """Test getting PID when no file exists"""
        assert get_pid_file_pid() is None
    
    def test_get_pid_file_pid_valid(self, temp_pid_file):
        """Test getting PID from valid file"""
        test_pid = 12345
        write_pid_file(test_pid)
        assert get_pid_file_pid() == test_pid
    
    def test_get_pid_file_pid_invalid_content(self, temp_pid_file):
        """Test getting PID from file with invalid content"""
        with open(temp_pid_file, 'w') as f:
            f.write("not_a_number")
        assert get_pid_file_pid() is None
    
    def test_write_pid_file(self, temp_pid_file):
        """Test writing PID to file"""
        test_pid = 54321
        write_pid_file(test_pid)
        
        assert temp_pid_file.exists()
        with open(temp_pid_file, 'r') as f:
            assert f.read().strip() == str(test_pid)
    
    def test_remove_pid_file(self, temp_pid_file):
        """Test removing PID file"""
        write_pid_file(12345)
        assert temp_pid_file.exists()
        
        remove_pid_file()
        assert not temp_pid_file.exists()
    
    def test_remove_pid_file_nonexistent(self, temp_pid_file):
        """Test removing non-existent PID file doesn't error"""
        remove_pid_file()  # Should not raise an exception


class TestProcessManagement:
    """Test process management utilities"""
    
    def test_is_process_running_current_process(self):
        """Test checking if current process is running"""
        current_pid = os.getpid()
        assert is_process_running(current_pid) is True
    
    def test_is_process_running_nonexistent(self):
        """Test checking non-existent process"""
        # Use a very high PID that's unlikely to exist
        fake_pid = 99999999
        assert is_process_running(fake_pid) is False


class TestDaemonHealthCheck:
    """Test daemon health checking functionality"""
    
    @pytest.mark.asyncio
    async def test_check_daemon_health_success(self):
        """Test successful health check"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "healthy", "daemon_started": True}
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            
            is_healthy, data = await check_daemon_health()
            
            assert is_healthy is True
            assert data == {"status": "healthy", "daemon_started": True}
    
    @pytest.mark.asyncio
    async def test_check_daemon_health_timeout(self):
        """Test health check timeout"""
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.TimeoutException("Timeout")
            )
            
            is_healthy, data = await check_daemon_health()
            
            assert is_healthy is False
            assert data is None
    
    @pytest.mark.asyncio
    async def test_check_daemon_health_connection_error(self):
        """Test health check connection error"""
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.ConnectError("Connection failed")
            )
            
            is_healthy, data = await check_daemon_health()
            
            assert is_healthy is False
            assert data is None


class TestDaemonAPIShutdown:
    """Test daemon API shutdown functionality"""
    
    @pytest.mark.asyncio
    async def test_stop_daemon_via_api_success(self):
        """Test successful API shutdown"""
        mock_response = Mock()
        mock_response.status_code = 200
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await stop_daemon_via_api()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_stop_daemon_via_api_failure(self):
        """Test failed API shutdown"""
        mock_response = Mock()
        mock_response.status_code = 500
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await stop_daemon_via_api()
            assert result is False
    
    @pytest.mark.asyncio
    async def test_stop_daemon_via_api_timeout(self):
        """Test API shutdown timeout"""
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                side_effect=httpx.TimeoutException("Timeout")
            )
            
            result = await stop_daemon_via_api()
            assert result is False


class TestDaemonStatusCommand:
    """Test daemon status command"""
    
    def test_daemon_status_not_running(self, cli_runner, temp_pid_file):
        """Test status when daemon is not running"""
        with patch('thinkflow.cli.daemon_commands.check_daemon_health', new_callable=AsyncMock) as mock_health:
            mock_health.return_value = (False, None)
            
            result = cli_runner.invoke(app, ["status"])
            
            assert result.exit_code == 0
            assert "Not running" in result.stdout
            assert "To start the daemon" in result.stdout
    
    def test_daemon_status_running_healthy(self, cli_runner, temp_pid_file):
        """Test status when daemon is running and healthy"""
        # Create fake PID file
        write_pid_file(os.getpid())  # Use current process PID
        
        health_data = {
            "status": "healthy",
            "daemon_started": True,
            "model_loaded": False,
            "model_info": {"model_type": "large-v3-turbo", "device": "cuda"}
        }
        
        with patch('thinkflow.cli.daemon_commands.check_daemon_health', new_callable=AsyncMock) as mock_health:
            mock_health.return_value = (True, health_data)
            
            with patch('httpx.AsyncClient') as mock_client:
                # Mock the detailed status and metrics calls
                mock_status_response = Mock()
                mock_status_response.json.return_value = {"uptime_seconds": 3600}
                mock_metrics_response = Mock()
                mock_metrics_response.json.return_value = {
                    "requests_total": 10,
                    "transcription_requests": 5,
                    "average_processing_time": 1.5
                }
                
                async def mock_get(url):
                    if "status" in url:
                        return mock_status_response
                    elif "metrics" in url:
                        return mock_metrics_response
                
                mock_client.return_value.__aenter__.return_value.get = mock_get
                
                result = cli_runner.invoke(app, ["status"])
                
                assert result.exit_code == 0
                assert "Running and healthy" in result.stdout
                assert "large-v3-turbo" in result.stdout
                assert "cuda" in result.stdout


class TestDaemonStartCommand:
    """Test daemon start command"""
    
    def test_daemon_start_already_running(self, cli_runner, temp_pid_file):
        """Test starting daemon when already running"""
        write_pid_file(os.getpid())  # Use current process PID
        
        with patch('thinkflow.cli.daemon_commands.check_daemon_health', new_callable=AsyncMock) as mock_health:
            mock_health.return_value = (True, {"status": "healthy"})
            
            result = cli_runner.invoke(app, ["start"])
            
            assert result.exit_code == 0
            assert "already running and healthy" in result.stdout
    
    def test_daemon_start_background_success(self, cli_runner, temp_pid_file):
        """Test successful background daemon start"""
        with patch('subprocess.Popen') as mock_popen:
            mock_process = Mock()
            mock_process.pid = 12345
            mock_process.poll.return_value = None  # Process is still running
            mock_popen.return_value = mock_process
            
            with patch('thinkflow.cli.daemon_commands.check_daemon_health', new_callable=AsyncMock) as mock_health:
                # First call returns False (not ready), second returns True (ready)
                mock_health.side_effect = [(False, None), (True, {"status": "healthy"})]
                
                with patch('time.sleep'):  # Speed up the test
                    result = cli_runner.invoke(app, ["start"])
                
                assert result.exit_code == 0
                assert "Daemon started successfully" in result.stdout
                assert str(mock_process.pid) in result.stdout
    
    def test_daemon_start_process_failed(self, cli_runner, temp_pid_file):
        """Test daemon start when process fails to start"""
        with patch('subprocess.Popen') as mock_popen:
            mock_process = Mock()
            mock_process.pid = 12345
            mock_process.poll.return_value = 1  # Process exited with error
            mock_process.returncode = 1
            mock_popen.return_value = mock_process
            
            result = cli_runner.invoke(app, ["start"])
            
            assert result.exit_code == 1
            assert "failed to start" in result.stdout


class TestDaemonStopCommand:
    """Test daemon stop command"""
    
    def test_daemon_stop_no_pid_file(self, cli_runner, temp_pid_file):
        """Test stopping daemon when no PID file exists"""
        result = cli_runner.invoke(app, ["stop"])
        
        assert result.exit_code == 0
        assert "No daemon PID file found" in result.stdout
    
    def test_daemon_stop_process_not_running(self, cli_runner, temp_pid_file):
        """Test stopping daemon when process is not running"""
        write_pid_file(99999999)  # Non-existent PID
        
        result = cli_runner.invoke(app, ["stop"])
        
        assert result.exit_code == 0
        assert "is not running" in result.stdout
        assert "Removing stale PID file" in result.stdout
    
    def test_daemon_stop_graceful_success(self, cli_runner, temp_pid_file):
        """Test successful graceful daemon stop"""
        write_pid_file(os.getpid())  # Use current process PID
        
        with patch('thinkflow.cli.daemon_commands.check_daemon_health', new_callable=AsyncMock) as mock_health:
            mock_health.return_value = (True, {"status": "healthy"})
            
            with patch('thinkflow.cli.daemon_commands.stop_daemon_via_api', new_callable=AsyncMock) as mock_stop:
                mock_stop.return_value = True
                
                with patch('thinkflow.cli.daemon_commands.is_process_running') as mock_running:
                    # First call returns True (running), second returns False (stopped)
                    mock_running.side_effect = [True, False]
                    
                    with patch('time.sleep'):  # Speed up the test
                        result = cli_runner.invoke(app, ["stop"])
                
                assert result.exit_code == 0
                assert "stopped gracefully" in result.stdout


class TestDaemonRestartCommand:
    """Test daemon restart command"""
    
    def test_daemon_restart_when_not_running(self, cli_runner, temp_pid_file):
        """Test restarting daemon when not currently running"""
        with patch('subprocess.Popen') as mock_popen:
            mock_process = Mock()
            mock_process.pid = 12345
            mock_process.poll.return_value = None
            mock_popen.return_value = mock_process
            
            with patch('thinkflow.cli.daemon_commands.check_daemon_health', new_callable=AsyncMock) as mock_health:
                mock_health.side_effect = [(False, None), (True, {"status": "healthy"})]
                
                with patch('time.sleep'):  # Speed up the test
                    result = cli_runner.invoke(app, ["restart"])
                
                assert result.exit_code == 0
                assert "Restarting ThinkFlow daemon" in result.stdout
                assert "Daemon started successfully" in result.stdout


class TestCommandIntegration:
    """Integration tests for command workflows"""
    
    def test_start_stop_workflow(self, cli_runner, temp_pid_file):
        """Test complete start -> stop workflow"""
        # Mock successful start
        with patch('subprocess.Popen') as mock_popen:
            mock_process = Mock()
            mock_process.pid = 12345
            mock_process.poll.return_value = None
            mock_popen.return_value = mock_process
            
            with patch('thinkflow.cli.daemon_commands.check_daemon_health', new_callable=AsyncMock) as mock_health:
                mock_health.return_value = (True, {"status": "healthy"})
                
                with patch('time.sleep'):
                    # Start daemon
                    start_result = cli_runner.invoke(app, ["start"])
                    assert start_result.exit_code == 0
                    assert "Daemon started successfully" in start_result.stdout
                    
                    # Verify PID file was created
                    assert get_pid_file_pid() == 12345
                    
                    # Mock successful stop
                    with patch('thinkflow.cli.daemon_commands.stop_daemon_via_api', new_callable=AsyncMock) as mock_stop:
                        mock_stop.return_value = True
                        
                        with patch('thinkflow.cli.daemon_commands.is_process_running') as mock_running:
                            mock_running.side_effect = [True, False]  # Running then stopped
                            
                            # Stop daemon
                            stop_result = cli_runner.invoke(app, ["stop"])
                            assert stop_result.exit_code == 0
                            assert "stopped gracefully" in stop_result.stdout
    
    def test_force_options(self, cli_runner, temp_pid_file):
        """Test force options for start and stop commands"""
        # Test force start
        write_pid_file(os.getpid())
        
        with patch('subprocess.Popen') as mock_popen:
            mock_process = Mock()
            mock_process.pid = 54321
            mock_process.poll.return_value = None
            mock_popen.return_value = mock_process
            
            with patch('thinkflow.cli.daemon_commands.check_daemon_health', new_callable=AsyncMock) as mock_health:
                mock_health.return_value = (True, {"status": "healthy"})
                
                with patch('time.sleep'):
                    result = cli_runner.invoke(app, ["start", "--force"])
                    assert result.exit_code == 0
                    assert "Daemon started successfully" in result.stdout


if __name__ == "__main__":
    pytest.main([__file__])