"""
Textual-based ThinkFlow dashboard application.

A clean, reactive implementation of the ThinkFlow dashboard using Textual's built-in functionality.
"""

from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.widgets import Header, Footer
from textual.reactive import reactive
from typing import Optional

from .textual_components import (
    ThoughtBrowser, 
    ThoughtDetail, 
    FilterModal
)
from .textual_components.thought_browser import ThoughtSelected
from ..services import get_thought_service_cached, DashboardData


class ThinkFlowApp(App):
    """Textual-based ThinkFlow dashboard application."""
    
    CSS_PATH = "thinkflow.tcss"
    
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("tab", "focus_next", "Switch Panel"),  
        ("shift+tab", "focus_previous", "Switch Panel"),
        ("r", "refresh", "Refresh"),
        ("f", "toggle_filter", "Filter"),
        ("question_mark", "help", "Help"),
    ]
    
    # Reactive state - let Textual manage this
    current_filter = reactive("all")
    dashboard_data = reactive(None)
    
    def __init__(self):
        super().__init__()
        self._thought_service = None
    
    @property 
    def thought_service(self):
        """Get cached thought service instance."""
        if self._thought_service is None:
            self._thought_service = get_thought_service_cached()
        return self._thought_service
    
    def compose(self) -> ComposeResult:
        """Create the dashboard layout."""
        yield Header()
        
        with Horizontal(id="main"):
            yield ThoughtBrowser(id="thought_browser")
            yield ThoughtDetail(id="thought_detail") 
            
        yield Footer()
    
    def on_mount(self) -> None:
        """Initialize the dashboard."""
        self.load_thoughts()
    
    def watch_dashboard_data(self, dashboard_data: Optional[DashboardData]) -> None:
        """React to dashboard data changes."""
        if dashboard_data is None:
            return
            
        # Update browser
        browser = self.query_one("#thought_browser", ThoughtBrowser)
        self.call_later(browser.update_thoughts, dashboard_data)
        
        # Update app title with thought count
        total_thoughts = (len(dashboard_data.today) + 
                         len(dashboard_data.yesterday) +
                         len(dashboard_data.this_week) + 
                         len(dashboard_data.older))
        
        self.title = f"ThinkFlow Dashboard ({total_thoughts} thoughts)"
        self.sub_title = f"Filter: {self.current_filter.title()}"
    
    def watch_current_filter(self, filter_name: str) -> None:
        """React to filter changes."""
        # Update browser filter
        browser = self.query_one("#thought_browser", ThoughtBrowser)
        browser.set_filter(filter_name)
        
        # Update subtitle
        self.sub_title = f"Filter: {filter_name.title()}"
    
    def load_thoughts(self) -> None:
        """Load thoughts from service."""
        try:
            self.dashboard_data = self.thought_service.get_dashboard_data()
        except Exception as e:
            self.notify(f"Error loading thoughts: {e}", severity="error")
    
    def on_thought_selected(self, message: ThoughtSelected) -> None:
        """Handle thought selection from browser."""
        # Update detail panel with the selected thought
        detail = self.query_one("#thought_detail", ThoughtDetail)
        detail.on_thought_selected(message)
    
    def action_refresh(self) -> None:
        """Refresh dashboard data."""
        self.load_thoughts()
        self.notify("Dashboard refreshed")
    
    def action_toggle_filter(self) -> None:
        """Show filter modal."""
        def handle_filter_result(filter_name: str | None):
            if filter_name:
                self.current_filter = filter_name
                self.notify(f"Filter: {filter_name.title()}")
        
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