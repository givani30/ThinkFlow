# ThinkFlow

ThinkFlow is a command-line interface (CLI) tool designed to capture your thoughts seamlessly, whether through text or voice. It uses the power of `faster-whisper` for high-quality, real-time transcription and stores everything locally in a database for easy access and management.

## Features

- **Text Capture:** Quickly jot down thoughts using a simple command.
- **Voice Transcription:** Record your thoughts with your microphone and have them transcribed to text.
- **File Transcription:** Transcribe audio files directly into text.
- **Live Mode:** Capture thoughts in real-time with automatic silence detection and live transcription feedback.
- **Local Storage:** All thoughts are saved to a local SQLite database using SQLModel.
- **GPU Accelerated:** Leverages `torch` and `faster-whisper` for fast, efficient transcription on a GPU if available.
- **Rich Output:** Uses `rich` for formatted and easy-to-read console output.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd thinkflow
    ```

2.  **Create a virtual environment and install dependencies:**
    This project uses `uv` for package management.

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    uv pip install -e .
    ```
    The project requires PyTorch. The `pyproject.toml` is configured to download it from the correct index.

## Usage

The main entry point for the application is the `thinkflow` command.

### Capture a thought via text

```bash
thinkflow capture "This is a new idea I just had."
```

### Capture a thought via voice recording

This command will start a voice recording. It will stop automatically after a period of silence or when you press Ctrl+C.

```bash
thinkflow voice
```

**Options:**
- `--max-duration <seconds>`: Set the maximum recording duration (default: 300s).
- `--language <lang_code>`: Specify the language for transcription (e.g., `en`, `es`). Auto-detects by default.
- `--force-cpu`: Force CPU usage even if a GPU is available.

### Transcribe an audio file

```bash
thinkflow voice-file /path/to/your/audio.wav
```

### Live transcription

This command provides real-time transcription as you speak and automatically stops after a period of silence.

```bash
thinkflow live
```

**Options:**
- `--silence-timeout <seconds>`: Seconds of silence before auto-stopping (default: 1.5s).
- `--chunk-duration <seconds>`: Duration of audio chunks for live transcription (default: 2.0s).

## Development

To set up the development environment, install the dev dependencies:

```bash
uv pip install -e .[dev]
```

To run the tests:

```bash
pytest
```

## Key Dependencies

- [Typer](https://typer.tiangolo.com/): For creating the CLI application.
- [Rich](https://github.com/Textualize/rich): For beautiful formatting in the terminal.
- [faster-whisper](https://github.com/guillaumekln/faster-whisper): For efficient Whisper model inference.
- [SQLModel](https://sqlmodel.tiangolo.com/): For database interaction.
- [Sounddevice](https://python-sounddevice.readthedocs.io/): For audio recording.
