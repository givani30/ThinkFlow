"""
Voice capture commands with daemon integration.

This module contains voice capture commands that can use the daemon for
optimized processing with fallback to direct processing.
"""

import asyncio
import tempfile
import os
from typing import Optional

import typer
from rich.console import Console

from ..database import get_db_session
from ..storage.repository import ThoughtRepository
from ..capture import VoiceCaptureProvider
from ..config import get_config
from ..daemon_client import try_daemon_transcribe
from ..utils import detect_magic_suffix, handle_ai_interaction

console = Console()
thought_repo = ThoughtRepository()


async def _process_voice_with_daemon_fallback(
    voice_provider: VoiceCaptureProvider, 
    max_duration: float, 
    language: Optional[str],
    capture_method: str = "standard",
    **kwargs
) -> Optional[dict]:
    """
    Process voice capture with daemon optimization and fallback to direct processing.
    
    Args:
        voice_provider: The voice capture provider
        max_duration: Maximum recording duration
        language: Language code
        capture_method: "standard", "live", or "file"
        **kwargs: Additional capture method specific arguments
        
    Returns:
        Result dictionary or None if failed
    """
    # Show model info for non-file methods (but not for live, which handles its own display)
    if capture_method not in ["file", "live"]:
        model_info = voice_provider.get_model_info()
        console.print(f"[blue]Ready with {model_info['model']} on {model_info['device']}[/blue]")
    
    # Record audio based on method
    if capture_method == "live":
        result = await voice_provider.capture_live(
            max_duration=max_duration,
            silence_timeout=kwargs.get('silence_timeout'),
            chunk_duration=kwargs.get('chunk_duration'),
            language=language
        )
    elif capture_method == "file":
        result = voice_provider.capture_from_file(
            audio_path=kwargs.get('audio_path'),
            language=language
        )
    else:  # standard
        result = voice_provider.capture(
            max_duration=max_duration,
            language=language
        )
    
    if not result.success:
        console.print(f"[red]Error: {result.error}[/red]")
        return None
    
    # For file processing, try daemon with existing file
    if capture_method == "file":
        daemon_success, daemon_result = await try_daemon_transcribe(kwargs.get('audio_path'), language)
        
        if daemon_success:
            console.print("[dim]✓ Processed using daemon[/dim]")
            # Replace result with daemon result
            result.thought.content = daemon_result['text']
            result.metadata.update({
                'detected_language': daemon_result.get('language'),
                'language_confidence': daemon_result.get('confidence', 0.0),
                'processing_time': daemon_result.get('processing_time', 0.0),
                'daemon_used': True
            })
        else:
            console.print("[dim]⚠ Daemon unavailable, using direct processing[/dim]")
    
    # For live/standard recording, try daemon with temp file
    elif hasattr(result, 'audio_data') and result.audio_data:
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(result.audio_data)
            temp_audio_path = temp_file.name
        
        try:
            daemon_success, daemon_result = await try_daemon_transcribe(temp_audio_path, language)
            
            if daemon_success:
                console.print("[dim]✓ Processed using daemon[/dim]")
                # Replace result with daemon result
                result.thought.content = daemon_result['text']
                result.metadata.update({
                    'detected_language': daemon_result.get('language'),
                    'language_confidence': daemon_result.get('confidence', 0.0),
                    'processing_time': daemon_result.get('processing_time', 0.0),
                    'daemon_used': True
                })
            else:
                console.print("[dim]⚠ Daemon unavailable, using direct processing[/dim]")
        
        finally:
            # Clean up temp file
            try:
                os.unlink(temp_audio_path)
            except OSError:
                pass
    
    return result


def _save_voice_result(result, source_override: Optional[str] = None):
    """
    Save voice capture result to database with magic suffix handling.
    
    Args:
        result: Voice capture result
        source_override: Override the source field
    """
    has_magic_suffix, cleaned_content = detect_magic_suffix(result.thought.content)
    
    with get_db_session() as session:
        saved_thought = thought_repo.add_thought(
            session,
            content=cleaned_content,
            source=source_override or result.thought.source,
            device=result.thought.device
        )
        
        source_name = source_override or result.thought.source
        console.print(f"[green]✅ {source_name.title()} thought captured: {saved_thought.content}[/green]")
        
        if has_magic_suffix:
            handle_ai_interaction(session, thought_repo, saved_thought, cleaned_content, source_name.title())


