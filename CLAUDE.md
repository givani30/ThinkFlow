# ThinkFlow - Voice Note Capture Application

## Project Overview

ThinkFlow is a modern voice note capture application built with Python that allows users to capture thoughts through both text and voice input. The application features advanced voice transcription using OpenAI Whisper with GPU optimization, modular capture architecture, and a CLI interface.

### Key Features
- **Voice Transcription**: Advanced speech-to-text using faster-whisper with GPU/CPU optimization
- **Live Voice Capture**: Real-time transcription with Voice Activity Detection (VAD)
- **Text Capture**: Simple text input for quick thought capture  
- **Modular Architecture**: Extensible capture provider system
- **Database Storage**: SQLModel-based storage with SQLite backend
- **CLI Interface**: Rich command-line interface with Typer and Rich
- **Centralized Configuration**: YAML-based configuration with CLI management
- **Multilingual Support**: Optimized for Dutch and English with auto-detection

## Project Structure

```
ThinkFlow/
├── src/thinkflow/           # Main application package
│   ├── __init__.py
│   ├── cli.py              # CLI commands and interface
│   ├── config.py           # Centralized configuration management
│   ├── voice.py            # Whisper transcription engine
│   ├── database.py         # Database configuration
│   ├── capture/            # Modular capture providers
│   │   ├── __init__.py
│   │   ├── base.py         # Abstract base capture provider
│   │   ├── text.py         # Text capture implementation
│   │   └── voice.py        # Voice capture implementation
│   └── storage/            # Database layer
│       ├── __init__.py
│       ├── models.py       # SQLModel data models
│       └── repository.py   # Database operations
├── tests/                  # Comprehensive test suite (87 tests)
│   ├── capture/            # Capture provider tests
│   │   ├── test_base.py    # Base provider tests
│   │   ├── test_text.py    # Text capture tests
│   │   └── test_voice.py   # Voice capture tests
│   ├── test_cli_integration.py  # CLI integration tests
│   └── test_config.py      # Configuration system tests
├── whisper_playground/     # Whisper performance testing
│   ├── README.md           # Performance analysis results
│   ├── test_*.py           # Various performance tests
│   └── *.wav              # Test audio files
├── config.example.yaml     # Configuration file example
├── pyproject.toml          # Project configuration
├── pytest.ini             # Test configuration
└── CLAUDE.md              # This file
```

## CLI Commands

### Text Capture
```bash
# Capture text thought
thinkflow capture "Your thought here"

# Examples
thinkflow capture "Remember to buy groceries"
thinkflow capture "Project idea: AI-powered task manager"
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

**Note**: All CLI options can be configured with defaults using `thinkflow config set`

## Development & Testing

### Running Tests
```bash
# Run all tests
uv run pytest

# Run specific test categories
uv run pytest tests/capture/          # Capture provider tests
uv run pytest tests/test_cli_*        # CLI integration tests

# Run with coverage
uv run pytest --cov=src/thinkflow

# Quick test run
uv run pytest -x --tb=line           # Stop on first failure
```

### Dependencies
```bash
# Core dependencies
uv add sqlmodel fastapi typer rich

# Voice processing
uv add faster-whisper pyaudio numpy

# Configuration management
uv add pyyaml

# Testing
uv add pytest pytest-mock

