"""
Live voice capture for ThinkFlow with real-time transcription.

Provides advanced live voice recording with Voice Activity Detection (VAD),
real-time transcription feedback, and automatic stopping based on silence.
"""

import tempfile
import time
import queue
import threading
import wave
import asyncio
import logging
import signal
from pathlib import Path
from typing import Optional, Callable

import numpy as np
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.text import Text
from rich.align import Align

try:
    import sounddevice as sd
    import soundfile as sf
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False
    sd = None
    sf = None

from .common import VoiceCommon, CaptureResult, pyaudio, PYAUDIO_AVAILABLE

logger = logging.getLogger(__name__)


class LiveVoiceCaptureProvider(VoiceCommon):
    """
    Live voice capture provider with real-time transcription and VAD.
    
    Features:
    - Real-time Voice Activity Detection (VAD)
    - Live transcription feedback as you speak
    - Automatic stopping based on silence detection
    - Session language detection for consistent multilingual handling
    - Beautiful Rich live display with growing sentences
    - Fallback to PyAudio if SoundDevice unavailable
    """
    
    async def capture_live(
        self,
        max_duration: float = None,
        silence_timeout: float = None,
        chunk_duration: float = None,
        language: Optional[str] = None,
        parent_id: Optional[str] = None,
        device: str = "desktop",
        on_live_text: Optional[Callable[[str], None]] = None
    ) -> CaptureResult:
        """
        Live voice capture with a streamlined and beautiful Rich UI.
        """
        from ...config import get_config
        config = get_config()
        
        if max_duration is None: max_duration = config.cli.max_duration
        if silence_timeout is None: silence_timeout = config.live_capture.silence_timeout
        if chunk_duration is None: chunk_duration = config.live_capture.chunk_duration
        if language is None: language = config.voice.language

        if not SOUNDDEVICE_AVAILABLE:
            return self._capture_live_fallback(max_duration, silence_timeout, chunk_duration, language, parent_id, device, on_live_text)

        console = Console()
        console.print()
        header = Panel(
            Align.center(
                Text("🎤 Live Voice Capture", style="bold blue") + 
                Text("\nAuto-stops after silence.", style="dim")
            ),
            title="[bold]ThinkFlow[/bold]",
            border_style="blue",
            padding=(1, 2)
        )
        console.print(header)

        samplerate = config.audio.sample_rate
        channels = config.audio.channels
        q = queue.Queue()
        all_frames = []
        silent_chunks = 0
        is_recording = False
        silence_threshold = 2.0
        silence_chunks_needed = int(silence_timeout * 10)
        
        from .daemon_helpers import DaemonTranscriptionHelper
        daemon_helper = DaemonTranscriptionHelper()

        live_sentence = ""
        status_message = "🔄 Initializing..."
        
        def get_display_panel(duration=0.0, has_speech=False):
            if is_recording:
                title_style = "bold red"
                title_text = "🔴 Recording"
                content = Text(f"💬 {live_sentence}", justify="left") if live_sentence else Text("...", style="dim", justify="center")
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

        with Live(get_display_panel(), console=console, refresh_per_second=10, auto_refresh=True, vertical_overflow="visible") as live_display:
            try:
                daemon_available = await asyncio.wait_for(daemon_helper.initialize(), timeout=5.0)
                
                if daemon_available:
                    model_info = daemon_helper.get_model_display_info()
                    if "loading model" in model_info:
                        status_message = "⏳ Waiting for daemon model..."
                        live_display.update(get_display_panel())
                        model_ready = await asyncio.wait_for(daemon_helper.wait_for_model_ready(30.0), timeout=35.0)
                        if model_ready:
                            model_info = daemon_helper.get_model_display_info()
                            status_message = f"✅ Daemon ready: {model_info}"
                        else:
                            status_message = "⚠️ Daemon timed out. Using direct processing."
                            daemon_available = False
                    else:
                        status_message = f"✅ Daemon ready: {model_info}"
                else:
                    daemon_available = False

                if not daemon_available:
                    status_message = "📋 Daemon not running, using direct processing..."
                    live_display.update(get_display_panel())
                    transcriber = self._get_transcriber()
                    live_transcriber = self._create_live_transcriber()
                    dummy_audio = np.zeros(int(samplerate * 0.1), dtype=np.float32)
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                        sf.write(f.name, dummy_audio, samplerate)
                        dummy_result = live_transcriber.transcribe_audio(f.name)
                        Path(f.name).unlink()
                    status_message = f"✅ Live model ready: {dummy_result.get('model', 'unknown')} on {dummy_result.get('device', 'unknown')}"
                
                live_display.update(get_display_panel())
                time.sleep(1.5) # Give user time to read status
                
                status_message = "🎯 Waiting for speech..."
                live_display.update(get_display_panel())
                
                start_time = time.time()
                last_live_update = 0
                last_speech_activity = 0
                speech_activity_level = 0.0
                detected_session_language = None
                stop_recording = threading.Event()

                def signal_handler(signum, frame):
                    stop_recording.set()

                original_handler = signal.signal(signal.SIGINT, signal_handler)
                
                def callback(indata, frames, time, status):
                    if status:
                        console.print(f"[red]Audio Error:[/red] {status}")
                    q.put(indata.copy())

                with sd.InputStream(samplerate=samplerate, channels=channels, callback=callback, blocksize=int(samplerate * 0.1)):
                    while not stop_recording.is_set():
                        try:
                            frame = q.get(timeout=0.1)
                            current_time = time.time()
                            
                            audio_data = frame.astype(np.float32).flatten()
                            rms_energy = np.sqrt(np.mean(audio_data ** 2)) * 1000
                            has_speech = rms_energy > silence_threshold
                            
                            if has_speech:
                                if not is_recording:
                                    is_recording = True
                                    start_time = time.time() # Reset start time on first speech
                                all_frames.append(frame)
                                silent_chunks = 0
                            elif is_recording:
                                all_frames.append(frame)
                                silent_chunks += 1
                            
                            recording_duration = current_time - start_time if is_recording else 0
                            
                            if is_recording:
                                live_display.update(get_display_panel(recording_duration, has_speech))

                            if is_recording and time.time() - last_live_update > config.live_capture.daemon_update_interval:
                                if daemon_available:
                                    max_frames = int(samplerate * config.live_capture.max_chunk_duration / 0.1)
                                    recent_frames = all_frames[-max_frames:] if len(all_frames) > max_frames else all_frames
                                    if recent_frames:
                                        recent_audio = np.concatenate(recent_frames)
                                        result = await daemon_helper.transcribe_live_chunk(recent_audio, samplerate, detected_session_language or language)
                                        if result and result[0]:
                                            live_sentence, detected_session_language = result
                                else:
                                    result = self._get_cumulative_transcription_with_language(all_frames, live_transcriber, detected_session_language or language)
                                    if result:
                                        live_sentence, detected_session_language = result
                                last_live_update = time.time()

                            if is_recording and silent_chunks >= silence_chunks_needed:
                                break
                            if time.time() - start_time > max_duration and is_recording:
                                break
                                
                        except queue.Empty:
                            if stop_recording.is_set():
                                break
                            continue
                
                signal.signal(signal.SIGINT, original_handler)

            except (KeyboardInterrupt, asyncio.CancelledError):
                pass
            except Exception as e:
                return self._create_error_result(f"Live capture failed: {e}")

        if not all_frames:
            return self._create_error_result("No speech detected")

        console.print("\n[bold blue][FINAL] Processing complete audio...[/bold blue]")
        try:
            full_audio = np.concatenate(all_frames)
            final_language = detected_session_language or language
            
            immediate_text, immediate_metadata = None, None
            
            if daemon_available:
                console.print("[dim]✓ Using daemon for final transcription...[/dim]")
                final_result = await daemon_helper.transcribe_final_audio(full_audio, samplerate, final_language)
                if final_result:
                    immediate_text, immediate_metadata = final_result
                    console.print(f"⚡ [green]Final daemon result ({immediate_metadata.get('model_type', 'unknown')} model): {immediate_text}[/green]")
            
            if not immediate_text:
                console.print("[dim]⚠ Using direct processing for final result...[/dim]")
                final_result = self._perform_final_transcription_from_array(full_audio, samplerate, transcriber, final_language)
                if final_result:
                    immediate_text, immediate_metadata = final_result
                else:
                    return self._create_error_result("Immediate transcription failed")

            final_text = immediate_text
            
            if daemon_available and immediate_text and len(immediate_text.strip()) > 3:
                console.print(f"🔧 [dim]Starting background enhancement...[/dim]")
                asyncio.create_task(self._background_enhance_transcription(full_audio, samplerate, immediate_text, final_language, len(all_frames) * 0.1))

            panel = Panel(Text(final_text, style="bold white"), title="[bold blue]📝 Final Transcription[/bold blue]", border_style="blue", padding=(1, 2))
            console.print(panel)
            
            thought = self._create_thought(content=final_text, parent_id=parent_id, device=device)
            
            total_time = time.time() - start_time
            audio_duration = len(all_frames) * 0.1
            processing_time = immediate_metadata.get('processing_time', total_time)
            speed_ratio = audio_duration / processing_time if processing_time > 0 else 0.0
            
            metadata = self._create_transcription_metadata(immediate_metadata, "live_voice_sounddevice", total_recording_time=total_time, audio_frames_captured=len(all_frames), vad_method="volume_based_realtime", silence_timeout_used=silence_timeout, session_language_detected=detected_session_language, text_edited=False, speed_ratio=speed_ratio)
            
            self._show_live_success_summary(console, metadata)
            
            return self._create_success_result(thought=thought, metadata=metadata)
            
        except Exception as e:
            return self._create_error_result(f"Final processing failed: {e}")

    def _show_live_success_summary(self, console: Console, metadata: dict):
        """Show beautiful success summary for live capture."""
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
    
    def _capture_live_fallback(
        self,
        max_duration: float,
        silence_timeout: float, 
        chunk_duration: float,
        language: Optional[str],
        parent_id: Optional[str],
        device: str,
        on_live_text: Optional[Callable[[str], None]]
    ) -> CaptureResult:
        """Fallback live capture using PyAudio when sounddevice unavailable"""
        console = Console()
        console.print("[yellow][FALLBACK] Using PyAudio-based live capture[/yellow]")
        
        try:
            audio = pyaudio.PyAudio()
        except Exception as e:
            return self._create_error_result(f"Audio initialization failed: {e}")
        
        # This is a simplified version that focuses on basic functionality
        try:
            stream = audio.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                frames_per_buffer=self.CHUNK
            )
            
            console.print("[blue][LIVE] Recording... Press ENTER to stop[/blue]")
            frames = []
            recording = True
            
            def stop_recording():
                nonlocal recording
                input()
                recording = False
                
            stop_thread = threading.Thread(target=stop_recording)
            stop_thread.daemon = True
            stop_thread.start()
            
            while recording:
                try:
                    data = stream.read(self.CHUNK, exception_on_overflow=False)
                    frames.append(data)
                except Exception as e:
                    console.print(f"[red][ERROR] Audio read failed: {e}[/red]")
                    break
            
            stream.stop_stream()
            stream.close()
            audio.terminate()
            
            if not frames:
                return self._create_error_result("No audio recorded")
            
            # Save and transcribe
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(self.CHANNELS)
                wf.setsampwidth(audio.get_sample_size(self.FORMAT))
                wf.setframerate(self.RATE)
                wf.writeframes(b''.join(frames))
            
            transcriber = self._get_transcriber()
            result = transcriber.transcribe_audio(temp_path, language)
            
            Path(temp_path).unlink()  # Cleanup
            
            if not result["text"].strip():
                return self._create_error_result("No speech detected")
            
            # Display final transcription with beautiful UI
            console = Console()
            transcribed_text = Text(result["text"], style="bold white")
            panel = Panel(
                transcribed_text,
                title="[bold blue]📝 Transcribed Text[/bold blue]",
                title_align="left",
                border_style="blue",
                padding=(1, 2)
            )
            console.print()
            console.print(panel)
            console.print("✅ [green]Live transcription complete![/green]")
            
            thought = self._create_thought(
                content=result["text"],
                parent_id=parent_id,
                device=device
            )
            
            metadata = self._create_transcription_metadata(
                result,
                "live_voice_fallback",
                text_edited=False  # No editing since confirmation is removed
            )
            
            return self._create_success_result(thought, metadata)
            
        except Exception as e:
            return self._create_error_result(f"Fallback capture failed: {e}")
        finally:
            try:
                audio.terminate()
            except:
                pass
    
    def _get_cumulative_transcription_with_language(
        self,
        all_frames: list,
        transcriber,
        language: Optional[str]
    ) -> Optional[tuple[str, str]]:
        """Get transcription of ALL audio recorded so far for growing sentence, returning text and detected language"""
        try:
            if len(all_frames) < 5:  # Need at least 0.5s of audio
                return None
                
            # Convert ALL frames to numpy array 
            cumulative_audio = np.concatenate(all_frames)
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Write all audio so far
            sf.write(temp_path, cumulative_audio, 16000)
            
            # Transcribe everything recorded so far
            result = transcriber.transcribe_audio(temp_path, language)
            live_text = result["text"].strip()
            detected_lang = result.get("language", "unknown")
            
            # Cleanup
            Path(temp_path).unlink()
            
            if live_text and len(live_text) > 3:  # Only return meaningful text
                return (live_text, detected_lang)
            return None
            
        except Exception as e:
            # Debug: uncomment this line to see live transcription errors
            # print(f"\\n[DEBUG] Cumulative transcription error: {e}")
            return None
    
    async def _background_enhance_transcription(
        self, 
        audio_data: np.ndarray, 
        samplerate: int, 
        original_text: str, 
        language: Optional[str],
        recording_duration: float
    ) -> None:
        """
        Background task to enhance transcription with standard model and show notification.
        
        Args:
            audio_data: Complete audio data
            samplerate: Audio sample rate
            original_text: Original transcription from live model
            language: Detected language
            recording_duration: Total recording time
        """
        try:
            from ...daemon_client import try_daemon_enhance_transcription
            from ...notifications import show_enhancement_notification
            
            # Try to get enhanced transcription
            success, result = await try_daemon_enhance_transcription(
                audio_data, samplerate, original_text, language
            )
            
            if success and result:
                enhanced_text = result["text"]
                processing_time = result.get("processing_time", 0.0)
                
                # Show notification with enhancement
                show_enhancement_notification(
                    original_text, enhanced_text, processing_time
                )
                
                logger.info(f"Background enhancement completed in {processing_time:.1f}s")
            else:
                logger.debug("Background enhancement not needed or failed")
                
        except Exception as e:
            logger.error(f"Background enhancement failed: {e}")
    
    async def _cleanup_enhancement_task(self, task: asyncio.Task) -> None:
        """
        Clean up completed enhancement task.
        
        Args:
            task: The enhancement task to clean up
        """
        try:
            await task
            logger.debug("Enhancement task completed successfully")
        except Exception as e:
            logger.error(f"Enhancement task failed: {e}")
        finally:
            # Task cleanup is automatic when it goes out of scope
            pass