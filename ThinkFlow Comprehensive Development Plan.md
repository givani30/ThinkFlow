# ThinkFlow Comprehensive Development Plan

## Executive Summary

This document integrates the cross-platform implementation plan, system tray integration, and OS-specific utilities structure into a unified development roadmap for ThinkFlow. The goal is to create a production-ready voice capture and transcription system with cross-platform support and professional daemon capabilities.

## Architecture Overview

### Core Components
1. **Cross-Platform Foundation** - OS compatibility layer with utilities
2. **FastAPI Daemon** - RESTful API with WebSocket support
3. **System Tray Integration** - Native platform experience
4. **Voice Processing Pipeline** - Audio capture and Whisper transcription
5. **Data Management** - SQLite with cross-platform paths

### Platform Support Matrix
- **Primary**: Windows 11, Arch Linux
- **Secondary**: macOS (post-thesis)
- **Web Interface**: Browser-based UI for cross-platform access

## Implementation Plan

### Phase 1: Cross-Platform Foundation (Days 1-2)

#### OS Utilities Structure
```
src/thinkflow/utils/
├── __init__.py
├── os_compat.py          # Central OS compatibility layer
├── audio_platform.py     # Platform-specific audio handling
├── paths_platform.py     # Platform-specific paths
└── service_platform.py   # Platform-specific service/daemon management
```

#### Day 1 Morning: Core OS Compatibility

**os_compat.py Implementation** (30 minutes)
```python
from enum import Enum
from typing import Dict, Any
import sys
import platform

class Platform(Enum):
    WINDOWS = "windows"
    MACOS = "macos" 
    LINUX = "linux"
    UNKNOWN = "unknown"

class OSCompat:
    """Central OS compatibility handler with singleton pattern"""
    _instance = None
    _platform = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @property
    def platform(self) -> Platform:
        if self._platform is None:
            if sys.platform.startswith('win'):
                self._platform = Platform.WINDOWS
            elif sys.platform == 'darwin':
                self._platform = Platform.MACOS
            elif sys.platform.startswith('linux'):
                self._platform = Platform.LINUX
            else:
                self._platform = Platform.UNKNOWN
        return self._platform
    
    @property
    def is_windows(self) -> bool:
        return self.platform == Platform.WINDOWS
    
    # Additional platform checks and system info methods...

os_compat = OSCompat()  # Global instance
```

#### Day 1 Afternoon: Platform-Specific Paths

**paths_platform.py Implementation** (1 hour)
```python
from pathlib import Path
import os
from .os_compat import os_compat

class PathsPlatform:
    """Platform-appropriate directory handling"""
    
    @staticmethod
    def get_config_dir() -> Path:
        if os_compat.is_windows:
            return Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local')) / 'thinkflow'
        elif os_compat.is_macos:
            return Path.home() / 'Library' / 'Application Support' / 'thinkflow'
        else:  # Linux/Unix XDG spec
            xdg_config = os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')
            return Path(xdg_config) / 'thinkflow'
    
    @staticmethod
    def get_data_dir() -> Path:
        # Platform-specific data directories
        pass
    
    @staticmethod
    def ensure_directories():
        """Create all required directories"""
        pass
```

#### Day 2: Audio Platform & Code Refactoring

**audio_platform.py Implementation** (2 hours)
```python
from typing import Dict, Any, Optional
import sounddevice as sd
from .os_compat import os_compat

class AudioPlatform:
    """Platform-specific audio configuration and diagnostics"""
    
    @staticmethod
    def get_audio_config() -> Dict[str, Any]:
        config = {"channels": 1, "samplerate": 16000, "dtype": "float32"}
        
        if os_compat.is_windows:
            config.update({
                "latency": "low",
                "blocksize": 512,  # Windows optimization
            })
            # Prefer WASAPI devices
        elif os_compat.is_macos:
            config.update({
                "latency": "low", 
                "blocksize": 256,  # Core Audio optimization
            })
        else:  # Linux
            config.update({
                "latency": "high",  # More stable
                "blocksize": 1024,
            })
        return config
    
    @staticmethod
    def check_microphone_permissions() -> tuple[bool, Optional[str]]:
        """Platform-specific permission checking"""
        if os_compat.is_macos:
            # macOS requires explicit permission grants
            try:
                sd.query_devices()
                return True, None
            except Exception:
                return False, "Grant microphone access in System Preferences > Security & Privacy"
        # Other platforms...
    
    @staticmethod
    def get_audio_error_help() -> str:
        """Platform-specific troubleshooting guidance"""
        if os_compat.is_windows:
            return """Windows audio troubleshooting:
1. Check Windows Sound Settings
2. Ensure microphone not used by another app
3. Try running as Administrator
4. Install/update audio drivers"""
        # Other platforms...
```

