"""
Thought browser component for the left panel of the dashboard.
"""

from textual.widgets import ListView, ListItem, Label, Collapsible
from textual.containers import Vertical
from textual.message import Message
from textual.reactive import reactive
from typing import Optional

from ...services import DashboardData, ThoughtWithInteractions


class ThoughtSelected(Message):
    """Message sent when a thought is selected."""
    
    def __init__(self, thought: ThoughtWithInteractions) -> None:
        self.thought = thought
        super().__init__()


class SectionListView(ListView):
    """A ListView for a specific time section."""
    
    def __init__(self, section_key: str, **kwargs):
        super().__init__(**kwargs)
        self.section_key = section_key
        self._thought_items = []
    
    def on_list_item_highlighted(self, event: ListView.Highlighted) -> None:
        """Handle item highlight changes - update right panel immediately."""
        self._handle_highlight(event.item)
    
    def on_list_item_selected(self, event: ListView.Selected) -> None:
        """Handle item selection - switch focus to detail panel."""
        detail_panel = self.app.query_one("#thought_detail")
        if detail_panel:
            detail_panel.focus()
    
    def _handle_highlight(self, item: ListItem) -> None:
        """Handle highlighting of items - update right panel."""
        for thought_item, thought in self._thought_items:
            if thought_item is item:
                self.post_message(ThoughtSelected(thought))
                return
    
    def action_cursor_down(self) -> None:
        """Move cursor down and update right panel."""
        # If we're at the last item, try to move to next section
        if self.index >= len(self.children) - 1:
            browser = self.parent.parent  # Get ThoughtBrowser
            if hasattr(browser, '_move_to_next_section'):
                if browser._move_to_next_section(self.section_key):
                    return  # Successfully moved to next section
        
        super().action_cursor_down()
        self._update_selection_after_move()
    
    def action_cursor_up(self) -> None:
        """Move cursor up and update right panel."""
        # If we're at the first item, try to move to previous section
        if self.index <= 0:
            browser = self.parent.parent  # Get ThoughtBrowser
            if hasattr(browser, '_move_to_previous_section'):
                if browser._move_to_previous_section(self.section_key):
                    return  # Successfully moved to previous section
        
        super().action_cursor_up()
        self._update_selection_after_move()
    
    def _update_selection_after_move(self) -> None:
        """Update right panel after cursor movement."""
        if self.highlighted_child is not None:
            self._handle_highlight(self.highlighted_child)
    
    def update_thoughts(self, thoughts: list[ThoughtWithInteractions], filter_name: str = "all"):
        """Update this section with thoughts."""
        filtered_thoughts = self._filter_thoughts(thoughts, filter_name)
        
        # Clear existing items
        self.clear()
        self._thought_items = []
        
        # Add filtered thoughts
        for thought in filtered_thoughts:
            thought_item = self._create_thought_item(thought)
            self.append(thought_item)
            self._thought_items.append((thought_item, thought))
        
        # TEMP DEBUG - notify if we added thoughts
        if filtered_thoughts:
            self.app.notify(f"Added {len(filtered_thoughts)} thoughts to {self.section_key}", timeout=1)
        
        # Auto-select first item if this section gets focus
        if filtered_thoughts and len(self._thought_items) > 0:
            self.call_later(self._auto_select_first, filtered_thoughts[0])
    
    def _auto_select_first(self, thought: ThoughtWithInteractions) -> None:
        """Auto-select the first thought if this section has focus."""
        if self.has_focus and len(self._thought_items) > 0:
            self.index = 0
            self.post_message(ThoughtSelected(thought))
    
    def _create_thought_item(self, thought: ThoughtWithInteractions) -> ListItem:
        """Create a ListItem for a thought."""
        time_str = thought.thought.timestamp.strftime("%H:%M")
        icon = "🎤" if thought.thought.source == "voice" else "📝"
        content_preview = thought.thought.content[:40]
        if len(thought.thought.content) > 40:
            content_preview += "..."
        
        display_text = f"[{time_str}] {icon} {content_preview}"
        
        return ListItem(
            Label(display_text),
            classes="thought-item"
        )
    
    def _filter_thoughts(self, thoughts: list[ThoughtWithInteractions], filter_name: str) -> list[ThoughtWithInteractions]:
        """Filter thoughts based on current filter."""
        if filter_name == "all":
            return thoughts
        elif filter_name == "voice":
            return [t for t in thoughts if t.thought.source == "voice"]
        elif filter_name == "text":
            return [t for t in thoughts if t.thought.source == "text"]
        else:
            return thoughts