# Development
uv sync                               # Install all dependencies
```

## Configuration Management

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

### Key Configuration Sections

- **`database`**: Database connection and settings
- **`voice.models`**: Whisper model selection (GPU/CPU/live_gpu/live_cpu)
- **`voice.performance`**: Transcription quality settings
- **`audio`**: Audio capture parameters
- **`live_capture`**: Live transcription behavior
- **`cli`**: Default CLI command values
- **`logging`**: Logging configuration

### Environment Variables

All settings can be overridden with environment variables:
```bash
export THINKFLOW_DATABASE_URL="sqlite:///./custom.db"
export THINKFLOW_VOICE_GPU_MODEL="large-v3"
export THINKFLOW_AUDIO_SAMPLE_RATE="22050"
export THINKFLOW_CLI_MAX_DURATION="600.0"
export THINKFLOW_LOG_LEVEL="DEBUG"
```

### Configuration Examples

See `config.example.yaml` for a complete configuration file with all options and examples.

## Voice Transcription Performance

### Hardware Optimization Results
Based on extensive testing in `whisper_playground/`:

**GPU Performance (GTX 1070 Ti + large-v3-turbo)**:
- Speed: 5-12x real-time processing
- Quality: Excellent Dutch/English detection (0.899+ confidence)
- Quantization: int8 optimal for older GPUs

**CPU Fallback (small model)**:
- Speed: 2-3x real-time processing  
- Quality: Good for shorter audio segments
- Memory: Lower resource usage

### Model Selection Strategy
- **Primary**: `large-v3-turbo` with GPU + int8 quantization
- **Fallback**: `small` model with CPU + int8 quantization
- **Auto-detection**: Automatic hardware detection and model selection

## Database Schema

### Thought Model
```python
class Thought(SQLModel, table=True, extend_existing=True):
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    content: str                    # The actual thought text
    timestamp: datetime = Field(default_factory=datetime.now)
    source: str                     # "text" or "voice"
    parent_id: None|str = None      # For hierarchical thoughts
    device: str = "desktop"         # Device identifier
```

### Database Operations
```python
# Add new thought
from thinkflow.storage.repository import add_thought
from thinkflow.storage.models import Thought

thought = Thought(content="My thought", source="text")
saved_thought = add_thought(session, thought)
```

## Capture Architecture

### Base Provider Pattern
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

### Available Providers
- **TextCaptureProvider**: Simple text input with validation
- **VoiceCaptureProvider**: Voice recording + transcription with VAD
  - Live transcription with real-time feedback
  - User confirmation workflow (Y/n/e)
  - Comprehensive metadata tracking

## Live Voice Capture Workflow

The live voice capture implements a sophisticated workflow:

1. **Start Recording**: Continuous audio buffer with real-time VAD
2. **Live Transcription**: Transcribe recent 2-second chunks for feedback
3. **Auto-Stop**: Detect 1.5s of silence to end recording
4. **Final Transcription**: High-accuracy transcription of complete audio
5. **User Confirmation**: Review and edit before saving

```bash
# Example live capture session
$ thinkflow live

[MIC] Starting live voice capture...
Ready with large-v3-turbo on cuda
[LIVE] Listening... (speak now)
[INFO] Will auto-stop after 1.5s of silence

🔴 [2.1s] Silence: 0.1s
[LIVE] Remember to call the client about the project update

⚫ [3.8s] Silence: 1.6s
[VAD] Detected 1.6s silence - stopping

[FINAL] Processing complete audio for final transcription...
============================================================
FINAL: "Remember to call the client about the project update"
============================================================

Save? [Y/n/e] (Yes / No / Edit) > y
[SUCCESS] Live thought captured: Remember to call the client about the project update
[Language: en (0.945)]
[Total time: 4.2s, Speed: 8.5x real-time]
```

## Testing & Quality Assurance

### Test Coverage (60 tests passing)
- **Base capture architecture** (12 tests)
- **Text capture provider** (17 tests)  
- **Voice capture provider** (18 tests)
- **CLI integration** (13 tests)

### Key Test Features
- Comprehensive mocking of external dependencies
- Synthetic audio generation for voice testing
- Parametrized tests for input validation
- Error scenario coverage
- CLI integration with typer testing

## Performance Considerations

### Whisper Model Optimization
- Uses faster-whisper instead of openai-whisper (2-3x speedup)
- GPU acceleration with automatic fallback
- Optimized settings: VAD enabled, beam_size=5, temperature=0.0
- Memory-efficient chunk processing for live transcription

### Database Performance
- SQLite with SQLModel for type safety
- UUID primary keys for distributed scalability
- Indexed timestamp fields for chronological queries

## Future Extension Points

The modular architecture supports easy extension:

1. **New Capture Methods**: Image OCR, web clipping, email parsing
2. **Export Formats**: Markdown, PDF, cloud sync
3. **AI Integration**: Automatic tagging, summarization, search
4. **Collaboration**: Shared thoughts, team workspaces
5. **Mobile Support**: React Native or Flutter frontend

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

---

# Task Master AI - Claude Code Integration Guide

## Essential Commands

### Core Workflow Commands

```bash
# Project Setup
task-master init                                    # Initialize Task Master in current project
task-master parse-prd .taskmaster/docs/prd.txt      # Generate tasks from PRD document
task-master models --setup                        # Configure AI models interactively

