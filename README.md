# ThinkFlow 🧠✨

**Modern voice-first thought capture application with beautiful UI and multilingual support**

ThinkFlow is a sophisticated command-line tool designed to seamlessly capture your thoughts through multiple input methods. Whether you prefer typing, traditional voice recording, or real-time speech capture, ThinkFlow provides a beautiful, responsive interface with state-of-the-art voice transcription powered by OpenAI Whisper.

![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)
![GPU Accelerated](https://img.shields.io/badge/GPU-accelerated-green.svg)
![Multilingual](https://img.shields.io/badge/multilingual-support-orange.svg)

## ✨ Key Features

### 🎤 **Advanced Voice Capture**
- **Live Voice Mode**: Real-time transcription with Voice Activity Detection (VAD)
- **Standard Voice Mode**: Traditional recording with beautiful Rich UI progress
- **File Transcription**: Process existing audio files with enhanced UI
- **Growing Sentences**: Watch your thoughts appear as you speak in real-time
- **Auto-Stop**: Intelligent silence detection ends recording automatically

### 🌍 **Multilingual Excellence** 
- **Mixed Language Support**: Seamlessly switch between languages mid-sentence
- **Session Language Detection**: Automatic detection with consistent handling
- **No Translation**: Preserves your exact words in their original languages
- **Optimized Models**: Dutch/English optimized with auto-detection

### 💎 **Beautiful User Interface**
- **Rich Panels**: Elegant bordered displays with color-coded information
- **Live Progress**: Real-time duration counters and visual feedback
- **Smart Confirmation**: Interactive text review and editing workflow  
- **Performance Metrics**: Speed ratios, confidence scores, and timing info

### ⚡ **High Performance**
- **GPU Acceleration**: Automatic hardware detection (CUDA/CPU fallback)
- **Optimized Models**: `large-v3-turbo` (GPU) / `small` (CPU) selection
- **Speed**: 5-12x real-time processing on modern GPUs
- **Efficient**: Smart model loading and memory management

### 🗄️ **Robust Data Management**
- **Local SQLite Database**: Type-safe storage with SQLModel
- **Hierarchical Thoughts**: Parent-child relationships for organization
- **Rich Metadata**: Device info, performance metrics, language detection
- **Privacy First**: Everything stored locally on your machine

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd ThinkFlow

# Install with uv (recommended)
uv sync

# Or with pip
pip install -e .
```

### Basic Usage

```bash
# 💬 Text capture
thinkflow capture "Your brilliant idea here"

# 🎤 Live voice capture (recommended)
thinkflow live

# 📹 Standard voice recording  
thinkflow voice

# 📁 Transcribe audio file
thinkflow voice-file audio.wav
```

## 🎯 Voice Capture Modes

### 🔴 Live Mode (Recommended)
**Real-time transcription with automatic stopping**

```bash
thinkflow live --silence-timeout 2.5 --language en
```

**Features:**
- 🎯 Voice Activity Detection starts recording automatically
- 💬 Growing sentence display as you speak
- 🌍 Session language detection for consistency  
- ⏹️ Auto-stop after customizable silence period
- 🎨 Beautiful Rich live display with progress

**Perfect for:** Natural conversations, brainstorming, meeting notes

### 🎙️ Standard Mode  
**Traditional recording with manual control**

```bash
thinkflow voice --max-duration 300 --language nl
```

**Features:**
- 🔴 Manual start/stop with ENTER key
- ⏱️ Real-time duration counter with visual feedback
- 📊 Rich progress panels with completion summary
- 🎨 Enhanced user confirmation workflow

**Perfect for:** Structured recordings, dictation, formal notes

### 📄 File Mode
**Process existing audio files**

```bash
thinkflow voice-file recording.wav --language auto
```

**Features:**
- 📁 Support for various audio formats (WAV, MP3, etc.)
- 🎨 Beautiful file processing interface
- 📈 Performance metrics and quality indicators
- ✏️ Interactive text editing and confirmation

## 🔧 Configuration & Settings

### 🎛️ **Centralized Configuration System**
ThinkFlow features a comprehensive configuration system with multiple ways to customize your experience:

```bash
# View current configuration
thinkflow config show

# Get specific setting
thinkflow config get voice.models.gpu_model

# Set configuration values (auto-saved)
thinkflow config set voice.models.gpu_model "large-v3"
thinkflow config set audio.sample_rate 22050

# Reset to defaults
thinkflow config reset --key voice.models.gpu_model
thinkflow config reset  # Reset all (with confirmation)

# Edit configuration file directly
thinkflow config edit

# Validate configuration
thinkflow config validate
```

### 📁 **Configuration File Locations**
Configuration files are searched in this order:
1. `./thinkflow.config.yaml` (project directory)
2. `~/.config/thinkflow/config.yaml` (user config)
3. `~/.thinkflow/config.yaml` (legacy location)

### 🌍 **Environment Variables**
Override any setting with environment variables:
```bash
export THINKFLOW_DATABASE_URL="sqlite:///./custom.db"
export THINKFLOW_VOICE_GPU_MODEL="large-v3"
export THINKFLOW_AUDIO_SAMPLE_RATE="22050"
export THINKFLOW_CLI_MAX_DURATION="600.0"
export THINKFLOW_LOG_LEVEL="DEBUG"
```

### ⚙️ **Key Configuration Sections**
- **`database`**: Database connection and settings
- **`voice.models`**: Whisper model selection (GPU/CPU/live_gpu/live_cpu)
- **`voice.performance`**: Transcription quality settings
- **`audio`**: Audio capture parameters
- **`live_capture`**: Live transcription behavior
- **`cli`**: Default CLI command values
- **`logging`**: Logging configuration

### CLI Override Options
All configuration defaults can be overridden per command:

```bash
# Live Mode Options
thinkflow live \
  --silence-timeout 2.5 \    # Seconds of silence before auto-stop
  --chunk-duration 1.5 \     # Live transcription chunk size  
  --max-duration 300 \       # Maximum recording length
  --language nl \            # Force specific language
  --force-cpu                # Disable GPU acceleration

# Voice Mode Options  
thinkflow voice \
  --max-duration 600 \       # Maximum recording duration
  --language en \            # Language code or 'auto'
  --force-cpu                # Force CPU mode
```

### 📋 **Configuration Hierarchy**
Settings are loaded with this priority (highest to lowest):
1. **CLI arguments** - Override everything for single command
2. **Environment variables** - Persistent overrides  
3. **Configuration file** - User customizations
4. **Default values** - Built-in defaults

## 🏗️ Architecture

### Modular Voice System
```
src/thinkflow/capture/voice/
├── __init__.py          # Unified API + backward compatibility  
├── common.py            # Shared utilities & configuration
├── standard.py          # Beautiful standard voice capture
└── live.py             # Live capture with VAD
```

### Database Schema
```python
class Thought(SQLModel, table=True):
    id: str = Field(primary_key=True)
    content: str                    # Transcribed text
    timestamp: datetime             # Creation time
    source: str                     # "text", "voice", "live_voice"
    parent_id: Optional[str]        # Hierarchical organization
    device: str = "desktop"         # Device identifier
```

### Performance Optimization
- **GPU Detection**: Automatic NVIDIA GPU detection with PYNVML
- **Model Selection**: Hardware-appropriate model sizing
- **Memory Management**: Efficient audio buffer handling
- **Concurrent Processing**: Separate threads for UI and audio

## 🧪 Testing & Quality

### Comprehensive Test Suite (60+ tests)
```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src/thinkflow

# Test specific components
uv run pytest tests/capture/test_voice.py
```

### Performance Benchmarks
**Hardware**: GTX 1070 Ti + Ryzen 5 3600
- **Live Transcription**: 8-12x real-time (medium model)
- **Final Transcription**: 5-8x real-time (large-v3-turbo)
- **CPU Fallback**: 2-3x real-time (small model)
- **Model Loading**: 2-4 seconds (GPU), 1-2 seconds (CPU)

## 🌟 Advanced Features

### Multilingual Session Management
```python
# Automatic language detection
result = provider.capture_live()
# Session detects primary language, preserves mixed content

# Mixed language example:
# Input: "Dit is een test. Now I switch to English. Merci beaucoup!"
# Output: Preserves all three languages exactly as spoken
```

### Hierarchical Thought Organization
```python
# Create related thoughts
parent = provider.capture("Main project idea")
child = provider.capture("Implementation detail", parent_id=parent.id)
```

### Rich Metadata Collection
```python
# Every capture includes comprehensive metadata
{
    "capture_method": "live_voice_sounddevice",
    "detected_language": "en", 
    "language_confidence": 0.94,
    "speed_ratio": 8.5,
    "model_used": "large-v3-turbo",
    "device_used": "cuda",
    "total_recording_time": 23.4,
    "session_language_detected": "en"
}
```

## 🛠️ Development

### Setup Development Environment
```bash
# Install with development dependencies
uv sync --dev

# Install pre-commit hooks
pre-commit install

# Run tests with watch mode
uv run pytest --watch
```

### Code Quality Tools
- **Black**: Code formatting
- **Ruff**: Linting and import sorting  
- **MyPy**: Type checking
- **Pytest**: Testing framework with fixtures

### Architecture Guidelines
- **Modular Design**: Separated concerns (common/standard/live)
- **Type Safety**: Full type hints with SQLModel/Pydantic
- **Error Handling**: Graceful fallbacks and user-friendly messages
- **Performance**: Async patterns and efficient resource usage

## 📋 Requirements

### System Requirements
- **Python**: 3.8+ (3.10+ recommended)
- **OS**: Windows 10+, macOS 10.15+, Linux (Ubuntu 18.04+)
- **Memory**: 4GB RAM minimum, 8GB recommended
- **Storage**: 2GB free space for models

### Optional Hardware
- **GPU**: NVIDIA GPU with CUDA support (GTX 1060+ recommended)
- **Microphone**: Any USB/integrated microphone
- **Audio Interface**: Professional audio interfaces supported

### Dependencies
```toml
# Core dependencies
faster-whisper = ">=1.0.0"      # Optimized Whisper inference
torch = ">=2.0.0"               # PyTorch for GPU acceleration  
rich = ">=13.0.0"               # Beautiful terminal UI
typer = ">=0.9.0"               # CLI framework
sqlmodel = ">=0.0.8"            # Type-safe database ORM

# Audio processing
sounddevice = ">=0.4.6"         # Live audio capture
soundfile = ">=0.12.1"          # Audio file I/O
pyaudio = ">=0.2.11"            # Fallback audio system

# Hardware detection  
pynvml = ">=11.5.0"             # NVIDIA GPU detection
```

## 🤝 Contributing

We welcome contributions! Please see our contributing guidelines:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`) 
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

### Development Priorities
- 🔊 Additional audio input sources
- 📱 Mobile companion app
- 🌐 Web interface
- 🔍 Full-text search capabilities
- 📊 Analytics and insights dashboard

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **OpenAI**: For the incredible Whisper models
- **Systran**: For faster-whisper optimization  
- **Rich Team**: For the beautiful terminal UI framework
- **SQLModel**: For elegant database abstraction
- **Community**: For testing, feedback, and contributions

---

**Ready to capture your thoughts?** 🚀

```bash
uv run -m thinkflow live
```

*Let your voice be heard, in any language, beautifully transcribed.*