class ThoughtBrowser(Vertical):
    """Left panel: browsable list of thoughts organized by time."""
    
    BINDINGS = [
        ("1", "section_today", "Today"),
        ("2", "section_yesterday", "Yesterday"),
        ("3", "section_week", "This Week"),
        ("4", "section_older", "Older"),
        ("space", "toggle_expand_all", "Expand All"),
    ]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dashboard_data: Optional[DashboardData] = None
        self.current_filter = reactive("all")
        self._sections = {}  # Store references to section ListViews
    
    def compose(self):
        """Compose the collapsible sections."""
        # Create collapsible sections for each time period  
        sections_data = [
            ("📅 TODAY", "today", True),
            ("📅 YESTERDAY", "yesterday", True),
            ("📅 THIS WEEK", "week", True),
            ("📅 OLDER", "older", True)
        ]
        
        for title, section_key, collapsed in sections_data:
            section_listview = SectionListView(section_key, id=f"section_{section_key}")
            self._sections[section_key] = section_listview
            
            yield Collapsible(
                section_listview,
                title=title,
                collapsed=False
            )
    
    def update_thoughts(self, dashboard_data: DashboardData):
        """Update with new dashboard data."""
        self.dashboard_data = dashboard_data
        self._update_sections()
    
    def _update_sections(self):
        """Update all sections with new data."""
        if not self.dashboard_data:
            return
        
        # Update each section with its thoughts
        sections_data = [
            ("today", self.dashboard_data.today),
            ("yesterday", self.dashboard_data.yesterday),
            ("week", self.dashboard_data.this_week),
            ("older", self.dashboard_data.older)
        ]
        
        first_non_empty_found = False
        for section_key, thoughts in sections_data:
            # Use stored section reference instead of query_one
            if section_key in self._sections:
                section_listview = self._sections[section_key]
                section_listview.update_thoughts(thoughts, self.current_filter)
                
                # Get filtered count for this section
                filtered_count = len(section_listview._thought_items)
                
                # Update collapsible title with count and visibility
                collapsible = section_listview.parent
                if hasattr(collapsible, 'title'):
                    title_map = {
                        "today": "📅 TODAY",
                        "yesterday": "📅 YESTERDAY", 
                        "week": "📅 THIS WEEK",
                        "older": "📅 OLDER"
                    }
                    base_title = title_map.get(section_key, section_key.upper())
                    collapsible.title = f"{base_title} ({filtered_count})"
                
                if hasattr(collapsible, 'collapsed'):
                    if filtered_count > 0:
                        # Show section and expand first non-empty one
                        collapsible.display = True
                        if not first_non_empty_found:
                            collapsible.collapsed = False  # Expand the section
                            section_listview.focus()
                            first_non_empty_found = True
                            # Debug: confirm expansion
                            self.app.notify(f"Expanded {section_key} section", timeout=1)
                        else:
                            collapsible.collapsed = True  # Keep others collapsed
                    else:
                        # Hide empty sections completely
                        collapsible.display = False
    
    def watch_current_filter(self, filter_name: str) -> None:
        """React to filter changes."""
        if self.dashboard_data:
            self._update_sections()
    
    def set_filter(self, filter_name: str):
        """Set the current filter and refresh display."""
        self.current_filter = filter_name
    
    def action_toggle_expand_all(self) -> None:
        """Toggle expand/collapse all sections."""
        # Get all collapsible widgets and toggle them
        collapsibles = self.query(Collapsible)
        if collapsibles:
            # Check if all are expanded
            all_expanded = all(not c.collapsed for c in collapsibles)
            # Toggle all to opposite state
            for collapsible in collapsibles:
                collapsible.collapsed = all_expanded
    
    def action_section_today(self) -> None:
        """Jump to Today section."""
        self._focus_section("today")
    
    def action_section_yesterday(self) -> None:
        """Jump to Yesterday section."""
        self._focus_section("yesterday")
    
    def action_section_week(self) -> None:
        """Jump to This Week section."""
        self._focus_section("week")
    
    def action_section_older(self) -> None:
        """Jump to Older section."""
        self._focus_section("older")
    
    def _focus_section(self, section_key: str):
        """Focus a specific section and expand it if needed."""
        if section_key in self._sections:
            section_listview = self._sections[section_key]
            collapsible = section_listview.parent
            
            # Expand the section if collapsed
            if hasattr(collapsible, 'collapsed'):
                collapsible.collapsed = False
            
            # Focus the section
            section_listview.focus()
    
    def _move_to_next_section(self, current_section: str) -> bool:
        """Move focus to the next non-empty section."""
        section_order = ["today", "yesterday", "week", "older"]
        try:
            current_idx = section_order.index(current_section)
            for i in range(current_idx + 1, len(section_order)):
                next_section = section_order[i]
                if (next_section in self._sections and 
                    len(self._sections[next_section]._thought_items) > 0):
                    # Expand and focus the next section
                    self._focus_section(next_section)
                    # Set cursor to first item
                    self._sections[next_section].index = 0
                    return True
        except ValueError:
            pass
        return False
    
    def _move_to_previous_section(self, current_section: str) -> bool:
        """Move focus to the previous non-empty section."""
        section_order = ["today", "yesterday", "week", "older"]
        try:
            current_idx = section_order.index(current_section)
            for i in range(current_idx - 1, -1, -1):
                prev_section = section_order[i]
                if (prev_section in self._sections and 
                    len(self._sections[prev_section]._thought_items) > 0):
                    # Expand and focus the previous section
                    self._focus_section(prev_section)
                    # Set cursor to last item
                    prev_listview = self._sections[prev_section]
                    prev_listview.index = len(prev_listview.children) - 1
                    return True
        except ValueError:
            pass
        return False