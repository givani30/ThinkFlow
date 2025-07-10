"""
Centralized configuration management for ThinkFlow.

This module provides a unified configuration system that supports:
- YAML configuration files
- Environment variables
- Command-line overrides
- Validation and type checking
- Default values
"""

import os
import logging
from pathlib import Path
from typing import Optional, Any, Dict, Union
from dataclasses import dataclass, field
from enum import Enum
import typer

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False
    yaml = None

logger = logging.getLogger(__name__)

APP_NAME = "thinkflow"
app_dir = Path(typer.get_app_dir(APP_NAME))
app_dir.mkdir(parents=True, exist_ok=True)


class LogLevel(str, Enum):
    """Supported logging levels"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class DatabaseConfig:
    """Database configuration settings"""
    url: str = f"sqlite:///{app_dir / 'thinkflow.db'}"
    echo: bool = False
    connect_timeout: int = 30
    pool_size: int = 10
    max_overflow: int = 20


@dataclass
class VoiceModelConfig:
    """Voice model configuration"""
    gpu_model: str = "large-v3-turbo"
    cpu_model: str = "small"
    live_gpu_model: str = "medium"
    live_cpu_model: str = "small"
    force_cpu: bool = False


@dataclass
class VoicePerformanceConfig:
    """Voice transcription performance settings"""
    compute_type_gpu: str = "int8"
    compute_type_cpu: str = "int8"
    beam_size: int = 5
    temperature: float = 0.0
    vad_filter: bool = True
    multilingual: bool = True
    task: str = "transcribe"


@dataclass
class AudioConfig:
    """Audio capture configuration"""
    sample_rate: int = 16000
    channels: int = 1
    chunk_size: int = 1024
    format: str = "paInt16"
    buffer_size: int = 4096


@dataclass
class VoiceConfig:
    """Voice transcription configuration"""
    models: VoiceModelConfig = field(default_factory=VoiceModelConfig)
    performance: VoicePerformanceConfig = field(default_factory=VoicePerformanceConfig)
    language: Optional[str] = None  # None for auto-detection


@dataclass
class LiveCaptureConfig:
    """Live voice capture configuration"""
    silence_timeout: float = 2.5
    chunk_duration: float = 1.5
    silence_threshold: float = 0.01
    vad_method: str = "energy"  # "energy" or "webrtc"
    min_chunk_size: int = 8192
    
    # Optimized timing controls  
    daemon_update_interval: float = 1.5    # 1.5s updates for daemon (was too frequent at 0.6s)
    direct_update_interval: float = 2.0    # 2s updates for direct mode  
    min_audio_duration: float = 1.0        # Wait 1s before first transcription
    max_chunk_duration: float = 4.0        # Send last 4s of audio to daemon (increased buffer)
    
    # Advanced options
    adaptive_timing: bool = False          # Disable adaptive timing for now (causing too many requests)
    fast_update_threshold: float = 1.0     # 1s updates during active speech (increased from 0.4s)


@dataclass
class CLIDefaultsConfig:
    """CLI command default values"""
    max_duration: float = 300.0
    silence_timeout: float = 2.5
    chunk_duration: float = 1.5
    language: Optional[str] = None
    force_cpu: bool = False


@dataclass
class DaemonConfig:
    """Daemon configuration"""
    host: str = "127.0.0.1"
    port: int = 8001
    warm_timeout: int = 900  # 15 minutes in seconds (deprecated - use caching config)
    log_level: str = "info"
    
    # Tiered caching system
    live_model_timeout: int = 3600     # 1 hour for live models (frequent use)
    standard_model_timeout: int = 300  # 5 minutes for standard models (infrequent use)
    
    # Memory management
    enable_memory_pressure_handling: bool = True
    memory_pressure_threshold: float = 0.85  # 85% memory usage threshold
    
    # Background enhancement
    enable_background_enhancement: bool = True
    enable_enhancement_notifications: bool = True
    notification_timeout: int = 5  # seconds
    show_improvement_preview: bool = True


@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: LogLevel = LogLevel.INFO
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: Optional[str] = None
    max_file_size: int = 10485760  # 10MB
    backup_count: int = 5


@dataclass
class ExportConfig:
    """Export configuration for various formats"""
    # Obsidian vault settings
    obsidian_vault_path: Optional[str] = None  # Auto-detect if None
    obsidian_folder: str = "00-Inbox"          # Default export folder
    file_prefix: str = "ThinkFlow-"            # File naming prefix
    include_frontmatter: bool = True           # Add YAML frontmatter
    overwrite_existing: bool = False           # Overwrite existing files
    
    # Export behavior
    auto_create_directories: bool = True       # Create directories if missing
    validate_vault_structure: bool = True     # Check for .obsidian folder


@dataclass
class ThinkFlowConfig:
    """Main ThinkFlow configuration"""
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    voice: VoiceConfig = field(default_factory=VoiceConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    live_capture: LiveCaptureConfig = field(default_factory=LiveCaptureConfig)
    cli: CLIDefaultsConfig = field(default_factory=CLIDefaultsConfig)
    daemon: DaemonConfig = field(default_factory=DaemonConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    export: ExportConfig = field(default_factory=ExportConfig)


class ConfigManager:
    """
    Configuration manager with hierarchical loading and validation.
    
    Configuration loading hierarchy (highest to lowest priority):
    1. Command-line arguments
    2. Environment variables
    3. Configuration file
    4. Default values
    """
    
    def __init__(self, config_file: Optional[Union[str, Path]] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_file: Path to configuration file. If None, searches standard locations.
        """
        self.config_file = self._find_config_file(config_file)
        self._config = ThinkFlowConfig()
        self._loaded = False
    
    def _find_config_file(self, config_file: Optional[Union[str, Path]]) -> Optional[Path]:
        """Find configuration file in standard locations"""
        if config_file:
            path = Path(config_file)
            if path.exists():
                return path
            else:
                logger.warning(f"Specified config file not found: {config_file}")
        
        # Standard locations to search
        search_paths = [
            Path.cwd() / "thinkflow.config.yaml",
            Path.cwd() / "thinkflow.config.yml",
            Path.home() / ".config" / "thinkflow" / "config.yaml",
            Path.home() / ".config" / "thinkflow" / "config.yml",
            Path.home() / ".thinkflow" / "config.yaml",
            Path.home() / ".thinkflow" / "config.yml",
        ]
        
        for path in search_paths:
            if path.exists():
                logger.info(f"Using config file: {path}")
                return path
        
        logger.debug("No configuration file found, using defaults")
        return None
    
    def load(self) -> ThinkFlowConfig:
        """Load configuration from all sources"""
        if self._loaded:
            return self._config
        
        # Start with defaults
        self._config = ThinkFlowConfig()
        
        # Load from file
        if self.config_file:
            self._load_from_file()
        
        # Load from environment
        self._load_from_env()
        
        # Validate configuration
        self._validate()
        
        self._loaded = True
        return self._config
    
    def _load_from_file(self) -> None:
        """Load configuration from YAML file"""
        if not YAML_AVAILABLE:
            logger.warning("PyYAML not available, skipping file configuration")
            return
        
        if not self.config_file or not self.config_file.exists():
            return
        
        try:
            with open(self.config_file, 'r') as f:
                data = yaml.safe_load(f)
            
            if data:
                self._update_config_from_dict(data)
                logger.info(f"Loaded configuration from {self.config_file}")
        
        except Exception as e:
            logger.error(f"Failed to load config file {self.config_file}: {e}")
    
    def _load_from_env(self) -> None:
        """Load configuration from environment variables"""
        env_mappings = {
            "THINKFLOW_DATABASE_URL": ("database", "url"),
            "THINKFLOW_DATABASE_ECHO": ("database", "echo"),
            "THINKFLOW_VOICE_GPU_MODEL": ("voice", "models", "gpu_model"),
            "THINKFLOW_VOICE_CPU_MODEL": ("voice", "models", "cpu_model"),
            "THINKFLOW_VOICE_LIVE_MODEL": ("voice", "models", "live_model"),
            "THINKFLOW_VOICE_FORCE_CPU": ("voice", "models", "force_cpu"),
            "THINKFLOW_VOICE_LANGUAGE": ("voice", "language"),
            "THINKFLOW_AUDIO_SAMPLE_RATE": ("audio", "sample_rate"),
            "THINKFLOW_AUDIO_CHANNELS": ("audio", "channels"),
            "THINKFLOW_AUDIO_CHUNK_SIZE": ("audio", "chunk_size"),
            "THINKFLOW_LIVE_SILENCE_TIMEOUT": ("live_capture", "silence_timeout"),
            "THINKFLOW_LIVE_CHUNK_DURATION": ("live_capture", "chunk_duration"),
            "THINKFLOW_CLI_MAX_DURATION": ("cli", "max_duration"),
            "THINKFLOW_CLI_SILENCE_TIMEOUT": ("cli", "silence_timeout"),
            "THINKFLOW_CLI_CHUNK_DURATION": ("cli", "chunk_duration"),
            "THINKFLOW_CLI_LANGUAGE": ("cli", "language"),
            "THINKFLOW_CLI_FORCE_CPU": ("cli", "force_cpu"),
            "THINKFLOW_LOG_LEVEL": ("logging", "level"),
            "THINKFLOW_LOG_FILE": ("logging", "file_path"),
        }
        
        for env_var, path in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                self._set_config_value(path, value)
    
    def _update_config_from_dict(self, data: Dict[str, Any]) -> None:
        """Update configuration from dictionary"""
        def update_nested(obj, updates):
            for key, value in updates.items():
                if hasattr(obj, key):
                    attr = getattr(obj, key)
                    if isinstance(value, dict) and hasattr(attr, '__dict__'):
                        update_nested(attr, value)
                    else:
                        # Type conversion
                        if hasattr(attr, '__class__'):
                            try:
                                if isinstance(attr, bool):
                                    value = bool(value) if not isinstance(value, str) else value.lower() in ('true', '1', 'yes', 'on')
                                elif isinstance(attr, int):
                                    value = int(value)
                                elif isinstance(attr, float):
                                    value = float(value)
                                elif isinstance(attr, LogLevel):
                                    value = LogLevel(value.upper())
                            except (ValueError, TypeError) as e:
                                logger.warning(f"Failed to convert {key}={value}: {e}")
                                continue
                        setattr(obj, key, value)
                else:
                    logger.warning(f"Unknown configuration key: {key}")
        
        update_nested(self._config, data)
    
    def _set_config_value(self, path: tuple, value: str) -> None:
        """Set configuration value from environment variable"""
        obj = self._config
        for key in path[:-1]:
            if hasattr(obj, key):
                obj = getattr(obj, key)
            else:
                logger.warning(f"Invalid config path: {'.'.join(path)}")
                return
        
        final_key = path[-1]
        if hasattr(obj, final_key):
            current_value = getattr(obj, final_key)
            try:
                # Type conversion based on current value type
                if isinstance(current_value, bool):
                    converted_value = value.lower() in ('true', '1', 'yes', 'on')
                elif isinstance(current_value, int):
                    converted_value = int(value)
                elif isinstance(current_value, float):
                    converted_value = float(value)
                elif isinstance(current_value, LogLevel):
                    converted_value = LogLevel(value.upper())
                else:
                    converted_value = value
                
                setattr(obj, final_key, converted_value)
                logger.debug(f"Set {'.'.join(path)} = {converted_value}")
            except (ValueError, TypeError) as e:
                logger.warning(f"Failed to convert environment variable {'.'.join(path)}={value}: {e}")
    
    def _validate(self) -> None:
        """Validate configuration values"""
        # Database validation
        if not self._config.database.url:
            raise ValueError("Database URL cannot be empty")
        
        # Voice model validation
        if not self._config.voice.models.gpu_model:
            raise ValueError("GPU model cannot be empty")
        if not self._config.voice.models.cpu_model:
            raise ValueError("CPU model cannot be empty")
        
        # Audio validation
        if self._config.audio.sample_rate <= 0:
            raise ValueError("Sample rate must be positive")
        if self._config.audio.channels <= 0:
            raise ValueError("Channels must be positive")
        if self._config.audio.chunk_size <= 0:
            raise ValueError("Chunk size must be positive")
        
        # Live capture validation
        if self._config.live_capture.silence_timeout <= 0:
            raise ValueError("Silence timeout must be positive")
        if self._config.live_capture.chunk_duration <= 0:
            raise ValueError("Chunk duration must be positive")
        
        # CLI validation
        if self._config.cli.max_duration <= 0:
            raise ValueError("Max duration must be positive")
        
        logger.debug("Configuration validation passed")
    
    def get_config(self) -> ThinkFlowConfig:
        """Get the current configuration"""
        return self.load()
    
    def save_config(self, config_file: Optional[Union[str, Path]] = None) -> None:
        """Save current configuration to file"""
        if not YAML_AVAILABLE:
            raise ImportError("PyYAML is required to save configuration files")
        
        if config_file:
            path = Path(config_file)
        elif self.config_file:
            path = self.config_file
        else:
            # Default save location
            config_dir = Path.home() / ".config" / "thinkflow"
            config_dir.mkdir(parents=True, exist_ok=True)
            path = config_dir / "config.yaml"
        
        # Convert config to dict
        config_dict = self._config_to_dict()
        
        # Save to file
        with open(path, 'w') as f:
            yaml.dump(config_dict, f, default_flow_style=False, sort_keys=False)
        
        logger.info(f"Configuration saved to {path}")
    
    def _config_to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        def dataclass_to_dict(obj, depth=0):
            if depth > 5:  # Prevent infinite recursion
                return str(obj)
            
            if hasattr(obj, '__dict__') and not isinstance(obj, (str, int, float, bool, type(None))):
                result = {}
                for key, value in obj.__dict__.items():
                    if hasattr(value, '__dict__') and not isinstance(value, (str, int, float, bool, type(None))):
                        result[key] = dataclass_to_dict(value, depth + 1)
                    elif isinstance(value, Enum):
                        result[key] = value.value
                    else:
                        result[key] = value
                return result
            return obj
        
        return dataclass_to_dict(self._config)
    
    def get_value(self, path: str) -> Any:
        """
        Get configuration value by dot-separated path.
        
        Args:
            path: Dot-separated path like "database.url" or "voice.models.gpu_model"
        
        Returns:
            Configuration value
        """
        config = self.load()
        parts = path.split('.')
        
        obj = config
        for part in parts:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            else:
                raise KeyError(f"Configuration key not found: {path}")
        
        return obj
    
    def set_value(self, path: str, value: Any) -> None:
        """
        Set configuration value by dot-separated path.
        
        Args:
            path: Dot-separated path like "database.url"
            value: Value to set
        """
        config = self.load()
        parts = path.split('.')
        
        obj = config
        for part in parts[:-1]:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            else:
                raise KeyError(f"Configuration key not found: {path}")
        
        final_key = parts[-1]
        if hasattr(obj, final_key):
            # Type conversion based on current value type
            current_value = getattr(obj, final_key)
            try:
                if isinstance(current_value, bool):
                    converted_value = bool(value) if not isinstance(value, str) else value.lower() in ('true', '1', 'yes', 'on')
                elif isinstance(current_value, int):
                    converted_value = int(value)
                elif isinstance(current_value, float):
                    converted_value = float(value)
                elif isinstance(current_value, LogLevel):
                    converted_value = LogLevel(value.upper())
                else:
                    converted_value = value
                
                setattr(obj, final_key, converted_value)
                logger.info(f"Set {path} = {converted_value}")
            except (ValueError, TypeError) as e:
                raise ValueError(f"Failed to convert value for {path}: {e}")
        else:
            raise KeyError(f"Configuration key not found: {path}")
    
    def reset_to_defaults(self, path: Optional[str] = None) -> None:
        """
        Reset configuration to defaults.
        
        Args:
            path: Optional path to reset specific section. If None, resets everything.
        """
        if path is None:
            self._config = ThinkFlowConfig()
            logger.info("Reset all configuration to defaults")
        else:
            defaults = ThinkFlowConfig()
            default_value = defaults
            
            parts = path.split('.')
            for part in parts:
                if hasattr(default_value, part):
                    default_value = getattr(default_value, part)
                else:
                    raise KeyError(f"Configuration key not found: {path}")
            
            # Set the default value
            obj = self._config
            for part in parts[:-1]:
                if hasattr(obj, part):
                    obj = getattr(obj, part)
                else:
                    raise KeyError(f"Configuration key not found: {path}")
            
            setattr(obj, parts[-1], default_value)
            logger.info(f"Reset {path} to default value")


# Global configuration manager instance
_config_manager: Optional[ConfigManager] = None


def get_config_manager(config_file: Optional[Union[str, Path]] = None) -> ConfigManager:
    """Get or create global configuration manager"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager(config_file)
    return _config_manager


def get_config() -> ThinkFlowConfig:
    """Get current configuration"""
    return get_config_manager().get_config()


def reload_config(config_file: Optional[Union[str, Path]] = None) -> ThinkFlowConfig:
    """Reload configuration from sources"""
    global _config_manager
    _config_manager = ConfigManager(config_file)
    return _config_manager.get_config()