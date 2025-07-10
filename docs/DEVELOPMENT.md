# Development Guide

This guide covers everything you need to know to contribute to ThinkFlow, including development setup, testing, code style, and contribution guidelines.

## Development Setup

### Prerequisites

Ensure you have the required system dependencies installed:

```bash
# Debian/Ubuntu
sudo apt-get install fzf portaudio19-dev ffmpeg

# macOS
brew install fzf portaudio ffmpeg

# Python 3.8+ required
python --version  # Should be 3.8 or higher
```

### Environment Setup

1. **Clone the repository**:
```bash
git clone https://github.com/givani30/thinkflow.git
cd thinkflow
```

2. **Create virtual environment with uv** (recommended):
```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create and activate virtual environment
uv venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows
```

3. **Install development dependencies**:
```bash
# Install package in editable mode with dev dependencies
uv pip install -e ".[dev]"

# Or manually install core dependencies
uv pip install -e .
uv pip install pytest pytest-mock pytest-cov pre-commit
```

4. **Install pre-commit hooks**:
```bash
pre-commit install
```

### Verify Installation

```bash
# Test basic functionality
thinkflow --help
thinkflow config show

# Test voice dependencies
python -c "import pyaudio, faster_whisper; print('Audio dependencies OK')"

# Run a quick test
thinkflow capture "Development setup test"
thinkflow list
```

## Project Structure

Understanding the codebase organization:

```
ThinkFlow/
├── src/thinkflow/              # Main application package
│   ├── __init__.py
│   ├── cli/                    # CLI command modules
│   │   ├── main.py            # Main CLI entry point
│   │   ├── voice_commands.py  # Voice capture commands
│   │   ├── text_commands.py   # Text and query commands
│   │   ├── display_commands.py # List, search commands
│   │   ├── data_commands.py   # Edit, delete commands
│   │   ├── config_commands.py # Configuration management
│   │   └── daemon_commands.py # Daemon management
│   ├── capture/               # Capture provider system
│   │   ├── __init__.py
│   │   ├── base.py           # Abstract base provider
│   │   ├── text.py           # Text capture implementation
│   │   └── voice/            # Voice capture implementations
│   │       ├── common.py     # Shared voice functionality
│   │       ├── live.py       # Live voice capture
│   │       └── daemon_helpers.py # Daemon integration
│   ├── daemon/               # JIT daemon system
│   │   ├── app.py           # FastAPI application
│   │   ├── daemon.py        # Core daemon logic
│   │   └── main.py          # Daemon entry point
│   ├── storage/             # Database layer
│   │   ├── models.py        # SQLModel data models
│   │   └── repository.py    # Database operations
│   ├── config.py            # Configuration system
│   ├── voice.py             # Whisper transcription engine
│   ├── database.py          # Database setup
│   ├── daemon_client.py     # Daemon client
│   ├── ai.py                # AI integration
│   ├── utils.py             # Utility functions
│   └── notifications.py     # Notification system
├── tests/                   # Comprehensive test suite
│   ├── capture/            # Capture provider tests
│   ├── test_cli_integration.py # CLI integration tests
│   └── test_config.py      # Configuration tests
├── whisper_playground/     # Performance analysis
├── docs/                   # Documentation
│   ├── CONFIGURATION.md    # Configuration guide
│   ├── DAEMON.md          # Daemon guide
│   └── DEVELOPMENT.md     # This file
├── pyproject.toml         # Project configuration
├── pytest.ini            # Test configuration
├── .pre-commit-config.yaml # Pre-commit configuration
└── README.md              # Main documentation
```

## Development Workflow

### Typical Development Cycle

1. **Create feature branch**:
```bash
git checkout -b feature/awesome-new-feature
```

2. **Make changes and test**:
```bash
# Make your changes
vim src/thinkflow/...

# Run tests frequently
pytest tests/

# Test manually
thinkflow your-new-command
```

3. **Commit with good messages**:
```bash
git add .
git commit -m "feat: add awesome new feature

- Implement feature X
- Add tests for feature X  
- Update documentation"
```

4. **Push and create PR**:
```bash
git push origin feature/awesome-new-feature
# Create pull request on GitHub
```

### Code Style and Quality

ThinkFlow uses automated code quality tools:

#### Pre-commit Hooks

Automatically run on every commit:
- **Black**: Code formatting
- **isort**: Import sorting
- **flake8**: Linting
- **mypy**: Type checking

```bash
# Run pre-commit manually
pre-commit run --all-files

# Skip hooks for urgent commits (discouraged)
git commit --no-verify -m "urgent fix"
```

#### Manual Quality Checks

```bash
# Format code
black src/ tests/

# Sort imports
isort src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/
```

### Testing

ThinkFlow has a comprehensive test suite with multiple testing approaches:

#### Running Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=src/thinkflow

# Run specific test files
pytest tests/capture/test_voice.py
pytest tests/test_config.py

# Run tests matching pattern
pytest -k "test_live_capture"

# Verbose output
pytest -v

# Stop on first failure
pytest -x

