#!/usr/bin/env python3
"""
Test Whisper models on GPU vs CPU for Dutch performance
"""

import time
import os

def test_gpu_vs_cpu(audio_file):
    """Compare GPU vs CPU performance for key models"""
    print(f"🎮 GPU vs CPU Performance Test: {audio_file}")
    print("=" * 80)
    
    # Models to test (focus on the good ones from CPU testing)
    models_to_test = [
        "small",
        "medium", 
        "large-v3",
        "large-v3-turbo"
    ]
    
    devices_to_test = ["cpu", "cuda"]
    all_results = []
    
    for device in devices_to_test:
        print(f"\n🔧 Testing on {device.upper()}...")
        print("-" * 50)
        
        if device == "cuda":
            try:
                import torch
                if not torch.cuda.is_available():
                    print("   ❌ CUDA not available, skipping GPU tests")
                    continue
                print(f"   🎮 GPU detected: {torch.cuda.get_device_name(0)}")
                print(f"   💾 VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f}GB")
            except ImportError:
                print("   ❌ PyTorch not available, skipping GPU tests")
                continue
        
        for model_name in models_to_test:
            print(f"\n  🔍 Testing {model_name} on {device}...")
            
            try:
                from faster_whisper import WhisperModel
                
                # Load model
                start_load = time.time()
                model = WhisperModel(
                    model_name,
                    device=device,
                    compute_type="float16" if device == "cuda" else "int8",
                    cpu_threads=4 if device == "cpu" else 0
                )
                load_time = time.time() - start_load
                
                print(f"     ⏳ Loaded in {load_time:.2f}s")
                
                # Transcribe with optimal settings
                start_transcribe = time.time()
                segments, info = model.transcribe(
                    audio_file,
                    beam_size=5,
                    best_of=3,
                    temperature=0.0,
                    vad_filter=True,
                    language=None,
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
                
                print(f"     ⏱️  Transcribe: {transcribe_time:.2f}s ({speed_ratio:.1f}x real-time)")
                print(f"     🌍 Language: {info.language} ({info.language_probability:.3f})")
                print(f"     🎯 Confidence: {avg_confidence:.3f}")
                
                # Real-time assessment
                if speed_ratio >= 3.0:
                    real_time_status = "🟢 Excellent"
                elif speed_ratio >= 1.5:
                    real_time_status = "🟡 Good"
                elif speed_ratio >= 1.0:
                    real_time_status = "🟠 Marginal"
                else:
                    real_time_status = "🔴 Too Slow"
                
                print(f"     📊 Real-time: {real_time_status}")
                
                all_results.append({
                    'model': model_name,
                    'device': device,
                    'load_time': load_time,
                    'transcribe_time': transcribe_time,
                    'speed': speed_ratio,
                    'language': info.language,
                    'lang_prob': info.language_probability,
                    'confidence': avg_confidence,
                    'text': full_text,
                    'real_time_status': real_time_status
                })
                
                # Memory cleanup for GPU
                if device == "cuda":
                    del model
                    import torch
                    torch.cuda.empty_cache()
                
            except Exception as e:
                print(f"     ❌ Error: {e}")
                continue
    
    # Comparison analysis
    print("\n" + "=" * 80)
    print("📊 GPU vs CPU PERFORMANCE COMPARISON")
    print("=" * 80)
    
    if all_results:
        print(f"{'Model':<15} | {'Device':<6} | {'Speed':<8} | {'Load':<6} | {'Lang':<4} | {'Status'}")
        print("-" * 80)
        
        for r in all_results:
            model = r['model']
            device = r['device'].upper()
            speed = f"{r['speed']:.1f}x"
            load = f"{r['load_time']:.1f}s"
            lang = r['language']
            status = r['real_time_status'].split()[0]  # Just emoji
            
            print(f"{model:<15} | {device:<6} | {speed:<8} | {load:<6} | {lang:<4} | {status}")
    
    # GPU speedup analysis
    print(f"\n🚀 GPU SPEEDUP ANALYSIS:")
    print("-" * 40)
    
    for model_name in models_to_test:
        cpu_result = next((r for r in all_results if r['model'] == model_name and r['device'] == 'cpu'), None)
        gpu_result = next((r for r in all_results if r['model'] == model_name and r['device'] == 'cuda'), None)
        
        if cpu_result and gpu_result:
            speedup = gpu_result['speed'] / cpu_result['speed']
            print(f"{model_name:<15}: {speedup:.1f}x faster on GPU")
    
    # Final recommendations
    print(f"\n💡 RECOMMENDATIONS FOR THINKFLOW:")
    print("-" * 50)
    
    # Find best GPU models for real-time
    gpu_real_time = [r for r in all_results if r['device'] == 'cuda' and r['speed'] >= 1.5]
    
    if gpu_real_time:
        best_gpu = max(gpu_real_time, key=lambda x: x['confidence'])
        print(f"🎮 Best GPU model: {best_gpu['model']}")
        print(f"   - {best_gpu['speed']:.1f}x real-time")
        print(f"   - Quality: {best_gpu['confidence']:.3f}")
        print(f"   - Load time: {best_gpu['load_time']:.1f}s")
        
        # Compare to best CPU option
        cpu_options = [r for r in all_results if r['device'] == 'cpu']
        if cpu_options:
            best_cpu = max(cpu_options, key=lambda x: x['speed'] if x['speed'] >= 1.0 else 0)
            print(f"\n💻 Best CPU alternative: {best_cpu['model']}")
            print(f"   - {best_cpu['speed']:.1f}x real-time")
            print(f"   - Quality: {best_cpu['confidence']:.3f}")
    
    return all_results

if __name__ == "__main__":
    # Test with Dutch sample
    test_files = ["dutch_sample2.mp3", "dutch_sample.mp3", "sample.wav"]
    
    for audio_file in test_files:
        if os.path.exists(audio_file):
            test_gpu_vs_cpu(audio_file)
            break
    else:
        print("❌ No audio files found for testing!")
        print("Available files should be: dutch_sample2.mp3, dutch_sample.mp3, or sample.wav")