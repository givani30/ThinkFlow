# ThinkFlow 2.0: API-First Architecture Migration Plan

**Created:** 2025-10-21
**Status:** Planning Phase
**Goal:** Transform ThinkFlow from local-first CLI to API-first hub-and-spoke system

---

## Executive Summary

ThinkFlow 2.0 pivots from a laptop-only CLI tool to a centralized, API-first architecture that solves the core workflow problem: **capturing thoughts when away from your PC**. This plan eliminates the TUI dashboard complexity and introduces a web UI accessible from both phone and desktop.

### Core Problems Being Solved
1. **Away-from-PC capture is missing** - Current "mental note and pray" workflow fails
2. **TUI dashboard development was painful** - Blocked project progress
3. **Management interface is inadequate** - Need unified view across devices
4. **Offline scenarios not handled** - No graceful degradation when server unreachable

### Solution Architecture
- **Hub:** Homelab server (24/7 FastAPI + Docker)
- **Spoke 1:** Phone web UI (quick capture + inbox view)
- **Spoke 2:** Desktop web UI (full management)
- **Spoke 3:** Desktop CLI (GPU live mode + offline fallback)

---

## Current State Audit

### ✅ What Already Exists

#### 1. **FastAPI Daemon (90% complete)**
Location: `src/thinkflow/daemon/`

**Existing endpoints:**
- ✅ `POST /transcribe` - Audio transcription with live/standard model selection
- ✅ `POST /ai-enhance` - AI enhancement with presets (enhance, critique, summarize)
- ✅ `GET /health` - Health checks
- ✅ `GET /status` - Detailed daemon status
- ✅ `GET /metrics` - Performance metrics
- ✅ `GET /ai-presets` - Available AI presets
- ✅ `POST /shutdown` - Graceful shutdown

**Daemon features:**
- ✅ JIT model caching (live + standard models)
- ✅ Async processing
- ✅ Memory management
- ✅ Process lifecycle management

#### 2. **Database Layer (Complete)**
Location: `src/thinkflow/storage/`

**Models:**
- ✅ `Thought` - Full schema with language, confidence, tags, metadata
- ✅ `AIInteraction` - AI enhancement history linked to thoughts

**Repository:**
- ✅ CRUD operations
- ✅ Time-based queries (today, this week, last N days)
- ✅ Search functionality
- ✅ Get thoughts with AI interactions

#### 3. **Service Layer (Complete)**
Location: `src/thinkflow/services/`

**Features:**
- ✅ `ThoughtService` - Business logic abstraction
- ✅ Dashboard data aggregation (today/yesterday/this week/older)
- ✅ Model conversion (storage ↔ service models)
- ✅ Designed for API migration (session factory pattern)

#### 4. **CLI Commands (Full-featured)**
Location: `src/thinkflow/cli/`

**Capture:**
- ✅ `thinkflow capture` - Text capture
- ✅ `thinkflow voice` - Voice recording (uses daemon)
- ✅ `thinkflow live` - GPU-accelerated live capture
- ✅ `thinkflow voice-file` - Transcribe existing audio

**Management:**
- ✅ `thinkflow list` - fzf-compatible list
- ✅ `thinkflow search` - Search thoughts
- ✅ `thinkflow edit` - Edit with fzf + $EDITOR
- ✅ `thinkflow delete` - Delete with confirmation
- ✅ `thinkflow show` - Rich display of thoughts
- ✅ `thinkflow today` - Today's thoughts

**AI:**
- ✅ `thinkflow query` - AI interactions with presets

**System:**
- ✅ `thinkflow daemon` - Start/stop/status
- ✅ `thinkflow config` - Configuration management
- ✅ `thinkflow export` - Obsidian export (daily/weekly/individual)

#### 5. **Voice Processing (GPU optimized)**
Location: `src/thinkflow/voice.py`, `src/thinkflow/capture/voice/`

**Features:**
- ✅ faster-whisper integration
- ✅ GPU detection and fallback
- ✅ Live transcription with VAD
- ✅ Standard high-quality transcription
- ✅ Language detection
- ✅ Daemon client integration

