#!/usr/bin/env python3
"""
Test Dutch sample specifically
"""

import time
import os

def test_dutch_sample():
    """Test with Dutch audio sample"""
    audio_file = "dutch_sample2.mp3"
    
    if not os.path.exists(audio_file):
        print(f"❌ Dutch sample not found: {audio_file}")
        return
    
    print(f"🇳🇱 Testing Dutch sample: {audio_file}")
    print("=" * 60)
    
    models_to_test = ["tiny", "small", "medium"]
    results = []
    
    for model_size in models_to_test:
        print(f"\n🔍 Testing {model_size} model with Dutch...")
        
        try:
            from faster_whisper import WhisperModel
            
            start_load = time.time()
            model = WhisperModel(
                model_size, 
                device="cpu", 
                compute_type="int8",
                cpu_threads=4
            )
            load_time = time.time() - start_load
            
            print(f"   Loaded in {load_time:.2f}s")
            
            # Test with language auto-detection
            start_transcribe = time.time()
            segments, info = model.transcribe(
                audio_file,
                beam_size=5,  # Higher for better accuracy
                best_of=3,    # Multiple samples for better quality
                temperature=0.0,
                vad_filter=True,
                language=None,  # Let it auto-detect Dutch
                task="transcribe"
            )
            
            # Collect segments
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
            
            print(f"   ⏱️  Transcribe: {transcribe_time:.2f}s")
            print(f"   🚀 Speed: {speed_ratio:.1f}x real-time")
            print(f"   🌍 Language: {info.language}")
            print(f"   📊 Language probability: {info.language_probability:.3f}")
            print(f"   🎯 Avg confidence: {avg_confidence:.3f}")
            print(f"   📝 Text preview: {full_text[:80]}...")
            print(f"   📄 Full text:")
            print(f"      \"{full_text}\"")
            
            # Quality assessment
            is_dutch = info.language == 'nl'
            high_lang_conf = info.language_probability > 0.8
            high_transcript_conf = avg_confidence > -0.7
            
            if is_dutch and high_lang_conf and high_transcript_conf:
                quality = "🟢 Excellent Dutch"
            elif is_dutch and high_lang_conf:
                quality = "🟡 Good Dutch"
            elif is_dutch:
                quality = "🟠 Poor Dutch"
            else:
                quality = f"🔴 Wrong language ({info.language})"
            
            print(f"   📈 Quality: {quality}")
            
            results.append({
                'model': model_size,
                'speed': speed_ratio,
                'language': info.language,
                'lang_prob': info.language_probability,
                'confidence': avg_confidence,
                'text': full_text,
                'quality': quality
            })
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    # Summary
    print("\n" + "=" * 60)
    print("🇳🇱 DUTCH TRANSCRIPTION RESULTS")
    print("=" * 60)
    
    if results:
        print(f"{'Model':<8} | {'Speed':<6} | {'Lang':<4} | {'LangConf':<8} | {'Quality'}")
        print("-" * 60)
        
        for r in results:
            speed = f"{r['speed']:.1f}x"
            lang = r['language']
            lang_conf = f"{r['lang_prob']:.3f}"
            quality = r['quality'].split()[1] if len(r['quality'].split()) > 1 else r['quality']
            
            print(f"{r['model']:<8} | {speed:<6} | {lang:<4} | {lang_conf:<8} | {quality}")
        
        # Show all full texts for comparison
        print(f"\n📋 FULL TEXT COMPARISON:")
        print("=" * 60)
        for r in results:
            print(f"\n{r['model'].upper()} MODEL ({r['language']}):")
            print(f"   \"{r['text']}\"")
        
        # Recommendation
        dutch_results = [r for r in results if r['language'] == 'nl']
        if dutch_results:
            best_dutch = max(dutch_results, key=lambda x: x['lang_prob'] + (x['confidence'] + 1))
            print(f"\n💡 RECOMMENDATION: '{best_dutch['model']}' model")
            print(f"   - {best_dutch['speed']:.1f}x real-time")
            print(f"   - Confident Dutch detection: {best_dutch['lang_prob']:.3f}")
            print(f"   - Good transcription quality: {best_dutch['confidence']:.3f}")
        else:
            print("\n⚠️  No models correctly detected Dutch!")
            print("   Consider using a clearer Dutch audio sample")

if __name__ == "__main__":
    test_dutch_sample()