"""
Unit tests for text capture provider functionality.
"""

import pytest
from src.thinkflow.capture.text import TextCaptureProvider


class TestTextCaptureProvider:
    """Test cases for TextCaptureProvider"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.provider = TextCaptureProvider()
    
    def test_provider_initialization(self):
        """Test provider initialization"""
        assert self.provider.source_name == "text"
        assert self.provider.name == "text"
    
    def test_capture_simple_text(self):
        """Test capturing simple text content"""
        result = self.provider.capture(content="Hello world")
        
        assert result.success is True
        assert result.error is None
        assert result.thought.content == "Hello world"
        assert result.thought.source == "text"
        assert result.thought.device == "desktop"
        
        # Check metadata
        assert result.metadata["input_length"] == 11
        assert result.metadata["cleaned_length"] == 11
        assert result.metadata["capture_method"] == "direct_text"
    
    def test_capture_text_with_whitespace(self):
        """Test capturing text with leading/trailing whitespace"""
        result = self.provider.capture(content="  Hello world  \n\t")
        
        assert result.success is True
        assert result.thought.content == "Hello world"
        
        # Check metadata shows original vs cleaned length
        assert result.metadata["input_length"] == 17  # Including whitespace
        assert result.metadata["cleaned_length"] == 11  # After stripping
    
    def test_capture_empty_content(self):
        """Test capturing empty content"""
        result = self.provider.capture(content="")
        
        assert result.success is False
        assert result.error == "Content cannot be empty"
    
    def test_capture_whitespace_only(self):
        """Test capturing whitespace-only content"""
        result = self.provider.capture(content="   \n\t  ")
        
        assert result.success is False
        assert result.error == "Content cannot be empty"
    
    def test_capture_with_parent_id(self):
        """Test capturing with parent ID"""
        result = self.provider.capture(
            content="Child thought",
            parent_id="parent-123"
        )
        
        assert result.success is True
        assert result.thought.parent_id == "parent-123"
    
    def test_capture_with_device(self):
        """Test capturing with specific device"""
        result = self.provider.capture(
            content="Mobile thought",
            device="mobile"
        )
        
        assert result.success is True
        assert result.thought.device == "mobile"
    
    def test_capture_multiline_text(self):
        """Test capturing multiline text content"""
        content = """This is a
multiline thought
with several lines"""
        
        result = self.provider.capture(content=content)
        
        assert result.success is True
        assert result.thought.content == content
        assert "\n" in result.thought.content
    
    def test_capture_special_characters(self):
        """Test capturing text with special characters"""
        content = "Special chars: àáâãäåæçèéêë 中文 🎤 @#$%^&*()"
        
        result = self.provider.capture(content=content)
        
        assert result.success is True
        assert result.thought.content == content
    
    def test_capture_very_long_text(self):
        """Test capturing very long text"""
        content = "A" * 10000  # 10KB of text
        
        result = self.provider.capture(content=content)
        
        assert result.success is True
        assert result.thought.content == content
        assert result.metadata["cleaned_length"] == 10000


@pytest.mark.parametrize("content,expected_success,expected_content", [
    ("Normal text", True, "Normal text"),
    ("  Trimmed  ", True, "Trimmed"),
    ("", False, None),
    ("   ", False, None),
    ("\n\t\r", False, None),
    ("Single word", True, "Single word"),
    ("123 456", True, "123 456"),
])
def test_capture_various_inputs(content, expected_success, expected_content):
    """Parametrized test for various input scenarios"""
    provider = TextCaptureProvider()
    result = provider.capture(content=content)
    
    assert result.success == expected_success
    
    if expected_success:
        assert result.thought.content == expected_content
        assert result.error is None
    else:
        assert result.error == "Content cannot be empty"