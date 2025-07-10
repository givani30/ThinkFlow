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
            "type": "daily-capture",
            "thought_count": len(thoughts),
            "sources": list(grouped_by_source.keys()),
            "tags": ["thinkflow", "daily", "thoughts"]
        }
        
        content = self._generate_yaml_frontmatter(metadata)
        content += f"# 🧠 ThinkFlow Daily Capture - {date}\n\n"
        
        # Add summary section with better formatting
        content += "## 📊 Daily Summary\n\n"
        content += f"**{len(thoughts)} thoughts captured today**\n\n"
        
        for source, source_thoughts in grouped_by_source.items():
            emoji = "💭" if source == "text" else "🎤" if source == "voice" else "🔗"
            content += f"- {emoji} **{source.title()}**: {len(source_thoughts)} thoughts\n"
        
        # Add word count if available
        total_words = sum(t.word_count for t in thoughts if t.word_count)
        if total_words > 0:
            avg_words = total_words / len([t for t in thoughts if t.word_count])
            content += f"- 📝 **Words**: {total_words} total ({avg_words:.1f} avg)\n"
        
        content += "\n---\n\n"
        
        # Group and display thoughts by source with better formatting
        for source, source_thoughts in sorted(grouped_by_source.items()):
            emoji = "💭" if source == "text" else "🎤" if source == "voice" else "🔗"
            content += f"## {emoji} {source.title()} Thoughts\n\n"
            
            for thought in sorted(source_thoughts, key=lambda t: t.timestamp):
                content += self._format_thought_for_daily(thought)
                content += "\n"
        
        # Add action items section
        content += "## ✅ Action Items\n\n"
        content += "- [ ] Review and process thoughts\n"
        content += "- [ ] Add relevant tags and links\n"
        content += "- [ ] Connect to existing notes\n\n"
        
        # Add reflection prompts
        content += "## 🤔 Daily Reflection\n\n"
        content += "### Key insights from today:\n\n\n"
        content += "### Patterns I notice:\n\n\n"
        content += "### Tomorrow's focus:\n\n\n"
        
        return content
    
    def _format_thought_for_daily(self, thought: Thought) -> str:
        """Format a single thought for daily export."""
        time_str = self._format_timestamp(thought.timestamp, "time")
        
        # Add time-based emoji
        hour = thought.timestamp.hour
        if 5 <= hour < 12:
            time_emoji = "🌅"  # Morning
        elif 12 <= hour < 17:
            time_emoji = "☀️"   # Afternoon  
        elif 17 <= hour < 21:
            time_emoji = "🌆"  # Evening
        else:
            time_emoji = "🌙"  # Night
            
        content = f"### {time_emoji} {time_str}\n\n"
        
        # Format the thought content with better styling
        thought_content = thought.content.strip()
        
        # If it's a short thought, make it a quote
        if len(thought_content) < 100:
            content += f"> {thought_content}\n\n"
        else:
            content += f"{thought_content}\n\n"
        
        # Add metadata tags if available
        tags = []
        if thought.language and thought.language != "en":
            tags.append(f"#{thought.language}")
        if thought.confidence and thought.confidence < 0.8:
            tags.append("#low-confidence")
        if thought.device and thought.device != "desktop":
            tags.append(f"#{thought.device}")
        
        if tags:
            content += f"*Tags: {' '.join(tags)}*\n\n"
        
        # Add word count for longer thoughts
        if thought.word_count and thought.word_count > 20:
            content += f"*📝 {thought.word_count} words*\n\n"
        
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
    
    def _export_weekly_review(self, session: Session, include_full_thoughts: bool = False) -> str:
        """Export a structured weekly review.
        
        Args:
            session: Database session
            include_full_thoughts: If True, include all thoughts; if False, just summaries and links
        """
        # Get thoughts from the last 7 days
        thoughts = self.repository.get_thoughts_last_n_days(session, 7)
        
        if not thoughts:
            return "No thoughts found for the past week."
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        week_num = end_date.isocalendar()[1]
        
        # Generate frontmatter
        metadata = {
            "type": "weekly-review",
            "week": f"{end_date.year}-W{week_num:02d}",
            "week_start": self._format_timestamp(start_date, "date"),
            "week_end": self._format_timestamp(end_date, "date"),
            "thought_count": len(thoughts),
            "tags": ["thinkflow", "weekly", "review"]
        }
        
        content = self._generate_yaml_frontmatter(metadata)
        content += f"# 📈 Weekly ThinkFlow Review\n"
        content += f"## Week {week_num}, {end_date.year} ({self._format_timestamp(start_date, 'date')} → {self._format_timestamp(end_date, 'date')})\n\n"
        
        # Executive summary
        content += "## 🎯 Executive Summary\n\n"
        by_source = self._group_thoughts_by_source(thoughts)
        total_words = sum(t.word_count for t in thoughts if t.word_count)
        
        content += f"**{len(thoughts)} thoughts captured** across {len(by_source)} input methods this week.\n\n"
        
        if total_words > 0:
            avg_words = total_words / len([t for t in thoughts if t.word_count])
            content += f"Generated **{total_words:,} words** of content (avg: {avg_words:.1f} words/thought).\n\n"
        
        # Activity patterns
        content += "### 📊 Activity Breakdown\n\n"
        for source, source_thoughts in sorted(by_source.items()):
            emoji = "💭" if source == "text" else "🎤" if source == "voice" else "🔗"
            percentage = (len(source_thoughts) / len(thoughts)) * 100
            content += f"- {emoji} **{source.title()}**: {len(source_thoughts)} thoughts ({percentage:.1f}%)\n"
        
        content += "\n---\n\n"
        
        # Daily pattern analysis with links
        content += "## 📅 Daily Patterns\n\n"
        grouped_by_date = self._group_thoughts_by_date(thoughts)
        
        # Create a chart-like visualization with links
        max_thoughts = max(len(thoughts) for thoughts in grouped_by_date.values()) if grouped_by_date else 1
        
        for date in sorted(grouped_by_date.keys()):
            day_thoughts = grouped_by_date[date]
            bar_length = int((len(day_thoughts) / max_thoughts) * 20)
            bar = "█" * bar_length + "░" * (20 - bar_length)
            
            day_name = datetime.strptime(date, "%Y-%m-%d").strftime("%A")
            
            # Create link to daily file
            daily_filename = f"ThinkFlow-Daily-{date}"
            content += f"**{day_name[:3]} {date}** [[{daily_filename}]] `{bar}` {len(day_thoughts)} thoughts\n"
        
        content += "\n*Click on the daily links above to view detailed thoughts for each day.*\n\n"
        
        # Peak productivity analysis
        content += "### ⚡ Peak Activity Times\n\n"
        hour_counts = {}
        for thought in thoughts:
            hour = thought.timestamp.hour
            hour_counts[hour] = hour_counts.get(hour, 0) + 1
        
        if hour_counts:
            peak_hours = sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)[:3]
            for hour, count in peak_hours:
                time_period = "Morning" if 5 <= hour < 12 else "Afternoon" if 12 <= hour < 17 else "Evening" if 17 <= hour < 21 else "Night"
                content += f"- **{hour:02d}:00** ({time_period}): {count} thoughts\n"
        
        content += "\n---\n\n"
        
        # Key insights section
        content += "## 💡 Key Insights\n\n"
        
        # Sort by word count or content length as a proxy for importance
        sorted_thoughts = sorted(thoughts, 
                               key=lambda t: t.word_count if t.word_count else len(t.content), 
                               reverse=True)[:5]
        
        for i, thought in enumerate(sorted_thoughts, 1):
            date_str = self._format_timestamp(thought.timestamp, "date")
            time_str = self._format_timestamp(thought.timestamp, "time")
            emoji = "💭" if thought.source == "text" else "🎤" if thought.source == "voice" else "🔗"
            
            content += f"### {i}. {emoji} {date_str} at {time_str}\n\n"
            content += f"> {thought.content[:300]}{'...' if len(thought.content) > 300 else ''}\n\n"
            
            if thought.word_count:
                content += f"*{thought.word_count} words*\n\n"
        
        # Weekly reflection prompts
        content += "---\n\n"
        content += "## 🤔 Weekly Reflection\n\n"
        content += "### What were the main themes this week?\n\n\n"
        content += "### Which thoughts deserve deeper exploration?\n\n\n"
        content += "### What patterns do I notice in my thinking?\n\n\n"
        content += "### Action items for next week:\n\n"
        content += "- [ ] Follow up on key insights\n"
        content += "- [ ] Expand on promising ideas\n"
        content += "- [ ] Connect thoughts to existing projects\n"
        content += "- [ ] Review and create daily captures\n\n"
        
        # Add navigation section
        content += "---\n\n"
        content += "## 🧭 Navigation\n\n"
        content += "### Quick Export Commands\n\n"
        content += "```bash\n"
        content += "# Export daily captures for this week\n"
        
        # Add commands for each day with thoughts
        for date in sorted(grouped_by_date.keys()):
            content += f"thinkflow export obsidian --format daily_batch --days 1 --date {date}\n"
        
        content += "\n# Export next week's review\n"
        content += "thinkflow export obsidian --format weekly_review\n"
        content += "```\n\n"
        
        content += "### Related Files\n\n"
        # Add links to all daily files
        for date in sorted(grouped_by_date.keys()):
            daily_filename = f"ThinkFlow-Daily-{date}"
            day_name = datetime.strptime(date, "%Y-%m-%d").strftime("%A")
            content += f"- [[{daily_filename}|{day_name} {date}]]\n"
        
        content += "\n"
        
        # Optional: Include full thoughts if requested
        if include_full_thoughts:
            content += "---\n\n"
            content += "## 📚 All Thoughts This Week\n\n"
            content += "*Complete list of all thoughts captured this week, organized by day.*\n\n"
            
            for date in sorted(grouped_by_date.keys()):
                day_thoughts = grouped_by_date[date]
                day_name = datetime.strptime(date, "%Y-%m-%d").strftime("%A")
                
                content += f"### {day_name} {date}\n\n"
                
                # Group by source for this day
                day_by_source = self._group_thoughts_by_source(day_thoughts)
                
                for source, source_thoughts in sorted(day_by_source.items()):
                    emoji = "💭" if source == "text" else "🎤" if source == "voice" else "🔗"
                    content += f"#### {emoji} {source.title()} Thoughts\n\n"
                    
                    for thought in sorted(source_thoughts, key=lambda t: t.timestamp):
                        time_str = self._format_timestamp(thought.timestamp, "time")
                        content += f"**{time_str}**\n"
                        
                        # Format thought content
                        thought_content = thought.content.strip()
                        if len(thought_content) < 100:
                            content += f"> {thought_content}\n\n"
                        else:
                            content += f"{thought_content}\n\n"
                        
                        # Add metadata for voice thoughts
                        if thought.source == "voice" and (thought.language or thought.confidence):
                            metadata_parts = []
                            if thought.language and thought.language != "en":
                                metadata_parts.append(f"Lang: {thought.language}")
                            if thought.confidence and thought.confidence < 0.9:
                                metadata_parts.append(f"Conf: {thought.confidence:.2f}")
                            if metadata_parts:
                                content += f"*{' | '.join(metadata_parts)}*\n\n"
                
                content += "---\n\n"
        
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
        # Determine source emoji and type
        source_emoji = "💭" if thought.source == "text" else "🎤" if thought.source == "voice" else "🔗"
        
        # Generate comprehensive metadata
        metadata = {
            "type": "thought",
            "id": thought.id,
            "created": self._format_timestamp(thought.timestamp, "iso"),
            "source": thought.source,
            "device": thought.device,
            "tags": ["thinkflow", "thought", f"source-{thought.source}"]
        }
        
        # Add optional metadata if available
        if thought.language:
            metadata["language"] = thought.language
            if thought.language != "en":
                metadata["tags"].append(f"lang-{thought.language}")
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
        
        # Add title based on content preview with emoji
        title = self._generate_thought_title(thought.content)
        content += f"# {source_emoji} {title}\n\n"
        
        # Add capture info
        date_str = self._format_timestamp(thought.timestamp, "date")
        time_str = self._format_timestamp(thought.timestamp, "time")
        content += f"*Captured on {date_str} at {time_str} via {thought.source}*\n\n"
        content += "---\n\n"
        
        # Add the actual thought content with better formatting
        thought_content = thought.content.strip()
        
        # Check if it looks like a structured note
        if "\n" in thought_content and any(line.strip().startswith(("-", "*", "•")) for line in thought_content.split("\n")):
            # Keep structure for lists
            content += thought_content + "\n\n"
        elif len(thought_content.split(".")) > 3:
            # Multiple sentences - format as paragraphs
            sentences = [s.strip() for s in thought_content.split(".") if s.strip()]
            paragraphs = []
            current_paragraph = []
            
            for sentence in sentences:
                current_paragraph.append(sentence + ".")
                if len(" ".join(current_paragraph)) > 200:
                    paragraphs.append(" ".join(current_paragraph))
                    current_paragraph = []
            
            if current_paragraph:
                paragraphs.append(" ".join(current_paragraph))
            
            content += "\n\n".join(paragraphs) + "\n\n"
        else:
            # Single thought or short content
            content += f"> {thought_content}\n\n"
        
        # Add processing section
        content += "---\n\n"
        content += "## 🔍 Processing Notes\n\n"
        content += "### Related concepts:\n\n\n"
        content += "### Action items:\n\n"
        content += "- [ ] \n\n"
        content += "### Follow-up questions:\n\n\n"
        
        # Add metadata section at the end
        content += "---\n\n"
        content += "## 📊 Technical Details\n\n"
        
        details = []
        details.append(f"**ID**: `{thought.id}`")
        details.append(f"**Timestamp**: {self._format_timestamp(thought.timestamp, 'datetime')}")
        details.append(f"**Source**: {thought.source}")
        details.append(f"**Device**: {thought.device}")
        
        if thought.language:
            details.append(f"**Language**: {thought.language}")
        if thought.confidence:
            confidence_label = "High" if thought.confidence > 0.9 else "Medium" if thought.confidence > 0.7 else "Low"
            details.append(f"**Confidence**: {thought.confidence:.3f} ({confidence_label})")
        if thought.word_count:
            details.append(f"**Word Count**: {thought.word_count}")
        if thought.processing_time:
            details.append(f"**Processing Time**: {thought.processing_time:.3f}s")
        
        content += "\n".join(f"- {detail}" for detail in details) + "\n\n"
        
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