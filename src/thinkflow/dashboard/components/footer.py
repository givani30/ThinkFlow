"""
Footer component for the split-panel dashboard.

Displays navigation hints, current state, and system status.
"""

from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich import box
from typing import Optional

from ..state import DashboardState


class FooterComponent:
    """Renders the dashboard footer with navigation and status."""
    
    def render(self, state: DashboardState) -> Panel:
        """Render the complete footer panel based on current state."""
        
        # First line: Navigation hints based on current view/mode
        line1 = self._render_navigation_hints(state)
        
        # Second line: Current state and system status
        line2 = self._render_status_line(state)
        
        # Combine lines
        footer_content = Text()
        footer_content.append_text(line1)
        footer_content.append("\n")
        footer_content.append_text(line2)
        
        return Panel(
            Align.center(footer_content),
            style="dim",
            box=box.SIMPLE,
            padding=(0, 1)
        )
    
    def _render_navigation_hints(self, state: DashboardState) -> Text:
        """Render navigation hints based on current mode."""
        text = Text()
        text.append("Navigate: ", style="dim")
        text.append("j/k/↕", style="bold cyan")
        text.append(" • Select: ", style="dim")
        text.append("Enter/→", style="bold cyan")
        text.append(" • Filter: ", style="dim")
        text.append("1-6", style="bold cyan")
        text.append(" • AI: ", style="dim")
        text.append("e/c/s", style="bold cyan")
        
        return text
    
    def _render_status_line(self, state: DashboardState) -> Text:
        """Render current state and system status."""
        text = Text()
        
        # Current mode and panel
        text.append("Mode: ", style="dim")
        text.append(state.current_mode.title(), style="bold")
        text.append(" • Panel: ", style="dim")
        text.append(state.current_panel.title(), style="bold cyan")
        
        # Current selection info
        if state.dashboard_data:
            section_data = getattr(state.dashboard_data, state.selected_section, [])
            if section_data:
                text.append(" • Selection: ", style="dim")
                text.append(f"{state.selected_index + 1}/{len(section_data)}", style="bold")
                text.append(f" {state.selected_section.upper()}", style="dim")
        
        # System status
        text.append(" • Sync: ", style="dim")
        text.append("2m ago", style="green")  # Static for Phase 1
        text.append(" • ", style="dim")
        text.append("?", style="bold cyan")
        text.append(": Help", style="dim")
        
        return text