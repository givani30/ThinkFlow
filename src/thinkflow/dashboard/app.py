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
            Layout(name="footer", size=3)
        )
        
        # Split main area into left (60%) and right (40%) panels
        self.layout["main"].split_row(
            Layout(name="left_panel", ratio=3),  # 60%
            Layout(name="right_panel", ratio=2)  # 40%
        )
    
    def run(self):
        """Run the interactive dashboard."""
        try:
            # Clear screen and initialize
            self.console.clear()
            self.console.print("")  # Top padding
            
            # Load initial data
            self._refresh_data()
            
            # Update display first
            self._update_display()
            
            # Start the main loop using screen instead of Live
            with self.console.screen() as screen:
                screen.update(self.layout)
                
                while True:
                    try:
                        char = self.keyboard_handler.get_char()
                        if not self.keyboard_handler.handle_key(char):
                            break
                        
                        # Update screen only when needed
                        self._update_display()
                        screen.update(self.layout)
                        
                    except KeyboardInterrupt:
                        break
                    except EOFError:
                        # Handle EOF gracefully
                        break
                    except Exception as e:
                        self.console.print(f"[red]Input error: {e}[/red]")
                        import traceback
                        traceback.print_exc()
                        break
                        
        except Exception as e:
            self.console.print(f"[red]Dashboard error: {e}[/red]")
    
    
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
    
    def _update_live_display(self, live):
        """Update the live display using Rich's proper update method."""
        # Create a fresh layout with current state
        fresh_layout = Layout()
        
        # Split into header, body, footer (same structure as initialization)
        fresh_layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=2)
        )
        
        # Split body into left and right panels
        fresh_layout["body"].split_row(
            Layout(name="left_panel", ratio=3),  # 60%
            Layout(name="right_panel", ratio=2)  # 40%
        )
        
        # Update all components with fresh content
        fresh_layout["header"].update(
            self.header.render(self.state.dashboard_data, self.state.current_mode)
        )
        fresh_layout["left_panel"].update(
            self.left_panel.render(self.state)
        )
        fresh_layout["right_panel"].update(
            self.right_panel.render(self.state)
        )
        fresh_layout["footer"].update(
            self.footer.render(self.state)
        )
        
        # Use Rich Live's update method
        live.update(fresh_layout)
    
    def refresh_data(self):
        """Public method to refresh data (called by keyboard handler)."""
        self._refresh_data()
    
    def get_current_section_data(self):
        """Get thoughts for the currently selected section."""
        if not self.state.dashboard_data:
            return []
        return getattr(self.state.dashboard_data, self.state.selected_section, [])