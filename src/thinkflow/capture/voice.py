"""
Voice capture provider for ThinkFlow.

Handles capturing thoughts from voice input using Whisper transcription.
"""

import tempfile
import time
import threading
import queue
import collections
from pathlib import Path
from typing import Optional, Dict, Any, Callable

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    pyaudio = None

try:
    import sounddevice as sd
    import soundfile as sf
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False
    sd = None
    sf = None


import wave
import numpy as np
from rich.live import Live
from rich.text import Text
from rich.console import Console
from .base import BaseCaptureProvider, CaptureResult
from ..voice import VoiceTranscriber

# Rich console for better display
live_console = Console()


class VoiceCaptureProvider(BaseCaptureProvider):
    """
    Voice capture provider for recording and transcribing speech.
    
    Features:
    - Real-time voice recording using PyAudio
    - Automatic transcription using faster-whisper
    - Support for key-press to stop recording
    - Multilingual support (Dutch/English)
    """
    
    # Audio configuration optimized for Whisper
    CHUNK = 1024
    FORMAT = pyaudio.paInt16 if PYAUDIO_AVAILABLE else None
    CHANNELS = 1
    RATE = 16000  # Whisper prefers 16kHz
    
    def __init__(self, force_cpu: bool = False):
        super().__init__("voice")
        self.force_cpu = force_cpu
        self.transcriber = None
        self._check_dependencies()
    
    def _check_dependencies(self) -> None:
        """Check if required dependencies are available"""
        if not PYAUDIO_AVAILABLE:
            raise ImportError(
                "PyAudio is not installed. "
                "Install with: uv add pyaudio"
            )
        
        if not SOUNDDEVICE_AVAILABLE:
            print("[WARNING] sounddevice not available - live capture will use fallback mode")
        
        # faster-whisper includes Silero VAD - no additional dependencies needed
    
    def _get_transcriber(self) -> VoiceTranscriber:
        """Get or create the voice transcriber with centralized multilingual config"""
        if self.transcriber is None:
            self.transcriber = VoiceTranscriber(force_cpu=self.force_cpu)
            # Apply centralized multilingual configuration
            self._apply_multilingual_config(self.transcriber)
        return self.transcriber
    
    def _apply_multilingual_config(self, transcriber: VoiceTranscriber) -> None:
        """Apply consistent multilingual configuration to any transcriber"""
        # This ensures both live and final transcribers use identical settings
        # The configuration will be applied in the transcribe_audio method
        transcriber._multilingual_config = {
            "task": "transcribe",  # Always transcribe, never translate
            "multilingual": True   # Enable proper mixed-language handling
        }
    
    def _record_audio(self, max_duration: float = 300.0) -> Optional[str]:
        """
        Record audio from microphone until key press or max duration.
        
        Args:
            max_duration: Maximum recording duration in seconds
            
        Returns:
            Path to recorded audio file, or None if recording failed
        """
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
            
            print(f"[REC] Recording started... Press ENTER to stop (max {max_duration}s)")
            
            frames = []
            recording = True
            start_time = time.time()
            
            def listen_for_stop():
                nonlocal recording
                input()  # Wait for Enter key
                recording = False
                print("\n[STOP] Stopping recording...")
            
            # Start listening for key press in separate thread
            stop_thread = threading.Thread(target=listen_for_stop)
            stop_thread.daemon = True
            stop_thread.start()
            
            try:
                while recording:
                    data = stream.read(self.CHUNK, exception_on_overflow=False)
                    frames.append(data)
                    
                    # Check max duration
                    duration = time.time() - start_time
                    if duration >= max_duration:
                        print(f"\n[TIME] Max duration ({max_duration}s) reached")
                        recording = False
                        break
                    
                    # Show progress
                    print(f"\r[TIME] Recording: {duration:.1f}s", end="", flush=True)
                    
            except KeyboardInterrupt:
                print("\n[STOP] Recording stopped by Ctrl+C")
                recording = False
            
            # Cleanup
            stream.stop_stream()
            stream.close()
            audio.terminate()
            
            duration = time.time() - start_time
            print(f"\n[DONE] Recording complete: {duration:.1f}s")
            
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
    
    def capture(
        self,
        max_duration: float = 300.0,
        language: Optional[str] = None,
        parent_id: Optional[str] = None,
        device: str = "desktop"
    ) -> CaptureResult:
        """
        Capture a thought from voice input.
        
        Args:
            max_duration: Maximum recording duration in seconds
            language: Language code for transcription (None for auto-detect)
            parent_id: Optional parent thought ID
            device: Device identifier
            
        Returns:
            CaptureResult containing the transcribed thought
        """
        recording_start = time.time()
        audio_file = None
        
        try:
            # Record audio
            print("[MIC] Starting voice capture...")
            audio_file = self._record_audio(max_duration)
            
            if not audio_file:
                return self._create_error_result("Recording failed")
            
            recording_time = time.time() - recording_start
            
            # Transcribe audio
            print("[TRANS] Transcribing audio...")
            transcriber = self._get_transcriber()
            transcription_result = transcriber.transcribe_audio(
                audio_file, 
                language=language
            )
            
            # Check if transcription was successful
            if not transcription_result["text"].strip():
                return self._create_error_result(
                    "No speech detected in recording",
                    metadata={
                        "recording_duration": recording_time,
                        "transcription_result": transcription_result
                    }
                )
            
            # Create thought from transcription
            thought = self._create_thought(
                content=transcription_result["text"],
                parent_id=parent_id,
                device=device
            )
            
            # Create comprehensive metadata
            metadata = {
                "capture_method": "voice_recording",
                "recording_duration": recording_time,
                "transcription_time": transcription_result["transcription_time"],
                "speed_ratio": transcription_result["speed_ratio"],
                "detected_language": transcription_result["language"],
                "language_confidence": transcription_result["language_probability"],
                "model_used": transcription_result["model"],
                "device_used": transcription_result["device"],
                "audio_duration": transcription_result["duration"],
                "total_time": recording_time + transcription_result["transcription_time"]
            }
            
            print(f"[SUCCESS] Captured: \"{transcription_result['text']}\"")
            print(f"[LANG] Language: {transcription_result['language']} ({transcription_result['language_probability']:.3f})")
            print(f"[PERF] Speed: {transcription_result['speed_ratio']:.2f}x real-time")
            
            return self._create_success_result(thought, metadata)
            
        except Exception as e:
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
        Capture a thought from an existing audio file.
        
        Args:
            audio_path: Path to audio file
            language: Language code for transcription (None for auto-detect)
            parent_id: Optional parent thought ID
            device: Device identifier
            
        Returns:
            CaptureResult containing the transcribed thought
        """
        try:
            audio_path = Path(audio_path)
            if not audio_path.exists():
                return self._create_error_result(f"Audio file not found: {audio_path}")
            
            # Transcribe audio file
            transcriber = self._get_transcriber()
            transcription_result = transcriber.transcribe_audio(
                audio_path, 
                language=language
            )
            
            # Check if transcription was successful
            if not transcription_result["text"].strip():
                return self._create_error_result(
                    "No speech detected in audio file",
                    metadata={"transcription_result": transcription_result}
                )
            
            # Create thought from transcription
            thought = self._create_thought(
                content=transcription_result["text"],
                parent_id=parent_id,
                device=device
            )
            
            # Create metadata
            metadata = {
                "capture_method": "audio_file",
                "source_file": str(audio_path),
                "transcription_time": transcription_result["transcription_time"],
                "speed_ratio": transcription_result["speed_ratio"],
                "detected_language": transcription_result["language"],
                "language_confidence": transcription_result["language_probability"],
                "model_used": transcription_result["model"],
                "device_used": transcription_result["device"],
                "audio_duration": transcription_result["duration"]
            }
            
            return self._create_success_result(thought, metadata)
            
        except Exception as e:
            return self._create_error_result(f"File transcription failed: {str(e)}")
    
    def capture_live(
        self,
        max_duration: float = 300.0,
        silence_timeout: float = 2.5,
        chunk_duration: float = 1.5,  # Reduced from 2.0 to 1.5 for faster first transcription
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
        if not SOUNDDEVICE_AVAILABLE:
            print("[WARNING] Using fallback mode - live capture may be less responsive")
            return self._capture_live_fallback(max_duration, silence_timeout, chunk_duration, 
                                             language, parent_id, device, on_live_text)
            
        print("🎤 [MIC] Starting live voice capture...")
        
        # Set up audio parameters
        samplerate = 16000  # Whisper requires 16kHz
        channels = 1
        q = queue.Queue()
        all_frames = []
        silent_chunks = 0
        is_recording = False
        silence_threshold = 2.0  # Lower threshold - more sensitive to quiet speech
        # Calculate chunks needed based on actual audio callback rate (~10 fps)
        silence_chunks_needed = int(silence_timeout * 10)  # Roughly 10 chunks per second
        transcriber = self._get_transcriber()
        # Create and preload a faster transcriber for live transcription
        print("🔄 Preloading live transcription model...")
        live_transcriber = VoiceTranscriber(force_cpu=self.force_cpu, model_size="medium")
        # Apply the same multilingual configuration as final transcriber
        self._apply_multilingual_config(live_transcriber)
        
        # Force actual model loading by creating a tiny dummy audio file and transcribing it
        import tempfile
        dummy_audio = np.zeros(int(samplerate * 0.1), dtype=np.float32)  # 0.1 second of silence
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            sf.write(f.name, dummy_audio, samplerate)
            dummy_result = live_transcriber.transcribe_audio(f.name)
            Path(f.name).unlink()  # Clean up
        
        print(f"✅ Live model ready: medium on {dummy_result.get('device', 'unknown')}")
        start_time = time.time()
        
        # Live display state
        live_sentence = ""
        last_live_update = 0
        detected_session_language = None  # Will be set after first transcription
        
        def callback(indata, frames, time, status):
            """Audio callback - runs in separate thread"""
            if status:
                print(f"[red]Audio Error:[/red] {status}")
            q.put(indata.copy())
        
        # Create Rich display objects for live updating text
        live_text = Text("🎯 Waiting for speech...", style="cyan")
        print(f"[INFO] Will auto-stop after {silence_timeout}s of silence")
        
        try:
            # Use Rich Live display for clean growing text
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
                            
                            # Optional debug: uncomment to see RMS levels
                            # if frame_count % 10 == 0:  # Every second
                            #     print(f"\n[DEBUG] RMS: {rms_energy:.2f}, Threshold: {silence_threshold}, Speech: {has_speech}")
                            #     print(f"[DEBUG] silent_chunks: {silent_chunks}, needed: {silence_chunks_needed}")
                            #     print("", end="")
                            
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
                                
                            # Show live transcription periodically when recording
                            if is_recording and frame_count % frames_per_chunk == 0 and len(all_frames) > frames_per_chunk:
                                # Get transcription of ALL audio recorded so far for growing sentence
                                result = self._get_cumulative_transcription_with_language(all_frames, live_transcriber, language)
                                if result:
                                    new_text, lang_detected = result
                                    
                                    # Set session language from first transcription
                                    if detected_session_language is None and lang_detected:
                                        detected_session_language = lang_detected
                                        print(f"\n🌍 Session language detected: {detected_session_language}")
                                    
                                    if new_text and new_text != live_sentence:
                                        live_sentence = new_text
                                        last_live_update = time.time()
                                        # Update Rich display with growing sentence
                                        live_text.plain = f"💬 {live_sentence}"
                                        live_display.update(live_text)
                            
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
                                
                                # Rich display handles all formatting now
                                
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
        print("\n[FINAL] Processing complete audio for final transcription...")
        try:
            full_audio = np.concatenate(all_frames)
            # Use detected session language for consistency, fallback to original language parameter
            final_language = detected_session_language or language
            if detected_session_language:
                print(f"[LANG] Using detected session language: {detected_session_language}")
            
            final_result = self._perform_final_transcription_from_array(
                full_audio, samplerate, transcriber, final_language
            )
            
            if not final_result:
                return self._create_error_result("Final transcription failed")
                
            final_text, transcription_metadata = final_result
            
            # User confirmation
            confirmed_text = self._get_user_confirmation(final_text)
            
            if not confirmed_text:
                return self._create_error_result("User cancelled capture")
            
            # Create final thought
            thought = self._create_thought(
                content=confirmed_text,
                parent_id=parent_id,
                device=device
            )
            
            # Create metadata
            total_time = time.time() - start_time
            metadata = {
                "capture_method": "live_voice_sounddevice",
                "total_recording_time": total_time,
                "audio_frames_captured": len(all_frames),
                "final_transcription_time": transcription_metadata.get("transcription_time", 0),
                "speed_ratio": transcription_metadata.get("speed_ratio", 0),
                "detected_language": transcription_metadata.get("language", "unknown"),
                "language_confidence": transcription_metadata.get("language_probability", 0),
                "model_used": transcription_metadata.get("model", "unknown"),
                "device_used": transcription_metadata.get("device", "unknown"),
                "vad_method": "volume_based_realtime",
                "silence_timeout_used": silence_timeout,
                "final_text_confirmed": confirmed_text != final_text
            }
            
            print(f"[SUCCESS] Live thought captured: {confirmed_text}")
            print(f"[Language: {transcription_metadata.get('language', 'unknown')} "
                  f"({transcription_metadata.get('language_probability', 0):.3f})]")
            print(f"[Total time: {total_time:.1f}s, Speed: {transcription_metadata.get('speed_ratio', 0):.1f}x real-time]")
            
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
        print("[FALLBACK] Using PyAudio-based live capture")
        
        try:
            audio = pyaudio.PyAudio()
        except Exception as e:
            return self._create_error_result(f"Audio initialization failed: {e}")
        
        # This is a simplified version of the original implementation
        # that focuses on basic functionality rather than advanced live features
        try:
            stream = audio.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                frames_per_buffer=self.CHUNK
            )
            
            print("[LIVE] Recording... Press ENTER to stop")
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
                    print(f"[ERROR] Audio read failed: {e}")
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
            
            # User confirmation
            confirmed_text = self._get_user_confirmation(result["text"])
            if not confirmed_text:
                return self._create_error_result("User cancelled capture")
            
            thought = self._create_thought(
                content=confirmed_text,
                parent_id=parent_id,
                device=device
            )
            
            metadata = {
                "capture_method": "live_voice_fallback",
                "detected_language": result.get("language", "unknown"),
                "language_confidence": result.get("language_probability", 0),
                "model_used": result.get("model", "unknown")
            }
            
            return self._create_success_result(thought, metadata)
            
        except Exception as e:
            return self._create_error_result(f"Fallback capture failed: {e}")
        finally:
            try:
                audio.terminate()
            except:
                pass
    
    def _detect_speech(self, audio_data: bytes) -> bool:
        """Simple volume-based speech detection for real-time VAD"""
        audio_array = np.frombuffer(audio_data, dtype=np.int16)
        # Calculate RMS volume with safe handling of edge cases
        rms = np.sqrt(np.mean(np.square(audio_array.astype(np.float64))))
        return rms > 500  # Threshold for speech detection
    
    def _perform_live_transcription(
        self, 
        audio_buffer: collections.deque, 
        chunk_frames: int,
        transcriber: VoiceTranscriber,
        language: Optional[str],
        on_live_text: Optional[Callable[[str], None]]
    ) -> None:
        """Perform live transcription on recent audio chunk"""
        try:
            # Get recent audio frames
            recent_frames = list(audio_buffer)[-chunk_frames:]
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Write audio data
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(self.CHANNELS)
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(self.RATE)
                wf.writeframes(b''.join(recent_frames))
            
            # Quick transcription
            result = transcriber.transcribe_audio(temp_path, language)
            live_text = result["text"].strip()
            
            if live_text:
                print(f"\r[LIVE] {live_text}")
                if on_live_text:
                    on_live_text(live_text)
            
            # Cleanup
            Path(temp_path).unlink()
            
        except Exception as e:
            print(f"\r[LIVE] Transcription error: {e}")
    
    def _get_cumulative_transcription_with_language(
        self,
        all_frames: list,
        transcriber: VoiceTranscriber,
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
            # print(f"\n[DEBUG] Cumulative transcription error: {e}")
            return None

    def _get_cumulative_transcription(
        self,
        all_frames: list,
        transcriber: VoiceTranscriber,
        language: Optional[str]
    ) -> Optional[str]:
        """Get transcription of ALL audio recorded so far for growing sentence"""
        result = self._get_cumulative_transcription_with_language(all_frames, transcriber, language)
        return result[0] if result else None

    def _get_live_transcription(
        self,
        all_frames: list,
        transcriber: VoiceTranscriber,
        language: Optional[str]
    ) -> Optional[str]:
        """Get live transcription of recent audio for real-time feedback"""
        try:
            # Take last 2 seconds of audio (20 frames at 0.1s each)
            recent_frames = all_frames[-20:] if len(all_frames) >= 20 else all_frames
            if len(recent_frames) < 5:  # Need at least 0.5s of audio
                return None
                
            # Convert to numpy array and save temporarily
            recent_audio = np.concatenate(recent_frames)
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Write recent audio
            sf.write(temp_path, recent_audio, 16000)
            
            # Quick transcription with error handling
            result = transcriber.transcribe_audio(temp_path, language)
            live_text = result["text"].strip()
            
            # Cleanup
            Path(temp_path).unlink()
            
            if live_text and len(live_text) > 3:  # Only return meaningful text
                return live_text
            return None
            
        except Exception as e:
            # Debug: uncomment this line to see live transcription errors
            # print(f"\n[DEBUG] Live transcription error: {e}")
            return None
    
    def _show_live_transcription(
        self,
        all_frames: list,
        transcriber: VoiceTranscriber,
        language: Optional[str]
    ) -> None:
        """Legacy method - kept for compatibility with old code"""
        live_text = self._get_live_transcription(all_frames, transcriber, language)
        if live_text:
            print(f"\n[LIVE] {live_text}")
    
    def _perform_final_transcription_from_array(
        self,
        audio_array: np.ndarray,
        samplerate: int,
        transcriber: VoiceTranscriber,
        language: Optional[str]
    ) -> Optional[tuple[str, Dict[str, Any]]]:
        """Perform final transcription on audio numpy array"""
        try:
            # Save audio array to temporary file
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Write audio using soundfile
            sf.write(temp_path, audio_array, samplerate)
            
            # Final transcription
            result = transcriber.transcribe_audio(temp_path, language)
            
            # Cleanup
            Path(temp_path).unlink()
            
            return result["text"].strip(), result
            
        except Exception as e:
            print(f"[ERROR] Final transcription failed: {e}")
            return None
    
    def _perform_final_transcription(
        self, 
        audio_buffer: collections.deque,
        transcriber: VoiceTranscriber,
        language: Optional[str]
    ) -> Optional[tuple[str, Dict[str, Any]]]:
        """Perform final high-accuracy transcription on complete audio"""
        try:
            # Save complete buffer to file
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Write complete audio
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(self.CHANNELS)
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(self.RATE)
                wf.writeframes(b''.join(audio_buffer))
            
            # Final transcription
            result = transcriber.transcribe_audio(temp_path, language)
            
            # Cleanup
            Path(temp_path).unlink()
            
            return result["text"].strip(), result
            
        except Exception as e:
            print(f"[ERROR] Final transcription failed: {e}")
            return None
    
    def _get_user_confirmation(self, text: str) -> Optional[str]:
        """Get user confirmation for the transcribed text"""
        print(f"\n" + "="*60)
        print(f"FINAL: \"{text}\"")
        print("="*60)
        
        while True:
            try:
                response = input("\nSave? [Y/n/e] (Yes / No / Edit) > ").strip().lower()
                
                if response in ('', 'y', 'yes'):
                    return text
                elif response in ('n', 'no'):
                    print("[CANCELLED] Thought discarded")
                    return None
                elif response in ('e', 'edit'):
                    print(f"Current text: {text}")
                    edited = input("Enter corrected text: ").strip()
                    if edited:
                        return edited
                    else:
                        print("Empty text - using original")
                        continue
                else:
                    print("Please enter Y (yes), n (no), or e (edit)")
                    
            except (KeyboardInterrupt, EOFError):
                print("\n[CANCELLED] User interrupted")
                return None

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current transcription model"""
        if self.transcriber is None:
            self.transcriber = VoiceTranscriber(force_cpu=self.force_cpu)
        return self.transcriber.get_model_info()