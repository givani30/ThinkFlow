# Configuration Guide

ThinkFlow provides a comprehensive configuration system that allows you to customize every aspect of the application's behavior. This guide covers all available configuration options, file formats, and management techniques.

## Configuration Management

### CLI Commands

```bash
# View current configuration from all sources
thinkflow config show

# Get a specific configuration value
thinkflow config get voice.models.gpu_model
thinkflow config get live_capture.silence_timeout

# Set configuration values (auto-saved to config file)
thinkflow config set cli.language "en"
thinkflow config set voice.models.gpu_model "large-v3"
thinkflow config set audio.sample_rate 22050

# Reset configuration to defaults
thinkflow config reset --key voice.models.gpu_model  # Reset specific key
thinkflow config reset                                # Reset all (with confirmation)

# Edit configuration file directly
thinkflow config edit

# Validate current configuration
thinkflow config validate

# Save current config to a specific file
thinkflow config save /path/to/backup-config.yaml
```

## Configuration Hierarchy

ThinkFlow loads configuration from multiple sources with the following priority (highest to lowest):

1. **Command-line arguments** - Override everything for single command
2. **Environment variables** - Persistent overrides
3. **Configuration file** - User customizations  
4. **Default values** - Built-in defaults

### Configuration File Locations

Configuration files are searched in this order:

1. `./thinkflow.config.yaml` (current directory)
2. `~/.config/thinkflow/config.yaml` (user config directory)
3. `~/.thinkflow/config.yaml` (user home directory)

## Complete Configuration Reference

### Database Configuration

Controls database connection and behavior:

```yaml
database:
  url: "sqlite:///./thinkflow.db"        # Database connection string
  echo: false                            # Log all SQL statements
  connect_timeout: 30                    # Connection timeout in seconds
  pool_size: 10                          # Database connection pool size
  max_overflow: 20                       # Max connections in pool overflow
```

**Environment Variables:**
- `THINKFLOW_DATABASE_URL`
- `THINKFLOW_DATABASE_ECHO`

### Voice Model Configuration

Controls which Whisper models are used for different scenarios:

```yaml
voice:
  models:
    gpu_model: "large-v3-turbo"          # Standard transcription on GPU
    cpu_model: "small"                   # Standard transcription on CPU
    live_gpu_model: "medium"             # Live transcription on GPU
    live_cpu_model: "small"              # Live transcription on CPU
    force_cpu: false                     # Force CPU usage globally
  
  language: null                         # Global language (null = auto-detect)
```

**Available Models:**
- `tiny`, `tiny.en`
- `base`, `base.en`  
- `small`, `small.en`
- `medium`, `medium.en`
- `large-v1`, `large-v2`, `large-v3`, `large-v3-turbo`

**Environment Variables:**
- `THINKFLOW_VOICE_GPU_MODEL`
- `THINKFLOW_VOICE_CPU_MODEL`
- `THINKFLOW_VOICE_LIVE_MODEL`
- `THINKFLOW_VOICE_FORCE_CPU`
- `THINKFLOW_VOICE_LANGUAGE`

### Voice Performance Configuration

Fine-tune transcription quality and speed:

```yaml
voice:
  performance:
    compute_type_gpu: "int8"             # GPU quantization (int8, float16, float32)
    compute_type_cpu: "int8"             # CPU quantization (int8, int16, float32)
    beam_size: 5                         # Beam search width (1=fast, 5=quality)
    temperature: 0.0                     # Randomness (0.0=deterministic)
    vad_filter: true                     # Voice Activity Detection
    multilingual: true                   # Enable multilingual support
    task: "transcribe"                   # Task type (transcribe/translate)
```

**Performance Tips:**
- Use `int8` for optimal speed/quality balance
- Increase `beam_size` for better quality (slower)
- Set `temperature: 0.0` for consistent results

### Audio Configuration

Controls audio capture parameters:

```yaml
audio:
  sample_rate: 16000                     # Audio sample rate in Hz
  channels: 1                            # Number of audio channels (1=mono)
  chunk_size: 1024                       # Audio chunk size for processing
  format: "paInt16"                      # PyAudio format string
  buffer_size: 4096                      # Audio buffer size
```

**Environment Variables:**
- `THINKFLOW_AUDIO_SAMPLE_RATE`
- `THINKFLOW_AUDIO_CHANNELS`
- `THINKFLOW_AUDIO_CHUNK_SIZE`

### Live Capture Configuration

Controls real-time voice capture behavior:

```yaml
live_capture:
  silence_timeout: 2.5                   # Seconds of silence before auto-stop
  chunk_duration: 1.5                    # Duration of chunks for live transcription
  silence_threshold: 0.01                # Energy threshold for silence detection
  vad_method: "energy"                   # VAD method (energy/webrtc)
  min_chunk_size: 8192                   # Minimum chunk size for live capture
  
  # Optimized timing controls
  daemon_update_interval: 1.5            # Update interval when using daemon
  direct_update_interval: 2.0            # Update interval for direct processing
  min_audio_duration: 1.0                # Wait before first transcription
  max_chunk_duration: 4.0                # Max audio sent to daemon per update
  
  # Advanced options
  adaptive_timing: false                 # Enable adaptive update timing
  fast_update_threshold: 1.0             # Fast update interval during speech
```

**Environment Variables:**
- `THINKFLOW_LIVE_SILENCE_TIMEOUT`
- `THINKFLOW_LIVE_CHUNK_DURATION`

### CLI Defaults Configuration

Default values for CLI command options:

