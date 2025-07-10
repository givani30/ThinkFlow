# Daemon Guide

The ThinkFlow daemon is a high-performance background service that provides Just-In-Time (JIT) model caching for instant voice processing. This guide covers daemon architecture, usage, optimization, and troubleshooting.

## Overview

The daemon eliminates the startup delay inherent in loading large AI models by keeping them in memory and providing a fast API interface. This is especially beneficial for live voice capture where immediate responsiveness is crucial.

### Benefits

- **Zero Startup Delay**: Models stay loaded in memory between requests
- **Instant Transcription**: No model loading time for voice commands
- **Background Enhancement**: Automatic transcription quality improvements
- **Memory Efficient**: Smart model management with automatic timeouts
- **Tiered Caching**: Separate live and standard models for optimal performance

## Quick Start

### Basic Usage

```bash
# Start the daemon in background (recommended)
thinkflow daemon start

# Use voice commands with instant startup
thinkflow live                    # ✅ Instant real-time transcription
thinkflow voice --max-duration 60 # ✅ Instant voice recording
```

### Daemon Management

```bash
# Start daemon in background (default)
thinkflow daemon start

# Start daemon in foreground (for debugging)
thinkflow daemon start --no-background

# Check detailed daemon status
thinkflow daemon status

# Stop the running daemon gracefully
thinkflow daemon stop

# Force stop if daemon is unresponsive
thinkflow daemon stop --force

# Restart the daemon (stop + start)
thinkflow daemon restart

# Legacy command (foreground mode)
thinkflow daemon

# View daemon logs (if running as systemd service)
journalctl -f -u thinkflow-daemon
```

## Architecture

### Process Management

The daemon includes robust process management features:

- **PID File Tracking**: Automatic creation and cleanup of `.pid` files
- **Background Process Support**: Detached daemon processes for production use
- **Graceful Shutdown**: API-first shutdown with signal fallbacks (SIGTERM, SIGKILL)
- **Health Monitoring**: Process and HTTP health validation
- **Automatic Cleanup**: Stale PID file detection and removal

### Process Lifecycle

1. **Start**: Creates PID file, spawns background process, validates startup
2. **Monitor**: Health checks via HTTP endpoints and process signals
3. **Stop**: Graceful API shutdown → SIGTERM → SIGKILL (if forced)
4. **Cleanup**: Automatic PID file removal and resource cleanup

### Tiered Model System

The daemon uses a two-tier model caching system:

1. **Live Model** (Primary)
   - Used for real-time transcription (`thinkflow live`)
   - Faster, smaller models (default: `medium`)
   - Longer cache timeout (1 hour)
   - Always loaded first

2. **Standard Model** (Secondary)  
   - Used for high-quality final transcription
   - Larger, more accurate models (default: `large-v3-turbo`)
   - Shorter cache timeout (5 minutes)
   - Loaded on-demand for background enhancement

### FastAPI Backend

The daemon runs a FastAPI server that provides:

- **RESTful API**: Standard HTTP endpoints for transcription
- **Async Processing**: Non-blocking model operations
- **Performance Metrics**: Request timing and throughput monitoring
- **Health Checks**: Status and readiness endpoints

## API Endpoints

The daemon exposes several endpoints for integration and monitoring:

### Core Endpoints

```bash
# Health check
curl http://127.0.0.1:8001/health

# Detailed status
curl http://127.0.0.1:8001/status

# Performance metrics
curl http://127.0.0.1:8001/metrics

# Transcribe audio file
curl -X POST http://127.0.0.1:8001/transcribe \
  -F "audio_file=@recording.wav" \
  -F "language=en" \
  -F "live_mode=false"

# AI enhancement
curl -X POST http://127.0.0.1:8001/ai-enhance \
  -H "Content-Type: application/json" \
  -d '{"text": "My thought", "preset": "enhance"}'
```

### Endpoint Details

#### `/transcribe`
- **Method**: POST
- **Parameters**:
  - `audio_file`: Audio file (WAV, MP3, etc.)
  - `language`: Optional language code (e.g., "en", "nl")
  - `live_mode`: "true" for fast processing, "false" for quality
  - `beam_size`: Beam search size (1-5)

#### `/status`
- **Method**: GET
- **Returns**: Daemon status, model info, uptime

#### `/metrics`
- **Method**: GET  
- **Returns**: Performance metrics, request counts, timing

#### `/shutdown`
- **Method**: POST
- **Returns**: Graceful shutdown confirmation
- **Note**: Used by `thinkflow daemon stop` command

## Configuration

### Daemon-Specific Settings

Configure daemon behavior in your `config.yaml`:

```yaml
daemon:
  host: "127.0.0.1"                      # Bind address
  port: 8001                             # Port number
  log_level: "info"                      # Logging level
  
  # Tiered caching timeouts
  live_model_timeout: 3600               # Live model: 1 hour
  standard_model_timeout: 300            # Standard model: 5 minutes
  
  # Memory management
  enable_memory_pressure_handling: true  # Monitor memory usage
  memory_pressure_threshold: 0.85        # Unload at 85% memory
  
  # Background enhancement
  enable_background_enhancement: true    # Auto-improve transcriptions
  enable_enhancement_notifications: true # Show notifications
  notification_timeout: 5                # Notification duration
  show_improvement_preview: true         # Preview improvements
```

