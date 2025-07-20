"""Tests for ObsidianExporter class."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, mock_open
from pathlib import Path

from thinkflow.export.obsidian import ObsidianExporter
from thinkflow.storage.models import Thought


class TestObsidianExporter:
    """Test cases for ObsidianExporter functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_repository = Mock()
        self.exporter = ObsidianExporter(self.mock_repository)
        self.mock_session = Mock()
    
    def test_initialization(self):
        """Test ObsidianExporter initialization."""
        assert self.exporter.repository is self.mock_repository
    
    def test_export_invalid_format(self):
        """Test export with invalid format raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            self.exporter.export(self.mock_session, "invalid_format")
        
        assert "Unsupported export format: invalid_format" in str(exc_info.value)
    
    def test_export_daily_batch_no_thoughts(self):
        """Test daily batch export with no thoughts."""
        self.mock_repository.get_thoughts_last_n_days.return_value = []
        
        result = self.exporter.export(self.mock_session, "daily_batch", days=7)
        
        assert result == "No thoughts found for the specified date range."
        self.mock_repository.get_thoughts_last_n_days.assert_called_once_with(self.mock_session, 7)
    
    def test_export_daily_batch_single_content(self, sample_thoughts):
        """Test daily batch export returning single content."""
        # Filter to recent thoughts only
        recent_thoughts = [t for t in sample_thoughts if t.timestamp >= datetime(2024, 1, 15)]
        self.mock_repository.get_thoughts_last_n_days.return_value = recent_thoughts
        
        result = self.exporter.export(self.mock_session, "daily_batch", days=7)
        
        # Should contain frontmatter
        assert result.startswith("---\n")
        # The export returns the latest date's content, which is 2024-01-17
        assert "date: '2024-01-17'" in result or "date: 2024-01-17" in result
        assert "thought_count: 1" in result
        
        # Should contain title
        assert "# 🧠 ThinkFlow Daily Capture - 2024-01-17" in result
        
        # Should contain summary
        assert "## Summary" in result
        assert "**Total thoughts**: 1" in result
        
        # Should contain source sections
        assert "## Text Thoughts" in result
        
        # Should contain specific thought content
        assert "Final thought of the week" in result
    
    @patch("builtins.open", new_callable=mock_open)
    @patch("pathlib.Path.mkdir")
    def test_export_daily_batch_multiple_files(self, mock_mkdir, mock_file, sample_thoughts):
        """Test daily batch export with multiple files."""
        self.mock_repository.get_thoughts_last_n_days.return_value = sample_thoughts
        
        result = self.exporter.export(self.mock_session, "daily_batch", days=7, output_dir="/test/dir")
        
        # Should create output directory
        mock_mkdir.assert_called_once_with(parents=True, exist_ok=True)
        
        # Should write multiple files
        assert mock_file.call_count >= 1  # At least one file should be written
        
        # Should return summary of written files
        assert "Exported" in result
        assert "daily files:" in result
        assert "ThinkFlow-" in result
    
    def test_generate_daily_markdown(self, sample_thoughts):
        """Test daily markdown generation."""
        # Use thoughts from 2024-01-15
        daily_thoughts = [t for t in sample_thoughts if t.timestamp.date() == datetime(2024, 1, 15).date()]
        
        result = self.exporter._generate_daily_markdown("2024-01-15", daily_thoughts)
        
        # Check frontmatter
        assert result.startswith("---\n")
        assert "date: '2024-01-15'" in result or "date: 2024-01-15" in result
        assert "thought_count: 3" in result
        
        # Check title
        assert "# 🧠 ThinkFlow Daily Capture - 2024-01-15" in result
        
        # Check summary section
        assert "## Summary" in result
        assert "**Total thoughts**: 3" in result
        assert "**Sources**: " in result
        
        # Check source sections
        assert "## Text Thoughts" in result
        assert "## Voice Thoughts" in result
        
        # Check individual thoughts are included
        for thought in daily_thoughts:
            assert thought.content in result
    
    def test_format_thought_for_daily(self, sample_thoughts):
        """Test formatting individual thought for daily export."""
        thought = sample_thoughts[1]  # Voice thought with metadata
        
        result = self.exporter._format_thought_for_daily(thought)
        
        # Should contain time as header (with emoji)
        assert "### ☀️ 12:00:00" in result
        
        # Should contain content
        assert thought.content in result
        
        # Should contain metadata
        assert "Language: en" in result
        assert "Confidence: 0.880" in result
        assert "Device: mobile" in result
    
    def test_format_thought_for_daily_minimal_metadata(self, sample_thoughts):
        """Test formatting thought with minimal metadata."""
        thought = sample_thoughts[2]  # Thought with minimal metadata
        
        result = self.exporter._format_thought_for_daily(thought)
        
        # Should contain time and content
        assert "###" in result
        assert thought.content in result
        
        # Should not contain metadata section since no extra metadata
        lines = result.split('\n')
        metadata_lines = [line for line in lines if line.startswith('*') and '|' in line]
        assert len(metadata_lines) == 0  # No metadata for this thought
    
    def test_export_weekly_review_no_thoughts(self):
        """Test weekly review with no thoughts."""
        self.mock_repository.get_thoughts_last_n_days.return_value = []
        
        result = self.exporter.export(self.mock_session, "weekly_review")
        
        assert result == "No thoughts found for the past week."
    
    def test_export_weekly_review_with_thoughts(self, sample_thoughts):
        """Test weekly review generation."""
        self.mock_repository.get_thoughts_last_n_days.return_value = sample_thoughts
        
        result = self.exporter.export(self.mock_session, "weekly_review")
        
        # Check frontmatter
        assert result.startswith("---\n")
        assert "type: weekly-review" in result
        assert "thought_count: 5" in result
        
        # Check title
        assert "# 📈 Weekly ThinkFlow Review" in result
        
        # Check statistics section
        assert "## Summary Statistics" in result
        assert "**Total thoughts captured**: 5" in result
        assert "**Text thoughts**: 3" in result
        assert "**Voice thoughts**: 2" in result
        
        # Should include word count stats
        assert "**Total words**:" in result
        assert "**Average words per thought**:" in result
        
        # Check daily breakdown
        assert "## Daily Breakdown" in result
        assert "### 2024-01-14" in result
        assert "### 2024-01-15" in result
        assert "### 2024-01-17" in result
        
        # Check highlights section
        assert "## Key Thoughts" in result
        assert "Top thoughts from this week" in result
    
    def test_export_individual_no_params(self):
        """Test individual export with no parameters."""
        result = self.exporter.export(self.mock_session, "individual")
        
        assert "Either 'date' (YYYY-MM-DD) or 'thought_id' parameter is required" in result
    
    def test_export_individual_by_id_not_found(self):
        """Test individual export by ID when thought not found."""
        self.mock_repository.get_thought_by_id.return_value = None
        
        result = self.exporter.export(self.mock_session, "individual", thought_id="nonexistent")
        
        assert "Thought with ID nonexistent not found." in result
        self.mock_repository.get_thought_by_id.assert_called_once_with(self.mock_session, "nonexistent")
    
    def test_export_individual_by_id_found(self, sample_thoughts):
        """Test individual export by ID when thought found."""
        thought = sample_thoughts[0]
        self.mock_repository.get_thought_by_id.return_value = thought
        
        result = self.exporter.export(self.mock_session, "individual", thought_id="1")
        
        # Should contain rich frontmatter
        assert result.startswith("---\n")
        assert "id: '1'" in result or "id: 1" in result
        assert "source: text" in result
        
        # Should contain title and content
        assert "# 💭 First thought of the day" in result
        assert "First thought of the day" in result
        
        # Should contain metadata section
        assert "## Metadata" in result
        assert "**Captured**:" in result
        assert "**Source**: text" in result
    
    def test_export_individual_by_date_invalid_format(self):
        """Test individual export with invalid date format."""
        result = self.exporter.export(self.mock_session, "individual", date="invalid-date")
        
        assert "Invalid date format: invalid-date" in result
    
    def test_export_individual_by_date_no_thoughts(self):
        """Test individual export by date with no thoughts."""
        self.mock_repository.get_thoughts_by_date.return_value = []
        
        result = self.exporter.export(self.mock_session, "individual", date="2024-01-01")
        
        assert "No thoughts found for 2024-01-01." in result
    
    def test_export_individual_by_date_with_thoughts(self, sample_thoughts):
        """Test individual export by date with thoughts."""
        daily_thoughts = [t for t in sample_thoughts if t.timestamp.date() == datetime(2024, 1, 15).date()]
        self.mock_repository.get_thoughts_by_date.return_value = daily_thoughts
        
        result = self.exporter.export(self.mock_session, "individual", date="2024-01-15")
        
        # Should contain header
        assert "# Individual Thoughts for 2024-01-15" in result
        assert f"Generated {len(daily_thoughts)} individual thought files:" in result
        
        # Should contain each thought as a section
        for thought in daily_thoughts:
            assert thought.content in result
    
    def test_generate_individual_markdown(self, sample_thoughts):
        """Test individual markdown generation."""
        thought = sample_thoughts[1]  # Voice thought with full metadata
        
        result = self.exporter._generate_individual_markdown(thought)
        
        # Check frontmatter
        assert result.startswith("---\n")
        assert "id: '2'" in result or "id: 2" in result
        assert "source: voice" in result
        assert "language: en" in result
        assert "confidence: 0.88" in result
        assert "processing_time: 1.5" in result
        assert "word_count: 25" in result
        
        # Check title (should be truncated version of content with voice emoji)
        assert "# 🎤 Second thought, much longer content that goes o..." in result
        
        # Check content
        assert thought.content in result
        
        # Check metadata section
        assert "## Metadata" in result
        assert "**Language**: en" in result
        assert "**Confidence**: 0.880" in result
        assert "**Processing Time**: 1.500s" in result
    
    def test_generate_thought_title(self):
        """Test thought title generation."""
        # Test with short content
        short_content = "Short thought"
        result = self.exporter._generate_thought_title(short_content)
        assert result == "Short thought"
        
        # Test with long content (should truncate)
        long_content = "This is a very long thought that should be truncated because it exceeds the maximum length"
        result = self.exporter._generate_thought_title(long_content, max_length=30)
        assert len(result) <= 30
        assert result.endswith("...")
        
        # Test with sentence ending
        sentence_content = "First sentence. Second sentence continues here."
        result = self.exporter._generate_thought_title(sentence_content)
        assert result == "First sentence."
        
        # Test with line break
        multiline_content = "First line\nSecond line continues here"
        result = self.exporter._generate_thought_title(multiline_content)
        assert result == "First line"
    
    def test_generate_individual_filename(self, sample_thoughts):
        """Test individual filename generation."""
        thought = sample_thoughts[0]
        
        result = self.exporter._generate_individual_filename(thought)
        
        # Should follow expected pattern
        assert result.startswith("ThinkFlow-2024-01-15-100000-")
        assert result.endswith(".md")
        assert "First_thought_of_the_day" in result
        
        # Should be filesystem safe
        safe_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
        for char in result:
            assert char in safe_chars
    
    def test_write_daily_batch_files_integration(self, sample_thoughts):
        """Test writing daily batch files with mocked filesystem."""
        grouped_thoughts = self.exporter._group_thoughts_by_date(sample_thoughts)
        
        with patch("builtins.open", mock_open()) as mock_file, \
             patch("pathlib.Path.mkdir") as mock_mkdir:
            
            result = self.exporter._write_daily_batch_files(grouped_thoughts, "/test/output")
            
            # Should create directory
            mock_mkdir.assert_called_once_with(parents=True, exist_ok=True)
            
            # Should write files for each date
            expected_dates = ["2024-01-14", "2024-01-15", "2024-01-17"]
            for date in expected_dates:
                expected_filename = f"ThinkFlow-{date}.md"
                # Check if file was opened for writing
                file_calls = [call for call in mock_file.call_args_list 
                             if expected_filename in str(call)]
                assert len(file_calls) > 0, f"File {expected_filename} was not written"
            
            # Should return summary
            assert "Exported" in result
            assert "daily files:" in result