#!/usr/bin/env python3
"""
Test GPU performance with older CUDA cards (GTX 1070 Ti compatibility)
"""

import time
import os

def test_gpu_compatible(audio_file):
    """Test GPU with compute types compatible with older cards"""
    print(f"🎮 GPU Compatibility Test (GTX 1070 Ti): {audio_file}")
    print("=" * 80)
    
    # Models to test (focus on the viable ones)
    models_to_test = [
        "small",
        "medium", 
        "large-v3-turbo",
        "large-v3"
    ]
    
    # Test different compute types for GPU
    test_configs = [
        ("cpu", "int8", "CPU Baseline"),
        ("cuda", "float32", "GPU Float32"),
        ("cuda", "int8", "GPU Int8"),
    ]
    
    all_results = []
    
    for device, compute_type, description in test_configs:
        print(f"\n🔧 Testing {description}...")
        print("-" * 50)
        
        if device == "cuda":
            try:
                import torch
                if not torch.cuda.is_available():
                    print("   ❌ CUDA not available, skipping")
                    continue
                print(f"   🎮 GPU: {torch.cuda.get_device_name(0)}")
                print(f"   💾 VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f}GB")
                print(f"   🔧 Compute type: {compute_type}")
            except ImportError:
                print("   ❌ PyTorch not available, skipping")
                continue
        
        for model_name in models_to_test:
            print(f"\n  🔍 {model_name} - {description}...")
            
            try:
                from faster_whisper import WhisperModel
                
                # Load model with compatible settings
                start_load = time.time()
                model = WhisperModel(
                    model_name,
                    device=device,
                    compute_type=compute_type,
                    cpu_threads=4 if device == "cpu" else 0,
                    num_workers=1  # Conservative for older GPU
                )
                load_time = time.time() - start_load
                
                print(f"     ⏳ Loaded in {load_time:.2f}s")
                
                # Monitor GPU memory if available
                if device == "cuda":
                    try:
                        import torch
                        memory_before = torch.cuda.memory_allocated() / 1e9
                        print(f"     💾 GPU memory: {memory_before:.1f}GB")
                    except:
                        pass
                
                # Transcribe
                start_transcribe = time.time()
                segments, info = model.transcribe(
                    audio_file,
                    beam_size=3,  # Conservative for older GPU
                    best_of=2,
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
                
                # Real-time viability
                if speed_ratio >= 2.0:
                    viability = "🟢 Excellent"
                elif speed_ratio >= 1.5:
                    viability = "🟡 Good"
                elif speed_ratio >= 1.0:
                    viability = "🟠 Marginal"
                else:
                    viability = "🔴 Too Slow"
                
                print(f"     📊 Viability: {viability}")
                
                # Check GPU memory usage
                if device == "cuda":
                    try:
                        import torch
                        memory_after = torch.cuda.memory_allocated() / 1e9
                        memory_used = memory_after - memory_before
                        print(f"     💾 GPU memory used: {memory_used:.1f}GB")
                    except:
                        pass
                
                all_results.append({
                    'model': model_name,
                    'device': device,
                    'compute_type': compute_type,
                    'description': description,
                    'load_time': load_time,
                    'transcribe_time': transcribe_time,
                    'speed': speed_ratio,
                    'language': info.language,
                    'lang_prob': info.language_probability,
                    'confidence': avg_confidence,
                    'text': full_text[:100] + "...",
                    'viability': viability
                })
                
                # Memory cleanup for GPU
                if device == "cuda":
                    del model
                    import torch
                    torch.cuda.empty_cache()
                
            except Exception as e:
                print(f"     ❌ Error: {e}")
                continue
    
    # Results analysis
    print("\n" + "=" * 80)
    print("📊 GTX 1070 Ti PERFORMANCE RESULTS")
    print("=" * 80)
    
    if all_results:
        print(f"{'Model':<15} | {'Config':<12} | {'Speed':<8} | {'Load':<6} | {'Quality'}")
        print("-" * 80)
        
        for r in all_results:
            model = r['model']
            config = r['compute_type'] if r['device'] == 'cuda' else 'cpu'
            speed = f"{r['speed']:.1f}x"
            load = f"{r['load_time']:.1f}s"
            viability_emoji = r['viability'].split()[0]
            
            print(f"{model:<15} | {config:<12} | {speed:<8} | {load:<6} | {viability_emoji}")
    
    # GPU vs CPU comparison
    print(f"\n🚀 GPU ACCELERATION ANALYSIS:")
    print("-" * 50)
    
    for model_name in models_to_test:
        cpu_result = next((r for r in all_results if r['model'] == model_name and r['device'] == 'cpu'), None)
        gpu_results = [r for r in all_results if r['model'] == model_name and r['device'] == 'cuda']
        
        if cpu_result and gpu_results:
            print(f"\n{model_name}:")
            print(f"  CPU (int8):     {cpu_result['speed']:.1f}x real-time")
            
            for gpu_result in gpu_results:
                speedup = gpu_result['speed'] / cpu_result['speed']
                compute = gpu_result['compute_type']
                print(f"  GPU ({compute}): {gpu_result['speed']:.1f}x real-time ({speedup:.1f}x speedup)")
    
    # Final recommendation for GTX 1070 Ti
    print(f"\n💡 GTX 1070 Ti RECOMMENDATIONS:")
    print("-" * 50)
    
    # Find best performing GPU config
    gpu_results = [r for r in all_results if r['device'] == 'cuda' and r['speed'] >= 1.5]
    
    if gpu_results:
        best_gpu = max(gpu_results, key=lambda x: x['speed'])
        print(f"🎮 Best GPU setup: {best_gpu['model']} with {best_gpu['compute_type']}")
        print(f"   - {best_gpu['speed']:.1f}x real-time")
        print(f"   - Load time: {best_gpu['load_time']:.1f}s")
        print(f"   - Quality: {best_gpu['confidence']:.3f}")
        
        # Compare to CPU
        cpu_equiv = next((r for r in all_results if r['model'] == best_gpu['model'] and r['device'] == 'cpu'), None)
        if cpu_equiv:
            speedup = best_gpu['speed'] / cpu_equiv['speed']
            print(f"   - {speedup:.1f}x faster than CPU")
    else:
        print("🤔 GPU doesn't provide significant benefits for this hardware")
        print("   Recommendation: Stick with CPU inference")
        
        # Best CPU option
        cpu_results = [r for r in all_results if r['device'] == 'cpu' and r['speed'] >= 1.5]
        if cpu_results:
            best_cpu = max(cpu_results, key=lambda x: x['speed'])
            print(f"\n💻 Best CPU option: {best_cpu['model']}")
            print(f"   - {best_cpu['speed']:.1f}x real-time")
            print(f"   - Load time: {best_cpu['load_time']:.1f}s")

if __name__ == "__main__":
    # Test with Dutch sample
    test_files = ["dutch_sample2.mp3", "dutch_sample.mp3", "sample.wav"]
    
    for audio_file in test_files:
        if os.path.exists(audio_file):
            test_gpu_compatible(audio_file)
            break
    else:
        print("❌ No audio files found for testing!")