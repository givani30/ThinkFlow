#!/usr/bin/env python3
"""
Compare openai-whisper vs faster-whisper performance
"""

import time
import os
from typing import Dict, Any

def test_openai_whisper(audio_path: str) -> Dict[str, Any]:
    """Test with openai-whisper"""
    print("\n🐍 Testing openai-whisper...")
    
    try:
        import whisper
        
        print("   Loading medium model...")
        start_load = time.time()
        model = whisper.load_model("medium")
        load_time = time.time() - start_load
        
        print(f"   Model loaded in {load_time:.2f}s")
        print("   Transcribing...")
        
        start_transcribe = time.time()
        result = model.transcribe(audio_path)
        transcribe_time = time.time() - start_transcribe
        
        # Get audio duration
        audio_duration = result.get('duration', 0)
        if not audio_duration and result['segments']:
            audio_duration = result['segments'][-1]['end']
        
        return {
            'library': 'openai-whisper',
            'model': 'medium',
            'device': str(model.device),
            'load_time': load_time,
            'transcribe_time': transcribe_time,
            'audio_duration': audio_duration,
            'text': result['text'],
            'language': result['language']
        }
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return {'error': str(e)}

def test_faster_whisper(audio_path: str, compute_type: str = "float32", num_workers: int = 4) -> Dict[str, Any]:
    """Test with faster-whisper with optimizations"""
    print(f"\n⚡ Testing faster-whisper (compute_type={compute_type}, workers={num_workers})...")
    
    try:
        from faster_whisper import WhisperModel
        
        print(f"   Loading medium model with {compute_type}...")
        start_load = time.time()
        model = WhisperModel(
            "medium", 
            device="cpu", 
            compute_type=compute_type,
            cpu_threads=num_workers,
            num_workers=num_workers
        )
        load_time = time.time() - start_load
        
        print(f"   Model loaded in {load_time:.2f}s")
        print("   Transcribing...")
        
        start_transcribe = time.time()
        segments, info = model.transcribe(
            audio_path,
            beam_size=1,  # Faster but lower quality
            best_of=1,    # Don't sample multiple times
            temperature=0,  # Deterministic
            vad_filter=True,  # Voice activity detection
            vad_parameters=dict(min_silence_duration_ms=500)
        )
        
        # Collect segments
        text_segments = []
        for segment in segments:
            text_segments.append(segment.text)
        
        transcribe_time = time.time() - start_transcribe
        full_text = "".join(text_segments).strip()
        
        return {
            'library': 'faster-whisper',
            'model': 'medium',
            'compute_type': compute_type,
            'device': 'cpu',
            'workers': num_workers,
            'load_time': load_time,
            'transcribe_time': transcribe_time,
            'audio_duration': info.duration,
            'text': full_text,
            'language': info.language
        }
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return {'error': str(e)}

def print_results(results: list):
    """Print comparison results"""
    print("\n" + "="*80)
    print("🏆 PERFORMANCE COMPARISON RESULTS")
    print("="*80)
    
    for result in results:
        if 'error' in result:
            continue
            
        lib = result['library']
        compute = result.get('compute_type', 'default')
        load_time = result['load_time']
        transcribe_time = result['transcribe_time']
        audio_duration = result['audio_duration']
        
        speed_ratio = audio_duration / transcribe_time if transcribe_time > 0 else 0
        
        print(f"\n📊 {lib} ({compute})")
        print(f"   ⏳ Load time: {load_time:.2f}s")
        print(f"   ⏱️  Transcribe time: {transcribe_time:.2f}s")
        print(f"   🎧 Audio duration: {audio_duration:.2f}s")
        print(f"   🚀 Speed: {speed_ratio:.1f}x real-time")
        print(f"   🗣️  Text: {result['text'][:60]}...")
        print(f"   🌍 Language: {result['language']}")
    
    # Find fastest
    valid_results = [r for r in results if 'error' not in r]
    if len(valid_results) > 1:
        fastest = min(valid_results, key=lambda x: x['transcribe_time'])
        slowest = max(valid_results, key=lambda x: x['transcribe_time'])
        
        speedup = slowest['transcribe_time'] / fastest['transcribe_time']
        
        print(f"\n🏁 WINNER: {fastest['library']} ({fastest.get('compute_type', 'default')})")
        print(f"   📈 {speedup:.1f}x faster than slowest option!")

def main():
    """Main comparison function"""
    audio_file = "sample.wav"
    
    if not os.path.exists(audio_file):
        print(f"❌ Audio file not found: {audio_file}")
        print("Convert your MP4 first: ffmpeg -i sample.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 sample.wav")
        return
    
    print(f"🎤 Testing with: {audio_file}")
    
    results = []
    
    # Test openai-whisper
    results.append(test_openai_whisper(audio_file))
    
    # Test faster-whisper with different configurations
    configs = [
        ("int8", 4),     # Best balance
        ("int8", 8),     # More threads
        ("float32", 4),  # Higher quality
    ]
    
    for compute_type, workers in configs:
        results.append(test_faster_whisper(audio_file, compute_type, workers))
    
    # Print comparison
    print_results(results)

if __name__ == "__main__":
    main()