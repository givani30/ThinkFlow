"""
Left panel component for the split-panel dashboard.

Contains the thought browser with time sections and filter panel.
"""

from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.layout import Layout
from rich import box
from typing import Optional

from ..state import DashboardState
from ...services import DashboardData, ThoughtWithInteractions


class LeftPanelComponent:
    """Renders the left panel with thought browser and filters."""
    
    def render(self, state: DashboardState) -> Layout:
        """Render the complete left panel layout."""
        layout = Layout()
        layout.split_column(
            Layout(name="browser", ratio=3),
            Layout(name="filters", ratio=1)
        )
        
        layout["browser"].update(self._render_thought_browser(state))
        layout["filters"].update(self._render_filter_panel(state))
        
        return layout
    
    def _render_thought_browser(self, state: DashboardState) -> Panel:
        """Render the main thought browser with time sections."""
        if not state.dashboard_data:
            return Panel("Loading thoughts...", title="📂 THOUGHT BROWSER", style="bright_blue")
        
        # Create time sections with collapsible headers
        content = Text()
        
        sections = [
            ("today", "📅 TODAY", state.dashboard_data.today),
            ("yesterday", "📅 YESTERDAY", state.dashboard_data.yesterday), 
            ("this_week", "📅 THIS WEEK", state.dashboard_data.this_week),
            ("older", "📅 OLDER", state.dashboard_data.older)
        ]
        
        for section_key, section_title, section_data in sections:
            # Section header
            content.append(f"{section_title} ({len(section_data)})", style="bold bright_white")
            content.append(" ───────────\n", style="dim")
            
            # Show thoughts based on expand mode
            if section_key == state.selected_section or state.all_sections_expanded:
                # Show expanded state
                self._render_section_thoughts(content, section_data, state, section_key)
            else:
                # Show collapsed state for other sections
                if section_data:
                    content.append("  [+] ", style="dim")
                    content.append(f"{len(section_data)} thoughts\n", style="dim")
            
            content.append("\n")
        
        return Panel(
            content,
            title="📂 THOUGHT BROWSER",
            style="bright_blue",
            box=box.ROUNDED
        )
    
    def _render_section_thoughts(self, content: Text, thoughts: list[ThoughtWithInteractions], state: DashboardState, section_key: str):
        """Render individual thoughts in the current section."""
        if not thoughts:
            content.append("  No thoughts in this section\n", style="dim")
            return
        
        for i, thought_data in enumerate(thoughts):
            thought = thought_data.thought
            # Only show selection in the currently selected section
            is_selected = (section_key == state.selected_section) and (i == state.selected_index)
            
            # Selection marker and styling
            if is_selected:
                marker = "▶ "
                style = "bold bright_cyan"
                time_style = "bold bright_cyan"
                content_style = "bold bright_white"
            else:
                marker = "• "
                style = "white"
                time_style = "dim cyan"
                content_style = "white"
            
            # Format time and content
            time_str = thought.timestamp.strftime("%H:%M")
            source_icon = self._get_source_icon(thought.source)
            
            # Truncate content for preview
            max_content = 40
            if len(thought.content) > max_content:
                preview = thought.content[:max_content] + "..."
            else:
                preview = thought.content
            
            # Build thought line
            content.append(marker, style=style)
            content.append(f"[{time_str}] ", style=time_style)
            content.append(f"{source_icon} ", style="bold")
            content.append(f"{preview}\n", style=content_style)
            
            # Add status/category tags on next line if selected
            if is_selected:
                tags = self._get_status_tags(thought_data)
                if tags:
                    content.append("   ", style="dim")
                    content.append(tags, style="dim")
                    content.append("\n", style="dim")
    
    def _render_filter_panel(self, state: DashboardState) -> Panel:
        """Render the filter panel with counts."""
        table = Table(show_header=False, box=box.MINIMAL, padding=(0, 1))
        table.add_column("", style="dim")
        table.add_column("", justify="right", style="dim")
        
        # Static filter counts for Phase 1
        filters = [
            ("1", "All", 47, "all"),
            ("2", "Unprocessed", 23, "unprocessed"),
            ("3", "AI-ready", 12, "ai_ready"),
            ("4", "AI-enhanced", 8, "ai_enhanced"),
            ("5", "Exported", 5, "exported"),
            ("6", "Urgent", 3, "urgent")
        ]
        
        for key, label, count, filter_key in filters:
            is_active = state.selected_filter == filter_key
            
            if is_active:
                # Active filter - bold with background and indicator
                row_text = f"► [{key}] {label}"
                style = "bold black on bright_cyan"
                count_style = "bold bright_white"
            else:
                # Inactive filter - dim
                row_text = f"  [{key}] {label}"
                style = "dim"
                count_style = "dim cyan"
            
            table.add_row(
                row_text,
                f"[{count_style}]{count}[/{count_style}]",
                style=style
            )
        
        return Panel(
            table,
            title="🔍 \\[f]ILTERS",
            style="bright_blue",
            box=box.ROUNDED
        )
    
    def _get_source_icon(self, source: str) -> str:
        """Get emoji icon for thought source."""
        icons = {
            "voice": "🎤",
            "text": "📝", 
            "ai": "🤖",
            "code": "💻",
            "idea": "💡"
        }
        return icons.get(source, "📝")
    
    def _get_status_tags(self, thought_data: ThoughtWithInteractions) -> str:
        """Generate status and category tags for a thought."""
        tags = []
        
        # Add AI interaction indicator
        if thought_data.interactions:
            tags.append("[ai-enhanced]")
        else:
            tags.append("[unprocessed]")
        
        # Add mock category tags
        tags.append("[thesis]")
        
        return " ".join(tags)