**Refactoring Existing Code** (2-3 hours)
- Update `config.py` to use `PathsPlatform.get_config_dir()`
- Update `voice.py` to use `AudioPlatform.get_audio_config()`
- Update `database.py` for cross-platform paths
- Test on both Linux and Windows

### Phase 2: FastAPI Daemon Enhancement (Day 3)

#### Core API Endpoints
```python
from fastapi import FastAPI, UploadFile, BackgroundTasks, WebSocket
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="ThinkFlow API", version="1.0.0")

# Enable CORS for web UI development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/status")
async def get_status():
    """System status and model state"""
    return {
        "status": "running",
        "model_loaded": daemon.model_loaded,
        "model_name": daemon.current_model,
        "platform": os_compat.platform.value,
        "version": "1.0.0"
    }

@app.get("/api/thoughts/recent")
async def get_recent_thoughts(limit: int = 10, offset: int = 0):
    """Paginated thought retrieval"""
    thoughts = thought_repository.get_recent(limit, offset)
    return {
        "thoughts": thoughts,
        "total": thought_repository.count(),
        "limit": limit,
        "offset": offset
    }

@app.post("/api/capture/text")
async def capture_text(content: str, source: str = "api"):
    """Direct text thought capture"""
    thought = thought_repository.create(content, source)
    return {"success": True, "thought": thought}

@app.post("/api/stt/transcribe")
async def transcribe_audio(audio: UploadFile, background_tasks: BackgroundTasks):
    """Core transcription endpoint - priority for web UI"""
    temp_path = save_temp_audio(audio)
    result = await daemon.transcribe(temp_path)
    background_tasks.add_task(cleanup_temp_file, temp_path)
    
    return {
        "text": result.text,
        "language": result.language,
        "duration": result.duration,
        "segments": result.segments
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Real-time updates for advanced UI features"""
    await websocket.accept()
    # Implement thought streaming
```

### Phase 3: System Tray Integration (Day 4)

#### Enhanced service_platform.py
```python
from typing import Callable, Optional
from .os_compat import os_compat

class ServicePlatform:
    @staticmethod
    def create_system_tray(
        on_activate: Callable,
        on_quit: Callable, 
        status_callback: Callable[[], str]
    ) -> Optional['SystemTrayInterface']:
        """Factory for platform-specific system tray"""
        if os_compat.is_windows:
            return WindowsSystemTray(on_activate, on_quit, status_callback)
        elif os_compat.is_macos:
            return MacOSMenuBar(on_activate, on_quit, status_callback)
        elif os_compat.is_linux:
            try:
                return LinuxSystemTray(on_activate, on_quit, status_callback)
            except ImportError:
                return None  # Optional on Linux
        return None

class WindowsSystemTray(SystemTrayInterface):
    """Windows implementation using pystray"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            import pystray
            from PIL import Image
            self.pystray = pystray
            self.Image = Image
        except ImportError:
            raise ImportError("pystray required: pip install pystray pillow")
    
    def _create_menu(self):
        return self.pystray.Menu(
            self.pystray.MenuItem("ThinkFlow", self.on_activate, default=True),
            self.pystray.MenuItem("Status", lambda: None, enabled=False),
            self.pystray.Menu.SEPARATOR,
            self.pystray.MenuItem("Open Config", self._open_config),
            self.pystray.MenuItem("View Logs", self._open_logs),
            self.pystray.Menu.SEPARATOR,
            self.pystray.MenuItem("Quit", self.on_quit)
        )
    
    def run(self):
        icon = self.pystray.Icon(
            "ThinkFlow",
            self._create_icon(),
            "ThinkFlow - " + self.status_callback(),
            self._create_menu()
        )
        # Status update thread
        # icon.run()
```

#### Daemon Integration
```python
class ThinkFlowDaemon:
    def run_with_tray(self):
        def on_activate():
            import webbrowser
            webbrowser.open("http://localhost:8000")
        
        def on_quit():
            self.stop()
        
        def get_status():
            return "Ready" if self.model_loaded else "Starting..."
        
        self.tray = ServicePlatform.create_system_tray(
            on_activate=on_activate,
            on_quit=on_quit, 
            status_callback=get_status
        )
        
        if self.tray:
            # Run FastAPI in background thread
            import threading
            api_thread = threading.Thread(target=self.run, daemon=True)
            api_thread.start()
            self.tray.run()  # Main thread
        else:
            self.run()  # Fallback
```

#### CLI Enhancement
```python
@app.command()
def daemon(
    action: str = typer.Argument(..., help="start|stop|status|run"),
    with_tray: bool = typer.Option(False, "--tray", help="System tray icon"),
):
    if action == "start" and with_tray:
        daemon = ThinkFlowDaemon()
        daemon.run_with_tray()
    # Other actions...
```

### Phase 4: Documentation & API Polish (Day 5)

