#!/usr/bin/env python3
"""
Test voice recording with key press to stop
"""

import pyaudio
import wave
import threading
import time
import os

def record_voice():
    """Record voice until key is pressed"""
    print("[MIC] Voice Recording Test")
    print("=" * 50)
    
    # Audio configuration
    CHUNK = 1024
    FORMAT = pyaudio.paInt16
    CHANNELS = 1
    RATE = 16000  # Whisper prefers 16kHz
    
    # Initialize PyAudio
    try:
        audio = pyaudio.PyAudio()
    except Exception as e:
        print(f"[ERROR] Error initializing audio: {e}")
        print("[TIP] Try: pip install pyaudio")
        return None
    
    # Check available input devices
    print("[INFO] Available audio input devices:")
    for i in range(audio.get_device_count()):
        device_info = audio.get_device_info_by_index(i)
        if device_info['maxInputChannels'] > 0:
            print(f"   {i}: {device_info['name']} (channels: {device_info['maxInputChannels']})")
    
    print(f"\n[AUDIO] Recording settings:")
    print(f"   Sample rate: {RATE} Hz")
    print(f"   Channels: {CHANNELS}")
    print(f"   Format: 16-bit PCM")
    
    # Start recording
    try:
        stream = audio.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK
        )
    except Exception as e:
        print(f"[ERROR] Error opening audio stream: {e}")
        audio.terminate()
        return None
    
    print(f"\n[REC] Recording started... Press ENTER to stop")
    
    frames = []
    recording = True
    
    def listen_for_stop():
        nonlocal recording
        input()  # Wait for Enter key
        recording = False
        print("\n[STOP] Stopping recording...")
    
    # Start listening for key press in separate thread
    stop_thread = threading.Thread(target=listen_for_stop)
    stop_thread.daemon = True
    stop_thread.start()
    
    start_time = time.time()
    
    try:
        while recording:
            data = stream.read(CHUNK, exception_on_overflow=False)
            frames.append(data)
            
            # Show recording progress
            duration = time.time() - start_time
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
    
    # Save to file
    output_file = "voice_test.wav"
    try:
        with wave.open(output_file, 'wb') as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(audio.get_sample_size(FORMAT))
            wf.setframerate(RATE)
            wf.writeframes(b''.join(frames))
        
        file_size = os.path.getsize(output_file) / 1024  # KB
        print(f"[SAVE] Saved to: {output_file} ({file_size:.1f} KB)")
        
        return output_file
        
    except Exception as e:
        print(f"[ERROR] Error saving file: {e}")
        return None

def test_playback(audio_file):
    """Test playback of recorded audio"""
    if not audio_file or not os.path.exists(audio_file):
        print("[ERROR] No audio file to test")
        return
    
    print(f"\n[PLAY] Testing playback of {audio_file}")
    
    try:
        import pygame
        pygame.mixer.init()
        pygame.mixer.music.load(audio_file)
        pygame.mixer.music.play()
        
        print("[>] Playing audio... Press ENTER to stop")
        input()
        pygame.mixer.music.stop()
        
    except ImportError:
        print("[TIP] Install pygame for playback test: pip install pygame")
    except Exception as e:
        print(f"[ERROR] Playback error: {e}")

def quick_transcribe(audio_file):
    """Quick transcription test with fastest model"""
    if not audio_file or not os.path.exists(audio_file):
        print("[ERROR] No audio file to transcribe")
        return
    
    print(f"\n[TRANS] Quick transcription test...")
    
    try:
        from faster_whisper import WhisperModel
        
        # Use tiny model for quick test
        print("[LOAD] Loading tiny model...")
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        
        print("[PROC] Transcribing...")
        start_time = time.time()
        segments, info = model.transcribe(
            audio_file,
            beam_size=1,  # Fast settings
            temperature=0.0,
            vad_filter=True,
            language=None
        )
        
        text = " ".join([segment.text for segment in segments]).strip()
        transcribe_time = time.time() - start_time
        
        print(f"[TIME] Transcription: {transcribe_time:.2f}s")
        print(f"[LANG] Language: {info.language} ({info.language_probability:.3f})")
        print(f"[TEXT] Text: \"{text}\"")
        
    except ImportError:
        print("[TIP] Install faster-whisper for transcription: pip install faster-whisper")
    except Exception as e:
        print(f"[ERROR] Transcription error: {e}")

if __name__ == "__main__":
    # Record voice
    audio_file = record_voice()
    
    if audio_file:
        print(f"\n" + "=" * 50)
        print("[SUCCESS] Recording successful!")
        
        # Optional tests
        while True:
            print(f"\nWhat would you like to do next?")
            print("1. [PLAY] Test playback")
            print("2. [TRANS] Quick transcription")
            print("3. [REC] Record again")
            print("4. [EXIT] Exit")
            
            choice = input("\nChoice (1-4): ").strip()
            
            if choice == "1":
                test_playback(audio_file)
            elif choice == "2":
                quick_transcribe(audio_file)
            elif choice == "3":
                audio_file = record_voice()
                if not audio_file:
                    break
            elif choice == "4":
                print("[BYE] Goodbye!")
                break
            else:
                print("[ERROR] Invalid choice")