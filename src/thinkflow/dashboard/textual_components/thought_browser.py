"""
Thought browser component for the left panel of the dashboard.
"""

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


class SectionHeader(ListItem):
    """A section header item (non-selectable)."""
    
    def __init__(self, title: str, count: int, **kwargs):
        self.section_title = title
        self.count = count
        super().__init__(**kwargs)
        self.classes = "section-header"
        self.can_focus = False  # Make non-focusable
    
    def compose(self):
        """Compose the section header."""
        header_text = f"📅 {self.section_title.upper()} ({self.count})"
        yield Label(header_text, classes="section-header-text")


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
    
    def on_click(self) -> None:
        """Handle mouse clicks on thought items."""
        # Post the selection message when clicked
        self.post_message(ThoughtSelected(self.thought))


class ThoughtBrowser(ListView):
    """Left panel: browsable list of thoughts organized by time."""
    
    BINDINGS = [
        Binding("j,down", "cursor_down", "Next", show=False),
        Binding("k,up", "cursor_up", "Previous", show=False), 
        Binding("1", "section_today", "Today", show=False),
        Binding("2", "section_yesterday", "Yesterday", show=False),
        Binding("3", "section_week", "This Week", show=False),
        Binding("4", "section_older", "Older", show=False),
        Binding("space", "toggle_expand_all", "Expand All", show=False),
        Binding("enter", "select_thought", "Select", show=False),
    ]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dashboard_data: Optional[DashboardData] = None
        self.current_filter = reactive("all")
        self.section_headers = []  # Track section header positions
        self.current_section = reactive("Today")  # Track which section we're in
        self.all_expanded = reactive(False)  # Start with only current section expanded
    
    def update_thoughts(self, dashboard_data: DashboardData):
        """Update with new dashboard data."""
        self.dashboard_data = dashboard_data
        self.refresh_display()
    
    def refresh_display(self):
        """Refresh the thought display based on current filter."""
        if not self.dashboard_data:
            return
        
        # Clear existing items
        self.clear()
        self.section_headers = []
        
        # Create time-based sections (reuse existing logic)
        sections_data = [
            ("Today", self.dashboard_data.today),
            ("Yesterday", self.dashboard_data.yesterday), 
            ("This Week", self.dashboard_data.this_week),
            ("Older", self.dashboard_data.older)
        ]
        
        # If current section has no thoughts, find the first non-empty section
        current_has_thoughts = False
        for title, thoughts in sections_data:
            if title == self.current_section and thoughts:
                current_has_thoughts = True
                break
        
        if not current_has_thoughts:
            # Find first non-empty section
            for title, thoughts in sections_data:
                if thoughts:
                    self.current_section = title
                    break
        
        # Filter and add items in flat structure
        first_thought_added = False
        auto_select_needed = len(self._nodes) == 0  # Only auto-select if list was empty
        
        for title, thoughts in sections_data:
            if thoughts:  # Only show non-empty sections
                filtered_thoughts = self._filter_thoughts(thoughts)
                if filtered_thoughts:
                    # Add section header
                    header = SectionHeader(title, len(filtered_thoughts))
                    self.append(header)
                    self.section_headers.append((title, len(self._nodes) - 1))  # Track position
                    
                    # Add thought items - show if all expanded OR this is the current section
                    if self.all_expanded or title == self.current_section:
                        for thought in filtered_thoughts:
                            thought_item = ThoughtItem(thought)
                            self.append(thought_item)
                            # Auto-select first thought only if we need to and none has been added yet
                            if not first_thought_added and auto_select_needed:
                                first_thought_added = True
                                # Set index to this item and post selection message
                                self.set_timer(0.1, lambda t=thought: self._auto_select_first(t))
                    # If collapsed, show a placeholder indicating hidden thoughts
                    elif not self.all_expanded and title != self.current_section:
                        # Don't add individual thoughts, just the header shows count
                        pass
    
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
        # Only handle ThoughtItem selections, ignore SectionHeader
        if isinstance(event.item, ThoughtItem):
            # Update which section this thought belongs to
            self._detect_current_section_from_thought(event.item.thought)
            self.post_message(ThoughtSelected(event.item.thought))
    
    def on_list_item_highlighted(self, event: ListView.Highlighted) -> None:
        """Handle item highlight changes - update right panel."""
        # Only handle ThoughtItem highlights, ignore SectionHeader
        if isinstance(event.item, ThoughtItem):
            # Update which section this thought belongs to
            self._detect_current_section_from_thought(event.item.thought)
            self.post_message(ThoughtSelected(event.item.thought))
    
    def action_cursor_down(self) -> None:
        """Override cursor down to ensure right panel updates."""
        if self._nodes:  # Ensure there are nodes before navigating
            super().action_cursor_down()
            self._send_current_selection()
    
    def action_cursor_up(self) -> None:
        """Override cursor up to ensure right panel updates."""
        if self._nodes:  # Ensure there are nodes before navigating
            super().action_cursor_up()
            self._send_current_selection()
    
    def _send_current_selection(self) -> None:
        """Send selection message for current highlighted item."""
        if self.highlighted_child and isinstance(self.highlighted_child, ThoughtItem):
            self.post_message(ThoughtSelected(self.highlighted_child.thought))
    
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
        # Always set current section (this determines which section stays expanded)
        if self.current_section != section_name:
            self.current_section = section_name
            self.refresh_display()
        
        # Find and jump to the section
        for title, position in self.section_headers:
            if title == section_name:
                # Jump to first thought after the header (position + 1)
                if position + 1 < len(self._nodes):
                    self.index = position + 1
                break
    
    def _set_current_section_from_thought(self, thought: ThoughtWithInteractions) -> None:
        """Set current_section based on which section this thought belongs to."""
        if not self.dashboard_data:
            return
            
        # Check which section this thought belongs to
        if thought in self.dashboard_data.today:
            self.current_section = "Today"
        elif thought in self.dashboard_data.yesterday:
            self.current_section = "Yesterday"  
        elif thought in self.dashboard_data.this_week:
            self.current_section = "This Week"
        elif thought in self.dashboard_data.older:
            self.current_section = "Older"

    def _detect_current_section_from_thought(self, thought: ThoughtWithInteractions) -> None:
        """Detect which section a thought belongs to and update current_section."""
        if not self.dashboard_data or self.all_expanded:
            return
            
        # Check which section this thought belongs to
        new_section = None
        if thought in self.dashboard_data.today:
            new_section = "Today"
        elif thought in self.dashboard_data.yesterday:
            new_section = "Yesterday"  
        elif thought in self.dashboard_data.this_week:
            new_section = "This Week"
        elif thought in self.dashboard_data.older:
            new_section = "Older"
            
        # If section changed and we're in collapsed mode, refresh to show only new section
        if new_section and new_section != self.current_section and not self.all_expanded:
            # Store current thought before changing sections
            current_thought = thought
            self.current_section = new_section
            self.refresh_display()
            # Restore selection to the same thought
            self.call_after_refresh(self._restore_selection_after_refresh, current_thought)
    
    def action_toggle_expand_all(self) -> None:
        """Toggle expand/collapse all sections."""
        # Store the currently selected thought ID
        selected_thought_id = None
        
        if self.highlighted_child and isinstance(self.highlighted_child, ThoughtItem):
            selected_thought_id = self.highlighted_child.thought.thought.id
            
            # When collapsing, set current_section to whichever section this thought belongs to
            if self.all_expanded:  # Currently expanded, about to collapse, so detect the section
                self._set_current_section_from_thought(self.highlighted_child.thought)
        
        # Toggle the expansion state
        self.all_expanded = not self.all_expanded
        
        # Refresh display with new expansion state
        self.refresh_display()
        
        # Try to restore selection to same thought
        if selected_thought_id:
            # Use call_after_refresh to ensure ListView is fully updated
            self.call_after_refresh(self._restore_to_thought_id, selected_thought_id)
        else:
            # If no specific thought to restore, select first available thought
            self.call_after_refresh(lambda: self._auto_select_first_available())
    
    def _auto_select_first(self, thought: ThoughtWithInteractions) -> None:
        """Auto-select the first thought by setting ListView index."""
        # Find the first ThoughtItem and set it as selected
        for i, item in enumerate(self._nodes):
            if isinstance(item, ThoughtItem):
                self.index = i
                # This should trigger the highlight event, but let's also send message directly
                self.post_message(ThoughtSelected(thought))
                break
    
    def _restore_selection_after_refresh(self, target_thought: ThoughtWithInteractions) -> None:
        """Restore selection to a specific thought after refresh."""
        self._restore_to_thought_id(target_thought.thought.id)
    
    def _auto_select_first_available(self) -> None:
        """Select the first available thought item."""
        for i, item in enumerate(self._nodes):
            if isinstance(item, ThoughtItem):
                self.index = i
                # Ensure the selection message is sent to update right panel
                self.post_message(ThoughtSelected(item.thought))
                break
    
    def _restore_to_thought_id(self, thought_id: str) -> None:
        """Restore selection to a thought by its ID."""
        for i, item in enumerate(self._nodes):
            if isinstance(item, ThoughtItem):
                if item.thought.thought.id == thought_id:
                    # Set the index and force ListView to update its state
                    self.index = i
                    # Ensure the highlighting is properly applied
                    self.call_after_refresh(self._validate_and_send_selection, thought_id)
                    return
        # If not found, select first available
        self._auto_select_first_available()
    
    def _validate_and_send_selection(self, expected_thought_id: str) -> None:
        """Validate selection and send message after restoration."""
        # Verify we have the correct thought selected
        if (self.highlighted_child and 
            isinstance(self.highlighted_child, ThoughtItem) and 
            self.highlighted_child.thought.thought.id == expected_thought_id):
            # Send selection message to update right panel
            self.post_message(ThoughtSelected(self.highlighted_child.thought))
        else:
            # If validation fails, try to restore again or fallback
            self._auto_select_first_available()