#### Developer Documentation (README-dev.md)
```markdown
# ThinkFlow Developer Guide

## Quick Start for Frontend Development

### Prerequisites
- Python 3.9+
- Node.js (for frontend)
- Windows: Visual C++ Build Tools

### Backend Setup
```bash
git clone https://github.com/yourusername/thinkflow.git
cd thinkflow

# Platform-specific install
pip install -e ".[dev,windows]"  # Windows
pip install -e ".[dev,macos]"    # macOS

# Download Whisper model
thinkflow config set voice.model_size base

# Start daemon
thinkflow daemon start --tray    # With system tray
thinkflow daemon run             # Terminal mode
```

### API Documentation
- Interactive Docs: http://localhost:8000/docs
- OpenAPI Schema: http://localhost:8000/openapi.json

### Example Integration
See `examples/web-client/` for minimal React example.
```

#### Example Web Client Structure
```
examples/
└── web-client/
    ├── index.html
    ├── app.js           # Vanilla JS example
    └── README.md        # Setup instructions
```

#### Enhanced CLI Commands
```python
@app.command()
def info():
    """System diagnostic information"""
    from rich.panel import Panel
    console.print(Panel(
        f"Platform: {os_compat.platform.value}\n"
        f"Python: {sys.version}\n" 
        f"Config: {PathsPlatform.get_config_dir()}\n"
        f"Audio: {AudioPlatform.check_microphone_permissions()[1]}"
    ))

@app.command() 
def diagnose():
    """Platform-specific diagnostics"""
    console.print("[bold]Platform Information:[/bold]")
    console.print(os_compat.get_platform_info())
    
    console.print("\n[bold]Audio Status:[/bold]")
    permissions_ok, msg = AudioPlatform.check_microphone_permissions()
    if permissions_ok:
        console.print("[green]✓ Microphone accessible[/green]")
    else:
        console.print(f"[red]✗ {msg}[/red]")
        console.print(AudioPlatform.get_audio_error_help())
```

### Phase 5: Testing & Polish (Days 6-7)

#### Cross-Platform Testing Checklist
**Windows 11**
- [ ] Clean install from git
- [ ] Audio capture works
- [ ] System tray appears and functions
- [ ] API accessible from browser
- [ ] All CLI commands work

**Arch Linux** 
- [ ] No regressions from refactoring
- [ ] All existing features work
- [ ] Performance maintained

**API Testing**
- [ ] All endpoints return expected data
- [ ] CORS works for local development
- [ ] WebSocket connection stable
- [ ] Audio upload handles various file sizes
- [ ] Error handling graceful

#### Dependency Management
```toml
# pyproject.toml updates
[project.optional-dependencies]
windows = [
    "pystray>=0.19.0",
    "pillow>=10.0.0",  # For tray icons
]
macos = [
    "rumps>=0.4.0",    # Menu bar apps
]
linux-gui = [
    "PyGObject>=3.42.0",  # AppIndicator (optional)
]
dev = [
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0",
    "httpx>=0.24.0",   # For API testing
]
```

## Success Metrics

### Must Have (for friend handoff)
- ✅ Runs on Windows without errors
- ✅ `/api/stt/transcribe` endpoint works reliably  
- ✅ Clear API documentation at `/docs`
- ✅ `README-dev.md` with setup instructions
- ✅ Cross-platform audio configuration

### Nice to Have
- ✅ System tray on Windows
- ✅ WebSocket for real-time updates
- ✅ Example web client
- ✅ Platform diagnostics commands

### Can Wait (post-thesis)
- ❌ macOS testing and optimization
- ❌ Mobile considerations
- ❌ Advanced plugin system
- ❌ Cloud sync architecture

## Emergency Simplifications

If time runs short, cut these in priority order:
1. System tray (daemon can run in terminal)
2. WebSocket support (HTTP polling works)
3. Advanced API endpoints (focus on core transcription)
4. Cross-platform audio optimizations

## Friend Handoff Message Template

```
Hey [Friend],

ThinkFlow backend is ready! Here's what you need:

1. Clone: github.com/username/thinkflow
2. Follow: README-dev.md (written specifically for you)
3. Run: `thinkflow daemon run` (starts the API)
4. Visit: http://localhost:8000/docs (interactive docs)

The main endpoint is POST /api/stt/transcribe - takes audio file, returns transcribed text.

I'll be in thesis mode, but ping me for any blockers. System tray is optional - focus on web UI first.

Can't wait to see what you build!
```

## Daily Progress Tracking

### Standup Questions
1. What did I complete today?
2. What's blocking progress?
3. What's the #1 priority for tomorrow?

### Key Milestones
- **Day 2 End**: Cross-platform foundation complete
- **Day 3 End**: API ready for frontend development
- **Day 4 End**: Professional daemon experience
- **Day 5 End**: Documentation and examples ready
- **Day 7 End**: Tested, polished, and handed off

This plan prioritizes the core transcription API while building a solid cross-platform foundation that will serve ThinkFlow well beyond the initial handoff.