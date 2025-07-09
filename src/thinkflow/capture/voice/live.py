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
        
        # Try to initialize daemon connection
        console.print("🔄 [blue]Initializing transcription system...[/blue]")
        try:
            # Initialize daemon directly (we're now async)
            daemon_available = await daemon_helper.initialize()
            
            if daemon_available:
                model_info = daemon_helper.get_model_display_info()
                console.print(f"✅ [green]Daemon ready: {model_info}[/green]")
                transcriber = None  # Will use daemon instead
                live_transcriber = None  # Will use daemon instead
            else:
                console.print("⚠️ [yellow]Daemon unavailable, using direct processing[/yellow]")
                transcriber = self._get_transcriber()
                live_transcriber = self._create_live_transcriber()
                
                # Force actual model loading by creating a tiny dummy audio file and transcribing it
                dummy_audio = np.zeros(int(samplerate * 0.1), dtype=np.float32)  # 0.1 second of silence
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    sf.write(f.name, dummy_audio, samplerate)
                    dummy_result = live_transcriber.transcribe_audio(f.name)
                    Path(f.name).unlink()  # Clean up
                
                console.print(f"✅ [green]Live model ready: {dummy_result.get('model', 'unknown')} on {dummy_result.get('device', 'unknown')}[/green]")
        except Exception as e:
            console.print(f"⚠️ [yellow]Daemon initialization failed: {e}[/yellow]")
            console.print("🔄 [blue]Falling back to direct processing...[/blue]")
            transcriber = self._get_transcriber()
            live_transcriber = self._create_live_transcriber()
            daemon_available = False
            
            # Force actual model loading for fallback
            dummy_audio = np.zeros(int(samplerate * 0.1), dtype=np.float32)  # 0.1 second of silence
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                sf.write(f.name, dummy_audio, samplerate)
                dummy_result = live_transcriber.transcribe_audio(f.name)
                Path(f.name).unlink()  # Clean up
            
            console.print(f"✅ [green]Live model ready: {dummy_result.get('model', 'unknown')} on {dummy_result.get('device', 'unknown')}[/green]")
        start_time = time.time()
        
        # Live display state
        live_sentence = ""
        last_live_update = 0
        detected_session_language = None  # Will be set after first transcription
        
        def callback(indata, frames, time, status):
            """Audio callback - runs in separate thread"""
            if status:
                console.print(f"[red]Audio Error:[/red] {status}")
            q.put(indata.copy())
        
        # Create Rich display objects for live updating text
        live_text = Text("🎯 Waiting for speech...", style="cyan")
        console.print(f"[dim][INFO] Will auto-stop after {silence_timeout}s of silence[/dim]")
        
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
                    
                    while True:
                        try:
                            frame = q.get(timeout=0.1)
                            frame_count += 1
                            
                            # Improved RMS-based VAD with debugging
                            # Convert to float and calculate RMS energy
                            audio_data = frame.astype(np.float32).flatten()
                            rms_energy = np.sqrt(np.mean(audio_data ** 2)) * 1000  # Scale up for easier thresholds
                            has_speech = rms_energy > silence_threshold
                            
                            if has_speech:
                                if not is_recording:
                                    is_recording = True
                                    live_text.plain = "🎤 Recording..."
                                    live_display.update(live_text)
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
                                
                            # Show live transcription periodically when recording (less frequent for daemon)
                            live_chunk_interval = frames_per_chunk * 2 if daemon_available else frames_per_chunk
                            # Start live transcription after just 1 second (10 frames) for daemon
                            min_frames_for_live = 10 if daemon_available else frames_per_chunk
                            
                            # Debug logging
                            if is_recording and frame_count % 10 == 0:  # Every 10 frames (1 second)
                                print(f"[DEBUG] frame_count={frame_count}, live_chunk_interval={live_chunk_interval}, all_frames={len(all_frames)}, min_frames={min_frames_for_live}")
                                print(f"[DEBUG] modulo check: {frame_count % live_chunk_interval == 0}, frames check: {len(all_frames) > min_frames_for_live}")
                            
                            if is_recording and frame_count % live_chunk_interval == 0 and len(all_frames) > min_frames_for_live:
                                print(f"[DEBUG] Starting live transcription with {len(all_frames)} frames")
                                
                                # For daemon, use cumulative audio but with timeout to avoid lag
                                if daemon_available:
                                    # Use cumulative audio for growing sentence but with timeout
                                    cumulative_audio = np.concatenate(all_frames)
                                    print(f"[DEBUG] Calling daemon with {len(cumulative_audio)} audio samples")
                                    result = await daemon_helper.transcribe_live_chunk(cumulative_audio, samplerate, language)
                                    print(f"[DEBUG] Daemon result: {result}")
                                else:
                                    # Use direct transcription with ALL audio for growing sentence
                                    result = self._get_cumulative_transcription_with_language(all_frames, live_transcriber, language)
                                    print(f"[DEBUG] Direct transcription result: {result}")
                                
                                if result:
                                    new_text, lang_detected = result
                                    print(f"[DEBUG] Got text: '{new_text}', lang: {lang_detected}")
                                    
                                    # Set session language from first transcription
                                    if detected_session_language is None and lang_detected:
                                        detected_session_language = lang_detected
                                        console.print(f"\n🌍 [cyan]Session language detected: {detected_session_language}[/cyan]")
                                    
                                    if new_text and new_text != live_sentence:
                                        live_sentence = new_text
                                        last_live_update = time.time()
                                        # Update Rich display with growing sentence
                                        live_text.plain = f"💬 {live_sentence}"
                                        live_display.update(live_text)
                                        print(f"[DEBUG] Updated live sentence to: '{live_sentence}'")
                                    else:
                                        print(f"[DEBUG] No update - same text or empty")
                                else:
                                    print(f"[DEBUG] No result from transcription")
                            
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
                            continue
                        except KeyboardInterrupt:
                            live_text.plain = f"💬 {live_sentence}\n❌ Stopped by user"
                            live_display.update(live_text)
                            break
                        
        except Exception as e:
            return self._create_error_result(f"Live capture failed: {e}")
        
        if not all_frames:
            return self._create_error_result("No speech detected")
        
        # Final transcription on complete audio
        console.print("\n[bold blue][FINAL] Processing complete audio for final transcription...[/bold blue]")
        try:
            full_audio = np.concatenate(all_frames)
            # Use detected session language for consistency, fallback to original language parameter
            final_language = detected_session_language or language
            if detected_session_language:
                console.print(f"[cyan][LANG] Using detected session language: {detected_session_language}[/cyan]")
            
            if daemon_available:
                # Use daemon for final transcription
                console.print("[dim]✓ Using daemon for final transcription[/dim]")
                final_result = await daemon_helper.transcribe_final_audio(full_audio, samplerate, final_language)
                
                if final_result:
                    final_text, transcription_metadata = final_result
                else:
                    return self._create_error_result("Final transcription failed")
            else:
                # Use direct transcription
                console.print("[dim]⚠ Using direct processing for final transcription[/dim]")
                final_result = self._perform_final_transcription_from_array(
                    full_audio, samplerate, transcriber, final_language
                )
                
                if not final_result:
                    return self._create_error_result("Final transcription failed")
                    
                final_text, transcription_metadata = final_result
            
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
            metadata = self._create_transcription_metadata(
                transcription_metadata,
                "live_voice_sounddevice",
                total_recording_time=total_time,
                audio_frames_captured=len(all_frames),
                vad_method="volume_based_realtime",
                silence_timeout_used=silence_timeout,
                session_language_detected=detected_session_language,
                text_edited=False  # No editing since confirmation is removed
            )
            
            # Performance and language info
            lang_prob = transcription_metadata.get('language_probability', 0)
            if lang_prob is not None:
                console.print(f"[dim][Language: {transcription_metadata.get('language', 'unknown')} "
                             f"({lang_prob:.3f})][/dim]")
            else:
                console.print(f"[dim][Language: {transcription_metadata.get('language', 'unknown')}][/dim]")
            speed_ratio = transcription_metadata.get('speed_ratio', 0)
            if speed_ratio is not None:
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