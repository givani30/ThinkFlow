"""
Textual-based ThinkFlow dashboard application.

This module provides the main dashboard application using Textual's reactive framework,
replacing the Rich-based manual implementation with a more maintainable and feature-rich solution.
"""

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Header, Footer
from textual.binding import Binding
from textual.message import Message
from textual.reactive import reactive

from .textual_components import (
    ThoughtBrowser, 
    ThoughtDetail, 
    FilterModal,
    ThinkFlowHeader,
    ThinkFlowFooter
)
from ..services import get_thought_service_cached, DashboardData
from .state import DashboardState


class ThoughtSelected(Message):
    """Message sent when a thought is selected in the browser."""
    
    def __init__(self, thought_id: str, thought_content: str) -> None:
        self.thought_id = thought_id
        self.thought_content = thought_content
        super().__init__()


class FilterChanged(Message):
    """Message sent when filter selection changes."""
    
    def __init__(self, filter_name: str) -> None:
        self.filter_name = filter_name
        super().__init__()


class ThinkFlowApp(App):
    """Textual-based ThinkFlow dashboard application."""
    
    CSS_PATH = "thinkflow.tcss"
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("tab", "focus_next", "Switch Panel"),  
        Binding("shift+tab", "focus_previous", "Switch Panel"),
        Binding("r", "refresh", "Refresh"),
        Binding("f", "toggle_filter", "Filter"),
        Binding("question_mark", "help", "Help"),
    ]
    
    # Reactive state
    current_filter = reactive("all")
    
    def __init__(self):
        super().__init__()
        self.state = DashboardState()
        self._thought_service = None
        self.dashboard_data = None
    
    @property 
    def thought_service(self):
        """Get cached thought service instance."""
        if self._thought_service is None:
            self._thought_service = get_thought_service_cached()
        return self._thought_service
    
    def compose(self) -> ComposeResult:
        """Create the dashboard layout."""
        yield ThinkFlowHeader(id="header")
        
        with Horizontal(id="main"):
            yield ThoughtBrowser(id="thought_browser")
            yield ThoughtDetail(id="thought_detail") 
            
        yield ThinkFlowFooter(id="footer")
    
    def on_mount(self) -> None:
        """Initialize the dashboard."""
        self.load_thoughts()
    
    def load_thoughts(self) -> None:
        """Load thoughts from service."""
        try:
            self.dashboard_data = self.thought_service.get_dashboard_data()
            browser = self.query_one("#thought_browser", ThoughtBrowser)
            browser.update_thoughts(self.dashboard_data)
            
            # Update header with thought count
            header = self.query_one("#header", ThinkFlowHeader)
            total_thoughts = (len(self.dashboard_data.today) + 
                            len(self.dashboard_data.yesterday) +
                            len(self.dashboard_data.this_week) + 
                            len(self.dashboard_data.older))
            header.update_status(total_thoughts, self.current_filter.title())
            
        except Exception as e:
            self.notify(f"Error loading thoughts: {e}", severity="error")
    
    def on_thought_selected(self, message: ThoughtSelected) -> None:
        """Handle thought selection from browser."""
        self.state.selected_thought_id = message.thought_id
        
        # Update detail panel
        detail = self.query_one("#thought_detail", ThoughtDetail)
        detail.update_thought(message.thought_id, message.thought_content)
    
    def on_filter_changed(self, message: FilterChanged) -> None:
        """Handle filter changes."""
        self.current_filter = message.filter_name
        
        # Update header
        header = self.query_one("#header", ThinkFlowHeader)
        total_thoughts = self._get_total_thought_count()
        header.update_status(total_thoughts, self.current_filter.title())
        
        self.notify(f"Filter: {message.filter_name.title()}")
    
    def _get_total_thought_count(self) -> int:
        """Get total thought count from current data."""
        if not self.dashboard_data:
            return 0
        return (len(self.dashboard_data.today) + 
                len(self.dashboard_data.yesterday) +
                len(self.dashboard_data.this_week) + 
                len(self.dashboard_data.older))
    
    def action_refresh(self) -> None:
        """Refresh dashboard data."""
        self.load_thoughts()
        self.notify("Dashboard refreshed")
    
    def action_toggle_filter(self) -> None:
        """Show filter modal."""
        def handle_filter_result(filter_name: str | None):
            if filter_name:
                browser = self.query_one("#thought_browser", ThoughtBrowser)
                browser.set_filter(filter_name)
                self.post_message(FilterChanged(filter_name))
        
        self.push_screen(FilterModal(), handle_filter_result)
    
    def action_help(self) -> None:
        """Show help information."""
        help_text = (
            "ThinkFlow Dashboard Help:\n"
            "• j/k or ↑/↓: Navigate thoughts\n"
            "• Tab: Switch between panels\n"
            "• f: Open filter menu\n"
            "• Enter: Select thought\n"
            "• r: Refresh data\n"
            "• q: Quit application"
        )
        self.notify(help_text, title="Help")


def main():
    """Entry point for the Textual dashboard."""
    app = ThinkFlowApp()
    app.run()


if __name__ == "__main__":
    main()