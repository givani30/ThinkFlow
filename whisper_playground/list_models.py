#!/usr/bin/env python3
"""
List all available Whisper models for faster-whisper and openai-whisper
"""

def list_openai_whisper_models():
    """List standard OpenAI Whisper models"""
    print("🐍 OpenAI Whisper Models:")
    print("-" * 40)
    
    try:
        import whisper
        models = whisper.available_models()
        for model in models:
            print(f"  - {model}")
    except ImportError:
        print("  ❌ openai-whisper not available")
    
    print()

def list_faster_whisper_models():
    """List models available for faster-whisper"""
    print("⚡ Faster-Whisper Models (from Hugging Face):")
    print("-" * 50)
    
    # Standard models
    standard_models = [
        "tiny", "tiny.en", 
        "base", "base.en",
        "small", "small.en", 
        "medium", "medium.en",
        "large-v1", "large-v2", "large-v3", "large-v3-turbo"
    ]
    
    print("📋 Standard Models:")
    for model in standard_models:
        print(f"  - {model}")
    
    print("\n🔥 Distilled Models (faster, similar quality):")
    distilled_models = [
        "distil-whisper/distil-small.en",
        "distil-whisper/distil-medium.en", 
        "distil-whisper/distil-large-v2",
        "distil-whisper/distil-large-v3",
    ]
    
    for model in distilled_models:
        print(f"  - {model}")
    
    print("\n🌍 Multilingual Distilled:")
    multilingual_distilled = [
        "distil-whisper/distil-large-v3",  # Supports 99 languages including Dutch
    ]
    
    for model in multilingual_distilled:
        print(f"  - {model}")
    
    print("\n🚀 Community Models:")
    community_models = [
        "openai/whisper-large-v3-turbo",
        "Systran/faster-distil-whisper-small",
        "Systran/faster-distil-whisper-medium",
        "Systran/faster-distil-whisper-large-v2",
    ]
    
    for model in community_models:
        print(f"  - {model}")

def test_distilled_model_availability():
    """Test if distilled models can be loaded"""
    print("\n🧪 Testing Distilled Model Availability:")
    print("-" * 50)
    
    models_to_test = [
        "distil-whisper/distil-large-v3",
        "distil-whisper/distil-medium.en",
        "openai/whisper-large-v3-turbo"
    ]
    
    try:
        from faster_whisper import WhisperModel
        
        for model_name in models_to_test:
            try:
                print(f"  🔍 Testing {model_name}...")
                # Just try to initialize (don't actually download)
                model = WhisperModel(model_name, device="cpu", download_root="./test_models")
                print(f"  ✅ {model_name} - Available")
            except Exception as e:
                print(f"  ❌ {model_name} - Error: {str(e)[:60]}...")
                
    except ImportError:
        print("  ❌ faster-whisper not available for testing")

def show_distilled_benefits():
    """Explain benefits of distilled models"""
    print("\n💡 Why Distilled Models?")
    print("-" * 30)
    print("✅ 2-6x faster than original models")
    print("✅ Similar accuracy (typically 95-99% of original)")
    print("✅ Smaller memory footprint")
    print("✅ Better for real-time applications")
    print("✅ Same multilingual support")
    
    print("\n🎯 Recommended for ThinkFlow:")
    print("   distil-whisper/distil-large-v3")
    print("   - Fast as 'medium', accuracy of 'large'")
    print("   - Supports Dutch + English")
    print("   - Should give ~3-5x real-time on CPU")

if __name__ == "__main__":
    print("🔍 WHISPER MODEL EXPLORER")
    print("=" * 60)
    
    list_openai_whisper_models()
    list_faster_whisper_models()
    test_distilled_model_availability()
    show_distilled_benefits()
    
    print("\n🚀 Next Steps:")
    print("   1. Test: uv run python test_distilled.py")
    print("   2. Compare speed vs standard models")
    print("   3. Check Dutch accuracy with distilled models")