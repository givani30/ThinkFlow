# Gemini Context

This document provides context for the Gemini AI assistant to understand the ThinkFlow project.

## Project Overview

**ThinkFlow** is a modern, voice-first thought capture application with a command-line interface (CLI). It allows users to capture their thoughts through various methods, including text, voice recording, and real-time speech-to-text transcription.

The key features of ThinkFlow are:

*   **Multiple Capture Methods**: Supports capturing thoughts via text, pre-recorded voice, live voice transcription, and from audio files.
*   **Advanced Voice Transcription**: Utilizes the `faster-whisper` library for high-performance, GPU-accelerated voice transcription, with GPU/CPU optimization and multilingual support (optimized for Dutch and English with auto-detection).
*   **Modular Capture Architecture**: Extensible capture provider system.
*   **Interactive Data Management**: Provides an `fzf`-powered interactive interface for listing, searching, editing, and deleting thoughts.
*   **Local-First Storage**: All data is stored locally in a SQLite database, ensuring privacy.
*   **Rich Terminal UI**: The application uses the `Rich` library to provide a visually appealing and user-friendly terminal interface.
*   **Hierarchical Configuration**: Configuration is handled through a combination of a YAML file, environment variables, and command-line arguments.
*   **AI Integration**: Includes a foundational module for integrating with Large Language Models (LLMs) to perform tasks like summarizing, enhancing, or critiquing thoughts.

## Key Technologies

*   **CLI Framework**: `Typer`
*   **Terminal UI**: `Rich`
*   **Database**: `SQLModel` (on top of SQLAlchemy)
*   **Voice Transcription**: `faster-whisper`
*   **Live Audio Processing**: `sounddevice`
*   **Packaging and Dependency Management**: `uv`

## Project Structure

The main source code for the application is located in the `src/thinkflow` directory. The project is organized into the following key modules:

*   `ai.py`: Handles integration with AI models.
*   `cli.py`: Defines the command-line interface using Typer.
*   `config.py`: Manages the application's configuration.
*   `database.py`: Sets up the database connection.
*   `voice.py`: Contains the core logic for voice transcription.
*   `capture/`: Includes modules for different capture methods (text, voice).
*   `export/`: Contains logic for exporting thoughts to other formats.
*   `storage/`: Manages the database schema (`models.py`) and data access (`repository.py`).
*   `utils/`: Contains utility functions used across the application.

## CLI Commands

ThinkFlow provides a comprehensive set of CLI commands for capturing and managing thoughts, as well as configuring the application.

### Text Capture
```bash
# Capture text thought
thinkflow capture "Your thought here"
```

### Voice Capture
```bash
# Record voice and transcribe (manual stop with ENTER)
thinkflow voice --max-duration 300 --language en

# Live voice capture with auto-stop (recommended)
thinkflow live --silence-timeout 1.5 --chunk-duration 2.0

# Transcribe existing audio file
thinkflow voice-file path/to/audio.wav --language nl

# Force CPU mode (useful for testing)
thinkflow voice --force-cpu
thinkflow live --force-cpu
```

### Configuration Management
```bash
# View current configuration
thinkflow config show

# Get specific setting
thinkflow config get voice.models.gpu_model

# Set configuration value (auto-saves)
thinkflow config set voice.models.gpu_model "large-v3"
thinkflow config set audio.sample_rate 22050

# Reset to defaults
thinkflow config reset --key voice.models.gpu_model
thinkflow config reset  # Reset all (with confirmation)

# Edit configuration file directly
thinkflow config edit

# Validate configuration
thinkflow config validate

# Save current config to file
thinkflow config save /path/to/config.yaml
```

### Command Options
- `--max-duration`: Maximum recording time in seconds (configurable default: 300)
- `--silence-timeout`: Seconds of silence before auto-stop (configurable default: 2.5)
- `--chunk-duration`: Duration of chunks for live transcription (configurable default: 1.5)
- `--language`: Language code (en, nl, etc.) or None for auto-detect (configurable)
- `--force-cpu`: Force CPU usage even if GPU available (configurable default: false)

## Configuration Management Details

ThinkFlow uses a centralized configuration system with support for YAML files, environment variables, and CLI management.

### Configuration File Locations

Configuration files are searched in this order:
1. `./thinkflow.config.yaml` (current directory)
2. `~/.config/thinkflow/config.yaml` (user config directory)
3. `~/.thinkflow/config.yaml` (user home directory)

### Configuration Hierarchy

Settings are loaded with this priority (highest to lowest):
1. **CLI arguments** - Override everything for single command
2. **Environment variables** - Persistent overrides
3. **Configuration file** - User customizations
4. **Default values** - Built-in defaults

### Environment Variables

