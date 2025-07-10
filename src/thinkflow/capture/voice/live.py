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
        Live voice capture with real-time transcription and VAD-based stopping.
        
        Uses sounddevice for non-blocking audio capture with callback-based approach
        for smooth real-time processing.
        
        Args:
            max_duration: Maximum recording duration in seconds
            silence_timeout: Seconds of silence before stopping
            chunk_duration: Duration of chunks for live transcription  
            language: Language code for transcription (None for auto-detect)
            parent_id: Optional parent thought ID
            device: Device identifier
            on_live_text: Callback for live text updates
            
        Returns:
            CaptureResult containing the final transcribed thought
        """
        # Get configuration defaults
        from ...config import get_config
        config = get_config()
        
        if max_duration is None:
            max_duration = config.cli.max_duration
        if silence_timeout is None:
            silence_timeout = config.live_capture.silence_timeout
        if chunk_duration is None:
            chunk_duration = config.live_capture.chunk_duration
        if language is None:
            language = config.voice.language
        
        if not SOUNDDEVICE_AVAILABLE:
            console = Console()
            console.print("⚠️ [yellow]Using fallback mode - live capture may be less responsive[/yellow]")
            return self._capture_live_fallback(max_duration, silence_timeout, chunk_duration, 
                                             language, parent_id, device, on_live_text)
            
        console = Console()
        console.print("🎤 [bold blue][MIC] Starting live voice capture...[/bold blue]")
        
        # Set up audio parameters
        samplerate = config.audio.sample_rate
        channels = config.audio.channels
        q = queue.Queue()
        all_frames = []
        silent_chunks = 0
        is_recording = False
        silence_threshold = 2.0  # Lower threshold - more sensitive to quiet speech
        # Calculate chunks needed based on actual audio callback rate (~10 fps)
        silence_chunks_needed = int(silence_timeout * 10)  # Roughly 10 chunks per second
        
        # Initialize daemon transcription helper
        from .daemon_helpers import DaemonTranscriptionHelper
        daemon_helper = DaemonTranscriptionHelper()
        
        # Try to initialize daemon connection with timeout
        console.print("🔄 [blue]Initializing transcription system...[/blue]")
        try:
            # Initialize daemon with timeout to prevent hanging
            daemon_available = await asyncio.wait_for(
                daemon_helper.initialize(), 
                timeout=5.0  # 5 second timeout for initial check
            )
            
            if daemon_available:
                model_info = daemon_helper.get_model_display_info()
                
                if "loading model" in model_info:
                    console.print(f"🔄 [yellow]Daemon running, {model_info}[/yellow]")
                    console.print("⏳ [blue]Waiting for model to be ready...[/blue]")
                    
                    # Wait for model to be ready
                    model_ready = await asyncio.wait_for(
                        daemon_helper.wait_for_model_ready(30.0),
                        timeout=35.0
                    )
                    
                    if model_ready:
                        model_info = daemon_helper.get_model_display_info()
                        console.print(f"✅ [green]Daemon ready: {model_info}[/green]")
                        transcriber = None  # Will use daemon instead
                        live_transcriber = None  # Will use daemon instead
                    else:
                        console.print("⚠️ [yellow]Daemon model loading timed out, using direct processing[/yellow]")
                        daemon_available = False
                else:
                    console.print(f"✅ [green]Daemon ready: {model_info}[/green]")
                    transcriber = None  # Will use daemon instead
                    live_transcriber = None  # Will use daemon instead
            
            # If daemon not available, fall back to direct processing
            if not daemon_available:
                console.print("📋 [blue]Note: Daemon not running - using direct processing (run 'thinkflow daemon' for faster startup)[/blue]")
                transcriber = self._get_transcriber()
                live_transcriber = self._create_live_transcriber()
                
                # Force actual model loading by creating a tiny dummy audio file and transcribing it
                dummy_audio = np.zeros(int(samplerate * 0.1), dtype=np.float32)  # 0.1 second of silence
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    sf.write(f.name, dummy_audio, samplerate)
                    dummy_result = live_transcriber.transcribe_audio(f.name)
                    Path(f.name).unlink()  # Clean up
                
                console.print(f"✅ [green]Live model ready: {dummy_result.get('model', 'unknown')} on {dummy_result.get('device', 'unknown')}[/green]")
                
        except asyncio.TimeoutError:
            console.print("⚠️ [yellow]Daemon initialization timed out, using direct processing[/yellow]")
            daemon_available = False
        except Exception as e:
            console.print(f"⚠️ [yellow]Daemon check failed: {e}[/yellow]")
            daemon_available = False
        
        # Handle fallback case
        if not daemon_available:
            console.print("🔄 [blue]Loading models for direct processing...[/blue]")
            transcriber = self._get_transcriber()
            live_transcriber = self._create_live_transcriber()
            
            # Force actual model loading for fallback
            dummy_audio = np.zeros(int(samplerate * 0.1), dtype=np.float32)  # 0.1 second of silence
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                sf.write(f.name, dummy_audio, samplerate)
                dummy_result = live_transcriber.transcribe_audio(f.name)
                Path(f.name).unlink()  # Clean up
            
            console.print(f"✅ [green]Live model ready: {dummy_result.get('model', 'unknown')} on {dummy_result.get('device', 'unknown')}[/green]")
        start_time = time.time()
        
        # Enhanced timing configuration
        live_config = config.live_capture
        daemon_update_interval = live_config.daemon_update_interval
        direct_update_interval = live_config.direct_update_interval
        min_audio_duration = live_config.min_audio_duration
        max_chunk_duration = live_config.max_chunk_duration
        adaptive_timing = live_config.adaptive_timing
        fast_update_threshold = live_config.fast_update_threshold
        
        # Live display state
        live_sentence = ""
        last_live_update = 0
        last_speech_activity = 0
        speech_activity_level = 0.0
        detected_session_language = None  # Will be set after first transcription
        
        # Stop flag for graceful interruption
        stop_recording = threading.Event()
        
        def signal_handler(signum, frame):
            console.print("\n🛑 [yellow]Stopping recording gracefully...[/yellow]")
            stop_recording.set()
        
        # Set up signal handler for Ctrl+C
        original_handler = signal.signal(signal.SIGINT, signal_handler)
        
        # Only start recording after everything is ready
        console.print(f"[dim][INFO] Will auto-stop after {silence_timeout}s of silence[/dim]")
        
        def callback(indata, frames, time, status):
            """Audio callback - runs in separate thread"""
            if status:
                console.print(f"[red]Audio Error:[/red] {status}")
            q.put(indata.copy())
        
        # Create Rich display objects for live updating text
        live_text = Text("🎯 Waiting for speech...", style="cyan")
        
        try:
            # Use Rich Live display for clean growing text
            live_console = Console()
            with Live(live_text, console=live_console, refresh_per_second=10, 
                     auto_refresh=True, redirect_stdout=False) as live_display:
                
                # Use fixed blocksize for consistent timing
                blocksize = int(samplerate * 0.1)  # 0.1 second blocks = 1600 samples
                with sd.InputStream(samplerate=samplerate, channels=channels, 
                                  callback=callback, blocksize=blocksize):
                    frames_per_chunk = int(chunk_duration / 0.1)  # chunks per live transcription
                    frame_count = 0
                    
                    while not stop_recording.is_set():
                        try:
                            frame = q.get(timeout=0.1)
                            frame_count += 1
                            
                            current_time = time.time()
                            
                            # Enhanced VAD with activity tracking
                            audio_data = frame.astype(np.float32).flatten()
                            rms_energy = np.sqrt(np.mean(audio_data ** 2)) * 1000  # Scale up for easier thresholds
                            has_speech = rms_energy > silence_threshold
                            
                            # Track speech activity level for adaptive timing
                            if has_speech:
                                speech_activity_level = min(1.0, speech_activity_level + 0.1)
                                last_speech_activity = current_time
                            else:
                                speech_activity_level = max(0.0, speech_activity_level - 0.05)
                            
                            if has_speech:
                                if not is_recording:
                                    is_recording = True
                                    console.print(f"\n🔴 [green]Recording started[/green]")
                                
                                all_frames.append(frame)
                                silent_chunks = 0
                            else:
                                # Always append frames when recording (for natural pauses)
                                if is_recording:
                                    all_frames.append(frame)
                                    silent_chunks += 1
                                else:
                                    # Not recording yet, don't count silence
                                    pass
                            
                            # **OPTIMIZED LIVE TRANSCRIPTION TIMING**
                            recording_duration = current_time - start_time if is_recording else 0
                            time_since_last_update = current_time - last_live_update
                            
                            # Determine update interval (adaptive or fixed)
                            if adaptive_timing and daemon_available:
                                # Faster updates during active speech
                                if speech_activity_level > 0.7:
                                    update_interval = fast_update_threshold  # 400ms during active speech
                                else:
                                    update_interval = daemon_update_interval  # 600ms during pauses
                            else:
                                update_interval = daemon_update_interval if daemon_available else direct_update_interval
                            
                            # Check if we should do live transcription
                            should_update = (
                                is_recording and 
                                recording_duration >= min_audio_duration and
                                time_since_last_update >= update_interval and
                                len(all_frames) > 10  # At least 1 second of audio
                            )
                            
                            if should_update:
                                try:
                                    if daemon_available:
                                        # **OPTIMIZED: Send only recent audio to daemon**
                                        max_frames = int(samplerate * max_chunk_duration / 0.1)  # Convert seconds to frame count
                                        recent_frames = all_frames[-max_frames:] if len(all_frames) > max_frames else all_frames
                                        
                                        if len(recent_frames) > 0:
                                            recent_audio = np.concatenate(recent_frames)
                                            
                                            # Use optimized daemon method
                                            result = await daemon_helper.transcribe_live_chunk(
                                                recent_audio, samplerate, detected_session_language or language
                                            )
                                            
                                            if result and result[0]:
                                                new_text, lang_detected = result
                                                
                                                # Set session language from first transcription
                                                if detected_session_language is None and lang_detected != "unknown":
                                                    detected_session_language = lang_detected
                                                
                                                # Update display if text changed
                                                if new_text and new_text != live_sentence:
                                                    live_sentence = new_text
                                                    live_text.plain = f"💬 {live_sentence}"
                                                    live_display.update(live_text)
                                    
                                    else:
                                        # Direct mode - use existing cumulative logic
                                        result = self._get_cumulative_transcription_with_language(
                                            all_frames, live_transcriber, detected_session_language or language
                                        )
                                        
                                        if result:
                                            new_text, lang_detected = result
                                            if new_text and new_text != live_sentence:
                                                live_sentence = new_text
                                                live_text.plain = f"💬 {live_sentence}"
                                                live_display.update(live_text)
                                    
                                    last_live_update = current_time
                                    
                                except Exception as e:
                                    logger.debug(f"Live transcription error: {e}")
                            
                            # Check if we should stop (only when recording)
                            if is_recording and silent_chunks >= silence_chunks_needed:
                                live_text.plain = f"💬 {live_sentence}\n⏹️  Stopping after {silence_timeout}s silence"
                                live_display.update(live_text)
                                break
                            
                            # Check max duration
                            if time.time() - start_time > max_duration:
                                live_text.plain = f"💬 {live_sentence}\n⏰ Max duration reached"
                                live_display.update(live_text)
                                break
                                
                            # Show pretty live progress
                            duration = time.time() - start_time
                            if is_recording:
                                silence_duration = silent_chunks * 0.1  # Each chunk is roughly 0.1s
                                
                                # Update status in Rich display
                                silence_duration = silent_chunks * 0.1
                                status_simple = "🎤" if has_speech else f"⏸️ {silence_duration:.1f}s"
                                if live_sentence:
                                    live_text.plain = f"💬 {live_sentence}\n{status_simple} {duration:.1f}s"
                                else:
                                    live_text.plain = f"🎤 Recording... {duration:.1f}s"
                                live_display.update(live_text)
                            else:
                                # Before recording starts
                                live_text.plain = f"🎯 Waiting for speech... ({duration:.1f}s)"
                                live_display.update(live_text)
                                  
                        except queue.Empty:
                            # Check if we should stop due to signal
                            if stop_recording.is_set():
                                break
                            continue
                        except KeyboardInterrupt:
                            # This shouldn't happen anymore due to signal handler
                            stop_recording.set()
                            break
                        
        except KeyboardInterrupt:
            # This should be handled by signal handler, but just in case
            stop_recording.set()
        except Exception as e:
            return self._create_error_result(f"Live capture failed: {e}")
        finally:
            # Restore original signal handler
            signal.signal(signal.SIGINT, original_handler)
        
        # Check if we were stopped by user
        if stop_recording.is_set():
            console.print("🛑 [yellow]Processing interrupted recording...[/yellow]")
        
        if not all_frames:
            return self._create_error_result("No speech detected")
        
        # Ensure we have the complete audio for final transcription
        # This is crucial when user presses Ctrl+C - we want ALL recorded audio
        total_frames_captured = len(all_frames)
        console.print(f"[dim]Captured {total_frames_captured} audio frames ({total_frames_captured * 0.1:.1f}s)[/dim]")
        
        # **HYBRID IMMEDIATE + ENHANCED TRANSCRIPTION FLOW**
        console.print("\n[bold blue][FINAL] Processing complete audio with hybrid enhancement...[/bold blue]")
        try:
            full_audio = np.concatenate(all_frames)
            recording_duration = time.time() - start_time
            final_language = detected_session_language or language
            
            if detected_session_language:
                console.print(f"[cyan][LANG] Using detected session language: {detected_session_language}[/cyan]")
            
            # Phase 1: Get immediate result using live model
            immediate_text = None
            immediate_metadata = None
            processing_method = "direct"
            
            if daemon_available:
                # Try daemon for final result using the complete audio
                console.print("[dim]✓ Using daemon for final transcription...[/dim]")
                final_result = await daemon_helper.transcribe_final_audio(
                    full_audio, samplerate, final_language
                )
                if final_result:
                    immediate_text, immediate_metadata = final_result
                    processing_method = "daemon"
                    console.print(f"⚡ [green]Final daemon result ({immediate_metadata.get('model_type', 'unknown')} model): {immediate_text}[/green]")
            
            # Fallback to direct transcription if daemon failed
            if not immediate_text:
                console.print("[dim]⚠ Using direct processing for immediate result...[/dim]")
                final_result = self._perform_final_transcription_from_array(
                    full_audio, samplerate, transcriber, final_language
                )
                
                if final_result:
                    immediate_text, immediate_metadata = final_result
                    processing_method = "direct"
                    console.print(f"⚡ [green]Immediate result: {immediate_text}[/green]")
                else:
                    return self._create_error_result("Immediate transcription failed")
            
            # Set up variables for the final result
            final_text = immediate_text
            transcription_metadata = immediate_metadata
            
            # Phase 2: Start background enhancement (non-blocking)
            if daemon_available and immediate_text and len(immediate_text.strip()) > 3:
                console.print(f"🔧 [dim]Starting background enhancement...[/dim]")
                
                # Create background enhancement task
                enhancement_task = asyncio.create_task(
                    self._background_enhance_transcription(
                        full_audio, samplerate, immediate_text, 
                        final_language, recording_duration
                    )
                )
                
                # Don't await - let it run in background
                asyncio.create_task(self._cleanup_enhancement_task(enhancement_task))
            
            # Display final transcription with beautiful UI
            console = Console()
            transcribed_text = Text(final_text, style="bold white")
            panel = Panel(
                transcribed_text,
                title="[bold blue]📝 Final Transcription[/bold blue]",
                title_align="left",
                border_style="blue",
                padding=(1, 2)
            )
            console.print()
            console.print(panel)
            console.print("✅ [green]Live transcription complete![/green]")
            
            # Create final thought
            thought = self._create_thought(
                content=final_text,
                parent_id=parent_id,
                device=device
            )
            
            # Create metadata
            total_time = time.time() - start_time
            
            # Calculate proper speed ratio
            audio_duration = len(all_frames) * 0.1  # Each frame is ~0.1s
            processing_time = transcription_metadata.get('processing_time')
            if processing_time is None:
                processing_time = transcription_metadata.get('speed_ratio')
            if processing_time is None:
                processing_time = total_time
            
            # Ensure processing_time is valid
            if processing_time and isinstance(processing_time, (int, float)) and processing_time > 0:
                speed_ratio = audio_duration / processing_time
            else:
                speed_ratio = 0.0
            
            # Ensure we have proper language probability
            lang_prob = transcription_metadata.get('language_probability', 0.0)
            if lang_prob is None:
                lang_prob = 0.0
            if lang_prob == 0.0 and daemon_available:
                # Daemon results might have confidence instead
                confidence = transcription_metadata.get('confidence', 0.0)
                if confidence is not None:
                    lang_prob = confidence
            
            metadata = self._create_transcription_metadata(
                transcription_metadata,
                "live_voice_sounddevice",
                total_recording_time=total_time,
                audio_frames_captured=len(all_frames),
                vad_method="volume_based_realtime",
                silence_timeout_used=silence_timeout,
                session_language_detected=detected_session_language,
                text_edited=False,  # No editing since confirmation is removed
                speed_ratio=speed_ratio
            )
            
            # Performance and language info
            language = transcription_metadata.get('language', 'unknown')
            if lang_prob and lang_prob > 0:
                console.print(f"[dim][Language: {language} ({lang_prob:.3f})][/dim]")
            else:
                console.print(f"[dim][Language: {language}][/dim]")
            
            if speed_ratio and speed_ratio > 0:
                console.print(f"[dim][Total time: {total_time:.1f}s, Speed: {speed_ratio:.1f}x real-time][/dim]")
            else:
                console.print(f"[dim][Total time: {total_time:.1f}s][/dim]")
            
            return self._create_success_result(thought, metadata)
            
        except Exception as e:
            return self._create_error_result(f"Final processing failed: {e}")
    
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