#### 6. **AI Integration (Working)**
Location: `src/thinkflow/ai.py`

**Features:**
- ✅ Multi-provider support (Gemini, Claude via CLI tools)
- ✅ Magic suffix detection (+, -, ~)
- ✅ Preset system (enhance, critique, summarize)
- ✅ Custom prompts

#### 7. **Export System (Obsidian ready)**
Location: `src/thinkflow/export/`

**Features:**
- ✅ Daily batch export
- ✅ Weekly review export
- ✅ Individual thought export
- ✅ Time-based grouping

#### 8. **Configuration System (Robust)**
Location: `src/thinkflow/config.py`

**Features:**
- ✅ YAML config files
- ✅ Environment variable overrides
- ✅ Hierarchical loading
- ✅ CLI management commands

### ❌ What's Missing (Must Build)

1. **Web UI** - None exists (primary deliverable)
2. **API endpoints for CRUD** - Daemon only has transcription/AI endpoints
3. **Thought management API** - GET/POST/PUT/DELETE for thoughts
4. **Authentication** - Currently none (will use Tailscale for now)
5. **Docker deployment** - No Dockerfile or compose files
6. **Offline CLI sync** - No `offline.db` or sync mechanism
7. **Auto-export worker** - No background Obsidian export process

### 🗑️ What to Remove

1. **TUI Dashboard** - `src/thinkflow/dashboard/` (entire directory)
2. **Rich backup dashboard** - `src/thinkflow/dashboard_rich_backup/` (already backed up)
3. **Old CLI management commands** - Keep for now, will be deprecated gradually

---

## ThinkFlow 2.0 Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                      HOMELAB SERVER                         │
│  ┌────────────────────────────────────────────────────┐    │
│  │          FastAPI App (Port 8001)                   │    │
│  │  ┌──────────────┐  ┌─────────────┐  ┌──────────┐ │    │
│  │  │ Transcription│  │ Thought API │  │ Web UI   │ │    │
│  │  │ Endpoints    │  │ (CRUD)      │  │ (Static) │ │    │
│  │  └──────────────┘  └─────────────┘  └──────────┘ │    │
│  │                                                    │    │
│  │  ┌──────────────┐  ┌─────────────┐               │    │
│  │  │ AI Engine    │  │ Auto-Export │               │    │
│  │  │ (Gemini/etc) │  │ Worker      │               │    │
│  │  └──────────────┘  └─────────────┘               │    │
│  └────────────────────────────────────────────────────┘    │
│                           │                                 │
│                    ┌──────┴──────┐                         │
│                    │  SQLite DB  │                         │
│                    │ thinkflow.db│                         │
│                    └─────────────┘                         │
└─────────────────────────────────────────────────────────────┘
                          │
                          │ Tailscale Network
            ┌─────────────┴─────────────┐
            │                           │
    ┌───────▼────────┐          ┌──────▼────────┐
    │  PHONE WEB UI  │          │ DESKTOP       │
    │                │          │               │
    │ • Record Audio │          │ Web UI:       │
    │ • View Inbox   │          │ • Full CRUD   │
    │ • Mark Export  │          │ • Search/Edit │
    │                │          │ • AI Features │
    └────────────────┘          │               │
                                │ CLI (offline):│
                                │ • GPU Live    │
                                │ • Sync Queue  │
                                └───────────────┘
```

### Component Responsibilities

#### **1. Homelab Server (Docker Container)**

**Technology:** FastAPI + Docker + SQLite

**Endpoints to Add:**
```
# Thought Management
GET    /api/thoughts              # List with filters (status, tags, date)
GET    /api/thoughts/{id}         # Get single thought
POST   /api/thoughts              # Create (from CLI or web)
PUT    /api/thoughts/{id}         # Update
DELETE /api/thoughts/{id}         # Delete
POST   /api/thoughts/{id}/status  # Update status (raw→processed→exported)

# Audio Upload (for phone)
POST   /api/capture/upload        # Upload audio file for async processing

# AI (already exists, keep as-is)
POST   /ai-enhance                # Existing endpoint
GET    /ai-presets                # Existing endpoint