### Environment Variables

```bash
export THINKFLOW_DAEMON_HOST="0.0.0.0"         # Bind to all interfaces
export THINKFLOW_DAEMON_PORT="8002"            # Custom port
export THINKFLOW_DAEMON_LOG_LEVEL="debug"      # Debug logging
```

## Model Management

### Automatic Loading

Models are loaded automatically when first needed:

1. **First voice command**: Triggers live model loading
2. **Background enhancement**: Triggers standard model loading if different
3. **JIT principle**: Models loaded just-in-time, not at startup

### Memory Management

The daemon includes intelligent memory management:

- **Timeout-based unloading**: Models unloaded after inactivity
- **Memory pressure detection**: Automatic unloading when memory is low
- **Graceful degradation**: Falls back to CPU if GPU memory exhausted

### Model Selection

Models are selected based on hardware and configuration:

```yaml
voice:
  models:
    # GPU available
    gpu_model: "large-v3-turbo"          # Standard quality
    live_gpu_model: "medium"             # Live speed
    
    # CPU fallback  
    cpu_model: "small"                   # Standard on CPU
    live_cpu_model: "small"              # Live on CPU
```

## Performance Optimization

### Hardware Recommendations

**For Optimal Performance:**
- **GPU**: NVIDIA GPU with 6GB+ VRAM
- **CPU**: Modern multi-core processor (8+ cores recommended)
- **RAM**: 16GB+ system memory
- **Storage**: SSD for model storage

**Model Size vs. Performance:**
- `tiny`: ~39MB, very fast, basic quality
- `small`: ~244MB, fast, good quality  
- `medium`: ~769MB, balanced, better quality
- `large-v3`: ~1550MB, slower, high quality
- `large-v3-turbo`: ~1550MB, optimized, best balance

### Configuration Tuning

#### For Speed Priority:
```yaml
voice:
  models:
    live_gpu_model: "small"
    gpu_model: "medium"
  performance:
    beam_size: 1
    compute_type_gpu: "int8"

daemon:
  live_model_timeout: 7200              # Keep live model longer
```

#### For Quality Priority:
```yaml
voice:
  models:
    live_gpu_model: "medium"
    gpu_model: "large-v3"
  performance:
    beam_size: 5
    compute_type_gpu: "float16"

daemon:
  enable_background_enhancement: true   # Always enhance
```

#### For Memory Efficiency:
```yaml
voice:
  models:
    live_gpu_model: "small"
    gpu_model: "medium"

daemon:
  live_model_timeout: 1800              # Shorter timeouts
  standard_model_timeout: 120
  memory_pressure_threshold: 0.75       # More aggressive unloading
```

## Deployment

### Development Mode

For development and testing:

```bash
# Run daemon in foreground with debug output
thinkflow daemon start --no-background

# Or start legacy command for foreground mode
thinkflow daemon

# Direct uvicorn for development with auto-reload
uvicorn thinkflow.daemon.app:app --reload --host 127.0.0.1 --port 8001
```

### Production Deployment

#### Using systemd (Linux)

Create `/etc/systemd/system/thinkflow-daemon.service`:

```ini
[Unit]
Description=ThinkFlow JIT Caching Daemon
After=network.target

[Service]
Type=exec
User=thinkflow
WorkingDirectory=/opt/thinkflow
ExecStart=/opt/thinkflow/.venv/bin/python -m thinkflow.daemon.main
Restart=always
RestartSec=10
Environment=THINKFLOW_LOG_LEVEL=info
Environment=THINKFLOW_DAEMON_HOST=127.0.0.1
Environment=THINKFLOW_DAEMON_PORT=8001

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable thinkflow-daemon
sudo systemctl start thinkflow-daemon

# Check status
sudo systemctl status thinkflow-daemon

# View logs
journalctl -u thinkflow-daemon -f
```

