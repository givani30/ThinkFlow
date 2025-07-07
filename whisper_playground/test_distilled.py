#!/usr/bin/env python3
"""
Test distilled Whisper models for Dutch performance
"""

import time
import os

def test_distilled_models(audio_file):
    """Test distilled models vs standard models"""
    print(f"🔥 Testing Distilled Models: {audio_file}")
    print("=" * 70)
    
    # Models to compare
    models_to_test = [
        ("small", "Standard Small"),
        ("medium", "Standard Medium"), 
        ("large-v3", "Standard Large v3"),
        ("distil-large-v3", "Distilled Large v3"),
        ("large-v3-turbo", "Large v3 Turbo"),
    ]
    
    results = []
    
    for model_name, description in models_to_test:
        print(f"\n🔍 Testing {description} ({model_name})...")
        
        try:
            from faster_whisper import WhisperModel
            
            # Load model
            start_load = time.time()
            model = WhisperModel(
                model_name,
                device="cpu", 
                compute_type="int8",
                cpu_threads=4
            )
            load_time = time.time() - start_load
            
            print(f"   ⏳ Loaded in {load_time:.2f}s")
            
            # Transcribe
            start_transcribe = time.time()
            segments, info = model.transcribe(
                audio_file,
                beam_size=3,
                best_of=2,
                temperature=0.0,
                vad_filter=True,
                language=None,  # Auto-detect
                task="transcribe"
            )
            
            # Collect results
            text_segments = []
            confidences = []
            
            for segment in segments:
                text_segments.append(segment.text)
                if hasattr(segment, 'avg_logprob'):
                    confidences.append(segment.avg_logprob)
            
            transcribe_time = time.time() - start_transcribe
            full_text = "".join(text_segments).strip()
            
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            speed_ratio = info.duration / transcribe_time
            
            print(f"   ⏱️  Transcribe: {transcribe_time:.2f}s ({speed_ratio:.1f}x real-time)")
            print(f"   🌍 Language: {info.language} ({info.language_probability:.3f})")
            print(f"   🎯 Confidence: {avg_confidence:.3f}")
            print(f"   📝 Text: {full_text[:80]}...")
            
            # Quality assessment
            is_correct_lang = info.language in ['nl', 'en']  # Accept both for multilingual
            high_confidence = avg_confidence > -0.5
            fast_enough = speed_ratio >= 1.5  # Real-time capable
            
            if is_correct_lang and high_confidence and fast_enough:
                quality = "🟢 Excellent"
            elif is_correct_lang and (high_confidence or fast_enough):
                quality = "🟡 Good"
            else:
                quality = "🔴 Poor"
            
            print(f"   📊 Overall: {quality}")
            
            results.append({
                'name': description,
                'model': model_name,
                'load_time': load_time,
                'transcribe_time': transcribe_time,
                'speed': speed_ratio,
                'language': info.language,
                'lang_prob': info.language_probability,
                'confidence': avg_confidence,
                'text': full_text,
                'quality': quality
            })
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            # Continue with other models
            continue
    
    # Comparison table
    print("\n" + "=" * 70)
    print("📊 DISTILLED vs STANDARD MODEL COMPARISON")
    print("=" * 70)
    
    if results:
        print(f"{'Model':<25} | {'Speed':<8} | {'Lang':<4} | {'Conf':<6} | {'Quality'}")
        print("-" * 70)
        
        for r in results:
            name = r['name'][:24]  # Truncate long names
            speed = f"{r['speed']:.1f}x"
            lang = r['language']
            conf = f"{r['confidence']:.3f}"
            quality_emoji = r['quality'].split()[0]
            
            print(f"{name:<25} | {speed:<8} | {lang:<4} | {conf:<6} | {quality_emoji}")
    
    # Show full transcriptions
    print(f"\n📋 FULL TRANSCRIPTION COMPARISON:")
    print("=" * 70)
    
    for r in results:
        print(f"\n{r['name'].upper()}:")
        print(f"   \"{r['text']}\"")
    
    # Recommendations
    print(f"\n🏆 RECOMMENDATIONS:")
    print("-" * 30)
    
    if results:
        # Best overall (speed + quality)
        distilled_results = [r for r in results if 'distil' in r['model'].lower() or 'turbo' in r['model'].lower()]
        
        if distilled_results:
            best_distilled = max(distilled_results, key=lambda x: x['speed'] * (1 + x['confidence']))
            print(f"🔥 Best Distilled: {best_distilled['name']}")
            print(f"   - {best_distilled['speed']:.1f}x real-time")
            print(f"   - Quality: {best_distilled['quality']}")
        
        # Fastest overall
        fastest = max(results, key=lambda x: x['speed'])
        print(f"🚀 Fastest: {fastest['name']} ({fastest['speed']:.1f}x real-time)")
        
        # Best quality
        best_quality = max(results, key=lambda x: x['confidence'])
        print(f"🎯 Best Quality: {best_quality['name']} (conf: {best_quality['confidence']:.3f})")

if __name__ == "__main__":
    # Test with available audio files
    test_files = ["dutch_sample.mp3", "dutch_sample2.mp3", "sample.wav"]
    
    for audio_file in test_files:
        if os.path.exists(audio_file):
            test_distilled_models(audio_file)
            # break
    else:
        print("❌ No audio files found for testing!")
        print("Available files should be: dutch_sample2.mp3, dutch_sample.mp3, or sample.wav")