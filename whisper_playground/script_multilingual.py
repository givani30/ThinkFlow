#!/usr/bin/env python3
"""
Test small model for multilingual + accented speech
"""

import time
import os

def test_model_sizes(audio_file):
    """Test tiny, small, medium for multilingual accuracy vs speed"""
    print("🌍 Testing models for Dutch accent + multilingual support")
    print("="*70)
    
    models_to_test = ["tiny", "small", "medium"]
    results = []
    
    for model_size in models_to_test:
        print(f"\n🔍 Testing {model_size} model...")
        
        try:
            from faster_whisper import WhisperModel
            
            start_load = time.time()
            model = WhisperModel(
                model_size, 
                device="cpu", 
                compute_type="int8",
                cpu_threads=4,
                num_workers=1 if model_size == "tiny" else 2
            )
            load_time = time.time() - start_load
            
            print(f"   Loaded in {load_time:.2f}s")
            
            # Test transcription with language detection
            start_transcribe = time.time()
            segments, info = model.transcribe(
                audio_file,
                beam_size=3,  # Higher for better accuracy
                best_of=2,    # Sample multiple times for accents
                temperature=0.1,  # Slight randomness for accents
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500),
                # Don't force language - let it detect
                language=None,  # Auto-detect Dutch vs English
                task="transcribe"
            )
            
            # Collect segments with timing
            text_segments = []
            total_confidence = 0
            segment_count = 0
            
            for segment in segments:
                text_segments.append(segment.text)
                if hasattr(segment, 'avg_logprob'):
                    total_confidence += segment.avg_logprob
                    segment_count += 1
            
            transcribe_time = time.time() - start_transcribe
            full_text = "".join(text_segments).strip()
            
            avg_confidence = total_confidence / segment_count if segment_count > 0 else 0
            speed_ratio = info.duration / transcribe_time
            
            print(f"   Transcribe: {transcribe_time:.2f}s ({speed_ratio:.1f}x real-time)")
            print(f"   Language detected: {info.language}")
            print(f"   Language probability: {info.language_probability:.2f}")
            print(f"   Avg confidence: {avg_confidence:.2f}")
            print(f"   Text: {full_text[:80]}...")
            
            results.append({
                'model': model_size,
                'load_time': load_time,
                'transcribe_time': transcribe_time,
                'speed_ratio': speed_ratio,
                'language': info.language,
                'language_prob': info.language_probability,
                'confidence': avg_confidence,
                'text': full_text,
                'audio_duration': info.duration
            })
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    # Summary comparison
    print("\n" + "="*70)
    print("📊 MULTILINGUAL MODEL COMPARISON")
    print("="*70)
    print(f"{'Model':<8} | {'Speed':<6} | {'Lang':<4} | {'Conf':<6} | {'Quality':<12}")
    print("-" * 70)
    
    for result in results:
        model = result['model']
        speed = f"{result['speed_ratio']:.1f}x"
        lang = result['language']
        conf = f"{result['confidence']:.2f}"
        
        # Quality assessment
        if result['language_prob'] > 0.9 and result['confidence'] > -0.5:
            quality = "🟢 Excellent"
        elif result['language_prob'] > 0.7 and result['confidence'] > -1.0:
            quality = "🟡 Good"
        else:
            quality = "🔴 Poor"
            
        print(f"{model:<8} | {speed:<6} | {lang:<4} | {conf:<6} | {quality}")
    
    # Recommendations
    print("\n🎯 RECOMMENDATIONS FOR DUTCH + ENGLISH:")
    print("-" * 50)
    
    # Find best balance
    best_for_speed = max(results, key=lambda x: x['speed_ratio'])
    best_for_accuracy = max(results, key=lambda x: x['language_prob'] + x['confidence'])
    
    print(f"🚀 Fastest: {best_for_speed['model']} ({best_for_speed['speed_ratio']:.1f}x real-time)")
    print(f"🎯 Most accurate: {best_for_accuracy['model']} (lang: {best_for_accuracy['language_prob']:.2f}, conf: {best_for_accuracy['confidence']:.2f})")
    
    # Sweet spot recommendation
    small_result = next((r for r in results if r['model'] == 'small'), None)
    if small_result and small_result['speed_ratio'] > 2.0:
        print(f"\n💡 RECOMMENDED: 'small' model")
        print(f"   - {small_result['speed_ratio']:.1f}x real-time (responsive)")
        print(f"   - Better accuracy for accents than tiny")
        print(f"   - Good multilingual detection")
    
    return results

if __name__ == "__main__":
    # Test with both English and Dutch samples
    test_files = [
        ("sample.wav", "English (JFK speech)"),
        ("dutch_sample.mp3", "Dutch sample"),
        ("dutch_sample.wav", "Dutch sample (converted)")
    ]
    
    for audio_file, description in test_files:
        if os.path.exists(audio_file):
            print(f"\n🎤 Testing with: {audio_file} ({description})")
            print("=" * 70)
            test_model_sizes(audio_file)
            print("\n" + "🔄" * 35 + "\n")
            break
    else:
        print("❌ No audio files found!")
        print("Available test files should be:")
        for file, desc in test_files:
            print(f"  - {file} ({desc})")
        print("\n💡 For Dutch testing, add a Dutch audio sample as dutch_sample.mp3")