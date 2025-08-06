"""
Main CLI application for ThinkFlow.

This module provides the main entry point for the ThinkFlow CLI with all commands
organized into logical modules.
"""

import typer
from rich.console import Console

from thinkflow.database import init_db
from ..storage.repository import ThoughtRepository
from .voice_commands import voice_command, voice_file_command, live_command
from .text_commands import capture_command, query_command
from .display_commands import show_command, today_command, list_command, search_command
from .data_commands import edit_command, delete_command
from .config_commands import config_app
from .daemon_commands import daemon_command, app as daemon_app
from .export_commands import export_app
from ..dashboard.textual_app import ThinkFlowApp

def dashboard_command():
    """Launch the Textual-based split-panel dashboard."""
    try:
        app = ThinkFlowApp()
        app.run()
    except Exception as e:
        import traceback
        console.print(f"[red]Dashboard error: {e}[/red]")
        console.print("[dim]Full traceback:[/dim]")
        traceback.print_exc()

console = Console()
app = typer.Typer()

# Add subcommands
app.add_typer(config_app, name="config")
app.add_typer(daemon_app, name="daemon")
app.add_typer(export_app, name="export")

# Initialize repository instance
thought_repo = ThoughtRepository()


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    init_db()
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())


# Text capture commands
@app.command()
def capture(content: str):
    """Capture a thought as text"""
    capture_command(content)


@app.command()
def query(
    content: str = typer.Argument(None, help="Text to query AI with"),
    preset: str = typer.Option("default", help="AI preset to use"),
    id: str = typer.Option(None, help="Thought ID to query about"),
    provider: str = typer.Option("gemini", help="LLM provider to use"),
    interactive: bool = typer.Option(False, help="Use interactive fzf selection")
):
    """Query AI with text, existing thoughts, or interactive selection"""
    query_command(content, preset, id, provider, interactive)


# Voice capture commands
@app.command()
def voice(
    max_duration: float = typer.Option(None, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """Capture a thought from voice recording"""
    voice_command(max_duration, language, force_cpu)


@app.command()
def voice_file(
    audio_path: str = typer.Argument(help="Path to audio file"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """Capture a thought from an audio file"""
    voice_file_command(audio_path, language, force_cpu)


@app.command()
def live(
    silence_timeout: float = typer.Option(None, help="Seconds of silence before auto-stop"),
    chunk_duration: float = typer.Option(None, help="Duration of chunks for live transcription"),
    max_duration: float = typer.Option(None, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """Live voice capture with real-time transcription and auto-stop"""
    live_command(silence_timeout, chunk_duration, max_duration, language, force_cpu)


# Display commands
@app.command()
def show(
    limit: int = typer.Option(10, help="Number of thoughts to display"),
    query: str = typer.Option(None, help="Search query to filter thoughts")
):
    """Display thoughts with their AI interactions in a rich format"""
    show_command(limit, query)


@app.command()
def today():
    """Display today's thoughts with their AI interactions"""
    today_command()


@app.command()
def list():
    """List all thoughts in fzf-compatible format"""
    list_command()


@app.command()
def search(query: str):
    """Search thoughts by content and display in fzf-compatible format"""
    search_command(query)


@app.command()
def dash():
    """Launch interactive Rich-based dashboard"""
    dashboard_command()


# Data management commands
@app.command()
def edit():
    """Edit a thought using fzf selection and external editor"""
    edit_command()


@app.command()
def delete():
    """Delete a thought using fzf selection with confirmation"""
    delete_command()


# Legacy daemon command for backward compatibility  
@app.command(hidden=True)
def daemon():
    """Start the ThinkFlow JIT caching daemon (legacy - use 'thinkflow daemon start')"""
    daemon_command()


if __name__ == "__main__":
    app()