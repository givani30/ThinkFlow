"""Tests for BaseExporter abstract class."""

import pytest
from datetime import datetime
from unittest.mock import Mock

from thinkflow.export.base import BaseExporter
from thinkflow.storage.models import Thought


class ConcreteExporter(BaseExporter):
    """Concrete implementation for testing BaseExporter."""
    
    def export(self, format: str, **kwargs) -> str:
        return f"Exported in {format} format"


class TestBaseExporter:
    """Test cases for BaseExporter functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_repository = Mock()
        self.exporter = ConcreteExporter(self.mock_repository)
    
    def test_initialization(self):
        """Test BaseExporter initialization."""
        assert self.exporter.repository is self.mock_repository
    
    def test_format_timestamp_iso(self):
        """Test ISO timestamp formatting."""
        dt = datetime(2024, 1, 15, 14, 30, 45)
        result = self.exporter._format_timestamp(dt, "iso")
        assert result == "2024-01-15T14:30:45"
    
    def test_format_timestamp_date(self):
        """Test date formatting."""
        dt = datetime(2024, 1, 15, 14, 30, 45)
        result = self.exporter._format_timestamp(dt, "date")
        assert result == "2024-01-15"
    
    def test_format_timestamp_datetime(self):
        """Test datetime formatting."""
        dt = datetime(2024, 1, 15, 14, 30, 45)
        result = self.exporter._format_timestamp(dt, "datetime")
        assert result == "2024-01-15 14:30:45"
    
    def test_format_timestamp_time(self):
        """Test time formatting."""
        dt = datetime(2024, 1, 15, 14, 30, 45)
        result = self.exporter._format_timestamp(dt, "time")
        assert result == "14:30:45"
    
    def test_format_timestamp_default(self):
        """Test default timestamp formatting."""
        dt = datetime(2024, 1, 15, 14, 30, 45)
        result = self.exporter._format_timestamp(dt, "unknown")
        assert result == "2024-01-15T14:30:45"
    
    def test_escape_markdown(self):
        """Test markdown escaping."""
        text = "This has *bold*, `code`, [links](url), and #headers"
        result = self.exporter._escape_markdown(text)
        expected = "This has \\*bold\\*, \\`code\\`, \\[links\\]\\(url\\), and \\#headers"
        assert result == expected
    
    def test_escape_markdown_backslashes(self):
        """Test escaping backslashes."""
        text = "This has \\ backslashes"
        result = self.exporter._escape_markdown(text)
        assert result == "This has \\\\ backslashes"
    
    def test_group_thoughts_by_date(self, sample_thoughts):
        """Test grouping thoughts by date."""
        result = self.exporter._group_thoughts_by_date(sample_thoughts)
        
        assert "2024-01-14" in result  # Yesterday's thought
        assert "2024-01-15" in result  # Today's thoughts
        assert "2024-01-17" in result  # Future thought
        
        assert len(result["2024-01-15"]) == 3  # Three thoughts on main day
        assert len(result["2024-01-14"]) == 1  # One thought yesterday
        assert len(result["2024-01-17"]) == 1  # One thought in future
    
    def test_group_thoughts_by_source(self, sample_thoughts):
        """Test grouping thoughts by source."""
        result = self.exporter._group_thoughts_by_source(sample_thoughts)
        
        assert "text" in result
        assert "voice" in result
        
        text_thoughts = result["text"]
        voice_thoughts = result["voice"]
        
        assert len(text_thoughts) == 3  # Three text thoughts
        assert len(voice_thoughts) == 2  # Two voice thoughts
        
        # Check that all text thoughts have source="text"
        for thought in text_thoughts:
            assert thought.source == "text"
        
        # Check that all voice thoughts have source="voice"
        for thought in voice_thoughts:
            assert thought.source == "voice"
    
    def test_generate_yaml_frontmatter(self):
        """Test YAML frontmatter generation."""
        metadata = {
            "title": "Test Title",
            "date": "2024-01-15",
            "tags": ["test", "export"],
            "count": 42,
            "null_value": None
        }
        
        result = self.exporter._generate_yaml_frontmatter(metadata)
        
        assert result.startswith("---\n")
        assert result.endswith("---\n")
        assert "title: Test Title" in result
        assert "date: '2024-01-15'" in result or "date: 2024-01-15" in result
        assert "count: 42" in result
        assert "null_value" not in result  # None values should be filtered out
    
    def test_safe_filename(self):
        """Test filename sanitization."""
        # Test problematic characters
        unsafe_name = "My File/Name: With|Problematic*Characters?.txt"
        result = self.exporter._safe_filename(unsafe_name)
        
        # Should only contain safe characters
        safe_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
        for char in result:
            assert char in safe_chars
        
        # Should not have consecutive underscores
        assert "__" not in result
        
        # Should not start or end with underscores
        assert not result.startswith("_")
        assert not result.endswith("_")
    
    def test_safe_filename_edge_cases(self):
        """Test filename sanitization edge cases."""
        # All problematic characters
        result = self.exporter._safe_filename("///***|||")
        assert result == "untitled"  # Should produce default name
        
        # Already safe filename
        safe_name = "already-safe_filename.txt"
        result = self.exporter._safe_filename(safe_name)
        assert result == safe_name
        
        # Empty string
        result = self.exporter._safe_filename("")
        assert result == "untitled"
    
    def test_concrete_export_method(self):
        """Test that concrete implementation works."""
        result = self.exporter.export("test_format")
        assert result == "Exported in test_format format"
    
    def test_abstract_base_cannot_be_instantiated(self):
        """Test that BaseExporter cannot be instantiated directly."""
        with pytest.raises(TypeError):
            BaseExporter(Mock())