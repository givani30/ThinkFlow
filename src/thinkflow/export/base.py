"""Base export functionality for ThinkFlow data."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path

from ..storage.models import Thought
from ..storage.repository import ThoughtRepository


class BaseExporter(ABC):
    """Abstract base class for all export providers."""
    
    def __init__(self, repository: ThoughtRepository):
        """Initialize with repository dependency."""
        self.repository = repository
    
    @abstractmethod
    def export(self, format: str, **kwargs) -> str:
        """Export thoughts in the specified format.
        
        Args:
            format: The export format identifier
            **kwargs: Format-specific arguments
            
        Returns:
            str: The exported content as a string
        """
        pass
    
    def _format_timestamp(self, timestamp: datetime, format_type: str = "iso") -> str:
        """Format timestamp for use in exports."""
        if format_type == "iso":
            return timestamp.isoformat()
        elif format_type == "date":
            return timestamp.strftime("%Y-%m-%d")
        elif format_type == "datetime":
            return timestamp.strftime("%Y-%m-%d %H:%M:%S")
        elif format_type == "time":
            return timestamp.strftime("%H:%M:%S")
        else:
            return timestamp.isoformat()
    
    def _escape_markdown(self, text: str) -> str:
        """Escape special markdown characters in text."""
        # Basic markdown escaping - escape common problematic characters
        replacements = {
            '\\': '\\\\',
            '`': '\\`',
            '*': '\\*',
            '_': '\\_',
            '#': '\\#',
            '[': '\\[',
            ']': '\\]',
            '(': '\\(',
            ')': '\\)',
        }
        
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        
        return text
    
    def _group_thoughts_by_date(self, thoughts: List[Thought]) -> Dict[str, List[Thought]]:
        """Group thoughts by date string (YYYY-MM-DD)."""
        grouped = {}
        for thought in thoughts:
            date_key = self._format_timestamp(thought.timestamp, "date")
            if date_key not in grouped:
                grouped[date_key] = []
            grouped[date_key].append(thought)
        
        return grouped
    
    def _group_thoughts_by_source(self, thoughts: List[Thought]) -> Dict[str, List[Thought]]:
        """Group thoughts by their source (text, voice, etc.)."""
        grouped = {}
        for thought in thoughts:
            source = thought.source
            if source not in grouped:
                grouped[source] = []
            grouped[source].append(thought)
        
        return grouped
    
    def _generate_yaml_frontmatter(self, metadata: Dict[str, Any]) -> str:
        """Generate YAML frontmatter for markdown files."""
        import yaml
        
        # Filter out None values
        clean_metadata = {k: v for k, v in metadata.items() if v is not None}
        
        return "---\n" + yaml.dump(clean_metadata, default_flow_style=False) + "---\n"
    
    def _safe_filename(self, filename: str) -> str:
        """Make a filename safe for filesystem usage."""
        # Replace problematic characters
        safe_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
        safe_filename = ''.join(c if c in safe_chars else '_' for c in filename)
        
        # Remove multiple consecutive underscores
        while '__' in safe_filename:
            safe_filename = safe_filename.replace('__', '_')
        
        # Remove leading/trailing underscores
        safe_filename = safe_filename.strip('_')
        
        # If result is empty, return a default name
        if not safe_filename:
            safe_filename = "untitled"
        
        return safe_filename