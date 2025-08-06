"""
Thought browser component for the left panel of the dashboard.
"""

from textual.containers import Vertical, Container
from textual.widgets import ListView, ListItem, Static, Label
from textual.message import Message
from textual.binding import Binding
from textual.reactive import reactive
from textual import events
from rich.text import Text
from datetime import datetime
from typing import Optional

from ...services import DashboardData, ThoughtWithInteractions
from ...storage.models import Thought


class ThoughtSelected(Message):
    """Message sent when a thought is selected."""
    
    def __init__(self, thought: ThoughtWithInteractions) -> None:
        self.thought = thought
        super().__init__()


class ThoughtItem(ListItem):
    """A single thought item in the browser."""
    
    def __init__(self, thought: ThoughtWithInteractions, **kwargs):
        self.thought = thought
        super().__init__(**kwargs)
        self.classes = "thought-item"
    
    def compose(self):
        """Compose the thought item."""
        # Format time - access through nested thought object
        time_str = self.thought.thought.timestamp.strftime("%H:%M")
        
        # Source icon - access through nested thought object
        icon = "🎤" if self.thought.thought.source == "voice" else "📝"
        
        # Content preview (40 chars max like in original) - access through nested thought object
        content_preview = self.thought.thought.content[:40]
        if len(self.thought.thought.content) > 40:
            content_preview += "..."
        
        yield Label(f"[{time_str}] {icon} {content_preview}")


class TimeSection(Container):
    """A time section container (Today, Yesterday, etc.)."""
    
    def __init__(self, title: str, thoughts: list[ThoughtWithInteractions], **kwargs):
        self.section_title = title
        self.thoughts = thoughts
        self.expanded = reactive(True)
        super().__init__(**kwargs)
        self.classes = "time-section"
    
    def compose(self):
        """Compose the time section."""
        section_header = f"📅 {self.section_title.upper()} ({len(self.thoughts)})"
        yield Static(section_header, classes="time-section-header")
        
        if self.expanded:
            for thought in self.thoughts:
                yield ThoughtItem(thought)
    
    def watch_expanded(self, expanded: bool) -> None:
        """React to expansion state changes."""
        self.refresh(recompose=True)


class ThoughtBrowser(ListView):
    """Left panel: browsable list of thoughts organized by time."""
    
    BINDINGS = [
        Binding("j,down", "cursor_down", "Next", show=False),
        Binding("k,up", "cursor_up", "Previous", show=False), 
        Binding("1", "section_today", "Today", show=False),
        Binding("2", "section_yesterday", "Yesterday", show=False),
        Binding("3", "section_week", "This Week", show=False),
        Binding("4", "section_older", "Older", show=False),
        Binding("space", "toggle_expand", "Expand All", show=False),
        Binding("enter", "select_thought", "Select", show=False),
    ]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dashboard_data: Optional[DashboardData] = None
        self.current_filter = reactive("all")
        self.all_sections_expanded = reactive(False)
        self.sections = []
    
    def update_thoughts(self, dashboard_data: DashboardData):
        """Update with new dashboard data."""
        self.dashboard_data = dashboard_data
        self.refresh_display()
    
    def refresh_display(self):
        """Refresh the thought display based on current filter."""
        if not self.dashboard_data:
            self.mount(Static("No thoughts available", classes="empty-state"))
            return
        
        # Clear existing items
        self.clear()
        self.sections = []
        
        # Create time-based sections (reuse existing logic)
        sections_data = [
            ("Today", self.dashboard_data.today),
            ("Yesterday", self.dashboard_data.yesterday), 
            ("This Week", self.dashboard_data.this_week),
            ("Older", self.dashboard_data.older)
        ]
        
        # Filter thoughts based on current filter
        filtered_sections = []
        for title, thoughts in sections_data:
            if thoughts:  # Only show non-empty sections
                filtered_thoughts = self._filter_thoughts(thoughts)
                if filtered_thoughts:
                    filtered_sections.append((title, filtered_thoughts))
        
        if not filtered_sections:
            self.mount(Static("No thoughts match current filter", classes="empty-state"))
            return
        
        # Create and mount section containers
        for title, thoughts in filtered_sections:
            section = TimeSection(title, thoughts)
            section.expanded = self.all_sections_expanded or (title == "Today")
            self.sections.append(section)
            self.mount(section)
    
    def _filter_thoughts(self, thoughts: list[ThoughtWithInteractions]) -> list[ThoughtWithInteractions]:
        """Filter thoughts based on current filter."""
        if self.current_filter == "all":
            return thoughts
        elif self.current_filter == "unprocessed":
            # For Phase 1, just return all - filtering logic to be implemented later
            return thoughts  
        elif self.current_filter == "voice":
            return [t for t in thoughts if t.thought.source == "voice"]
        elif self.current_filter == "text":
            return [t for t in thoughts if t.thought.source == "text"]
        else:
            return thoughts
    
    def set_filter(self, filter_name: str):
        """Set the current filter and refresh display."""
        self.current_filter = filter_name
        self.refresh_display()
    
    def on_list_item_selected(self, event: ListView.Selected) -> None:
        """Handle item selection."""
        if isinstance(event.item, ThoughtItem):
            self.post_message(ThoughtSelected(event.item.thought))
    
    def action_select_thought(self) -> None:
        """Select the currently highlighted thought."""
        if self.highlighted_child and isinstance(self.highlighted_child, ThoughtItem):
            thought = self.highlighted_child.thought
            self.post_message(ThoughtSelected(thought))
    
    def action_section_today(self) -> None:
        """Jump to Today section."""
        self._jump_to_section("Today")
    
    def action_section_yesterday(self) -> None:
        """Jump to Yesterday section."""
        self._jump_to_section("Yesterday")
    
    def action_section_week(self) -> None:
        """Jump to This Week section."""
        self._jump_to_section("This Week")
    
    def action_section_older(self) -> None:
        """Jump to Older section."""
        self._jump_to_section("Older")
    
    def _jump_to_section(self, section_name: str):
        """Jump to a specific section."""
        for section in self.sections:
            if section.section_title == section_name:
                # Find first thought item in this section
                for child in section.children:
                    if isinstance(child, ThoughtItem):
                        self.index = self.children.index(child)
                        break
                break
    
    def action_toggle_expand(self) -> None:
        """Toggle expand all sections."""
        self.all_sections_expanded = not self.all_sections_expanded
        for section in self.sections:
            section.expanded = self.all_sections_expanded or (section.section_title == "Today")
        self.refresh_display()