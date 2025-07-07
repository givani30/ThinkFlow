#!/usr/bin/env python3
"""
Whisper playground - experiment with OpenAI Whisper
"""

import whisper
import tempfile
import os

def test_whisper_models():
    """Test different Whisper models"""
    print("🎤 Whisper Playground")
    print("=" * 40)
    
    # List available models
    print("Available models:")
    models = whisper.available_models()
    for model in models:
        print(f"  - {model}")
    
    print("\n" + "=" * 40)
    
    # Test with a small model first
    print("Loading 'medium' model...")
    model = whisper.load_model("medium")
    print(f"Model loaded: {type(model)}")
    
    # Show model info
    print(f"Model device: {model.device}")
    print(f"Model type: {type(model).__name__}")
    
    return model

def test_sample_audio(model):
    """Test with a sample audio file (you'll need to provide one)"""
    # This is just a placeholder - you'd need an actual audio file
    sample_files = [
        "sample.wav",
        "sample.mp3", 
        "sample.m4a"
    ]
    
    for file in sample_files:
        if os.path.exists(file):
            print(f"\n🎵 Testing with {file}...")
            transcribe_file(model, file)
            break
    else:
        print("\n⚠️  No sample audio files found.")
        print("Create a short audio file (sample.wav, sample.mp3, etc.) to test!")

def transcribe_file(model, audio_path):
    """Transcribe a specific audio file with timing metrics"""
    import time
    
    if not os.path.exists(audio_path):
        print(f"❌ File not found: {audio_path}")
        return None
        
    print(f"🎵 Transcribing: {audio_path}")
    
    # Start timing
    start_time = time.time()
    
    # Basic transcription
    result = model.transcribe(audio_path)
    
    # End timing
    end_time = time.time()
    transcription_time = end_time - start_time
    
    # Get audio duration from result
    audio_duration = result.get('duration', 0)
    if not audio_duration and result['segments']:
        audio_duration = result['segments'][-1]['end']
    
    # Calculate speed metrics
    if audio_duration > 0:
        speed_ratio = audio_duration / transcription_time
        print(f"⏱️  Transcription time: {transcription_time:.2f}s")
        print(f"🎧 Audio duration: {audio_duration:.2f}s")
        print(f"🚀 Speed: {speed_ratio:.1f}x real-time")
        if speed_ratio > 1:
            print(f"   📈 {speed_ratio:.1f}x faster than real-time!")
        else:
            print(f"   📉 {1/speed_ratio:.1f}x slower than real-time")
    else:
        print(f"⏱️  Transcription time: {transcription_time:.2f}s")
    
    print(f"Text: {result['text']}")
    print(f"Language detected: {result['language']}")
    print(f"Segments: {len(result['segments'])}")
    
    # Show segments for longer audio
    if len(result['segments']) > 1:
        print("\nSegments:")
        for i, segment in enumerate(result['segments'][:3]):  # Show first 3
            print(f"  {i+1}: [{segment['start']:.1f}s-{segment['end']:.1f}s] {segment['text']}")
    
    return result

if __name__ == "__main__":
    try:
        model = test_whisper_models()
        test_sample_audio(model)
        
        print("\n" + "=" * 40)
        print("💡 Try:")
        print("  python test_whisper.py")
        print("  # or with a specific file:")
        print("  # result = transcribe_file(model, 'your_audio.wav')")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Make sure you have openai-whisper installed:")
        print("  uv add openai-whisper")