# Run tests in parallel (if pytest-xdist installed)
pytest -n auto
```

#### Test Categories

**Unit Tests** (`tests/capture/`, `tests/test_config.py`):
- Test individual components in isolation
- Mock external dependencies
- Fast execution

**Integration Tests** (`tests/test_cli_integration.py`):
- Test complete workflows
- Use real components where possible
- Slower but more comprehensive

**Manual Testing**:
```bash
# Test voice capture
thinkflow voice --max-duration 5

# Test live capture
thinkflow live --silence-timeout 1

# Test daemon integration
thinkflow daemon &
thinkflow live
```

#### Writing Tests

Follow these patterns when adding tests:

```python
import pytest
from unittest.mock import Mock, patch

def test_feature_basic_functionality():
    """Test basic feature behavior."""
    # Arrange
    input_data = "test input"
    
    # Act
    result = your_function(input_data)
    
    # Assert
    assert result.success
    assert result.data == "expected output"

@patch('thinkflow.module.external_dependency')
def test_feature_with_mocking(mock_external):
    """Test feature with mocked dependencies."""
    mock_external.return_value = "mocked response"
    
    result = your_function()
    
    assert result == "expected result"
    mock_external.assert_called_once()

@pytest.mark.parametrize("input_val,expected", [
    ("input1", "output1"),
    ("input2", "output2"),
])
def test_feature_with_parameters(input_val, expected):
    """Test feature with multiple input scenarios."""
    result = your_function(input_val)
    assert result == expected
```

### Adding New Features

#### 1. Capture Providers

To add a new capture method:

```python
# src/thinkflow/capture/my_provider.py
from .base import BaseCaptureProvider, CaptureResult

class MyCaptureProvider(BaseCaptureProvider):
    def __init__(self):
        super().__init__("my_source")
    
    def capture(self, **kwargs) -> CaptureResult:
        # Implement capture logic
        content = self._do_capture(**kwargs)
        thought = self._create_thought(content)
        metadata = {"capture_method": "my_method"}
        return self._create_success_result(thought, metadata)
```

Register in `src/thinkflow/capture/__init__.py`:

```python
from .my_provider import MyCaptureProvider

__all__ = ["MyCaptureProvider", ...]
```

Add CLI command in `src/thinkflow/cli/`:

```python
@app.command()
def my_command():
    """Capture thought using my method."""
    provider = MyCaptureProvider()
    result = provider.capture()
    # Handle result
```

#### 2. CLI Commands

Follow the modular CLI structure:

```python
# src/thinkflow/cli/my_commands.py
import typer
from rich.console import Console

console = Console()

