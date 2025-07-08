"""
Standard voice capture for ThinkFlow with beautiful Rich UI.

Provides traditional voice recording with manual stop control and enhanced
visual feedback using Rich components.
"""

import tempfile
import time
import threading
import wave
from pathlib import Path
from typing import Optional

import numpy as np
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.text import Text
from rich.align import Align

from .common import VoiceCommon, CaptureResult, pyaudio, PYAUDIO_AVAILABLE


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
            header = Panel(
                Align.center(
                    Text("🎤 Voice Capture", style="bold blue") + 
                    Text("\nPress ENTER to stop recording", style="dim")
                ),
                title="[bold]ThinkFlow[/bold]",
                border_style="blue",
                padding=(1, 2)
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
            
            # Check if transcription was successful
            if not transcription_result["text"].strip():
                console.print("⚠️ [yellow]No speech detected in recording[/yellow]")
                return self._create_error_result(
                    "No speech detected in recording",
                    metadata={
                        "recording_duration": recording_time,
                        "transcription_result": transcription_result
                    }
                )
            
            # Display final transcription with beautiful UI
            console = Console()
            transcribed_text = Text(transcription_result["text"], style="bold white")
            panel = Panel(
                transcribed_text,
                title="[bold blue]📝 Transcribed Text[/bold blue]",
                title_align="left",
                border_style="blue",
                padding=(1, 2)
            )
            console.print()
            console.print(panel)
            console.print("✅ [green]Thought saved automatically![/green]")
            
            # Create thought from transcription
            thought = self._create_thought(
                content=transcription_result["text"],
                parent_id=parent_id,
                device=device
            )
            
            # Create comprehensive metadata
            metadata = self._create_transcription_metadata(
                transcription_result,
                "voice_recording",
                recording_duration=recording_time,
                total_time=recording_time + transcription_result["transcription_time"],
                text_edited=transcription_result["text"] != transcription_result["text"]
            )
            
            # Beautiful success message
            self._show_success_summary(console, transcription_result, recording_time)
            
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
            header = Panel(
                Align.center(
                    Text("📁 File Transcription", style="bold green") + 
                    Text(f"\nProcessing: {audio_path.name}", style="dim")
                ),
                title="[bold]ThinkFlow[/bold]",
                border_style="green",
                padding=(1, 2)
            )
            console.print(header)
            
            # Transcribe audio file with progress
            with console.status("[bold green]🔄 Transcribing audio file...", spinner="dots"):
                transcriber = self._get_transcriber()
                transcription_result = transcriber.transcribe_audio(
                    audio_path, 
                    language=language
                )
            
            # Check if transcription was successful
            if not transcription_result["text"].strip():
                console.print("⚠️ [yellow]No speech detected in audio file[/yellow]")
                return self._create_error_result(
                    "No speech detected in audio file",
                    metadata={"transcription_result": transcription_result}
                )
            
            # Display final transcription with beautiful UI
            console = Console()
            transcribed_text = Text(transcription_result["text"], style="bold white")
            panel = Panel(
                transcribed_text,
                title="[bold blue]📝 Transcribed Text[/bold blue]",
                title_align="left",
                border_style="blue",
                padding=(1, 2)
            )
            console.print()
            console.print(panel)
            console.print("✅ [green]Thought saved automatically![/green]")
            
            # Create thought from transcription
            thought = self._create_thought(
                content=transcription_result["text"],
                parent_id=parent_id,
                device=device
            )
            
            # Create metadata
            metadata = self._create_transcription_metadata(
                transcription_result,
                "audio_file",
                source_file=str(audio_path),
                text_edited=transcription_result["text"] != transcription_result["text"]
            )
            
            # Beautiful success message
            self._show_success_summary(console, transcription_result, 0)
            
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
            
        try:
            audio = pyaudio.PyAudio()
        except Exception as e:
            raise RuntimeError(f"Failed to initialize audio: {e}")
        
        # Create temporary file for recording
        temp_file = tempfile.NamedTemporaryFile(
            suffix=".wav", 
            delete=False
        )
        temp_path = temp_file.name
        temp_file.close()
        
        try:
            # Open audio stream
            stream = audio.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                frames_per_buffer=self.CHUNK
            )
            
            frames = []
            recording = True
            start_time = time.time()
            
            def listen_for_stop():
                nonlocal recording
                input()  # Wait for Enter key
                recording = False
            
            # Start listening for key press in separate thread
            stop_thread = threading.Thread(target=listen_for_stop)
            stop_thread.daemon = True
            stop_thread.start()
            
            # Create beautiful progress display
            progress_text = Text("🔴 Recording... Press ENTER to stop", style="bold red")
            duration_text = Text("⏱️  Duration: 0.0s", style="blue")
            max_text = Text(f"📏 Max: {max_duration}s", style="dim")
            
            display_text = Text.assemble(
                progress_text, "\n",
                duration_text, "\n",
                max_text
            )
            
            panel = Panel(
                Align.center(display_text),
                title="[bold red]🎤 Recording in Progress[/bold red]",
                border_style="red",
                padding=(1, 2)
            )
            
            try:
                with Live(panel, console=console, refresh_per_second=4, auto_refresh=True) as live_display:
                    while recording:
                        data = stream.read(self.CHUNK, exception_on_overflow=False)
                        frames.append(data)
                        
                        # Check max duration
                        duration = time.time() - start_time
                        if duration >= max_duration:
                            recording = False
                            break
                        
                        # Update display with current duration
                        duration_text = Text(f"⏱️  Duration: {duration:.1f}s", style="blue")
                        if duration > max_duration * 0.9:  # Warning when near max
                            duration_text.style = "bold yellow"
                        
                        display_text = Text.assemble(
                            progress_text, "\n",
                            duration_text, "\n",
                            max_text
                        )
                        
                        updated_panel = Panel(
                            Align.center(display_text),
                            title="[bold red]🎤 Recording in Progress[/bold red]",
                            border_style="red",
                            padding=(1, 2)
                        )
                        
                        # Update the live display
                        live_display.update(updated_panel)
                        
            except KeyboardInterrupt:
                console.print("\n🛑 [yellow]Recording stopped by Ctrl+C[/yellow]")
                recording = False
            
            # Cleanup
            stream.stop_stream()
            stream.close()
            audio.terminate()
            
            duration = time.time() - start_time
            
            # Show completion message
            completion_panel = Panel(
                Align.center(
                    Text(f"✅ Recording Complete!", style="bold green") +
                    Text(f"\n⏱️  Duration: {duration:.1f}s", style="blue") +
                    Text(f"\n📊 {len(frames)} audio chunks captured", style="dim")
                ),
                title="[bold green]🎤 Recording Finished[/bold green]",
                border_style="green",
                padding=(1, 2)
            )
            console.print(completion_panel)
            
            # Save to WAV file
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(self.CHANNELS)
                wf.setsampwidth(audio.get_sample_size(self.FORMAT))
                wf.setframerate(self.RATE)
                wf.writeframes(b''.join(frames))
            
            return temp_path
            
        except Exception as e:
            # Cleanup on error
            if Path(temp_path).exists():
                Path(temp_path).unlink()
            raise RuntimeError(f"Recording failed: {e}")
    
    def _show_success_summary(self, console: Console, result: dict, recording_time: float):
        """Show beautiful success summary with transcription details"""
        summary_text = Text.assemble(
            Text("📝 Transcription: ", style="bold"),
            Text(f'"{result["text"][:50]}{"..." if len(result["text"]) > 50 else ""}"', style="white"),
            "\n",
            Text("🌍 Language: ", style="bold"),
            Text(f'{result["language"]} ({result["language_probability"]:.1%} confidence)', style="cyan"),
            "\n",
            Text("⚡ Speed: ", style="bold"),
            Text(f'{result["speed_ratio"]:.1f}x real-time', style="green"),
            "\n",
            Text("⏱️  Times: ", style="bold"),
            Text(f'Recording: {recording_time:.1f}s, Transcription: {result["transcription_time"]:.1f}s', style="blue")
        )
        
        summary_panel = Panel(
            summary_text,
            title="[bold green]✅ Success Summary[/bold green]",
            border_style="green",
            padding=(1, 2)
        )
        
        console.print()
        console.print(summary_panel)