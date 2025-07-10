"""
UI helpers for voice capture with reusable Rich components.

This module provides reusable Rich UI components to eliminate duplication
between standard and live voice capture implementations.
"""

from typing import Optional, Dict, Any, Union
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.text import Text
from rich.align import Align


def create_header_panel(
    title: str,
    subtitle: str,
    title_style: str = "bold blue",
    border_style: str = "blue"
) -> Panel:
    """
    Create a standardized header panel for voice capture modes.
    
    Args:
        title: Main title text
        subtitle: Subtitle text
        title_style: Style for the title
        border_style: Border color style
        
    Returns:
        Rich Panel with header content
    """
    content = Text(title, style=title_style) + Text(f"\n{subtitle}", style="dim")
    
    return Panel(
        Align.center(content),
        title="[bold]ThinkFlow[/bold]",
        border_style=border_style,
        padding=(1, 2)
    )


def create_transcription_panel(text: str, title: str = "📝 Transcribed Text") -> Panel:
    """
    Create a standardized panel for displaying transcription results.
    
    Args:
        text: The transcribed text to display
        title: Panel title
        
    Returns:
        Rich Panel with transcription content
    """
    transcribed_text = Text(text, style="bold white")
    
    return Panel(
        transcribed_text,
        title=f"[bold blue]{title}[/bold blue]",
        title_align="left",
        border_style="blue",
        padding=(1, 2)
    )


def create_success_summary_panel(
    result: Dict[str, Any],
    recording_time: float = 0.0,
    additional_info: Optional[Dict[str, str]] = None
) -> Panel:
    """
    Create a standardized success summary panel.
    
    Args:
        result: Transcription result dictionary
        recording_time: Recording duration in seconds
        additional_info: Optional additional information to display
        
    Returns:
        Rich Panel with success summary
    """
    # Build summary text
    text_preview = result.get("text", "")
    if len(text_preview) > 50:
        text_preview = text_preview[:50] + "..."
    
    summary_parts = [
        Text("📝 Transcription: ", style="bold"),
        Text(f'"{text_preview}"', style="white"),
        "\n",
        Text("🌍 Language: ", style="bold"),
        Text(f'{result.get("language", "unknown")} ({result.get("language_probability", result.get("confidence", 0.0)):.1%} confidence)', style="cyan"),
        "\n",
        Text("⚡ Speed: ", style="bold"),
        Text(f'{result.get("speed_ratio", 0.0):.1f}x real-time', style="green"),
    ]
    
    # Add timing information
    if recording_time > 0:
        summary_parts.extend([
            "\n",
            Text("⏱️  Times: ", style="bold"),
            Text(f'Recording: {recording_time:.1f}s, Transcription: {result.get("transcription_time", result.get("processing_time", 0.0)):.1f}s', style="blue")
        ])
    elif result.get("processing_time"):
        summary_parts.extend([
            "\n",
            Text("⏱️  Processing: ", style="bold"),
            Text(f'{result.get("processing_time", 0.0):.1f}s', style="blue")
        ])
    
    # Add any additional information
    if additional_info:
        for key, value in additional_info.items():
            summary_parts.extend([
                "\n",
                Text(f"{key}: ", style="bold"),
                Text(value, style="white")
            ])
    
    summary_text = Text.assemble(*summary_parts)
    
    return Panel(
        summary_text,
        title="[bold green]✅ Success Summary[/bold green]",
        border_style="green",
        padding=(1, 2)
    )


def create_live_capture_panel(
    live_sentence: str = "",
    duration: float = 0.0,
    max_duration: float = 300.0,
    silence_timeout: float = 2.0,
    is_recording: bool = False,
    has_speech: bool = False,
    silent_chunks: int = 0,
    status_message: str = ""
) -> Panel:
    """
    Create a dynamic panel for live voice capture display.
    
    Args:
        live_sentence: Current live transcription text
        duration: Current recording duration
        max_duration: Maximum recording duration
        silence_timeout: Silence timeout setting
        is_recording: Whether currently recording
        has_speech: Whether speech is detected
        silent_chunks: Number of silent chunks detected
        status_message: Status message to display
        
    Returns:
        Rich Panel for live capture display
    """
    if is_recording:
        title_style = "bold red"
        title_text = "🔴 Recording"
        
        if live_sentence:
            content = Text(f"💬 {live_sentence}", justify="left")
        else:
            content = Text("...", style="dim", justify="center")
        
        status_icon = "🎤" if has_speech else f"⏸️ {silent_chunks * 0.1:.1f}s"
        subtitle_message = f"{status_icon} Duration: {duration:.1f}s / {max_duration:.0f}s"
    else:
        title_style = "bold blue"
        title_text = "🔵 Standby"
        content = Text(status_message, justify="center", style="cyan")
        subtitle_message = f"Will stop after {silence_timeout:.1f}s of silence."

    panel_content = Align.center(content, vertical="middle", height=3)
    
    return Panel(
        panel_content,
        title=f"[{title_style}]{title_text}[/]",
        subtitle=f"[dim]{subtitle_message}[/dim]",
        border_style="blue",
        padding=(1, 2),
    )


