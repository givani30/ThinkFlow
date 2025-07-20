"""
Rich-based terminal dashboard for ThinkFlow.

Interactive dashboard with keyboard navigation using the service layer.
"""
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any
from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.rule import Rule
from rich import box
from rich.live import Live
from rich.prompt import Prompt
import sys

from ..services import (
    get_thought_service_cached, 
    service_health_check,
    DashboardData,
    ThoughtWithInteractions,
    SearchRequest
)
from ..config import get_config


class DashboardApp:
    """Rich-based interactive dashboard application."""
    
    def __init__(self):
        self.console = Console()
        self.thought_service = get_thought_service_cached()
        self.config = get_config()
        
        # App state
        self.current_view = "dashboard"  # dashboard, search, detail
        self.selected_section = "today"  # today, yesterday, this_week, older
        self.selected_index = 0
        self.search_query = ""
        self.search_results = None
        self.dashboard_data = None
        self.detailed_thought = None
        
        # Layout
        self.layout = Layout()
        self._setup_layout()
        
    def _setup_layout(self):
        """Setup the Rich layout structure."""
        # Create the main column layout first
        self.layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        # Then split the main area into sidebar and content
        self.layout["main"].split_row(
            Layout(name="sidebar", ratio=1),
            Layout(name="content", ratio=3)
        )
    
    def run(self):
        """Run the interactive dashboard."""
        try:
            # Clear screen first
            self.console.clear()
            
            # Initialize data and display
            self._refresh_data()
            self._update_display()
            self.console.print(self.layout)
            
            # Simple approach: use getch-like functionality
            while True:
                try:
                    char = self._get_char()
                    if not self._handle_key(char):
                        break
                        
                except KeyboardInterrupt:
                    break
                except EOFError:
                    break
                        
        except Exception as e:
            self.console.print(f"[red]Dashboard error: {e}[/red]")
    
    def _get_char(self):
        """Get a single character from stdin with proper terminal handling."""
        try:
            import termios, tty
            if sys.stdin.isatty():
                # Real terminal - use raw mode
                old_settings = termios.tcgetattr(sys.stdin)
                try:
                    tty.setraw(sys.stdin.fileno())
                    char = sys.stdin.read(1)
                    
                    # Handle arrow keys and escape sequences
                    if char == '\x1b':
                        try:
                            char += sys.stdin.read(2)
                        except:
                            pass
                    
                    return char
                finally:
                    termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
            else:
                # Not a real terminal - use input with prompt
                response = input("\nCommand (q to quit): ").strip().lower()
                return response[0] if response else ''
                
        except (ImportError, OSError):
            # Fallback for systems without termios
            response = input("\nCommand (q to quit): ").strip().lower()
            return response[0] if response else ''
    
    def _redraw(self):
        """Redraw the dashboard with minimal flicker."""
        # Update layout components
        self._update_display()
        
        # Clear and redraw (Rich handles this efficiently)
        self.console.clear()
        self.console.print(self.layout)
    
    def _handle_key(self, key: str) -> bool:
        """Handle keyboard input. Returns False to quit."""
        if key.lower() == 'q':
            return False
        elif key.lower() == 'h':
            self._show_help()
            return True
        elif key.lower() == 'r':
            self._refresh_data()
            self._redraw()
        elif key.lower() == '/':
            self._start_search()
        elif key in ['j'] or key == '\x1b[B':  # Down arrow or j
            self._move_selection(1)
            self._redraw()
        elif key in ['k'] or key == '\x1b[A':  # Up arrow or k
            self._move_selection(-1)
            self._redraw()
        elif key in ['l', '\n', '\r'] or key == '\x1b[C':  # Right arrow, l, or Enter
            self._open_selected_thought()
            if self.current_view == "detail":
                self._redraw()
        elif key in ['1', '2', '3', '4']:
            self._switch_section(key)
            self._redraw()
        elif key == '\x1b':  # ESC key alone
            self._escape_pressed()
            self._redraw()
        elif key.lower() == 'd':
            self._delete_selected_thought()
        elif self.current_view == "search":
            if key in ['\n', '\r']:  # Enter in search
                self._open_selected_search_result()
                if self.current_view == "detail":
                    self._redraw()
        elif self.current_view == "detail":
            if key in ['h'] or key == '\x1b[D':  # Left arrow or h
                self._back_to_dashboard()
                self._redraw()
            elif key.lower() == 'e':
                self._edit_current_thought()
            elif key.lower() == 'd':
                self._delete_current_thought()
        
        return True
    
    def _refresh_data(self):
        """Refresh dashboard data from service."""
        try:
            self.dashboard_data = self.thought_service.get_dashboard_data()
            if self.current_view == "search" and self.search_query:
                self._perform_search()
        except Exception as e:
            self.console.print(f"[red]Error refreshing data: {e}[/red]")
    
    def _update_display(self):
        """Update the Rich layout with current state."""
        self.layout["header"].update(self._render_header())
        self.layout["sidebar"].update(self._render_sidebar())
        self.layout["content"].update(self._render_content())
        self.layout["footer"].update(self._render_footer())
    
    def _render_header(self) -> Panel:
        """Render the header panel."""
        health = service_health_check()
        service_status = "🟢" if health['local_service']['healthy'] else "🔴"
        
        if health['container_service']['healthy']:
            service_status += "🟢"
        
        header_text = Text("ThinkFlow Dashboard", style="bold blue")
        header_text.append(f" {service_status}", style="dim")
        
        if self.dashboard_data:
            header_text.append(f" | Total: {self.dashboard_data.total_count}", style="dim")
        
        return Panel(
            Align.center(header_text),
            style="blue",
            box=box.SIMPLE,
            padding=(0, 1)
        )
    
    def _render_sidebar(self) -> Panel:
        """Render the sidebar with sections."""
        if not self.dashboard_data:
            return Panel("Loading...", title="Sections")
        
        table = Table(show_header=False, box=None, padding=(0, 1))
        table.add_column("", style="dim")
        table.add_column("", justify="right", style="dim")
        
        sections = [
            ("today", "Today", len(self.dashboard_data.today)),
            ("yesterday", "Yesterday", len(self.dashboard_data.yesterday)),
            ("this_week", "This Week", len(self.dashboard_data.this_week)),
            ("older", "Older", len(self.dashboard_data.older))
        ]
        
        for i, (key, label, count) in enumerate(sections, 1):
            style = "bold cyan" if self.selected_section == key else "white"
            marker = "→ " if self.selected_section == key else "  "
            table.add_row(f"{marker}{i}. {label}", str(count), style=style)
        
        return Panel(table, title="Sections", style="blue")
    
    def _render_content(self) -> Panel:
        """Render the main content area."""
        if self.current_view == "dashboard":
            return self._render_dashboard_content()
        elif self.current_view == "search":
            return self._render_search_content()
        elif self.current_view == "detail":
            return self._render_detail_content()
        else:
            return Panel("Unknown view", style="red")
    
    def _render_dashboard_content(self) -> Panel:
        """Render dashboard thoughts list."""
        if not self.dashboard_data:
            return Panel("Loading dashboard data...", title="Thoughts")
        
        # Get current section thoughts
        section_data = getattr(self.dashboard_data, self.selected_section, [])
        
        if not section_data:
            empty_msg = f"No thoughts in {self.selected_section.replace('_', ' ').title()}"
            return Panel(Align.center(empty_msg, vertical="middle"), 
                        title=f"{self.selected_section.replace('_', ' ').title()}")
        
        table = Table(show_header=True, box=box.SIMPLE)
        table.add_column("", width=2)  # Selection marker
        table.add_column("Time", style="dim", width=12)
        table.add_column("Source", width=8)
        table.add_column("Content", ratio=1)
        table.add_column("AI", width=4, justify="center")
        
        for i, thought_data in enumerate(section_data):
            thought = thought_data.thought
            is_selected = i == self.selected_index
            marker = "→" if is_selected else ""
            style = "bold cyan" if is_selected else "white"
            
            # Format timestamp
            time_str = thought.timestamp.strftime("%H:%M")
            
            # Truncate content
            content = thought.content[:60] + "..." if len(thought.content) > 60 else thought.content
            
            # AI interactions indicator
            ai_count = len(thought_data.interactions)
            ai_indicator = f"({ai_count})" if ai_count > 0 else ""
            
            table.add_row(
                marker, time_str, thought.source, content, ai_indicator,
                style=style
            )
        
        title = f"{self.selected_section.replace('_', ' ').title()} ({len(section_data)})"
        return Panel(table, title=title, style="blue")
    
    def _render_search_content(self) -> Panel:
        """Render search results."""
        if not self.search_results:
            return Panel(f"Search: {self.search_query}\nNo results found.", title="Search Results")
        
        table = Table(show_header=True, box=box.SIMPLE)
        table.add_column("", width=2)
        table.add_column("Date", width=10)
        table.add_column("Source", width=8)
        table.add_column("Content", ratio=1)
        
        for i, thought_data in enumerate(self.search_results.thoughts):
            thought = thought_data.thought
            is_selected = i == self.selected_index
            marker = "→" if is_selected else ""
            style = "bold cyan" if is_selected else "white"
            
            date_str = thought.timestamp.strftime("%m/%d")
            content = thought.content[:70] + "..." if len(thought.content) > 70 else thought.content
            
            table.add_row(marker, date_str, thought.source, content, style=style)
        
        title = f"Search: '{self.search_query}' ({self.search_results.total_count} results, {self.search_results.execution_time_ms:.1f}ms)"
        return Panel(table, title=title, style="green")
    
    def _render_detail_content(self) -> Panel:
        """Render detailed thought view."""
        if not self.detailed_thought:
            return Panel("No thought selected", title="Detail View")
        
        thought = self.detailed_thought.thought
        
        # Create content sections
        content_text = Text()
        content_text.append("Content:\n", style="bold")
        content_text.append(thought.content)
        content_text.append("\n\n")
        
        # Metadata
        content_text.append("Metadata:\n", style="bold")
        content_text.append(f"ID: {thought.id}\n", style="dim")
        content_text.append(f"Timestamp: {thought.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n", style="dim")
        content_text.append(f"Source: {thought.source}\n", style="dim")
        content_text.append(f"Device: {thought.device}\n", style="dim")
        
        if thought.language:
            content_text.append(f"Language: {thought.language}", style="dim")
            if thought.confidence:
                content_text.append(f" (confidence: {thought.confidence:.3f})", style="dim")
            content_text.append("\n")
        
        if thought.word_count:
            content_text.append(f"Word count: {thought.word_count}\n", style="dim")
        
        if thought.processing_time:
            content_text.append(f"Processing time: {thought.processing_time:.2f}s\n", style="dim")
        
        # AI Interactions
        if self.detailed_thought.interactions:
            content_text.append(f"\nAI Interactions ({len(self.detailed_thought.interactions)}):\n", style="bold")
            for i, interaction in enumerate(self.detailed_thought.interactions, 1):
                content_text.append(f"{i}. {interaction.llm_model} - {interaction.timestamp.strftime('%H:%M')}\n", style="cyan")
                content_text.append(f"   {interaction.response_text[:100]}...\n", style="dim")
        
        return Panel(content_text, title=f"Thought Detail", style="yellow")
    
    def _render_footer(self) -> Panel:
        """Render the footer with help."""
        if self.current_view == "dashboard":
            help_text = "Commands: j/k (navigate) | 1-4 (sections) | enter (detail) | /query (search) | r (refresh) | q (quit)"
        elif self.current_view == "search":
            help_text = "Commands: j/k (navigate) | enter (detail) | back (return) | q (quit)"
        elif self.current_view == "detail":
            help_text = "Commands: back (return) | e (edit) | d (delete) | q (quit)"
        else:
            help_text = "Commands: q (quit)"
        
        return Panel(
            Text(help_text, style="dim"),
            style="dim",
            box=box.SIMPLE,
            padding=(0, 1)
        )
    
    # Navigation methods
    def _move_selection(self, delta: int):
        """Move selection within current section."""
        if not self.dashboard_data:
            return
        
        section_data = getattr(self.dashboard_data, self.selected_section, [])
        if not section_data:
            return
        
        self.selected_index = max(0, min(len(section_data) - 1, self.selected_index + delta))
    
    def _move_search_selection(self, delta: int):
        """Move selection in search results."""
        if not self.search_results or not self.search_results.thoughts:
            return
        
        self.selected_index = max(0, min(len(self.search_results.thoughts) - 1, self.selected_index + delta))
    
    def _switch_section(self, key: str):
        """Switch to different time section."""
        sections = ["today", "yesterday", "this_week", "older"]
        section_index = int(key) - 1
        
        if 0 <= section_index < len(sections):
            self.selected_section = sections[section_index]
            self.selected_index = 0
    
    def _open_selected_thought(self):
        """Open the currently selected thought in detail view."""
        if not self.dashboard_data:
            return
        
        section_data = getattr(self.dashboard_data, self.selected_section, [])
        if 0 <= self.selected_index < len(section_data):
            self.detailed_thought = section_data[self.selected_index]
            self.current_view = "detail"
    
    def _open_selected_search_result(self):
        """Open selected search result in detail view."""
        if not self.search_results or not self.search_results.thoughts:
            return
        
        if 0 <= self.selected_index < len(self.search_results.thoughts):
            self.detailed_thought = self.search_results.thoughts[self.selected_index]
            self.current_view = "detail"
    
    def _back_to_dashboard(self):
        """Return to dashboard view."""
        self.current_view = "dashboard"
        self.detailed_thought = None
    
    def _escape_pressed(self):
        """Handle escape key."""
        if self.current_view == "search":
            self.current_view = "dashboard"
            self.search_results = None
            self.search_query = ""
            self.selected_index = 0
        elif self.current_view == "detail":
            self._back_to_dashboard()
    
    def _start_search(self):
        """Start search mode."""
        try:
            query = self.console.input("\n[cyan]Search query[/cyan]: ").strip()
            if query:
                self.search_query = query
                self._perform_search()
                self.current_view = "search"
                self.selected_index = 0
                self._redraw()
        except KeyboardInterrupt:
            pass  # User cancelled
    
    def _perform_search(self):
        """Perform search using the service layer."""
        if not self.search_query:
            return
        
        try:
            search_request = SearchRequest(query=self.search_query, limit=50)
            self.search_results = self.thought_service.search_thoughts(search_request)
        except Exception as e:
            self.console.print(f"[red]Search error: {e}[/red]")
    
    def _delete_selected_thought(self):
        """Delete the currently selected thought."""
        # TODO: Implement confirmation dialog and deletion
        pass
    
    def _delete_current_thought(self):
        """Delete the currently viewed thought."""
        # TODO: Implement confirmation dialog and deletion
        pass
    
    def _edit_current_thought(self):
        """Edit the currently viewed thought."""
        # TODO: Implement external editor integration
        pass
    
    def _show_help(self):
        """Show help dialog."""
        help_content = """
[bold cyan]ThinkFlow Dashboard Help[/bold cyan]

[bold]Navigation:[/bold]
  j/k or ↑/↓     Move selection up/down
  h/l or ←/→     Navigate back/forward in views
  Enter          Open detailed view
  Esc            Go back/cancel

[bold]Sections:[/bold]
  1-4            Switch between time sections
                 (1: Today, 2: Yesterday, 3: This Week, 4: Older)

[bold]Actions:[/bold]
  /              Start search
  r              Refresh data
  d              Delete thought (with confirmation)
  e              Edit thought (in detail view)

[bold]General:[/bold]
  h              Show this help
  q              Quit dashboard

[dim]Press any key to continue...[/dim]
"""
        self.console.print(Panel(help_content, title="Help", style="cyan"))
        try:
            sys.stdin.read(1)  # Wait for any key
        except:
            pass


def dashboard_command():
    """Entry point for the dashboard command."""
    app = DashboardApp()
    app.run()