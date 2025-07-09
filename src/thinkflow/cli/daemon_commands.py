"""
Daemon management commands for ThinkFlow CLI.

This module contains commands for managing the ThinkFlow daemon.
"""

import typer
from rich.console import Console

console = Console()


def daemon_command():
    """
    Start the ThinkFlow JIT caching daemon
    """
    try:
        from ..daemon.main import main as daemon_main
        from ..config import get_config
        
        config = get_config()
        daemon_url = f"http://{config.daemon.host}:{config.daemon.port}"
        
        console.print("[blue]Starting ThinkFlow JIT caching daemon...[/blue]")
        console.print(f"[dim]The daemon will run on {daemon_url}[/dim]")
        console.print("[dim]Press Ctrl+C to stop[/dim]")
        daemon_main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Daemon stopped[/yellow]")
    except Exception as e:
        console.print(f"[red]Error starting daemon: {e}[/red]")
        raise typer.Abort()