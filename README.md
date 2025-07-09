# ThinkFlow 🧠✨

**A modern, voice-first thought capture application with a beautiful UI, multilingual support, and powerful data management tools.**

ThinkFlow is a sophisticated command-line tool designed to seamlessly capture your thoughts. Whether you prefer typing, traditional voice recording, or real-time speech capture, ThinkFlow provides a responsive interface with state-of-the-art voice transcription. All thoughts are stored locally in a SQLite database, and can be easily managed, searched, and edited using an efficient, `fzf`-powered workflow.

![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)
![GPU Accelerated](https://img.shields.io/badge/GPU-accelerated-green.svg)
![Multilingual](https://img.shields.io/badge/multilingual-support-orange.svg)
![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)

---

## ✨ Key Features

- **Multiple Capture Methods**: `text`, `voice`, `live` (real-time), and from `file`.
- **Advanced Voice Transcription**: High-performance, GPU-accelerated transcription using `faster-whisper`.
- **Live Voice Capture**: Real-time transcription with Voice Activity Detection (VAD) and automatic stopping on silence.
- **Beautiful Terminal UI**: Built with `Rich` for elegant progress bars, panels, and tables.
- **Powerful Data Management**: `fzf`-powered interactive commands to `list`, `search`, `edit`, and `delete` thoughts.
- **Robust Configuration**: Hierarchical configuration system (file, env vars, CLI args).
- **Privacy First**: All data is stored locally in a SQLite database.
- **AI Integration Core**: Foundational module for interacting with LLMs to enhance, summarize, or critique thoughts.

---

## 🚀 Getting Started

### 1. Prerequisites

Before installing, ensure you have the necessary system dependencies.

#### General
- **fzf**: Required for interactive menus (`list`, `edit`, `delete`).
  - On Debian/Ubuntu: `sudo apt-get install fzf`
  - On macOS: `brew install fzf`

#### Audio Processing
- **PortAudio**: Required by `pyaudio` for microphone recording.
  - On Debian/Ubuntu: `sudo apt-get install portaudio19-dev`
  - On macOS: `brew install portaudio`
- **FFmpeg**: Required for processing a wide range of audio file formats.
  - On Debian/Ubuntu: `sudo apt-get install ffmpeg`
  - On macOS: `brew install ffmpeg`

#### GPU Acceleration (Optional)
For high-performance transcription, an NVIDIA GPU is recommended.
- **NVIDIA Driver**: A recent NVIDIA driver.
- **CUDA Toolkit**: `faster-whisper` is optimized for **CUDA 12**.
- **cuDNN**: **cuDNN 9** is required for CUDA 12 support.
- **cuBLAS**: This is included with the CUDA Toolkit.

*Note: If CUDA libraries are not detected, ThinkFlow will automatically fall back to CPU mode.*

### 2. Installation

It is highly recommended to install ThinkFlow in a dedicated virtual environment.

```bash
# Clone the repository
git clone https://github.com/givani30/thinkflow.git
cd thinkflow

# Create and activate a virtual environment (e.g., using uv)
uv venv
source .venv/bin/activate

# Install the package and its dependencies
uv pip install -e .
```

### 3. Initialize the Database

The first time you run a command (e.g., `thinkflow list`), the `thinkflow.db` SQLite database will be created in your current directory.

---

## 💻 Usage

ThinkFlow provides a simple and powerful command-line interface.

### Capturing Thoughts

```bash
# 💬 Capture a simple text thought
thinkflow capture "My new idea is to build a CLI app."

# 🎤 Capture from your voice with real-time transcription (auto-stops on silence)
thinkflow live

# 🎙️ Capture using traditional voice recording (press Enter to stop)
thinkflow voice

# 📁 Transcribe an existing audio file
thinkflow voice-file /path/to/my/recording.mp3
```

### Managing Thoughts

ThinkFlow uses `fzf` for an efficient, interactive workflow.

```bash
#  लिस्ट all thoughts in an fzf-compatible format
thinkflow list

# 🔍 Search for thoughts containing "CLI"
thinkflow search "CLI"

# ✏️ Interactively select a thought to edit in your $EDITOR
thinkflow edit

# 🗑️ Interactively select a thought to delete (with confirmation)
thinkflow delete
```

---

## 🔧 Configuration

ThinkFlow is highly configurable. You can view and manage settings using the `config` subcommand.

```bash
# Show the current configuration from all sources
thinkflow config show

# Get a specific value
thinkflow config get voice.models.gpu_model

# Set a new value (saved to ~/.config/thinkflow/config.yaml)
thinkflow config set cli.language "en"

# Open the config file in your default editor
thinkflow config edit
```

**Configuration Hierarchy (highest priority first):**
1.  Command-line arguments (`--force-cpu`)
2.  Environment variables (`export THINKFLOW_VOICE_FORCE_CPU=True`)
3.  YAML configuration file (`~/.config/thinkflow/config.yaml`)
4.  Built-in default values

### Configuration Details

This table provides a detailed breakdown of all available configuration options, which can be set in your `config.yaml` file.

#### `database`
| Key | Type | Default | Description |
|---|---|---|---|
| `url` | str | "sqlite:///./thinkflow.db" | Database connection string. |
| `echo` | bool | False | Log all SQL statements if `True`. |
| `connect_timeout` | int | 30 | Connection timeout in seconds (for SQLite). |
| `pool_size` | int | 10 | Database connection pool size. |
| `max_overflow` | int | 20 | Max connections to allow in pool overflow. |

#### `voice.models`
| Key | Type | Default | Description |
|---|---|---|---|
| `gpu_model` | str | "large-v3-turbo" | Whisper model for standard transcription on GPU. |
| `cpu_model` | str | "small" | Whisper model for standard transcription on CPU. |
| `live_gpu_model` | str | "medium" | Whisper model for live transcription on GPU. |
| `live_cpu_model` | str | "small" | Whisper model for live transcription on CPU. |
| `force_cpu` | bool | False | Globally force CPU usage, even if GPU is available. |

#### `voice.performance`
| Key | Type | Default | Description |
|---|---|---|---|
| `compute_type_gpu` | str | "int8" | Quantization for GPU models (e.g., `int8`, `float16`). |
| `compute_type_cpu` | str | "int8" | Quantization for CPU models. |
| `beam_size` | int | 5 | Number of beams for transcription search. |
| `temperature` | float | 0.0 | Transcription temperature for randomness. |
| `vad_filter` | bool | True | Enable Voice Activity Detection filter. |
| `multilingual` | bool | True | Enable multilingual transcription. |
| `task` | str | "transcribe" | Task to perform (`transcribe` or `translate`). |

#### `voice`
| Key | Type | Default | Description |
|---|---|---|---|
| `language` | str | `None` | Global language for transcription (e.g., "en"). `None` for auto-detect. |

#### `audio`
| Key | Type | Default | Description |
|---|---|---|---|
| `sample_rate` | int | 16000 | Audio sample rate in Hz. |
| `channels` | int | 1 | Number of audio channels (1 for mono). |
| `chunk_size` | int | 1024 | Audio chunk size for processing. |
| `format` | str | "paInt16" | PyAudio format string. |
| `buffer_size` | int | 4096 | Audio buffer size. |

#### `live_capture`
| Key | Type | Default | Description |
|---|---|---|---|
| `silence_timeout` | float | 2.5 | Seconds of silence to wait before stopping live capture. |
| `chunk_duration` | float | 1.5 | Duration of audio chunks for live transcription. |
| `silence_threshold` | float | 0.01 | Energy threshold for silence detection. |
| `vad_method` | str | "energy" | VAD method to use (`energy` or `webrtc`). |
| `min_chunk_size` | int | 8192 | Minimum chunk size for live capture. |

#### `cli`
| Key | Type | Default | Description |
|---|---|---|---|
| `max_duration` | float | 300.0 | Default max recording duration for CLI commands. |
| `silence_timeout` | float | 2.5 | Default silence timeout for `live` command. |
| `chunk_duration` | float | 1.5 | Default chunk duration for `live` command. |
| `language` | str | `None` | Default language for CLI commands. |
| `force_cpu` | bool | False | Default for `--force-cpu` flag in CLI commands. |

#### `logging`
| Key | Type | Default | Description |
|---|---|---|---|
| `level` | str | "INFO" | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `format` | str | `%(asctime)s...` | Log message format string. |
| `file_path` | str | `None` | Path to log file. `None` to disable file logging. |
| `max_file_size` | int | 10485760 | Max log file size in bytes (10MB). |
| `backup_count` | int | 5 | Number of backup log files to keep. |

---

## 🤖 AI Integration

ThinkFlow includes a foundational module (`ai.py`) for interacting with Large Language Models (LLMs). While not yet fully exposed in the CLI, this module provides core functions to:

-   **Enhance**: Expand on a thought with actionable suggestions.
-   **Critique**: Provide constructive criticism and identify potential issues.
-   **Summarize**: Condense a thought into a few key sentences.

This functionality is designed as a simple wrapper around CLI-based LLM tools (`gemini`, `claude`, etc.) and serves as a placeholder for future, more direct API integration.

---

## 🏗️ Development

Interested in contributing? Welcome!

### Setup

```bash
# Install dev dependencies
uv pip install -e ".[dev]"

# Install pre-commit hooks for automated code quality
pre-commit install
```

### Running Tests

```bash
# Run the full test suite
pytest

# Run tests with coverage report
pytest --cov=src/thinkflow
```

### Key Technologies

-   **CLI Framework**: `Typer`
-   **UI**: `Rich`
-   **Database**: `SQLModel`
-   **Voice Transcription**: `faster-whisper`
-   **Live Audio**: `sounddevice`
-   **Packaging**: `uv`

---

## 📄 License

This project is licensed under the MIT License. See the `LICENSE` file for details.