def my_command(
    param: str = typer.Option("default", help="Parameter description")
):
    """Command description."""
    try:
        # Implementation
        console.print("[green]Success![/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
```

Register in `src/thinkflow/cli/main.py`:

```python
from .my_commands import my_command

app.command()(my_command)
```

#### 3. Configuration Options

Add new configuration in `src/thinkflow/config.py`:

```python
@dataclass
class MyFeatureConfig:
    """My feature configuration"""
    option1: str = "default_value"
    option2: int = 42

@dataclass
class ThinkFlowConfig:
    # ... existing fields ...
    my_feature: MyFeatureConfig = field(default_factory=MyFeatureConfig)
```

Update environment variable mappings:

```python
env_mappings = {
    # ... existing mappings ...
    "THINKFLOW_MY_FEATURE_OPTION1": ("my_feature", "option1"),
    "THINKFLOW_MY_FEATURE_OPTION2": ("my_feature", "option2"),
}
```

### Debugging

#### Common Debugging Techniques

1. **Enable debug logging**:
```bash
export THINKFLOW_LOG_LEVEL=DEBUG
thinkflow your-command
```

2. **Use Python debugger**:
```python
import pdb; pdb.set_trace()  # Insert breakpoint
```

3. **Rich debugging**:
```python
from rich import inspect
inspect(your_object, methods=True)
```

4. **Test in isolation**:
```bash
python -c "
from thinkflow.your_module import your_function
result = your_function('test')
print(result)
"
```

#### Debugging Voice Issues

```python
# Test audio devices
import pyaudio
p = pyaudio.PyAudio()
for i in range(p.get_device_count()):
    info = p.get_device_info_by_index(i)
    print(f"{i}: {info['name']} - {info['maxInputChannels']} inputs")
```

```python
# Test Whisper models
from thinkflow.voice import VoiceTranscriber
transcriber = VoiceTranscriber()
info = transcriber.get_model_info()
print(f"Model: {info}")
```

#### Debugging Daemon Issues

```bash
# Test daemon directly
curl http://127.0.0.1:8001/health

# Check daemon logs
journalctl -u thinkflow-daemon -f

# Test daemon API
curl -X POST http://127.0.0.1:8001/transcribe \
  -F "audio_file=@test.wav" \
  -F "live_mode=true"
```

## Contributing Guidelines

### Pull Request Process

1. **Fork and branch**: Create feature branch from `main`
2. **Implement changes**: Include tests and documentation
3. **Test thoroughly**: Run full test suite and manual testing
4. **Update documentation**: Update relevant docs if needed
5. **Submit PR**: Clear title and description of changes

### PR Requirements

- **Tests**: All new functionality must include tests
- **Documentation**: Update docs for user-facing changes
- **Code quality**: Must pass all pre-commit hooks
- **Performance**: Consider performance impact of changes
- **Backwards compatibility**: Avoid breaking changes when possible

### Commit Message Format

Follow conventional commit format:

```
type(scope): description

Longer description if needed.

- List specific changes
- Include context for why changes were made
- Reference issues: Fixes #123
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring without functionality changes
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Examples:
```
feat(voice): add live transcription with VAD

- Implement real-time voice activity detection
- Add configurable silence timeout
- Include Rich UI for live feedback

Fixes #45
```

```
fix(daemon): resolve memory leak in model caching

The daemon was not properly releasing model memory
after timeout. Added explicit cleanup in _unload_model().

Fixes #67
```

### Code Review Guidelines

When reviewing PRs:

1. **Functionality**: Does it work as intended?
2. **Tests**: Adequate test coverage?
3. **Performance**: Any performance implications?
4. **Security**: Any security concerns?
5. **Maintainability**: Is code clear and well-documented?
6. **Consistency**: Follows project patterns and style?

## Release Process

### Version Management

ThinkFlow uses semantic versioning (SemVer):

- **MAJOR**: Breaking changes
- **MINOR**: New features, backwards compatible
- **PATCH**: Bug fixes, backwards compatible

### Release Checklist

1. **Update version** in `pyproject.toml`
2. **Update CHANGELOG.md** with new features and fixes
3. **Run full test suite**: `pytest`
4. **Update documentation** if needed
5. **Create release PR** and get approval
6. **Tag release**: `git tag v1.2.3`
7. **Push tag**: `git push origin v1.2.3`
8. **Create GitHub release** with changelog

### Deployment

```bash
# Build package
python -m build

# Test package installation
pip install dist/thinkflow-*.whl

# Upload to PyPI (maintainers only)
twine upload dist/*
```

## Architecture Decisions

### Design Principles

1. **Modularity**: Components should be loosely coupled
2. **Testability**: Code should be easy to unit test
3. **Configuration**: Everything should be configurable
4. **Performance**: Optimize for voice processing speed
5. **User Experience**: CLI should be intuitive and responsive

### Key Architectural Patterns

**Capture Provider Pattern**:
- Abstract base class for different input methods
- Consistent interface for all capture types
- Easy to extend with new providers

**Configuration System**:
- Hierarchical configuration loading
- Type-safe with dataclasses
- Environment variable support

**Daemon Architecture**:
- JIT model loading for performance
- REST API for language-agnostic access
- Tiered caching for memory efficiency

### Technology Choices

- **CLI Framework**: Typer (type-safe, intuitive)
- **UI**: Rich (beautiful terminal interfaces)
- **Database**: SQLModel + SQLite (type-safe, embedded)
- **Voice**: faster-whisper (optimized inference)
- **Audio**: sounddevice + pyaudio (cross-platform)
- **Daemon**: FastAPI (high-performance async)
- **Packaging**: uv (fast, modern dependency management)

## Performance Considerations

### Profiling

```bash
# Profile memory usage
python -m memory_profiler your_script.py

# Profile execution time
python -m cProfile -o profile.stats your_script.py
python -m snakeviz profile.stats  # Visualize

# Profile specific functions
python -m line_profiler your_script.py
```

### Optimization Guidelines

1. **Voice Processing**:
   - Use appropriate model sizes for hardware
   - Implement proper model caching
   - Optimize audio processing pipelines

2. **Database Operations**:
   - Use bulk operations when possible
   - Add indexes for common queries
   - Consider connection pooling for high load

3. **Memory Management**:
   - Monitor model memory usage
   - Implement timeout-based cleanup
   - Use memory profiling tools

### Benchmarking

Create benchmarks for critical paths:

```python
import time
import numpy as np

def benchmark_transcription():
    # Generate test audio
    audio = np.random.random(16000 * 10)  # 10 seconds
    
    # Benchmark
    start_time = time.time()
    result = transcriber.transcribe(audio)
    end_time = time.time()
    
    speed_ratio = 10.0 / (end_time - start_time)
    print(f"Speed: {speed_ratio:.1f}x real-time")
```

## Troubleshooting Development Issues

### Common Issues

1. **Import errors**: Check PYTHONPATH and virtual environment
2. **Audio issues**: Verify system audio dependencies
3. **Model loading**: Check internet connection and disk space
4. **Test failures**: Ensure clean test environment

### Getting Help

1. **Check existing issues**: Search GitHub issues
2. **Review documentation**: README, docs/, and docstrings
3. **Ask questions**: Create GitHub discussion or issue
4. **Debug systematically**: Use logging and debugging tools

### Contributing Environment

Make sure your development environment supports:

- Python 3.8+
- Audio system access (microphone)
- Sufficient disk space (models can be large)
- Internet access (for model downloads)
- Modern terminal (for Rich UI features)

---

Happy coding! 🚀