def create_recording_progress_panel(
    duration: float,
    max_duration: float,
    chunk_count: int
) -> Panel:
    """
    Create a panel for standard recording progress display.
    
    Args:
        duration: Current recording duration
        max_duration: Maximum recording duration
        chunk_count: Number of audio chunks captured
        
    Returns:
        Rich Panel for recording progress
    """
    progress_text = Text("🔴 Recording... Press ENTER to stop", style="bold red")
    duration_text = Text(f"⏱️  Duration: {duration:.1f}s", style="blue")
    
    # Warning when near max duration
    if duration > max_duration * 0.9:
        duration_text.style = "bold yellow"
    
    max_text = Text(f"📏 Max: {max_duration}s", style="dim")
    
    display_text = Text.assemble(
        progress_text, "\n",
        duration_text, "\n",
        max_text
    )
    
    return Panel(
        Align.center(display_text),
        title="[bold red]🎤 Recording in Progress[/bold red]",
        border_style="red",
        padding=(1, 2)
    )


def create_completion_panel(duration: float, chunk_count: int) -> Panel:
    """
    Create a panel for recording completion display.
    
    Args:
        duration: Total recording duration
        chunk_count: Total number of audio chunks captured
        
    Returns:
        Rich Panel for completion display
    """
    content = Text.assemble(
        Text("✅ Recording Complete!", style="bold green"),
        Text(f"\n⏱️  Duration: {duration:.1f}s", style="blue"),
        Text(f"\n📊 {chunk_count} audio chunks captured", style="dim")
    )
    
    return Panel(
        Align.center(content),
        title="[bold green]🎤 Recording Finished[/bold green]",
        border_style="green",
        padding=(1, 2)
    )


def show_transcription_result(
    console: Console,
    text: str,
    auto_saved: bool = True,
    title: str = "📝 Transcribed Text"
) -> None:
    """
    Display transcription result with consistent formatting.
    
    Args:
        console: Rich console for output
        text: Transcribed text to display
        auto_saved: Whether the text was automatically saved
        title: Panel title
    """
    console.print()
    console.print(create_transcription_panel(text, title))
    
    if auto_saved:
        console.print("✅ [green]Thought saved automatically![/green]")


def show_success_summary(
    console: Console,
    result: Dict[str, Any],
    recording_time: float = 0.0,
    additional_info: Optional[Dict[str, str]] = None
) -> None:
    """
    Display success summary with consistent formatting.
    
    Args:
        console: Rich console for output
        result: Transcription result dictionary
        recording_time: Recording duration in seconds
        additional_info: Optional additional information to display
    """
    console.print()
    console.print(create_success_summary_panel(result, recording_time, additional_info))


def show_live_success_summary(
    console: Console,
    metadata: Dict[str, Any]
) -> None:
    """
    Display success summary specifically for live capture.
    
    Args:
        console: Rich console for output
        metadata: Capture metadata dictionary
    """
    summary_text = Text.assemble(
        Text("✅ Thought Captured Successfully!", style="bold green"),
        "\n",
        Text("🌍 Language: ", style="bold"),
        Text(f'{metadata.get("language", "n/a")} ({metadata.get("language_confidence", 0.0):.1%} confidence)', style="cyan"),
        "\n",
        Text("⚡ Speed: ", style="bold"),
        Text(f'{metadata.get("speed_ratio", 0.0):.1f}x real-time', style="green"),
        "\n",
        Text("⏱️  Times: ", style="bold"),
        Text(f'Total: {metadata.get("total_recording_time", 0.0):.1f}s, Transcription: {metadata.get("processing_time", 0.0):.1f}s', style="blue")
    )
    
    summary_panel = Panel(
        summary_text,
        title="[bold green]✅ Success[/bold green]",
        border_style="green",
        padding=(1, 2)
    )
    
    console.print()
    console.print(summary_panel)


class LiveDisplayManager:
    """
    Manager class for live display updates during voice capture.
    
    Provides a clean interface for updating live displays without
    recreating panels each time.
    """
    
    def __init__(self, console: Console):
        self.console = console
        self.live_display: Optional[Live] = None
    
    def start_live_display(self, initial_panel: Panel) -> Live:
        """
        Start a live display with an initial panel.
        
        Args:
            initial_panel: Initial panel to display
            
        Returns:
            Live display object
        """
        self.live_display = Live(
            initial_panel,
            console=self.console,
            refresh_per_second=10,
            auto_refresh=True,
            vertical_overflow="visible"
        )
        self.live_display.start()
        return self.live_display
    
    def update_display(self, panel: Panel) -> None:
        """
        Update the live display with a new panel.
        
        Args:
            panel: New panel to display
        """
        if self.live_display:
            self.live_display.update(panel)
    
    def stop_display(self) -> None:
        """Stop the live display."""
        if self.live_display:
            self.live_display.stop()
            self.live_display = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop_display()