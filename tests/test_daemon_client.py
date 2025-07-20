"""
Tests for the daemon client integration.

This module tests the daemon client functionality including status checking,
auto-start, and fallback logic.
"""

import pytest
import asyncio
import tempfile
import subprocess
import os
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from src.thinkflow.daemon_client import (
    DaemonClient,
    get_daemon_client,
    try_daemon_transcribe,
    try_daemon_ai_enhance
)


class TestDaemonClient:
    """Test DaemonClient functionality."""
    
    def test_daemon_client_initialization(self):
        """Test daemon client initialization."""
        client = DaemonClient("http://127.0.0.1:8000")
        assert client.daemon_url == "http://127.0.0.1:8000"
        assert client.timeout == 30.0
        assert client.startup_timeout == 60.0
        assert client.daemon_process is None
    
    @pytest.mark.asyncio
    async def test_check_daemon_status_healthy(self):
        """Test daemon status check when daemon is healthy."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        # Mock successful response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "healthy", "daemon_started": True}
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            
            is_running, status = await client.check_daemon_status()
            assert is_running is True
            assert status == {"status": "healthy", "daemon_started": True}
    
    @pytest.mark.asyncio
    async def test_check_daemon_status_unhealthy(self):
        """Test daemon status check when daemon is unhealthy."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        # Mock failed response
        mock_response = MagicMock()
        mock_response.status_code = 500
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_response)
            
            is_running, status = await client.check_daemon_status()
            assert is_running is False
            assert status is None
    
    @pytest.mark.asyncio
    async def test_check_daemon_status_connection_error(self):
        """Test daemon status check when connection fails."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(side_effect=httpx.RequestError("Connection failed"))
            
            is_running, status = await client.check_daemon_status()
            assert is_running is False
            assert status is None
    
    @pytest.mark.asyncio
    async def test_transcribe_audio_success(self):
        """Test successful audio transcription."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        # Mock successful response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "text": "Hello world",
            "language": "en",
            "confidence": 0.95,
            "processing_time": 1.5
        }
        
        # Create a temporary audio file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(b'fake audio data')
            temp_audio_path = temp_file.name
        
        try:
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
                
                result = await client.transcribe_audio(temp_audio_path, "en")
                assert result["text"] == "Hello world"
                assert result["language"] == "en"
                assert result["confidence"] == 0.95
                assert result["processing_time"] == 1.5
                
        finally:
            os.unlink(temp_audio_path)
    
    @pytest.mark.asyncio
    async def test_transcribe_audio_failure(self):
        """Test audio transcription failure."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        # Mock failed response
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal server error"
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(b'fake audio data')
            temp_audio_path = temp_file.name
        
        try:
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
                
                result = await client.transcribe_audio(temp_audio_path, "en")
                assert result is None
                
        finally:
            os.unlink(temp_audio_path)
    
    @pytest.mark.asyncio
    async def test_enhance_with_ai_success(self):
        """Test successful AI enhancement."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        # Mock successful response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "original_text": "Hello world",
            "enhanced_text": "Hello, world! This is a greeting.",
            "preset": "enhance",
            "provider": "gemini",
            "processing_time": 0.5
        }
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await client.enhance_with_ai("Hello world", "enhance", "gemini")
            assert result["original_text"] == "Hello world"
            assert result["enhanced_text"] == "Hello, world! This is a greeting."
            assert result["preset"] == "enhance"
            assert result["provider"] == "gemini"
    
    @pytest.mark.asyncio
    async def test_enhance_with_ai_failure(self):
        """Test AI enhancement failure."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        # Mock failed response
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal server error"
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await client.enhance_with_ai("Hello world", "enhance", "gemini")
            assert result is None


class TestDaemonClientIntegration:
    """Test daemon client integration functions."""
    
    def test_get_daemon_client(self):
        """Test getting daemon client singleton."""
        client1 = get_daemon_client()
        client2 = get_daemon_client()
        
        # Should be the same instance
        assert client1 is client2
        assert isinstance(client1, DaemonClient)
    
    @pytest.mark.asyncio
    async def test_try_daemon_transcribe_success(self):
        """Test successful daemon transcription attempt."""
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(b'fake audio data')
            temp_audio_path = temp_file.name
        
        try:
            with patch('src.thinkflow.daemon_client.get_daemon_client') as mock_get_client:
                mock_client = MagicMock()
                mock_client.check_daemon_status = AsyncMock(return_value=(True, {"status": "healthy"}))
                mock_client.transcribe_audio = AsyncMock(return_value={
                    "text": "Hello world",
                    "language": "en",
                    "confidence": 0.95
                })
                mock_get_client.return_value = mock_client
                
                success, result = await try_daemon_transcribe(temp_audio_path, "en")
                assert success is True
                assert result["text"] == "Hello world"
                assert result["language"] == "en"
                
        finally:
            os.unlink(temp_audio_path)
    
    @pytest.mark.asyncio
    async def test_try_daemon_transcribe_daemon_down(self):
        """Test daemon transcription when daemon is down."""
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(b'fake audio data')
            temp_audio_path = temp_file.name
        
        try:
            with patch('src.thinkflow.daemon_client.get_daemon_client') as mock_get_client:
                mock_client = MagicMock()
                mock_client.check_daemon_status = AsyncMock(return_value=(False, None))
                mock_client.start_daemon = AsyncMock(return_value=False)
                mock_get_client.return_value = mock_client
                
                success, result = await try_daemon_transcribe(temp_audio_path, "en")
                assert success is False
                assert result is None
                
        finally:
            os.unlink(temp_audio_path)
    
    @pytest.mark.asyncio
    async def test_try_daemon_transcribe_auto_start(self):
        """Test daemon transcription with auto-start."""
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(b'fake audio data')
            temp_audio_path = temp_file.name
        
        try:
            with patch('src.thinkflow.daemon_client.get_daemon_client') as mock_get_client:
                mock_client = MagicMock()
                # First call: daemon down, second call: daemon up
                mock_client.check_daemon_status = AsyncMock(return_value=(False, None))
                mock_client.start_daemon = AsyncMock(return_value=True)
                mock_client.transcribe_audio = AsyncMock(return_value={
                    "text": "Hello world",
                    "language": "en",
                    "confidence": 0.95
                })
                mock_get_client.return_value = mock_client
                
                success, result = await try_daemon_transcribe(temp_audio_path, "en")
                assert success is True
                assert result["text"] == "Hello world"
                
                # Verify start_daemon was called
                mock_client.start_daemon.assert_called_once()
                
        finally:
            os.unlink(temp_audio_path)
    
    @pytest.mark.asyncio
    async def test_try_daemon_ai_enhance_success(self):
        """Test successful daemon AI enhancement attempt."""
        with patch('src.thinkflow.daemon_client.get_daemon_client') as mock_get_client:
            mock_client = MagicMock()
            mock_client.check_daemon_status = AsyncMock(return_value=(True, {"status": "healthy"}))
            mock_client.enhance_with_ai = AsyncMock(return_value={
                "original_text": "Hello world",
                "enhanced_text": "Hello, world! This is a greeting.",
                "preset": "enhance",
                "provider": "gemini"
            })
            mock_get_client.return_value = mock_client
            
            success, result = await try_daemon_ai_enhance("Hello world", "enhance", "gemini")
            assert success is True
            assert result["original_text"] == "Hello world"
            assert result["enhanced_text"] == "Hello, world! This is a greeting."
    
    @pytest.mark.asyncio
    async def test_try_daemon_ai_enhance_daemon_down(self):
        """Test daemon AI enhancement when daemon is down."""
        with patch('src.thinkflow.daemon_client.get_daemon_client') as mock_get_client:
            mock_client = MagicMock()
            mock_client.check_daemon_status = AsyncMock(return_value=(False, None))
            mock_client.start_daemon = AsyncMock(return_value=False)
            mock_get_client.return_value = mock_client
            
            success, result = await try_daemon_ai_enhance("Hello world", "enhance", "gemini")
            assert success is False
            assert result is None


class TestDaemonStartup:
    """Test daemon startup functionality."""
    
    @pytest.mark.asyncio
    async def test_start_daemon_already_running(self):
        """Test starting daemon when already running."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        with patch.object(client, 'check_daemon_status') as mock_check:
            mock_check.return_value = (True, {"status": "healthy"})
            
            result = await client.start_daemon()
            assert result is True
            mock_check.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_start_daemon_success(self):
        """Test successful daemon startup."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        with patch('subprocess.Popen') as mock_popen, \
             patch.object(client, 'check_daemon_status') as mock_check, \
             patch('time.time') as mock_time:
            
            # Mock process
            mock_process = MagicMock()
            mock_popen.return_value = mock_process
            
            # Mock status check: first False, then True  
            mock_check.side_effect = [(False, None), (True, {"status": "healthy"})]
            
            # Mock time progression - need more calls since time.time() is called multiple times
            mock_time.side_effect = [0, 0.5, 1.5, 2.0]  # start_time, first loop check, after sleep, second loop check
            
            result = await client.start_daemon()
            assert result is True
            assert client.daemon_process == mock_process
            
            # Verify subprocess was started
            mock_popen.assert_called_once()
            # Sleep may or may not be called depending on how quickly the daemon becomes available
            # The important thing is that the daemon started successfully
    
    @pytest.mark.asyncio
    async def test_start_daemon_timeout(self):
        """Test daemon startup timeout."""
        client = DaemonClient("http://127.0.0.1:8000")
        client.startup_timeout = 2.0  # Short timeout for testing
        
        with patch('subprocess.Popen') as mock_popen, \
             patch.object(client, 'check_daemon_status') as mock_check, \
             patch('time.time') as mock_time, \
             patch('asyncio.sleep') as mock_sleep:
            
            # Mock process
            mock_process = MagicMock()
            mock_popen.return_value = mock_process
            
            # Mock status check: always False (daemon never starts)
            mock_check.return_value = (False, None)
            
            # Mock time progression to exceed timeout
            mock_time.side_effect = [0, 3.0]  # 3 seconds elapsed > 2 second timeout
            
            result = await client.start_daemon()
            assert result is False
            
            # Verify process was terminated
            mock_process.terminate.assert_called_once()
            mock_process.wait.assert_called_once_with(timeout=5.0)
    
    def test_stop_daemon(self):
        """Test stopping daemon process."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        # Mock process
        mock_process = MagicMock()
        client.daemon_process = mock_process
        
        client.stop_daemon()
        
        # Verify process was terminated and waited for
        mock_process.terminate.assert_called_once()
        mock_process.wait.assert_called_once_with(timeout=10.0)
        assert client.daemon_process is None
    
    def test_stop_daemon_timeout(self):
        """Test stopping daemon process with timeout."""
        client = DaemonClient("http://127.0.0.1:8000")
        
        # Mock process that times out on wait
        mock_process = MagicMock()
        # First call to wait() (with timeout) raises TimeoutExpired, second call (without timeout) succeeds
        mock_process.wait.side_effect = [subprocess.TimeoutExpired("cmd", 10.0), None]
        client.daemon_process = mock_process
        
        client.stop_daemon()
        
        # Verify process was terminated, waited for, then killed
        mock_process.terminate.assert_called_once()
        mock_process.kill.assert_called_once()
        assert mock_process.wait.call_count == 2  # Called twice - once with timeout, once without
        assert client.daemon_process is None