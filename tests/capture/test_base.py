"""
Unit tests for base capture provider functionality.
"""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.thinkflow.capture.base import BaseCaptureProvider, CaptureResult
from src.thinkflow.storage.models import Thought


class MockCaptureProvider(BaseCaptureProvider):
    """Test implementation of BaseCaptureProvider for testing"""
    
    def capture(self, content: str = "test", should_fail: bool = False, **kwargs) -> CaptureResult:
        if should_fail:
            return self._create_error_result("Test error")
        
        thought = self._create_thought(content)
        return self._create_success_result(thought, {"test_meta": "value"})


class TestBaseCaptureProvider:
    """Test cases for BaseCaptureProvider base class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.provider = MockCaptureProvider("test_source")
    
    def test_provider_initialization(self):
        """Test provider initialization"""
        assert self.provider.source_name == "test_source"
        assert self.provider.name == "test_source"
        assert str(self.provider) == "MockCaptureProvider(source='test_source')"
    
    def test_create_thought(self):
        """Test thought creation helper"""
        thought = self.provider._create_thought("test content")
        
        assert isinstance(thought, Thought)
        assert thought.content == "test content"
        assert thought.source == "test_source"
        assert thought.device == "desktop"
        assert thought.parent_id is None
        assert isinstance(thought.timestamp, datetime)
    
    def test_create_thought_with_parent(self):
        """Test thought creation with parent ID"""
        thought = self.provider._create_thought(
            "child content", 
            parent_id="parent-123",
            device="mobile"
        )
        
        assert thought.content == "child content"
        assert thought.parent_id == "parent-123"
        assert thought.device == "mobile"
    
    def test_create_success_result(self):
        """Test successful result creation"""
        thought = self.provider._create_thought("test")
        metadata = {"key": "value"}
        
        result = self.provider._create_success_result(thought, metadata)
        
        assert isinstance(result, CaptureResult)
        assert result.success is True
        assert result.error is None
        assert result.thought == thought
        assert result.metadata == metadata
    
    def test_create_success_result_without_metadata(self):
        """Test successful result creation without metadata"""
        thought = self.provider._create_thought("test")
        
        result = self.provider._create_success_result(thought)
        
        assert result.success is True
        assert result.metadata == {}
    
    def test_create_error_result(self):
        """Test error result creation"""
        error_msg = "Something went wrong"
        metadata = {"error_code": 500}
        
        result = self.provider._create_error_result(error_msg, metadata)
        
        assert isinstance(result, CaptureResult)
        assert result.success is False
        assert result.error == error_msg
        assert result.metadata == metadata
        assert result.thought.content == ""  # Empty thought for errors
    
    def test_capture_success(self):
        """Test successful capture implementation"""
        result = self.provider.capture(content="hello world")
        
        assert result.success is True
        assert result.error is None
        assert result.thought.content == "hello world"
        assert result.metadata["test_meta"] == "value"
    
    def test_capture_failure(self):
        """Test failed capture implementation"""
        result = self.provider.capture(should_fail=True)
        
        assert result.success is False
        assert result.error == "Test error"


class TestCaptureResult:
    """Test cases for CaptureResult dataclass"""
    
    def test_capture_result_creation(self):
        """Test CaptureResult creation"""
        thought = Thought(content="test", source="test")
        metadata = {"duration": 1.5}
        
        result = CaptureResult(
            thought=thought,
            metadata=metadata,
            success=True
        )
        
        assert result.thought == thought
        assert result.metadata == metadata
        assert result.success is True
        assert result.error is None
    
    def test_capture_result_with_error(self):
        """Test CaptureResult with error"""
        thought = Thought(content="", source="test")
        
        result = CaptureResult(
            thought=thought,
            metadata={},
            success=False,
            error="Failed to capture"
        )
        
        assert result.success is False
        assert result.error == "Failed to capture"


class TestAbstractMethods:
    """Test that abstract methods are properly enforced"""
    
    def test_abstract_capture_method(self):
        """Test that BaseCaptureProvider cannot be instantiated directly"""
        with pytest.raises(TypeError):
            BaseCaptureProvider("test")
    
    def test_concrete_implementation_required(self):
        """Test that concrete implementations must implement capture"""
        
        class IncompleteProvider(BaseCaptureProvider):
            pass  # Missing capture method
        
        with pytest.raises(TypeError):
            IncompleteProvider("test")