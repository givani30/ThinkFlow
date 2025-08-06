"""
Header and footer components for the ThinkFlow dashboard.
"""

from textual.widgets import Static
from textual.containers import Horizontal
from textual.reactive import reactive
from rich.text import Text


class ThinkFlowHeader(Static):
    """Custom header with app info and status."""
    
    thought_count = reactive(0)
    current_filter = reactive("All")
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.classes = "header-content"
    
    def compose(self):
        """Compose the header."""
        with Horizontal():
            yield Static("📝 ThinkFlow", classes="app-title")
            yield Static("🟢 Local", classes="status-indicator")
            yield Static("Search: _______", classes="search-box")
            yield Static("Filter: All", classes="filter-indicator", id="filter_display")
    
    def update_status(self, thought_count: int, filter_name: str = "All"):
        """Update header status information."""
        # Update app title with thought count
        title_widget = self.query_one(".app-title", Static)
        title_widget.update(f"📝 ThinkFlow ({thought_count})")
        
        # Update filter indicator
        filter_widget = self.query_one("#filter_display", Static)
        filter_widget.update(f"Filter: {filter_name}")
        
        # Store reactive values
        self.thought_count = thought_count
        self.current_filter = filter_name
    
    def watch_thought_count(self, count: int) -> None:
        """React to thought count changes."""
        title_widget = self.query_one(".app-title", Static)
        title_widget.update(f"📝 ThinkFlow ({count})")
    
    def watch_current_filter(self, filter_name: str) -> None:
        """React to filter changes."""
        filter_widget = self.query_one("#filter_display", Static)
        filter_widget.update(f"Filter: {filter_name}")


class ThinkFlowFooter(Static):
    """Custom footer with context-aware shortcuts."""
    
    current_panel = reactive("left")
    current_mode = reactive("browse")
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.classes = "footer-content"
    
    def compose(self):
        """Compose the footer."""
        yield Static(self._get_shortcuts_text(), classes="shortcuts-text")
    
    def on_mount(self):
        """Called when the footer is mounted."""
        self.update_shortcuts()
    
    def _get_shortcuts_text(self) -> str:
        """Generate shortcuts text based on current context."""
        if self.current_mode == "filter":
            return "1-6:select filter • f/Esc:exit filter • q:quit"
        elif self.current_panel == "left":
            return "j/k:navigate • Enter:select • f:filter • Space:expand • Tab:switch • q:quit"
        else:  # right panel
            return "e:edit • d:delete • t:tags • x:export • Tab:switch • q:quit"
    
    def update_context(self, panel: str = "left", mode: str = "browse"):
        """Update footer based on current context."""
        self.current_panel = panel
        self.current_mode = mode
        self.update_shortcuts()
    
    def update_shortcuts(self):
        """Update the shortcuts display."""
        try:
            shortcuts_widget = self.query_one(".shortcuts-text", Static)
            shortcuts_widget.update(self._get_shortcuts_text())
        except Exception:
            # Widget not mounted yet, ignore
            pass
    
    def watch_current_panel(self, panel: str) -> None:
        """React to panel changes."""
        self.update_shortcuts()
    
    def watch_current_mode(self, mode: str) -> None:
        """React to mode changes."""
        self.update_shortcuts()