```yaml
cli:
  max_duration: 300.0                    # Default max recording duration
  silence_timeout: 2.5                   # Default silence timeout for live
  chunk_duration: 1.5                    # Default chunk duration for live
  language: null                         # Default language (null = auto-detect)
  force_cpu: false                       # Default for --force-cpu flag
```

**Environment Variables:**
- `THINKFLOW_CLI_MAX_DURATION`
- `THINKFLOW_CLI_SILENCE_TIMEOUT`
- `THINKFLOW_CLI_CHUNK_DURATION`
- `THINKFLOW_CLI_LANGUAGE`
- `THINKFLOW_CLI_FORCE_CPU`

### Daemon Configuration

Controls JIT daemon behavior:

```yaml
daemon:
  host: "127.0.0.1"                      # Daemon host address
  port: 8001                             # Daemon port
  log_level: "info"                      # Daemon log level
  
  # Tiered caching system
  live_model_timeout: 3600               # Live model cache timeout (1 hour)
  standard_model_timeout: 300            # Standard model cache timeout (5 min)
  
  # Memory management
  enable_memory_pressure_handling: true  # Enable memory pressure detection
  memory_pressure_threshold: 0.85        # Memory usage threshold (85%)
  
  # Background enhancement
  enable_background_enhancement: true    # Enable background transcription improvement
  enable_enhancement_notifications: true # Show enhancement notifications
  notification_timeout: 5                # Notification display time
  show_improvement_preview: true         # Preview improvements
```

### Logging Configuration

Controls application logging:

```yaml
logging:
  level: "INFO"                          # Log level (DEBUG/INFO/WARNING/ERROR)
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file_path: null                        # Log file path (null = console only)
  max_file_size: 10485760                # Max log file size (10MB)
  backup_count: 5                        # Number of backup log files
```

**Environment Variables:**
- `THINKFLOW_LOG_LEVEL`
- `THINKFLOW_LOG_FILE`

## Environment Variable Naming

All configuration options can be overridden with environment variables using this pattern:

```
THINKFLOW_<SECTION>_<SUBSECTION>_<KEY>
```

Examples:
```bash
export THINKFLOW_DATABASE_URL="sqlite:///./custom.db"
export THINKFLOW_VOICE_GPU_MODEL="large-v3"
export THINKFLOW_AUDIO_SAMPLE_RATE="22050"
export THINKFLOW_CLI_MAX_DURATION="600.0"
export THINKFLOW_LOG_LEVEL="DEBUG"
```

## Configuration Examples

### Example: Optimized for Speed

```yaml
voice:
  models:
    gpu_model: "medium"
    live_gpu_model: "small"
  performance:
    beam_size: 1
    compute_type_gpu: "int8"

live_capture:
  silence_timeout: 1.5
  daemon_update_interval: 1.0
```

### Example: Optimized for Quality

```yaml
voice:
  models:
    gpu_model: "large-v3"
    live_gpu_model: "medium"
  performance:
    beam_size: 5
    compute_type_gpu: "float16"

live_capture:
  silence_timeout: 3.0
  daemon_update_interval: 2.0
```

### Example: CPU-Only Setup

```yaml
voice:
  models:
    force_cpu: true
    cpu_model: "small"
    live_cpu_model: "tiny"
  performance:
    compute_type_cpu: "int8"
    beam_size: 1
```

### Example: Multilingual Setup

```yaml
voice:
  language: null  # Auto-detect
  performance:
    multilingual: true
    
cli:
  language: null  # Auto-detect for all commands
```

## Configuration Validation

ThinkFlow automatically validates configuration on startup. Common validation errors:

- **Invalid model names**: Check available models list
- **Invalid file paths**: Ensure directories exist and are writable
- **Invalid numeric ranges**: Check min/max values for numeric settings
- **Missing dependencies**: Some features require additional packages

Use `thinkflow config validate` to check your configuration manually.

## Troubleshooting Configuration

### Configuration Not Loading

1. Check file location and permissions
2. Validate YAML syntax: `python -c "import yaml; yaml.safe_load(open('config.yaml'))"`
3. Check environment variable names
4. Use `thinkflow config show` to see effective configuration

### Performance Issues

1. Check model sizes vs. available memory
2. Adjust `compute_type` settings
3. Tune `beam_size` for speed/quality balance
4. Review daemon timeout settings

### Audio Issues

1. Verify audio device compatibility
2. Check `sample_rate` and `channels` settings
3. Adjust `chunk_size` and `buffer_size`
4. Test with different `vad_method` options

## Advanced Configuration

### Custom Configuration Files

You can specify a custom configuration file:

```bash
# Use custom config file
THINKFLOW_CONFIG_FILE="/path/to/custom.yaml" thinkflow voice

# Or set it persistently
export THINKFLOW_CONFIG_FILE="/path/to/custom.yaml"
```

### Configuration Profiles

Create multiple configuration files for different use cases:

```bash
# Speed profile
cp config.yaml ~/.config/thinkflow/speed-config.yaml

# Quality profile  
cp config.yaml ~/.config/thinkflow/quality-config.yaml

# Switch profiles
ln -sf ~/.config/thinkflow/speed-config.yaml ~/.config/thinkflow/config.yaml
```

### Environment-Specific Settings

Use environment variables for deployment-specific settings:

```bash
# Development
export THINKFLOW_LOG_LEVEL="DEBUG"
export THINKFLOW_DATABASE_ECHO="true"

# Production
export THINKFLOW_LOG_LEVEL="ERROR"
export THINKFLOW_LOG_FILE="/var/log/thinkflow.log"
```