#### Using Docker

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    portaudio19-dev \
    && rm -rf /var/lib/apt/lists/*

# Install ThinkFlow
COPY . /app
WORKDIR /app
RUN pip install -e .

# Expose daemon port
EXPOSE 8001

# Run daemon
CMD ["python", "-m", "thinkflow.daemon.main"]
```

```bash
# Build and run
docker build -t thinkflow-daemon .
docker run -d -p 8001:8001 --name thinkflow-daemon thinkflow-daemon
```

### Network Configuration

#### Local Access Only (Default)
```yaml
daemon:
  host: "127.0.0.1"  # Localhost only
  port: 8001
```

#### Network Access
```yaml
daemon:
  host: "0.0.0.0"    # All interfaces
  port: 8001
```

**Security Note**: Only bind to `0.0.0.0` in trusted environments. The daemon does not include authentication.

## Monitoring and Diagnostics

### Health Monitoring

```bash
# Use ThinkFlow's built-in status command (recommended)
thinkflow daemon status

# Or check via HTTP endpoints directly
# Quick health check
curl -f http://127.0.0.1:8001/health || echo "Daemon unhealthy"

# Detailed status
curl -s http://127.0.0.1:8001/status | jq .

# Performance metrics
curl -s http://127.0.0.1:8001/metrics | jq .
```

### Key Metrics

The `/metrics` endpoint provides:

- **Request counts**: Total, transcription, AI enhancement
- **Processing times**: Average, min, max response times
- **Model status**: Loaded models, memory usage
- **System info**: Uptime, error rates

### Log Analysis

Daemon logs include structured information:

```bash
# Filter for specific events
journalctl -u thinkflow-daemon | grep "Model loaded"
journalctl -u thinkflow-daemon | grep "ERROR"

# Monitor performance
journalctl -u thinkflow-daemon | grep "Processing time"
```

## Troubleshooting

### Common Issues

#### Daemon Won't Start

**Symptoms**: `thinkflow daemon` fails immediately

**Solutions**:
1. Check port availability: `netstat -ln | grep 8001`
2. Verify dependencies: `python -c "import fastapi, uvicorn"`
3. Check permissions: Ensure user can bind to port
4. Review logs: `thinkflow daemon --log-level debug`

#### Models Won't Load

**Symptoms**: Transcription requests fail with "model not available"

**Solutions**:
1. Check disk space: Models require several GB
2. Verify internet connection: Models download on first use
3. Check CUDA installation: `nvidia-smi` for GPU models
4. Try CPU fallback: `export THINKFLOW_VOICE_FORCE_CPU=true`

#### High Memory Usage

**Symptoms**: System becomes slow, OOM errors

**Solutions**:
1. Reduce model sizes in configuration
2. Lower memory pressure threshold
3. Decrease model timeout values
4. Enable memory pressure handling

#### Poor Performance

**Symptoms**: Slow transcription, high CPU usage

**Solutions**:
1. Check model-hardware compatibility
2. Verify GPU acceleration: Look for "cuda" in status
3. Adjust compute types: Try "int8" for speed
4. Monitor system resources: `htop`, `nvidia-smi`

### Diagnostic Commands

```bash
# Check daemon connectivity and detailed status
thinkflow daemon status

# Test transcription directly via HTTP
curl -X POST http://127.0.0.1:8001/transcribe \
  -F "audio_file=@test.wav" \
  -F "live_mode=true"

# Monitor resource usage
watch -n 1 'curl -s http://127.0.0.1:8001/metrics | jq ".memory_usage"'

# Check model loading
curl -s http://127.0.0.1:8001/status | jq '.model_info'

# Graceful shutdown test
curl -X POST http://127.0.0.1:8001/shutdown
```

### Performance Profiling

For detailed performance analysis:

```bash
# Enable debug logging
export THINKFLOW_LOG_LEVEL=DEBUG

# Monitor processing times
journalctl -u thinkflow-daemon -f | grep "Processing time"

# Profile memory usage
python -m memory_profiler thinkflow/daemon/main.py
```

## Integration

### Client Integration

The daemon can be used by any HTTP client:

```python
import httpx
import asyncio

async def transcribe_with_daemon(audio_path, language=None):
    async with httpx.AsyncClient() as client:
        files = {"audio_file": open(audio_path, "rb")}
        data = {"language": language, "live_mode": "false"}
        
        response = await client.post(
            "http://127.0.0.1:8001/transcribe",
            files=files,
            data=data
        )
        
        return response.json()

# Usage
result = asyncio.run(transcribe_with_daemon("recording.wav", "en"))
print(result["text"])
```

### Load Balancing

For high-throughput scenarios, run multiple daemon instances:

```bash
# Start multiple daemons on different ports
# Note: Requires configuration changes for different ports
THINKFLOW_DAEMON_PORT=8001 thinkflow daemon start &
THINKFLOW_DAEMON_PORT=8002 thinkflow daemon start &
THINKFLOW_DAEMON_PORT=8003 thinkflow daemon start &

# Use nginx or HAProxy for load balancing
```

### Backup and Recovery

```bash
# Backup configuration
cp ~/.config/thinkflow/config.yaml config-backup.yaml

# Backup model cache (if needed)
tar -czf models-backup.tar.gz ~/.cache/huggingface/

# Restore after system migration
tar -xzf models-backup.tar.gz -C ~/.cache/huggingface/
```

## Advanced Usage

### Custom Model Management

```python
# Direct daemon API usage
from thinkflow.daemon.daemon import ThinkFlowDaemon
import asyncio

async def manual_model_management():
    daemon = ThinkFlowDaemon()
    await daemon.start()
    
    # Preload models
    await daemon.load_live_model()
    await daemon.load_standard_model()
    
    # Check status
    status = daemon.get_status()
    print(f"Models loaded: {status['live_model_loaded']}, {status['standard_model_loaded']}")
    
    await daemon.stop()

asyncio.run(manual_model_management())
```

### Custom Endpoints

Extend the daemon with custom endpoints:

```python
from thinkflow.daemon.app import app
from fastapi import APIRouter

router = APIRouter()

@router.post("/custom-transcribe")
async def custom_transcribe(audio_data: bytes):
    # Custom transcription logic
    pass

app.include_router(router, prefix="/api/v1")
```