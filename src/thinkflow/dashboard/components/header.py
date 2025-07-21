"""
Header component for the split-panel dashboard.

Displays app identity, service status, current mode, and global controls.
"""

from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich import box
from typing import Optional

from ...services import DashboardData


class HeaderComponent:
    """Renders the dashboard header with status and controls."""
    
    def render(self, dashboard_data: Optional[DashboardData], current_mode: str) -> Panel:
        """Render the complete header panel."""
        
        # First line: App identity and service status
        line1 = Text()
        line1.append("📝 ", style="bold")
        line1.append("ThinkFlow", style="bold bright_white")
        
        # Add thought count
        if dashboard_data:
            line1.append(f" ({dashboard_data.total_count})", style="bold cyan")
        
        # Phase 1: Static service status (KISS - no network calls during rendering)
        line1.append(" • ", style="dim")
        line1.append("Local:🟢", style="dim")
        # TODO Phase 2: Add async background health monitoring
        #   - Background task periodically updates app.state.service_health
        #   - UI renders from cached state: Container:🟢/🔴 Local:🟢/🔴
        #   - No blocking network calls in render path
        
        # Current mode
        line1.append(" • ", style="dim")
        line1.append("Mode: ", style="dim")
        line1.append(current_mode.title(), style="bold yellow")
        
        # Second line: Search and filters (static for Phase 1)
        line2 = Text()
        line2.append("🔍 Search: ", style="dim")
        line2.append("_________________", style="dim")
        line2.append(" • Filter: ", style="dim")
        line2.append("[All ▼]", style="cyan")
        line2.append(" • Sort: ", style="dim") 
        line2.append("⏰", style="yellow")
        
        # Combine lines with spacing
        header_content = Text()
        header_content.append_text(line1)
        header_content.append("\n")
        header_content.append_text(line2)
        
        return Panel(
            Align.center(header_content),
            style="bright_blue",
            box=box.SIMPLE,
            padding=(0, 1)
        )