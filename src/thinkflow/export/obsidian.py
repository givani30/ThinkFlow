"""Obsidian vault export functionality for ThinkFlow."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict
from sqlmodel import Session

from .base import BaseExporter
from ..storage.models import Thought


class ObsidianExporter(BaseExporter):
    """Export thoughts to Obsidian-compatible markdown formats."""
    
    def export(self, session: Session, format: str, **kwargs) -> str:
        """Export thoughts in the specified Obsidian format.
        
        Args:
            session: Database session
            format: Export format ('daily_batch', 'weekly_review', 'individual')
            **kwargs: Format-specific arguments
            
        Returns:
            str: The exported markdown content
            
        Raises:
            ValueError: If format is not supported
        """
        if format == "daily_batch":
            return self._export_daily_batch(session, **kwargs)
        elif format == "weekly_review":
            return self._export_weekly_review(session, **kwargs)
        elif format == "individual":
            return self._export_individual(session, **kwargs)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def _export_daily_batch(self, session: Session, days: int = 7, output_dir: Optional[str] = None) -> str:
        """Export thoughts grouped by day.
        
        Args:
            session: Database session
            days: Number of days to export (default: 7)
            output_dir: Optional output directory path
            
        Returns:
            str: Summary of exported files or single file content
        """
        thoughts = self.repository.get_thoughts_last_n_days(session, days)
        
        if not thoughts:
            return "No thoughts found for the specified date range."
        
        # Group thoughts by date
        grouped_by_date = self._group_thoughts_by_date(thoughts)
        
        if output_dir:
            # Multiple files mode
            return self._write_daily_batch_files(grouped_by_date, output_dir)
        else:
            # Single content mode - return content for the most recent day
            latest_date = max(grouped_by_date.keys())
            return self._generate_daily_markdown(latest_date, grouped_by_date[latest_date])
    
    def _generate_daily_markdown(self, date: str, thoughts: List[Thought]) -> str:
        """Generate markdown content for a single day."""
        # Group thoughts by source
        grouped_by_source = self._group_thoughts_by_source(thoughts)
        
        # Generate frontmatter
        metadata = {
            "date": date,
            "thought_count": len(thoughts),
            "sources": list(grouped_by_source.keys()),
            "tags": ["thinkflow", "daily-thoughts"]
        }
        
        content = self._generate_yaml_frontmatter(metadata)
        content += f"# ThinkFlow Daily Thoughts - {date}\n\n"
        
        # Add summary stats
        content += "## Summary\n\n"
        content += f"- **Total thoughts**: {len(thoughts)}\n"
        content += f"- **Sources**: {', '.join(grouped_by_source.keys())}\n"
        
        # Add word count if available
        total_words = sum(t.word_count for t in thoughts if t.word_count)
        if total_words > 0:
            content += f"- **Total words**: {total_words}\n"
        
        content += "\n"
        
        # Group and display thoughts by source
        for source, source_thoughts in grouped_by_source.items():
            content += f"## {source.title()} Thoughts\n\n"
            
            for thought in sorted(source_thoughts, key=lambda t: t.timestamp):
                content += self._format_thought_for_daily(thought)
                content += "\n"
        
        return content
    
    def _format_thought_for_daily(self, thought: Thought) -> str:
        """Format a single thought for daily export."""
        time_str = self._format_timestamp(thought.timestamp, "time")
        content = f"### {time_str}\n\n"
        content += f"{thought.content}\n\n"
        
        # Add metadata if available
        metadata_parts = []
        if thought.language:
            metadata_parts.append(f"Language: {thought.language}")
        if thought.confidence:
            metadata_parts.append(f"Confidence: {thought.confidence:.3f}")
        if thought.device and thought.device != "desktop":
            metadata_parts.append(f"Device: {thought.device}")
        
        if metadata_parts:
            content += f"*{' | '.join(metadata_parts)}*\n\n"
        
        return content
    
    def _write_daily_batch_files(self, grouped_by_date: Dict[str, List[Thought]], output_dir: str) -> str:
        """Write multiple daily files to output directory."""
        from pathlib import Path
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        files_written = []
        
        for date, thoughts in grouped_by_date.items():
            filename = f"ThinkFlow-{date}.md"
            file_path = output_path / filename
            
            content = self._generate_daily_markdown(date, thoughts)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            files_written.append(str(file_path))
        
        return f"Exported {len(files_written)} daily files:\n" + "\n".join(f"- {f}" for f in files_written)
    
    def _export_weekly_review(self, session: Session) -> str:
        """Export a structured weekly review."""
        # Get thoughts from the last 7 days
        thoughts = self.repository.get_thoughts_last_n_days(session, 7)
        
        if not thoughts:
            return "No thoughts found for the past week."
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        
        # Generate frontmatter
        metadata = {
            "type": "weekly-review",
            "week_start": self._format_timestamp(start_date, "date"),
            "week_end": self._format_timestamp(end_date, "date"),
            "thought_count": len(thoughts),
            "tags": ["thinkflow", "weekly-review"]
        }
        
        content = self._generate_yaml_frontmatter(metadata)
        content += f"# Weekly Review - {self._format_timestamp(start_date, 'date')} to {self._format_timestamp(end_date, 'date')}\n\n"
        
        # Statistics section
        content += "## Summary Statistics\n\n"
        content += f"- **Total thoughts captured**: {len(thoughts)}\n"
        
        # Group by source for stats
        by_source = self._group_thoughts_by_source(thoughts)
        for source, source_thoughts in by_source.items():
            content += f"- **{source.title()} thoughts**: {len(source_thoughts)}\n"
        
        # Word count stats
        total_words = sum(t.word_count for t in thoughts if t.word_count)
        if total_words > 0:
            content += f"- **Total words**: {total_words}\n"
            avg_words = total_words / len([t for t in thoughts if t.word_count])
            content += f"- **Average words per thought**: {avg_words:.1f}\n"
        
        content += "\n"
        
        # Daily breakdown
        content += "## Daily Breakdown\n\n"
        grouped_by_date = self._group_thoughts_by_date(thoughts)
        
        for date in sorted(grouped_by_date.keys()):
            day_thoughts = grouped_by_date[date]
            content += f"### {date}\n\n"
            content += f"- {len(day_thoughts)} thoughts captured\n"
            
            # Show sources for this day
            day_sources = self._group_thoughts_by_source(day_thoughts)
            for source, count in [(s, len(ts)) for s, ts in day_sources.items()]:
                content += f"  - {source}: {count}\n"
            
            content += "\n"
        
        # Highlights section
        content += "## Key Thoughts\n\n"
        content += "*Top thoughts from this week (by length/complexity):*\n\n"
        
        # Sort by word count or content length as a proxy for importance
        sorted_thoughts = sorted(thoughts, 
                               key=lambda t: t.word_count if t.word_count else len(t.content), 
                               reverse=True)[:5]
        
        for i, thought in enumerate(sorted_thoughts, 1):
            date_str = self._format_timestamp(thought.timestamp, "date")
            time_str = self._format_timestamp(thought.timestamp, "time")
            content += f"{i}. **{date_str} {time_str}** ({thought.source})\n"
            content += f"   {thought.content[:200]}{'...' if len(thought.content) > 200 else ''}\n\n"
        
        return content
    
    def _export_individual(self, session: Session, date: Optional[str] = None, thought_id: Optional[str] = None) -> str:
        """Export individual thoughts with rich metadata.
        
        Args:
            session: Database session
            date: Specific date to export (YYYY-MM-DD format)
            thought_id: Specific thought ID to export
            
        Returns:
            str: Markdown content for individual thought(s)
        """
        if thought_id:
            # Export single thought by ID
            thought = self.repository.get_thought_by_id(session, thought_id)
            if not thought:
                return f"Thought with ID {thought_id} not found."
            return self._generate_individual_markdown(thought)
        
        elif date:
            # Export all thoughts for specific date
            try:
                target_date = datetime.strptime(date, "%Y-%m-%d")
                thoughts = self.repository.get_thoughts_by_date(session, target_date)
            except ValueError:
                return f"Invalid date format: {date}. Use YYYY-MM-DD format."
            
            if not thoughts:
                return f"No thoughts found for {date}."
            
            # Generate individual files for each thought
            content = f"# Individual Thoughts for {date}\n\n"
            content += f"Generated {len(thoughts)} individual thought files:\n\n"
            
            for thought in thoughts:
                filename = self._generate_individual_filename(thought)
                content += f"## {filename}\n\n"
                content += self._generate_individual_markdown(thought)
                content += "\n---\n\n"
            
            return content
        
        else:
            return "Either 'date' (YYYY-MM-DD) or 'thought_id' parameter is required for individual export."
    
    def _generate_individual_markdown(self, thought: Thought) -> str:
        """Generate rich markdown for a single thought."""
        # Generate comprehensive metadata
        metadata = {
            "id": thought.id,
            "timestamp": self._format_timestamp(thought.timestamp, "iso"),
            "date": self._format_timestamp(thought.timestamp, "date"),
            "time": self._format_timestamp(thought.timestamp, "time"),
            "source": thought.source,
            "device": thought.device,
            "tags": ["thinkflow", f"source-{thought.source}"]
        }
        
        # Add optional metadata if available
        if thought.language:
            metadata["language"] = thought.language
        if thought.confidence:
            metadata["confidence"] = round(thought.confidence, 3)
        if thought.processing_time:
            metadata["processing_time"] = round(thought.processing_time, 3)
        if thought.word_count:
            metadata["word_count"] = thought.word_count
        if thought.tags:
            metadata["tags"].extend(thought.tags)
        if thought.parent_id:
            metadata["parent_id"] = thought.parent_id
        
        # Generate frontmatter and content
        content = self._generate_yaml_frontmatter(metadata)
        
        # Add title based on content preview
        title = self._generate_thought_title(thought.content)
        content += f"# {title}\n\n"
        
        # Add the actual thought content
        content += thought.content + "\n\n"
        
        # Add metadata section at the end
        content += "## Metadata\n\n"
        content += f"- **Captured**: {self._format_timestamp(thought.timestamp, 'datetime')}\n"
        content += f"- **Source**: {thought.source}\n"
        content += f"- **Device**: {thought.device}\n"
        
        if thought.language:
            content += f"- **Language**: {thought.language}\n"
        if thought.confidence:
            content += f"- **Confidence**: {thought.confidence:.3f}\n"
        if thought.word_count:
            content += f"- **Word Count**: {thought.word_count}\n"
        if thought.processing_time:
            content += f"- **Processing Time**: {thought.processing_time:.3f}s\n"
        
        return content
    
    def _generate_thought_title(self, content: str, max_length: int = 50) -> str:
        """Generate a title from thought content."""
        # Take first sentence or first line, whichever is shorter
        first_line = content.split('\n')[0]
        first_sentence = content.split('.')[0] + ('.' if '.' in content else '')
        
        # Choose the shorter one
        title = first_line if len(first_line) <= len(first_sentence) else first_sentence
        
        # Truncate if too long
        if len(title) > max_length:
            title = title[:max_length-3] + "..."
        
        # Clean up the title
        title = title.strip()
        
        return title
    
    def _generate_individual_filename(self, thought: Thought) -> str:
        """Generate a safe filename for individual thought export."""
        date_str = self._format_timestamp(thought.timestamp, "date")
        time_str = thought.timestamp.strftime("%H%M%S")
        title_part = self._generate_thought_title(thought.content, 30)
        safe_title = self._safe_filename(title_part)
        
        filename = f"ThinkFlow-{date_str}-{time_str}-{safe_title}.md"
        return filename