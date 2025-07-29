"""
Standard voice capture for ThinkFlow with beautiful Rich UI.

Provides traditional voice recording with manual stop control and enhanced
visual feedback using Rich components.
"""

import time
import wave
from pathlib import Path
from typing import Optional

import numpy as np
from rich.console import Console
from rich.live import Live

from .common import VoiceCommon, CaptureResult, pyaudio, PYAUDIO_AVAILABLE
from .ui_helpers import (
    create_header_panel,
    create_recording_progress_panel,
    create_completion_panel,
    show_transcription_result,
    show_success_summary,
    LiveDisplayManager
)


class StandardVoiceCaptureProvider(VoiceCommon):
    """
    Standard voice capture provider with beautiful Rich UI.
    
    Features:
    - Manual recording control (press ENTER to stop)
    - Beautiful Rich progress display
    - Real-time duration counter
    - Visual feedback during recording and transcription
    - Enhanced user confirmation flow
    """
    
    def capture(
        self,
        max_duration: float = 300.0,
        language: Optional[str] = None,
        parent_id: Optional[str] = None,
        device: str = "desktop"
    ) -> CaptureResult:
        """
        Capture a thought from voice input with beautiful UI.
        
        Args:
            max_duration: Maximum recording duration in seconds
            language: Language code for transcription (None for auto-detect)
            parent_id: Optional parent thought ID
            device: Device identifier
            
        Returns:
            CaptureResult containing the transcribed thought
        """
        console = Console()
        recording_start = time.time()
        audio_file = None
        
        try:
            # Beautiful header
            console.print()
            header = create_header_panel(
                "🎤 Voice Capture",
                "Press ENTER to stop recording"
            )
            console.print(header)
            
            # Record audio with beautiful progress
            audio_file = self._record_audio_with_ui(max_duration, console)
            
            if not audio_file:
                return self._create_error_result("Recording failed")
            
            recording_time = time.time() - recording_start
            
            # Beautiful transcription progress
            with console.status("[bold blue]🔄 Transcribing your voice...", spinner="dots"):
                transcriber = self._get_transcriber()
                transcription_result = transcriber.transcribe_audio(
                    audio_file, 
                    language=language
                )
            
            # Process transcription result using consolidated method
            try:
                text, metadata = self._process_transcription_result(
                    transcription_result,
                    "voice_recording",
                    {
                        "recording_duration": recording_time,
                        "total_time": recording_time + transcription_result.get("transcription_time", 0),
                        "text_edited": False
                    }
                )
            except ValueError as e:
                console.print("⚠️ [yellow]No speech detected in recording[/yellow]")
                return self._create_error_result(
                    str(e),
                    metadata={
                        "recording_duration": recording_time,
                        "transcription_result": transcription_result
                    }
                )
            
            # Display final transcription with beautiful UI
            console = Console()
            show_transcription_result(console, text)
            
            # Create thought from transcription
            thought = self._create_thought(
                content=text,
                parent_id=parent_id,
                device=device
            )
            
            # Beautiful success message
            show_success_summary(console, transcription_result, recording_time)
            
            return self._create_success_result(thought, metadata)
            
        except Exception as e:
            console.print(f"❌ [red]Voice capture failed: {str(e)}[/red]")
            return self._create_error_result(
                f"Voice capture failed: {str(e)}",
                metadata={"recording_time": time.time() - recording_start}
            )
        finally:
            # Cleanup temporary audio file
            if audio_file and Path(audio_file).exists():
                try:
                    Path(audio_file).unlink()
                except Exception:
                    pass  # Ignore cleanup errors
    
    def capture_from_file(
        self,
        audio_path: str | Path,
        language: Optional[str] = None,
        parent_id: Optional[str] = None,
        device: str = "desktop"
    ) -> CaptureResult:
        """
        Capture a thought from an existing audio file with beautiful UI.
        
        Args:
            audio_path: Path to audio file
            language: Language code for transcription (None for auto-detect)
            parent_id: Optional parent thought ID
            device: Device identifier
            
        Returns:
            CaptureResult containing the transcribed thought
        """
        console = Console()
        
        try:
            audio_path = Path(audio_path)
            if not audio_path.exists():
                console.print(f"❌ [red]Audio file not found: {audio_path}[/red]")
                return self._create_error_result(f"Audio file not found: {audio_path}")
            
            # Beautiful header for file transcription
            console.print()
            header = create_header_panel(
                "📁 File Transcription",
                f"Processing: {audio_path.name}",
                title_style="bold green",
                border_style="green"
            )
            console.print(header)
            
            # Transcribe audio file with progress
            with console.status("[bold green]🔄 Transcribing audio file...", spinner="dots"):
                transcriber = self._get_transcriber()
                transcription_result = transcriber.transcribe_audio(
                    audio_path, 
                    language=language
                )
            
            # Process transcription result using consolidated method
            try:
                text, metadata = self._process_transcription_result(
                    transcription_result,
                    "audio_file",
                    {
                        "source_file": str(audio_path),
                        "text_edited": False
                    }
                )
            except ValueError as e:
                console.print("⚠️ [yellow]No speech detected in audio file[/yellow]")
                return self._create_error_result(
                    str(e),
                    metadata={"transcription_result": transcription_result}
                )
            
            # Display final transcription with beautiful UI
            console = Console()
            show_transcription_result(console, text)
            
            # Create thought from transcription
            thought = self._create_thought(
                content=text,
                parent_id=parent_id,
                device=device
            )
            
            # Beautiful success message
            show_success_summary(console, transcription_result, 0)
            
            return self._create_success_result(thought, metadata)
            
        except Exception as e:
            console.print(f"❌ [red]File transcription failed: {str(e)}[/red]")
            return self._create_error_result(f"File transcription failed: {str(e)}")
    
    def _record_audio_with_ui(self, max_duration: float = 300.0, console: Console = None) -> Optional[str]:
        """
        Record audio from microphone with beautiful Rich UI progress.
        
        Args:
            max_duration: Maximum recording duration in seconds
            console: Rich console for output
            
        Returns:
            Path to recorded audio file, or None if recording failed
        """
        if console is None:
            console = Console()
        
        # Create beautiful progress display
        panel = create_recording_progress_panel(0.0, max_duration, 0)
        
        try:
            with Live(panel, console=console, refresh_per_second=4, auto_refresh=True) as live_display:
                def update_progress(duration, frame_count):
                    """Callback to update the live display during recording"""
                    updated_panel = create_recording_progress_panel(
                        duration, max_duration, frame_count
                    )
                    live_display.update(updated_panel)
                
                # Use the consolidated recording method
                temp_path = self._record_with_manual_stop(max_duration, update_progress)
                
                if temp_path:
                    # Calculate final duration for completion display
                    with wave.open(temp_path, 'rb') as wf:
                        frame_count = wf.getnframes()
                        duration = frame_count / self.RATE
                    
                    # Show completion message
                    completion_panel = create_completion_panel(duration, frame_count // self.CHUNK)
                    console.print(completion_panel)
                
                return temp_path
                
        except KeyboardInterrupt:
            console.print("\n🛑 [yellow]Recording stopped by Ctrl+C[/yellow]")
            return None
        except Exception as e:
            raise RuntimeError(f"Recording failed: {e}")
    
