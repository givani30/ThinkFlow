"""
Essential export tests for ThinkFlow.

Focus on core functionality rather than detailed formatting.
"""
import pytest
from datetime import datetime
from unittest.mock import MagicMock

from thinkflow.export.obsidian import ObsidianExporter
from thinkflow.storage.models import Thought


class TestObsidianExportCore:
    """Test core Obsidian export functionality."""
    
    def setup_method(self):
        self.mock_repository = MagicMock()
        self.exporter = ObsidianExporter(self.mock_repository)
        self.mock_session = MagicMock()
    
    @pytest.fixture
    def sample_thoughts(self):
        """Create sample thoughts for testing."""
        return [
            Thought(
                id='1', 
                content='First thought', 
                timestamp=datetime(2024, 1, 15, 10, 0), 
                source='text',
                device='desktop'
            ),
            Thought(
                id='2', 
                content='Second thought', 
                timestamp=datetime(2024, 1, 15, 12, 0), 
                source='voice',
                device='mobile'
            )
        ]
    
    def test_export_daily_batch_basic(self, sample_thoughts):
        """Test basic daily batch export."""
        self.mock_repository.get_thoughts_last_n_days.return_value = sample_thoughts
        
        result = self.exporter.export(self.mock_session, "daily_batch", days=1)
        
        # Should contain basic structure
        assert result.startswith("---\n")  # YAML frontmatter
        assert "ThinkFlow" in result
        assert "2024-01-15" in result
        assert "First thought" in result
        assert "Second thought" in result
    
    def test_export_weekly_review_basic(self, sample_thoughts):
        """Test basic weekly review export."""
        self.mock_repository.get_thoughts_last_n_days.return_value = sample_thoughts
        
        result = self.exporter.export(self.mock_session, "weekly_review")
        
        # Should contain basic structure
        assert result.startswith("---\n")
        assert "Weekly" in result
        assert "2 thoughts" in result
    
    def test_export_individual_basic(self, sample_thoughts):
        """Test basic individual export."""
        thought = sample_thoughts[0]
        self.mock_repository.get_thought_by_id.return_value = thought
        
        result = self.exporter.export(self.mock_session, "individual", thought_id="1")
        
        # Should contain basic structure
        assert result.startswith("---\n")
        assert "First thought" in result
        assert "id: '1'" in result or "id: 1" in result
    
    def test_export_individual_not_found(self):
        """Test individual export when thought not found."""
        self.mock_repository.get_thought_by_id.return_value = None
        
        with pytest.raises(ValueError, match="Thought with ID .* not found"):
            self.exporter.export(self.mock_session, "individual", thought_id="nonexistent")
    
    def test_export_invalid_format(self):
        """Test export with invalid format."""
        with pytest.raises(ValueError, match="Unsupported format"):
            self.exporter.export(self.mock_session, "invalid_format")
    
    def test_safe_filename_generation(self):
        """Test safe filename generation."""
        # Test basic functionality without going into details
        filename = self.exporter._safe_filename("Test / File * Name")
        assert "/" not in filename
        assert "*" not in filename
        assert len(filename) > 0