# Daily Development Workflow
task-master list                                   # Show all tasks with status
task-master next                                   # Get next available task to work on
task-master show <id>                             # View detailed task information (e.g., task-master show 1.2)
task-master set-status --id=<id> --status=done    # Mark task complete

# Task Management
task-master add-task --prompt="description" --research        # Add new task with AI assistance
task-master expand --id=<id> --research --force              # Break task into subtasks
task-master update-task --id=<id> --prompt="changes"         # Update specific task
task-master update --from=<id> --prompt="changes"            # Update multiple tasks from ID onwards
task-master update-subtask --id=<id> --prompt="notes"        # Add implementation notes to subtask

# Analysis & Planning
task-master analyze-complexity --research          # Analyze task complexity
task-master complexity-report                      # View complexity analysis
task-master expand --all --research               # Expand all eligible tasks

# Dependencies & Organization
task-master add-dependency --id=<id> --depends-on=<id>       # Add task dependency
task-master move --from=<id> --to=<id>                       # Reorganize task hierarchy
task-master validate-dependencies                            # Check for dependency issues
task-master generate                                         # Update task markdown files (usually auto-called)
```

## Key Files & Project Structure

### Core Files

- `.taskmaster/tasks/tasks.json` - Main task data file (auto-managed)
- `.taskmaster/config.json` - AI model configuration (use `task-master models` to modify)
- `.taskmaster/docs/prd.txt` - Product Requirements Document for parsing
- `.taskmaster/tasks/*.txt` - Individual task files (auto-generated from tasks.json)
- `.env` - API keys for CLI usage

### Claude Code Integration Files

- `CLAUDE.md` - Auto-loaded context for Claude Code (this file)
- `.claude/settings.json` - Claude Code tool allowlist and preferences
- `.claude/commands/` - Custom slash commands for repeated workflows
- `.mcp.json` - MCP server configuration (project-specific)

### Directory Structure

```
project/
├── .taskmaster/
│   ├── tasks/              # Task files directory
│   │   ├── tasks.json      # Main task database
│   │   ├── task-1.md      # Individual task files
│   │   └── task-2.md
│   ├── docs/              # Documentation directory
│   │   ├── prd.txt        # Product requirements
│   ├── reports/           # Analysis reports directory
│   │   └── task-complexity-report.json
│   ├── templates/         # Template files
│   │   └── example_prd.txt  # Example PRD template
│   └── config.json        # AI models & settings
├── .claude/
│   ├── settings.json      # Claude Code configuration
│   └── commands/         # Custom slash commands
├── .env                  # API keys
├── .mcp.json            # MCP configuration
└── CLAUDE.md            # This file - auto-loaded by Claude Code
```

## MCP Integration

Task Master provides an MCP server that Claude Code can connect to. Configure in `.mcp.json`:

```json
{
  "mcpServers": {
    "task-master-ai": {
      "command": "npx",
      "args": ["-y", "--package=task-master-ai", "task-master-ai"],
      "env": {
        "ANTHROPIC_API_KEY": "your_key_here",
        "PERPLEXITY_API_KEY": "your_key_here",
        "OPENAI_API_KEY": "OPENAI_API_KEY_HERE",
        "GOOGLE_API_KEY": "GOOGLE_API_KEY_HERE",
        "XAI_API_KEY": "XAI_API_KEY_HERE",
        "OPENROUTER_API_KEY": "OPENROUTER_API_KEY_HERE",
        "MISTRAL_API_KEY": "MISTRAL_API_KEY_HERE",
        "AZURE_OPENAI_API_KEY": "AZURE_OPENAI_API_KEY_HERE",
        "OLLAMA_API_KEY": "OLLAMA_API_KEY_HERE"
      }
    }
  }
}
```

### Essential MCP Tools

```javascript
help; // = shows available taskmaster commands
// Project setup
initialize_project; // = task-master init
parse_prd; // = task-master parse-prd

// Daily workflow
get_tasks; // = task-master list
next_task; // = task-master next
get_task; // = task-master show <id>
set_task_status; // = task-master set-status

// Task management
add_task; // = task-master add-task
expand_task; // = task-master expand
update_task; // = task-master update-task
update_subtask; // = task-master update-subtask
update; // = task-master update

// Analysis
analyze_project_complexity; // = task-master analyze-complexity
complexity_report; // = task-master complexity-report
```

## Claude Code Workflow Integration

### Standard Development Workflow

#### 1. Project Initialization

```bash
# Initialize Task Master
task-master init

# Create or obtain PRD, then parse it
task-master parse-prd .taskmaster/docs/prd.txt

# Analyze complexity and expand tasks
task-master analyze-complexity --research
task-master expand --all --research
```

If tasks already exist, another PRD can be parsed (with new information only!) using parse-prd with --append flag. This will add the generated tasks to the existing list of tasks..

#### 2. Daily Development Loop

```bash
# Start each session
task-master next                           # Find next available task
task-master show <id>                     # Review task details

# During implementation, check in code context into the tasks and subtasks
task-master update-subtask --id=<id> --prompt="implementation notes..."

# Complete tasks
task-master set-status --id=<id> --status=done
```

#### 3. Multi-Claude Workflows

For complex projects, use multiple Claude Code sessions:

```bash
# Terminal 1: Main implementation
cd project && claude

# Terminal 2: Testing and validation
cd project-test-worktree && claude

# Terminal 3: Documentation updates
cd project-docs-worktree && claude
```

### Custom Slash Commands

Create `.claude/commands/taskmaster-next.md`:

```markdown
Find the next available Task Master task and show its details.

Steps:

1. Run `task-master next` to get the next task
2. If a task is available, run `task-master show <id>` for full details
3. Provide a summary of what needs to be implemented
4. Suggest the first implementation step
```

Create `.claude/commands/taskmaster-complete.md`:

```markdown
Complete a Task Master task: $ARGUMENTS

Steps:

1. Review the current task with `task-master show $ARGUMENTS`
2. Verify all implementation is complete
3. Run any tests related to this task
4. Mark as complete: `task-master set-status --id=$ARGUMENTS --status=done`
5. Show the next available task with `task-master next`
```

## Tool Allowlist Recommendations

Add to `.claude/settings.json`:

```json
{
  "allowedTools": [
    "Edit",
    "Bash(task-master *)",
    "Bash(git commit:*)",
    "Bash(git add:*)",
    "Bash(npm run *)",
    "mcp__task_master_ai__*"
  ]
}
```

## Configuration & Setup

### API Keys Required

At least **one** of these API keys must be configured:

- `ANTHROPIC_API_KEY` (Claude models) - **Recommended**
- `PERPLEXITY_API_KEY` (Research features) - **Highly recommended**
- `OPENAI_API_KEY` (GPT models)
- `GOOGLE_API_KEY` (Gemini models)
- `MISTRAL_API_KEY` (Mistral models)
- `OPENROUTER_API_KEY` (Multiple models)
- `XAI_API_KEY` (Grok models)

An API key is required for any provider used across any of the 3 roles defined in the `models` command.

### Model Configuration

```bash
# Interactive setup (recommended)
task-master models --setup

# Set specific models
task-master models --set-main claude-3-5-sonnet-20241022
task-master models --set-research perplexity-llama-3.1-sonar-large-128k-online
task-master models --set-fallback gpt-4o-mini
```

## Task Structure & IDs

### Task ID Format

- Main tasks: `1`, `2`, `3`, etc.
- Subtasks: `1.1`, `1.2`, `2.1`, etc.
- Sub-subtasks: `1.1.1`, `1.1.2`, etc.

### Task Status Values

- `pending` - Ready to work on
- `in-progress` - Currently being worked on
- `done` - Completed and verified
- `deferred` - Postponed
- `cancelled` - No longer needed
- `blocked` - Waiting on external factors

### Task Fields

```json
{
  "id": "1.2",
  "title": "Implement user authentication",
  "description": "Set up JWT-based auth system",
  "status": "pending",
  "priority": "high",
  "dependencies": ["1.1"],
  "details": "Use bcrypt for hashing, JWT for tokens...",
  "testStrategy": "Unit tests for auth functions, integration tests for login flow",
  "subtasks": []
}
```

## Claude Code Best Practices with Task Master

### Context Management

- Use `/clear` between different tasks to maintain focus
- This CLAUDE.md file is automatically loaded for context
- Use `task-master show <id>` to pull specific task context when needed

### Iterative Implementation

1. `task-master show <subtask-id>` - Understand requirements
2. Explore codebase and plan implementation
3. `task-master update-subtask --id=<id> --prompt="detailed plan"` - Log plan
4. `task-master set-status --id=<id> --status=in-progress` - Start work
5. Implement code following logged plan
6. `task-master update-subtask --id=<id> --prompt="what worked/didn't work"` - Log progress
7. `task-master set-status --id=<id> --status=done` - Complete task

### Complex Workflows with Checklists

For large migrations or multi-step processes:

1. Create a markdown PRD file describing the new changes: `touch task-migration-checklist.md` (prds can be .txt or .md)
2. Use Taskmaster to parse the new prd with `task-master parse-prd --append` (also available in MCP)
3. Use Taskmaster to expand the newly generated tasks into subtasks. Consdier using `analyze-complexity` with the correct --to and --from IDs (the new ids) to identify the ideal subtask amounts for each task. Then expand them.
4. Work through items systematically, checking them off as completed
5. Use `task-master update-subtask` to log progress on each task/subtask and/or updating/researching them before/during implementation if getting stuck

### Git Integration

Task Master works well with `gh` CLI:

```bash
# Create PR for completed task
gh pr create --title "Complete task 1.2: User authentication" --body "Implements JWT auth system as specified in task 1.2"

# Reference task in commits
git commit -m "feat: implement JWT auth (task 1.2)"
```

### Parallel Development with Git Worktrees

```bash
# Create worktrees for parallel task development
git worktree add ../project-auth feature/auth-system
git worktree add ../project-api feature/api-refactor

# Run Claude Code in each worktree
cd ../project-auth && claude    # Terminal 1: Auth work
cd ../project-api && claude     # Terminal 2: API work
```

## Troubleshooting

### AI Commands Failing

```bash
# Check API keys are configured
cat .env                           # For CLI usage

# Verify model configuration
task-master models

# Test with different model
task-master models --set-fallback gpt-4o-mini
```

### MCP Connection Issues

- Check `.mcp.json` configuration
- Verify Node.js installation
- Use `--mcp-debug` flag when starting Claude Code
- Use CLI as fallback if MCP unavailable

### Task File Sync Issues

```bash
# Regenerate task files from tasks.json
task-master generate

# Fix dependency issues
task-master fix-dependencies
```

DO NOT RE-INITIALIZE. That will not do anything beyond re-adding the same Taskmaster core files.

## Important Notes

### AI-Powered Operations

These commands make AI calls and may take up to a minute:

- `parse_prd` / `task-master parse-prd`
- `analyze_project_complexity` / `task-master analyze-complexity`
- `expand_task` / `task-master expand`
- `expand_all` / `task-master expand --all`
- `add_task` / `task-master add-task`
- `update` / `task-master update`
- `update_task` / `task-master update-task`
- `update_subtask` / `task-master update-subtask`

### File Management

- Never manually edit `tasks.json` - use commands instead
- Never manually edit `.taskmaster/config.json` - use `task-master models`
- Task markdown files in `tasks/` are auto-generated
- Run `task-master generate` after manual changes to tasks.json

### Claude Code Session Management

- Use `/clear` frequently to maintain focused context
- Create custom slash commands for repeated Task Master workflows
- Configure tool allowlist to streamline permissions
- Use headless mode for automation: `claude -p "task-master next"`

### Multi-Task Updates

- Use `update --from=<id>` to update multiple future tasks
- Use `update-task --id=<id>` for single task updates
- Use `update-subtask --id=<id>` for implementation logging

### Research Mode

- Add `--research` flag for research-based AI enhancement
- Requires a research model API key like Perplexity (`PERPLEXITY_API_KEY`) in environment
- Provides more informed task creation and updates
- Recommended for complex technical tasks

---

_This guide ensures Claude Code has immediate access to Task Master's essential functionality for agentic development workflows._
