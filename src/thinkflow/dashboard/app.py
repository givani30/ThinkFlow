"""
Main split-panel dashboard application.

Coordinates the UI components and handles the main application loop.
"""

import sys
from rich.console import Console
from rich.layout import Layout
from rich.live import Live

from .state import DashboardState
from .components import HeaderComponent, LeftPanelComponent, RightPanelComponent, FooterComponent
from .navigation import KeyboardHandler
from ..services import get_thought_service_cached
from ..config import get_config


class SplitPanelDashboard:
    """Main application class for the split-panel dashboard."""
    
    def __init__(self):
        self.console = Console()
        self.config = get_config()
        
        # Lazy initialization - don't load services until needed
        self._thought_service = None
        
        # Initialize state
        self.state = DashboardState()
        
        # Initialize components
        self.header = HeaderComponent()
        self.left_panel = LeftPanelComponent()
        self.right_panel = RightPanelComponent()
        self.footer = FooterComponent()
        
        # Initialize keyboard handler
        self.keyboard_handler = KeyboardHandler(self)
        
        # Setup layout
        self.layout = Layout()
        self._setup_layout()
    
    @property
    def thought_service(self):
        """Lazy-loaded thought service."""
        if self._thought_service is None:
            from ..services import get_thought_service_cached
            self._thought_service = get_thought_service_cached()
        return self._thought_service
    
    def _setup_layout(self):
        """Setup the Rich layout structure for 60/40 split."""
        # Main layout: header, main content, footer
        self.layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=2)
        )
        
        # Split main area into left (60%) and right (40%) panels
        self.layout["main"].split_row(
            Layout(name="left_panel", ratio=3),  # 60%
            Layout(name="right_panel", ratio=2)  # 40%
        )
    
    def run(self):
        """Run the interactive dashboard."""
        try:
            # Detect terminal size
            self._detect_terminal_size()
            
            # Check minimum terminal requirements
            if not self._check_terminal_requirements():
                return
            
            # Clear screen and initialize
            self.console.clear()
            self.console.print("")  # Top padding
            
            # Load initial data
            self._refresh_data()
            
            # Start the main loop
            with Live(self.layout, console=self.console, refresh_per_second=10, screen=True) as live:
                self._update_display()
                
                while True:
                    try:
                        char = self.keyboard_handler.get_char()
                        if not self.keyboard_handler.handle_key(char):
                            break
                        
                        # Update display if needed
                        self._update_display()
                        
                    except KeyboardInterrupt:
                        break
                    except EOFError:
                        break
                        
        except Exception as e:
            self.console.print(f"[red]Dashboard error: {e}[/red]")
    
    def _detect_terminal_size(self):
        """Detect and store terminal dimensions."""
        size = self.console.size
        self.state.terminal_width = size.width
        self.state.terminal_height = size.height
    
    def _check_terminal_requirements(self) -> bool:
        """Check if terminal meets minimum size requirements."""
        min_width = 120
        min_height = 30
        
        if self.state.terminal_width < min_width or self.state.terminal_height < min_height:
            self.console.print(f"[red]Terminal too small![/red]")
            self.console.print(f"Minimum required: {min_width}x{min_height}")
            self.console.print(f"Current: {self.state.terminal_width}x{self.state.terminal_height}")
            self.console.print("Please resize your terminal and try again.")
            return False
        return True
    
    def _refresh_data(self):
        """Refresh dashboard data from service."""
        try:
            self.state.dashboard_data = self.thought_service.get_dashboard_data()
            
            # Auto-select first thought if none selected
            if self.state.dashboard_data and not self.state.detailed_thought:
                self._auto_select_first_thought()
                
        except Exception as e:
            self.console.print(f"[red]Error refreshing data: {e}[/red]")
    
    def _auto_select_first_thought(self):
        """Auto-select the first available thought."""
        if not self.state.dashboard_data:
            return
        
        # Find first non-empty section
        sections = ["today", "yesterday", "this_week", "older"]
        for section in sections:
            section_data = getattr(self.state.dashboard_data, section, [])
            if section_data:
                self.state.selected_section = section
                self.state.selected_index = 0
                self.state.detailed_thought = section_data[0]
                break
    
    def _update_display(self):
        """Update all layout components with current state."""
        # Update header
        self.layout["header"].update(
            self.header.render(self.state.dashboard_data, self.state.current_mode)
        )
        
        # Update left panel
        self.layout["left_panel"].update(
            self.left_panel.render(self.state)
        )
        
        # Update right panel
        self.layout["right_panel"].update(
            self.right_panel.render(self.state)
        )
        
        # Update footer
        self.layout["footer"].update(
            self.footer.render(self.state)
        )
    
    def refresh_data(self):
        """Public method to refresh data (called by keyboard handler)."""
        self._refresh_data()
    
    def get_current_section_data(self):
        """Get thoughts for the currently selected section."""
        if not self.state.dashboard_data:
            return []
        return getattr(self.state.dashboard_data, self.state.selected_section, [])