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

# Note: We use faster-whisper's built-in VAD (Silero VAD) instead of webrtcvad

import wave
import numpy as np
from .base import BaseCaptureProvider, CaptureResult
from ..voice import VoiceTranscriber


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
        
        # faster-whisper includes Silero VAD - no additional dependencies needed
    
    def _get_transcriber(self) -> VoiceTranscriber:
        """Get or create the voice transcriber"""
        if self.transcriber is None:
            self.transcriber = VoiceTranscriber(force_cpu=self.force_cpu)
        return self.transcriber
    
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
        silence_timeout: float = 1.5,
        chunk_duration: float = 2.0,
        language: Optional[str] = None,
        parent_id: Optional[str] = None,
        device: str = "desktop",
        on_live_text: Optional[Callable[[str], None]] = None
    ) -> CaptureResult:
        """
        Live voice capture with real-time transcription and VAD-based stopping.
        
        Workflow:
        1. Start recording to continuous buffer
        2. Transcribe recent audio chunks for live feedback
        3. Detect end of speech with VAD
        4. Final high-accuracy transcription on complete audio
        5. User confirmation before saving
        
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
        print("🎤 [MIC] Starting live voice capture...")
        
        try:
            audio = pyaudio.PyAudio()
        except Exception as e:
            return self._create_error_result(f"Audio initialization failed: {e}")
        
        # Audio stream setup
        try:
            stream = audio.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                frames_per_buffer=self.CHUNK
            )
        except Exception as e:
            audio.terminate()
            return self._create_error_result(f"Audio stream failed: {e}")
        
        # Use simple volume-based VAD for real-time detection
        # faster-whisper's VAD will be used during transcription
        
        # Recording state
        audio_buffer = collections.deque(maxlen=int(max_duration * self.RATE / self.CHUNK))
        chunk_frames = int(chunk_duration * self.RATE / self.CHUNK)
        live_transcriber = self._get_transcriber()
        
        recording = True
        start_time = time.time()
        last_speech_time = start_time
        frame_count = 0
        last_live_transcription = ""
        
        print("[LIVE] Listening... (speak now)")
        print("[INFO] Will auto-stop after {:.1f}s of silence".format(silence_timeout))
        
        try:
            while recording:
                # Read audio chunk
                try:
                    data = stream.read(self.CHUNK, exception_on_overflow=False)
                    audio_buffer.append(data)
                    frame_count += 1
                except Exception as e:
                    print(f"[ERROR] Audio read failed: {e}")
                    break
                
                # Check for speech activity
                current_time = time.time()
                is_speech = self._detect_speech(data)
                
                if is_speech:
                    last_speech_time = current_time
                
                # Check silence timeout
                silence_duration = current_time - last_speech_time
                if silence_duration > silence_timeout and frame_count > chunk_frames:
                    print(f"\n[VAD] Detected {silence_duration:.1f}s silence - stopping")
                    recording = False
                    break
                
                # Check max duration
                if current_time - start_time > max_duration:
                    print(f"\n[TIME] Max duration reached - stopping")
                    recording = False
                    break
                
                # Live transcription every chunk_duration
                if frame_count % chunk_frames == 0 and len(audio_buffer) >= chunk_frames:
                    self._perform_live_transcription(
                        audio_buffer, 
                        chunk_frames,
                        live_transcriber,
                        language,
                        on_live_text
                    )
                
                # Show progress
                duration = current_time - start_time
                silence_indicator = "🔴" if is_speech else "⚫"
                print(f"\r{silence_indicator} [{duration:.1f}s] Silence: {silence_duration:.1f}s", 
                      end="", flush=True)
                
        except KeyboardInterrupt:
            print("\n[STOP] Recording stopped by user")
            recording = False
        
        finally:
            stream.stop_stream()
            stream.close()
            audio.terminate()
        
        # Check if we have enough audio
        if len(audio_buffer) < chunk_frames // 2:
            return self._create_error_result("Recording too short - no speech detected")
        
        # Step 4: High-accuracy final transcription
        print("\n[FINAL] Processing complete audio for final transcription...")
        final_result = self._perform_final_transcription(
            audio_buffer, 
            live_transcriber, 
            language
        )
        
        if not final_result:
            return self._create_error_result("Final transcription failed")
        
        final_text, transcription_metadata = final_result
        
        # Step 5: User confirmation
        confirmed_text = self._get_user_confirmation(final_text)
        
        if not confirmed_text:
            return self._create_error_result("User cancelled capture")
        
        # Create final thought
        thought = self._create_thought(
            content=confirmed_text,
            parent_id=parent_id,
            device=device
        )
        
        # Create comprehensive metadata
        total_time = time.time() - start_time
        metadata = {
            "capture_method": "live_voice",
            "total_recording_time": total_time,
            "audio_buffer_size": len(audio_buffer),
            "final_transcription_time": transcription_metadata.get("transcription_time", 0),
            "speed_ratio": transcription_metadata.get("speed_ratio", 0),
            "detected_language": transcription_metadata.get("language", "unknown"),
            "language_confidence": transcription_metadata.get("language_probability", 0),
            "model_used": transcription_metadata.get("model", "unknown"),
            "device_used": transcription_metadata.get("device", "unknown"),
            "vad_method": "volume_based_realtime_plus_silero_final",
            "silence_timeout_used": silence_timeout,
            "final_text_confirmed": confirmed_text != final_text
        }
        
        print(f"[SUCCESS] Thought captured with live workflow!")
        return self._create_success_result(thought, metadata)
    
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