All settings can be overridden with environment variables following the pattern `THINKFLOW_<SECTION>_<KEY>`. For example:
```bash
export THINKFLOW_DATABASE_URL="sqlite:///./custom.db"
export THINKFLOW_VOICE_GPU_MODEL="large-v3"
```

## Voice Transcription Performance

### Hardware Optimization Results
- **GPU Performance (e.g., GTX 1070 Ti + large-v3-turbo)**: 5-12x real-time processing, excellent quality, `int8` quantization optimal for older GPUs.
- **CPU Fallback (small model)**: 2-3x real-time processing, good for shorter audio segments, lower memory usage.

### Model Selection Strategy
- **Primary**: `large-v3-turbo` with GPU + `int8` quantization.
- **Fallback**: `small` model with CPU + `int8` quantization.
- **Auto-detection**: Automatic hardware detection and model selection.

## Database Schema

The core data model for thoughts is defined as follows:
```python
class Thought(SQLModel, table=True, extend_existing=True):
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    content: str                    # The actual thought text
    timestamp: datetime = Field(default_factory=datetime.now)
    source: str                     # "text" or "voice"
    parent_id: None|str = None      # For hierarchical thoughts
    device: str = "desktop"         # Device identifier
```

## Capture Architecture

ThinkFlow uses a modular capture architecture based on a `BaseCaptureProvider` pattern:
```python
from thinkflow.capture.base import BaseCaptureProvider, CaptureResult

class CustomCaptureProvider(BaseCaptureProvider):
    def __init__(self):
        super().__init__("custom_source")

    def capture(self, **kwargs) -> CaptureResult:
        # Implementation here
        thought = self._create_thought(content)
        return self._create_success_result(thought, metadata)
```
Available providers include `TextCaptureProvider` and `VoiceCaptureProvider`.

## Live Voice Capture Workflow

The live voice capture implements a sophisticated workflow:

1.  **Start Recording**: Continuous audio buffer with real-time VAD.
2.  **Live Transcription**: Transcribe recent 2-second chunks for feedback.
3.  **Auto-Stop**: Detect 1.5s of silence to end recording.
4.  **Final Transcription**: High-accuracy transcription of complete audio.
5.  **User Confirmation**: Review and edit before saving.

## Testing & Quality Assurance

The project has comprehensive test coverage (60 tests passing) including:
-   Base capture architecture (12 tests)
-   Text capture provider (17 tests)
-   Voice capture provider (18 tests)
-   CLI integration (13 tests)

Key test features include mocking external dependencies, synthetic audio generation, parametrized tests, and error scenario coverage.

## Performance Considerations

-   **Whisper Model Optimization**: Uses `faster-whisper` (2-3x speedup over `openai-whisper`), GPU acceleration with automatic fallback, optimized settings (VAD enabled, `beam_size=5`, `temperature=0.0`), and memory-efficient chunk processing.
-   **Database Performance**: SQLite with SQLModel, UUID primary keys, and indexed timestamp fields.

## Future Extension Points

The modular architecture supports easy extension for:
1.  **New Capture Methods**: Image OCR, web clipping, email parsing.
2.  **Export Formats**: Markdown, PDF, cloud sync.
3.  **AI Integration**: Automatic tagging, summarization, search.
4.  **Collaboration**: Shared thoughts, team workspaces.
5.  **Mobile Support**: React Native or Flutter frontend.

## Troubleshooting

### Voice Capture Issues
```bash
# Check dependencies
uv run python -c "import pyaudio; import faster_whisper; print('Dependencies OK')"

# Test model loading
uv run python -c "from src.thinkflow.voice import VoiceTranscriber; VoiceTranscriber().get_model_info()"

# Debug audio devices
uv run python -c "import pyaudio; p=pyaudio.PyAudio(); [print(f'{i}: {p.get_device_info_by_index(i)}') for i in range(p.get_device_count())]"
```

### Database Issues
```bash
# Check database file
ls -la thinkflow.db

# Test database connection
uv run python -c "from src.thinkflow.database import get_session; next(get_session())"
```

## Development Workflow

The project uses `pytest` for testing and `pre-commit` for code quality checks. To set up the development environment, developers should use `uv` to install the necessary dependencies, including the `[dev]` extras.

### Running Tests

Tests can be run using the `pytest` command.

### Code Style

The project follows standard Python best practices and uses `ruff` for linting and formatting, enforced by pre-commit hooks.

## How to Use Gemini in This Project

Gemini can be used to:

*   **Add new features**: Implement new commands for the CLI, new capture methods, or new export formats.
*   **Improve existing code**: Refactor code for better readability, performance, or maintainability.
*   **Write tests**: Add unit or integration tests for new or existing features.
*   **Update documentation**: Keep the `README.md` and other documentation up-to-date.
*   **Help with debugging**: Analyze code and suggest fixes for bugs.