# Transcription (already exists, keep as-is)
POST   /transcribe                # Existing endpoint

# Static files
GET    /                          # Serve web UI
GET    /static/*                  # CSS/JS assets
```

**Background Workers:**
- **Obsidian Auto-Export** (runs every 60s)
  1. Query thoughts with `status = "processed"`
  2. Use existing `ObsidianExporter`
  3. Write to git-synced vault
  4. Update status to `"exported"`

**Configuration:**
- Database: SQLite at `/app/data/thinkflow.db` (volume mounted)
- Models: Cached at `/app/models` (volume mounted)
- Config: Shared config at `/app/config` (volume mounted)

#### **2. Web UI (Vanilla HTML/JS → shadcn later)**

**Phase 1: MVP (Vanilla HTML/JS)**

**Phone View (`/mobile`):**
```html
<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link href="https://cdn.jsdelivr.net/npm/tailwindcss@3/dist/tailwind.min.css" rel="stylesheet">
</head>
<body class="bg-gray-100">
  <div class="container mx-auto p-4">
    <!-- Giant Record Button -->
    <button id="recordBtn" class="w-full h-48 bg-red-500 text-white text-2xl rounded-lg">
      🎤 Press to Record
    </button>

    <!-- Recording Status -->
    <div id="status" class="mt-4 text-center"></div>

    <!-- Inbox List (raw thoughts) -->
    <div id="inbox" class="mt-8">
      <h2 class="text-xl font-bold mb-4">Inbox (Raw Thoughts)</h2>
      <div id="thoughtList"></div>
    </div>
  </div>

  <script>
    // MediaRecorder API for audio capture
    // POST to /api/capture/upload
    // Poll /api/thoughts?status=raw for inbox
  </script>
</body>
</html>
```

**Desktop View (`/`):**
```html
<!DOCTYPE html>
<html>
<head>
  <link href="https://cdn.jsdelivr.net/npm/tailwindcss@3/dist/tailwind.min.css" rel="stylesheet">
</head>
<body>
  <div class="grid grid-cols-12 h-screen">
    <!-- Left: Thought List -->
    <div class="col-span-4 border-r overflow-y-auto">
      <input type="text" placeholder="Search..." id="search">
      <div id="thoughtList"></div>
    </div>

    <!-- Right: Detail + Actions -->
    <div class="col-span-8 p-4">
      <div id="thoughtDetail">
        <!-- Content, metadata, AI interactions -->
      </div>

      <div class="mt-4">
        <button class="btn">Edit</button>
        <button class="btn">Mark for Export</button>
        <button class="btn">Delete</button>
      </div>

      <div class="mt-4">
        <h3>AI Actions</h3>
        <button class="btn">Enhance</button>
        <button class="btn">Critique</button>
        <button class="btn">Summarize</button>
      </div>
    </div>
  </div>

  <script>
    // Fetch from /api/thoughts
    // PUT to /api/thoughts/{id}
    // POST to /ai-enhance
  </script>
</body>
</html>
```

**Phase 2: Upgrade to shadcn (later)**
- Keep API contract the same
- Rebuild UI with React + shadcn components
- Add advanced features (real-time updates, better UX)

#### **3. Desktop CLI (Simplified)**

**Keep:**
- `thinkflow live` - GPU-accelerated live capture (NO CHANGES)
- `thinkflow voice` - Standard voice capture
- `thinkflow capture` - Text capture
- `thinkflow config` - Configuration management

**Modify:**
- All capture commands POST to server API first
- If server unreachable → save to `offline.db`
- Show notification on offline save

**Add:**
- `thinkflow sync` - Sync offline queue to server

**Remove (after Web UI is stable):**
- `thinkflow dash` - Web UI replaces this
- `thinkflow list` - Web UI replaces this
- `thinkflow search` - Web UI replaces this
- `thinkflow edit` - Web UI replaces this
- `thinkflow delete` - Web UI replaces this

**Offline Database:**
```python
# New: src/thinkflow/storage/offline.py
class OfflineQueue:
    """Manage offline thought queue."""
    db_path = "~/.local/share/thinkflow/offline.db"

    def add(self, thought_data: dict):
        """Add thought to offline queue."""

    def get_pending(self) -> List[dict]:
        """Get all pending thoughts."""

    def mark_synced(self, thought_id: str):
        """Remove from queue after sync."""
```

---

## Implementation Phases

### **Phase 1: Server API (Week 1)**

**Goal:** Server can receive thoughts from CLI and serve basic web UI

**Tasks:**
1. ✅ FastAPI daemon already running
2. ➕ Add thought CRUD endpoints
   - `GET /api/thoughts`
   - `GET /api/thoughts/{id}`
   - `POST /api/thoughts`
   - `PUT /api/thoughts/{id}`
   - `DELETE /api/thoughts/{id}`
3. ➕ Add audio upload endpoint
   - `POST /api/capture/upload`
   - Save to temp file → transcribe → create thought
4. ➕ Add static file serving
   - Serve HTML/CSS/JS from `/app/static`
5. ➕ Test end-to-end: Phone → Server → Database

**Success Criteria:**
- [ ] Can POST thought from curl
- [ ] Can GET thought list from curl
- [ ] Can upload audio file and get thought created
- [ ] Static HTML loads at `http://localhost:8001`

**Code Changes:**
```python
# src/thinkflow/daemon/app.py

@app.post("/api/thoughts")
async def create_thought(request: CreateThoughtRequest):
    """Create new thought from CLI or web UI."""
    with get_session() as session:
        thought = Thought(**request.dict())
        session.add(thought)
        session.commit()
        return {"id": thought.id}

@app.get("/api/thoughts")
async def list_thoughts(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """List thoughts with optional filtering."""
    service = get_thought_service()
    thoughts = service.get_thoughts(status=status, limit=limit, offset=offset)
    return {"thoughts": thoughts}

@app.post("/api/capture/upload")
async def upload_audio(audio: UploadFile = File(...)):
    """Upload audio for async transcription."""
    # Save audio → transcribe → create thought with status="raw"
    # Return thought ID immediately
```

### **Phase 2: Web UI MVP (Week 2)**

**Goal:** Phone and desktop can access web interface

**Tasks:**
1. ➕ Create mobile HTML template
   - MediaRecorder button
   - Inbox list view
2. ➕ Create desktop HTML template
   - Thought list + detail view
   - Edit/delete buttons
   - AI action buttons
3. ➕ JavaScript API client
   - Fetch thoughts
   - Create/update/delete
   - Handle audio upload
4. ➕ Deploy to homelab
   - Docker setup (see Phase 4 details)
5. 🧪 Test from phone via Tailscale

**Success Criteria:**
- [ ] Can record from phone and see in inbox
- [ ] Can view thoughts on desktop browser
- [ ] Can edit thought content
- [ ] Can mark for export (status change)
- [ ] Can trigger AI enhancement

**Code Changes:**
```html
<!-- src/thinkflow/daemon/static/mobile.html -->
<script>
let mediaRecorder;
let audioChunks = [];

recordBtn.onclick = async () => {
  if (!mediaRecorder) {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder = new MediaRecorder(stream);

    mediaRecorder.ondataavailable = (e) => {
      audioChunks.push(e.data);
    };

    mediaRecorder.onstop = async () => {
      const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
      const formData = new FormData();
      formData.append('audio', audioBlob, 'recording.wav');

      const response = await fetch('/api/capture/upload', {
        method: 'POST',
        body: formData
      });

      audioChunks = [];
      loadInbox();
    };

    mediaRecorder.start();
    recordBtn.textContent = '⏹ Stop Recording';
  } else {
    mediaRecorder.stop();
    mediaRecorder = null;
    recordBtn.textContent = '🎤 Press to Record';
  }
};

async function loadInbox() {
  const response = await fetch('/api/thoughts?status=raw');
  const data = await response.json();
  // Render thoughts...
}
</script>
```

### **Phase 3: CLI Offline Mode (Week 3)**

**Goal:** Desktop CLI works offline and syncs when online

**Tasks:**
1. ➕ Create offline database
   - New SQLite at `~/.local/share/thinkflow/offline.db`
2. ➕ Modify capture commands
   - Try server POST first
   - Fall back to offline.db on failure
   - Show desktop notification
3. ➕ Implement sync command
   - `thinkflow sync`
   - POST all offline thoughts to server
   - Clear local queue on success
4. 🧪 Test airplane mode scenario

**Success Criteria:**
- [ ] CLI works without server
- [ ] Offline thoughts saved locally
- [ ] Sync command uploads to server
- [ ] User notified of offline mode
- [ ] No data loss in offline→online transition

**Code Changes:**
```python
# src/thinkflow/cli/text_commands.py

@app.command()
def capture(text: str):
    """Capture thought (server-first, offline fallback)."""
    try:
        # Try server first
        response = httpx.post(
            "http://homelab.local:8001/api/thoughts",
            json={"content": text, "source": "text"},
            timeout=5.0
        )
        console.print("✅ Thought captured")
    except httpx.RequestError:
        # Fallback to offline
        offline_queue.add({"content": text, "source": "text"})
        notify("Server offline - thought saved locally")
        console.print("💾 Saved offline (run 'thinkflow sync' later)")

# src/thinkflow/cli/sync_commands.py

@app.command()
def sync():
    """Sync offline queue to server."""
    pending = offline_queue.get_pending()

    for thought in pending:
        try:
            response = httpx.post(
                "http://homelab.local:8001/api/thoughts",
                json=thought
            )
            offline_queue.mark_synced(thought["id"])
        except httpx.RequestError:
            console.print("❌ Server still unreachable")
            return

    console.print(f"✅ Synced {len(pending)} thoughts")
```

### **Phase 4: Docker Deployment (Week 4)**

**Goal:** Containerized deployment on homelab

**Tasks:**
1. ➕ Create Dockerfile
2. ➕ Create docker-compose.yml
3. ➕ Volume mapping for data persistence
4. ➕ Test on homelab server
5. ➕ Document deployment process

**Success Criteria:**
- [ ] Container builds successfully
- [ ] Data persists across container restarts
- [ ] Accessible via Tailscale
- [ ] Auto-restarts on failure
- [ ] Logs accessible

**Code Changes:**
```dockerfile
# Dockerfile
FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    portaudio19-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy project files
COPY pyproject.toml ./
COPY src/ ./src/

# Install Python dependencies
RUN pip install -e .

# Create data directories
RUN mkdir -p /app/data /app/models /app/config /app/static

# Expose port
EXPOSE 8001

# Run daemon
CMD ["python", "-m", "thinkflow.daemon.main"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  thinkflow:
    build: .
    container_name: thinkflow-server
    ports:
      - "8001:8001"
    volumes:
      # Data persistence
      - ./data:/app/data
      # Model cache
      - ~/.cache/thinkflow:/app/models
      # Configuration
      - ~/.config/thinkflow:/app/config
      # Web UI static files
      - ./src/thinkflow/daemon/static:/app/static
    environment:
      - THINKFLOW_DATABASE_URL=sqlite:////app/data/thinkflow.db
      - THINKFLOW_DAEMON_HOST=0.0.0.0
      - THINKFLOW_DAEMON_PORT=8001
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8001/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

**Deployment:**
```bash
# On homelab
cd /opt/thinkflow
docker compose up -d

# Check logs
docker compose logs -f

# Access via Tailscale
# Phone: http://homelab.tailnet:8001/mobile
# Desktop: http://homelab.tailnet:8001
```

### **Phase 5: Auto-Export Worker (Week 5)**

**Goal:** Automatic Obsidian export pipeline

**Tasks:**
1. ➕ Background worker in daemon
2. ➕ Query processed thoughts every 60s
3. ➕ Use existing ObsidianExporter
4. ➕ Update thought status to "exported"
5. ➕ Git commit + push to vault

**Success Criteria:**
- [ ] Thoughts auto-export when marked "processed"
- [ ] Exported thoughts appear in Obsidian vault
- [ ] Git sync works automatically
- [ ] Worker survives restarts

**Code Changes:**
```python
# src/thinkflow/daemon/workers.py

import asyncio
from pathlib import Path
from ..export import ObsidianExporter
from ..database import get_session

class ObsidianAutoExportWorker:
    """Background worker for automatic Obsidian export."""

    def __init__(self, vault_path: str, interval: int = 60):
        self.vault_path = Path(vault_path)
        self.interval = interval
        self.exporter = ObsidianExporter()

    async def run(self):
        """Main worker loop."""
        while True:
            await asyncio.sleep(self.interval)
            await self._export_processed_thoughts()

    async def _export_processed_thoughts(self):
        """Export thoughts with status='processed'."""
        with get_session() as session:
            # Get processed thoughts
            thoughts = session.query(Thought).filter(
                Thought.status == "processed"
            ).all()

            if not thoughts:
                return

            for thought in thoughts:
                # Export using existing logic
                markdown = self.exporter._format_thought(thought)
                file_path = self.vault_path / f"{thought.timestamp.date()}.md"

                # Append to daily note
                with open(file_path, "a") as f:
                    f.write(markdown + "\n\n")

                # Update status
                thought.status = "exported"

            session.commit()

            # Git commit and push
            await self._git_sync()

    async def _git_sync(self):
        """Commit and push to git."""
        import subprocess
        subprocess.run(["git", "add", "."], cwd=self.vault_path)
        subprocess.run(
            ["git", "commit", "-m", "ThinkFlow auto-export"],
            cwd=self.vault_path
        )
        subprocess.run(["git", "push"], cwd=self.vault_path)

# src/thinkflow/daemon/app.py

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start daemon
    await daemon.start()

    # Start auto-export worker
    worker = ObsidianAutoExportWorker(
        vault_path=config.get("export.obsidian.vault_path"),
        interval=60
    )
    asyncio.create_task(worker.run())

    yield

    # Shutdown
    await daemon.stop()
```

---

## Migration Strategy

### Incremental Approach

**Week 1:** Server API only
- CLI still works as-is
- New API endpoints available but not used yet

**Week 2:** Web UI available
- CLI still primary interface
- Web UI is "new option" for mobile

**Week 3:** CLI uses server
- CLI calls server API
- Offline fallback preserves existing behavior

**Week 4:** Docker deployment
- Deploy to homelab
- CLI can point to homelab or local daemon

**Week 5:** Auto-export
- Manual export still available
- Auto-export is opt-in via config

### No Breaking Changes

- Keep all existing CLI commands working
- Add new functionality without removing old
- Gradual deprecation of TUI dashboard
- User can choose CLI vs Web UI

---

## Testing Strategy

### Phase 1: Server API
```bash
# Test thought creation
curl -X POST http://localhost:8001/api/thoughts \
  -H "Content-Type: application/json" \
  -d '{"content": "Test thought", "source": "text"}'

# Test thought retrieval
curl http://localhost:8001/api/thoughts

# Test audio upload
curl -X POST http://localhost:8001/api/capture/upload \
  -F "audio=@test.wav"
```

### Phase 2: Web UI
- Test on phone (Chrome mobile)
- Test on desktop (Chrome/Firefox)
- Test audio recording permission flow
- Test offline behavior (airplane mode)

### Phase 3: CLI Offline
```bash
# Test offline mode
sudo systemctl stop docker  # Kill server
thinkflow capture "Test offline"  # Should save locally
sudo systemctl start docker
thinkflow sync  # Should upload to server
```

### Phase 4: Docker
```bash
# Test container build
docker compose build

# Test container startup
docker compose up -d

# Test health check
curl http://localhost:8001/health

# Test data persistence
docker compose down && docker compose up -d
# Verify thoughts still exist
```

---

## Configuration Changes

### New Config Sections

```yaml
# config.yaml

server:
  host: "0.0.0.0"  # Bind to all interfaces in container
  port: 8001
  base_url: "http://homelab.tailnet:8001"  # For CLI to find server

offline:
  enabled: true
  db_path: "~/.local/share/thinkflow/offline.db"
  auto_sync: true  # Sync on every command if server available
  sync_interval: 300  # Auto-sync every 5 minutes

export:
  obsidian:
    auto_export: true
    vault_path: "/path/to/obsidian/vault"
    interval: 60  # Check every 60 seconds
    git_sync: true  # Auto commit and push

web_ui:
  theme: "light"  # light | dark | auto
  default_view: "desktop"  # desktop | mobile
```

---

## Success Metrics

### Phase 1: Server API
- [ ] All API endpoints return 200 for valid requests
- [ ] Audio upload creates thought in database
- [ ] API response time < 100ms (excluding transcription)

### Phase 2: Web UI
- [ ] Can capture 5+ thoughts from phone
- [ ] Can edit thoughts in web UI
- [ ] Can mark thoughts for export
- [ ] UI loads in < 2 seconds on 4G

### Phase 3: CLI Offline
- [ ] CLI works without server
- [ ] No data loss in offline mode
- [ ] Sync uploads all queued thoughts
- [ ] User is notified of offline status

### Phase 4: Docker
- [ ] Container restarts automatically
- [ ] Data persists across restarts
- [ ] Logs are accessible
- [ ] Accessible via Tailscale from phone

### Phase 5: Auto-Export
- [ ] Thoughts appear in Obsidian within 60s
- [ ] Git commits are clean
- [ ] No duplicate exports
- [ ] Worker survives daemon restarts

---

## Rollback Plan

If any phase fails:

1. **Keep existing CLI working** - No changes to core capture
2. **Server is optional** - CLI can work standalone
3. **Web UI is optional** - Server works without UI
4. **Docker is optional** - Can run FastAPI directly

Each phase is independently deployable and can be rolled back without affecting previous phases.

---

## Future Enhancements (Post-MVP)

### Short Term (1-3 months)
- [ ] Real-time updates (WebSocket)
- [ ] Search with filters
- [ ] Bulk operations
- [ ] Tag management UI
- [ ] Advanced AI presets

### Medium Term (3-6 months)
- [ ] React + shadcn UI rebuild
- [ ] Mobile app (React Native)
- [ ] Multi-user support
- [ ] Cloud backup
- [ ] Improved search (full-text, semantic)

### Long Term (6-12 months)
- [ ] Knowledge graph visualization
- [ ] Collaboration features
- [ ] Plugin system
- [ ] Third-party integrations
- [ ] Analytics dashboard

---

## Risk Assessment

### High Risk
- **Web audio recording compatibility** - Some browsers/devices may not support MediaRecorder
  - *Mitigation:* Provide file upload fallback

- **Tailscale reliability** - Network issues could block access
  - *Mitigation:* Offline mode in CLI ensures no data loss

### Medium Risk
- **Database migrations** - Schema changes during development
  - *Mitigation:* Use Alembic migrations, test rollback

- **Docker resource usage** - Model caching uses RAM
  - *Mitigation:* Monitor memory, adjust model sizes

### Low Risk
- **Browser compatibility** - Modern features may not work everywhere
  - *Mitigation:* Progressive enhancement, feature detection

---

## Development Timeline

**Estimated Total: 5 weeks** (part-time, 10-15 hours/week)

| Week | Phase | Deliverable | Hours |
|------|-------|-------------|-------|
| 1 | Server API | CRUD endpoints working | 12h |
| 2 | Web UI MVP | Mobile + desktop UI | 15h |
| 3 | CLI Offline | Sync mechanism | 10h |
| 4 | Docker | Deployed to homelab | 8h |
| 5 | Auto-Export | Obsidian pipeline | 10h |

**Total:** ~55 hours

---

## Conclusion

This plan transforms ThinkFlow from a local CLI tool into a flexible, API-first system that solves the core problem: capturing thoughts when away from your PC. The migration is incremental, non-breaking, and each phase delivers immediate value.

The architecture is simple (FastAPI + SQLite + vanilla HTML), pragmatic (Tailscale for auth), and extensible (clear upgrade path to React/mobile app).

**Next Steps:**
1. Review and approve this plan
2. Archive old planning docs
3. Begin Phase 1: Server API implementation
