#!/usr/bin/env python3
"""
Test tiny model for speed - for real-time voice capture
"""

import time
import os

def test_tiny_models(audio_file):
    """Test tiny models from both libraries"""
    print("🚀 Testing TINY models for real-time performance")
    print("="*60)
    
    results = []
    
    # Test openai-whisper tiny
    try:
        print("\n🐍 openai-whisper tiny...")
        import whisper
        start = time.time()
        model = whisper.load_model("tiny")
        load_time = time.time() - start
        
        start = time.time()
        result = model.transcribe(audio_file)
        transcribe_time = time.time() - start
        
        audio_duration = result.get('duration', 0)
        if not audio_duration and result['segments']:
            audio_duration = result['segments'][-1]['end']
            
        speed_ratio = audio_duration / transcribe_time
        
        print(f"   Load: {load_time:.2f}s, Transcribe: {transcribe_time:.2f}s")
        print(f"   Speed: {speed_ratio:.1f}x real-time")
        print(f"   Text: {result['text'][:50]}...")
        
        results.append(('openai-whisper tiny', transcribe_time, speed_ratio))
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test faster-whisper tiny with optimizations
    try:
        print("\n⚡ faster-whisper tiny (int8, optimized)...")
        from faster_whisper import WhisperModel
        
        start = time.time()
        model = WhisperModel(
            "tiny", 
            device="cpu", 
            compute_type="int8",
            cpu_threads=4,
            num_workers=1  # tiny model doesn't need many workers
        )
        load_time = time.time() - start
        
        start = time.time()
        segments, info = model.transcribe(
            audio_file,
            beam_size=1,
            best_of=1,
            temperature=0,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=300)
        )
        
        # Collect text
        text_segments = []
        for segment in segments:
            text_segments.append(segment.text)
        transcribe_time = time.time() - start
        
        full_text = "".join(text_segments).strip()
        speed_ratio = info.duration / transcribe_time
        
        print(f"   Load: {load_time:.2f}s, Transcribe: {transcribe_time:.2f}s")
        print(f"   Speed: {speed_ratio:.1f}x real-time")
        print(f"   Text: {full_text[:50]}...")
        
        results.append(('faster-whisper tiny', transcribe_time, speed_ratio))
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Summary
    print("\n" + "="*60)
    print("📊 TINY MODEL COMPARISON")
    print("="*60)
    
    for name, time_taken, speed in results:
        if speed >= 1.0:
            status = "🟢 REAL-TIME CAPABLE"
        else:
            status = "🔴 TOO SLOW"
        print(f"{name:25} | {time_taken:6.2f}s | {speed:5.1f}x | {status}")
    
    if results:
        fastest = min(results, key=lambda x: x[1])
        print(f"\n🏆 Winner: {fastest[0]} ({fastest[2]:.1f}x real-time)")

if __name__ == "__main__":
    audio_file = "sample.wav"
    
    if not os.path.exists(audio_file):
        print(f"❌ Audio file not found: {audio_file}")
        print("Convert your MP4 first!")
    else:
        test_tiny_models(audio_file)