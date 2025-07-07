from thinkflow.database import get_session
import typer
from rich.console import Console
from .storage.repository import add_thought
from .capture import TextCaptureProvider, VoiceCaptureProvider

console = Console()
app = typer.Typer()


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())


@app.command()
def hello(name: str = "Givani"):
    console.print(f"Hello {name}!", style="bold green")


@app.command()
def capture(content: str):
    """
    Capture a thought as text
    """
    text_provider = TextCaptureProvider()
    result = text_provider.capture(content=content)
    
    if not result.success:
        console.print(f"[red]Error: {result.error}[/red]")
        return
    
    # Save to database
    with next(get_session()) as session:
        saved_thought = add_thought(session, result.thought)
    
    console.print(f"Thought captured: {saved_thought.content}")


@app.command()
def voice(
    max_duration: float = typer.Option(300.0, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(False, help="Force CPU usage even if GPU available")
):
    """
    Capture a thought from voice recording
    """
    try:
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        # Show model info
        model_info = voice_provider.get_model_info()
        console.print(f"[blue]Ready with {model_info['model']} on {model_info['device']}[/blue]")
        
        result = voice_provider.capture(
            max_duration=max_duration,
            language=language
        )
        
        if not result.success:
            console.print(f"[red]Error: {result.error}[/red]")
            return
        
        # Save to database
        with next(get_session()) as session:
            saved_thought = add_thought(session, result.thought)
        
        console.print(f"[green]Voice thought captured: {saved_thought.content}[/green]")
        
        # Show performance info
        metadata = result.metadata
        console.print(f"[dim]Language: {metadata.get('detected_language')} "
                     f"({metadata.get('language_confidence', 0):.3f})[/dim]")
        console.print(f"[dim]Speed: {metadata.get('speed_ratio', 0):.2f}x real-time[/dim]")
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio[/yellow]")
    except Exception as e:
        console.print(f"[red]Voice capture failed: {e}[/red]")


@app.command() 
def voice_file(
    audio_path: str = typer.Argument(help="Path to audio file"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(False, help="Force CPU usage even if GPU available")
):
    """
    Capture a thought from an audio file
    """
    try:
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        result = voice_provider.capture_from_file(
            audio_path=audio_path,
            language=language
        )
        
        if not result.success:
            console.print(f"[red]Error: {result.error}[/red]")
            return
        
        # Save to database
        with next(get_session()) as session:
            saved_thought = add_thought(session, result.thought)
        
        console.print(f"[green]Audio file thought captured: {saved_thought.content}[/green]")
        
        # Show performance info
        metadata = result.metadata
        console.print(f"[dim]Language: {metadata.get('detected_language')} "
                     f"({metadata.get('language_confidence', 0):.3f})[/dim]")
        console.print(f"[dim]Speed: {metadata.get('speed_ratio', 0):.2f}x real-time[/dim]")
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio[/yellow]")
    except Exception as e:
        console.print(f"[red]Audio file transcription failed: {e}[/red]")


@app.command()
def live(
    silence_timeout: float = typer.Option(1.5, help="Seconds of silence before auto-stop"),
    chunk_duration: float = typer.Option(2.0, help="Duration of chunks for live transcription"),
    max_duration: float = typer.Option(300.0, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(False, help="Force CPU usage even if GPU available")
):
    """
    Live voice capture with real-time transcription and auto-stop
    
    Workflow:
    1. Start recording with live transcription feedback
    2. Auto-stop after silence timeout 
    3. Final high-accuracy transcription
    4. User confirmation before saving
    """
    try:
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        # Show model info
        model_info = voice_provider.get_model_info()
        console.print(f"[blue]Ready with {model_info['model']} on {model_info['device']}[/blue]")
        
        result = voice_provider.capture_live(
            max_duration=max_duration,
            silence_timeout=silence_timeout,
            chunk_duration=chunk_duration,
            language=language
        )
        
        if not result.success:
            console.print(f"[red]Error: {result.error}[/red]")
            return
        
        # Save to database
        with next(get_session()) as session:
            saved_thought = add_thought(session, result.thought)
        
        console.print(f"[green]Live thought captured: {saved_thought.content}[/green]")
        
        # Show performance info
        metadata = result.metadata
        console.print(f"[dim]Language: {metadata.get('detected_language')} "
                     f"({metadata.get('language_confidence', 0):.3f})[/dim]")
        console.print(f"[dim]Total time: {metadata.get('total_recording_time', 0):.1f}s, "
                     f"Speed: {metadata.get('speed_ratio', 0):.2f}x real-time[/dim]")
        console.print(f"[dim]VAD: {metadata.get('vad_method')}[/dim]")
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio numpy[/yellow]")
    except Exception as e:
        console.print(f"[red]Live voice capture failed: {e}[/red]")
    
if __name__ == "__main__":
    app()