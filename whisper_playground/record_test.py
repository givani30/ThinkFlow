#!/usr/bin/env python3
"""
Record a short audio sample to test Whisper with
"""

import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wav
import time

def record_audio(duration=5, sample_rate=16000, filename="test_recording.wav"):
    """Record audio from microphone"""
    print(f"🎤 Recording {duration} seconds of audio...")
    print("3...")
    time.sleep(1)
    print("2...")
    time.sleep(1) 
    print("1...")
    time.sleep(1)
    print("🔴 Recording now! Speak clearly...")
    
    # Record audio
    audio_data = sd.rec(int(duration * sample_rate), 
                       samplerate=sample_rate, 
                       channels=1, 
                       dtype=np.int16)
    
    sd.wait()  # Wait for recording to complete
    
    # Save to file
    wav.write(filename, sample_rate, audio_data)
    print(f"✅ Recording saved to: {filename}")
    
    return filename

def quick_test():
    """Quick recording and transcription test"""
    print("🎤 Quick Whisper Test")
    print("=" * 30)
    
    # Record a short sample
    audio_file = record_audio(duration=3)
    
    # Test transcription
    try:
        import whisper
        print("\n🧠 Loading Whisper model...")
        model = whisper.load_model("tiny")
        
        print("🎵 Transcribing...")
        result = model.transcribe(audio_file)
        
        print(f"\n✨ Result: '{result['text']}'")
        print(f"Language: {result['language']}")
        
    except ImportError:
        print("❌ Whisper not installed. Run: uv add openai-whisper")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    quick_test()