def _show_performance_info(metadata: dict, show_live_stats: bool = False):
    """
    Display performance information.
    
    Args:
        metadata: Metadata dictionary
        show_live_stats: Whether to show live capture stats
    """
    # Language info
    if 'detected_language' in metadata:
        confidence = metadata.get('language_confidence')
        if confidence is not None:
            console.print(f"[dim]Language: {metadata['detected_language']} ({confidence:.3f})[/dim]")
        else:
            console.print(f"[dim]Language: {metadata['detected_language']}[/dim]")
    
    # Processing speed
    if 'speed_ratio' in metadata:
        speed_ratio = metadata.get('speed_ratio')
        if speed_ratio is not None:
            console.print(f"[dim]Speed: {speed_ratio:.2f}x real-time[/dim]")
    
    # Live capture specific stats
    if show_live_stats:
        if 'total_recording_time' in metadata:
            total_time = metadata.get('total_recording_time')
            if total_time is not None:
                console.print(f"[dim]Total time: {total_time:.1f}s[/dim]")
        if 'vad_method' in metadata:
            vad_method = metadata.get('vad_method')
            if vad_method is not None:
                console.print(f"[dim]VAD: {vad_method}[/dim]")
    
    # Daemon usage indicator
    if metadata.get('daemon_used'):
        processing_time = metadata.get('processing_time')
        if processing_time is not None:
            console.print(f"[dim]Processing time: {processing_time:.2f}s[/dim]")


def voice_command(
    max_duration: float = typer.Option(None, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """
    Capture a thought from voice recording
    """
    try:
        # Get configuration defaults
        config = get_config()
        
        # Use config defaults if not provided
        if max_duration is None:
            max_duration = config.cli.max_duration
        if force_cpu is None:
            force_cpu = config.cli.force_cpu
        if language is None:
            language = config.cli.language
        
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        # Process with daemon fallback
        result = asyncio.run(_process_voice_with_daemon_fallback(
            voice_provider, max_duration, language, "standard"
        ))
        
        if result:
            # The live capture provider now handles its own success message and saving.
            pass
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio[/yellow]")
    except Exception as e:
        console.print(f"[red]Voice capture failed: {e}[/red]")


def voice_file_command(
    audio_path: str = typer.Argument(help="Path to audio file"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """
    Capture a thought from an audio file
    """
    try:
        # Get configuration defaults
        config = get_config()
        
        if force_cpu is None:
            force_cpu = config.cli.force_cpu
        if language is None:
            language = config.cli.language
        
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        # Process with daemon fallback
        result = asyncio.run(_process_voice_with_daemon_fallback(
            voice_provider, None, language, "file", audio_path=audio_path
        ))
        
        if result:
            _save_voice_result(result, "voice_file")
            _show_performance_info(result.metadata)
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio[/yellow]")
    except Exception as e:
        console.print(f"[red]Audio file transcription failed: {e}[/red]")


async def live_command_async(
    silence_timeout: float = typer.Option(None, help="Seconds of silence before auto-stop"),
    chunk_duration: float = typer.Option(None, help="Duration of chunks for live transcription"),
    max_duration: float = typer.Option(None, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """
    Live voice capture with real-time transcription and auto-stop (async version)
    """
    try:
        # Get configuration defaults
        config = get_config()
        
        if max_duration is None:
            max_duration = config.cli.max_duration
        if silence_timeout is None:
            silence_timeout = config.cli.silence_timeout
        if chunk_duration is None:
            chunk_duration = config.cli.chunk_duration
        if force_cpu is None:
            force_cpu = config.cli.force_cpu
        if language is None:
            language = config.cli.language
        
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        # Process with daemon fallback
        result = await _process_voice_with_daemon_fallback(
            voice_provider, max_duration, language, "live",
            silence_timeout=silence_timeout, chunk_duration=chunk_duration
        )
        
        if result:
            # The live capture provider now handles its own success message and saving.
            pass
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio numpy[/yellow]")
    except Exception as e:
        console.print(f"[red]Live voice capture failed: {e}[/red]")


def live_command(
    silence_timeout: float = typer.Option(None, help="Seconds of silence before auto-stop"),
    chunk_duration: float = typer.Option(None, help="Duration of chunks for live transcription"),
    max_duration: float = typer.Option(None, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """
    Live voice capture with real-time transcription and auto-stop
    """
    asyncio.run(live_command_async(silence_timeout, chunk_duration, max_duration, language, force_cpu))