"""
Configuration management commands for ThinkFlow CLI.

This module contains commands for managing ThinkFlow configuration.
"""

import os
import subprocess
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ..config import get_config_manager, get_config

console = Console()

# Create config subcommand
config_app = typer.Typer(name="config", help="Configuration management commands")


@config_app.command("show")
def config_show():
    """Show current configuration"""
    try:
        config = get_config()
        config_manager = get_config_manager()
        
        # Create a configuration display
        table = Table(title="ThinkFlow Configuration", show_header=True, header_style="bold blue")
        table.add_column("Setting", style="cyan", width=30)
        table.add_column("Value", style="green", width=40)
        table.add_column("Source", style="yellow", width=15)
        
        # Helper to add config rows
        def add_config_section(section_name, section_obj, prefix="", depth=0):
            if depth > 3:  # Prevent infinite recursion
                return
            for key, value in section_obj.__dict__.items():
                full_key = f"{prefix}{key}" if prefix else key
                if hasattr(value, '__dict__') and not isinstance(value, (str, int, float, bool, type(None))):
                    add_config_section(f"{section_name}.{key}", value, f"{full_key}.", depth + 1)
                else:
                    display_value = str(value)
                    if len(display_value) > 35:
                        display_value = display_value[:32] + "..."
                    
                    # Determine source (simplified)
                    source = "file" if config_manager.config_file else "default"
                    
                    table.add_row(f"{section_name}.{key}", display_value, source)
        
        # Add all sections
        add_config_section("database", config.database)
        add_config_section("voice.models", config.voice.models)
        add_config_section("voice.performance", config.voice.performance)
        add_config_section("audio", config.audio)
        add_config_section("live_capture", config.live_capture)
        add_config_section("cli", config.cli)
        add_config_section("daemon", config.daemon)
        add_config_section("logging", config.logging)
        
        console.print(table)
        
        # Show config file location
        if config_manager.config_file:
            console.print(f"\n[dim]Configuration file: {config_manager.config_file}[/dim]")
        else:
            console.print(f"\n[dim]No configuration file found - using defaults[/dim]")
            
    except Exception as e:
        console.print(f"[red]Error showing configuration: {e}[/red]")


@config_app.command("get")
def config_get(key: str):
    """Get a specific configuration value"""
    try:
        config_manager = get_config_manager()
        value = config_manager.get_value(key)
        console.print(f"[cyan]{key}[/cyan] = [green]{value}[/green]")
    except KeyError:
        console.print(f"[red]Configuration key not found: {key}[/red]")
        console.print("[yellow]Use 'thinkflow config show' to see available keys[/yellow]")
    except Exception as e:
        console.print(f"[red]Error getting configuration: {e}[/red]")


@config_app.command("set")
def config_set(key: str, value: str):
    """Set a configuration value and save it"""
    try:
        config_manager = get_config_manager()
        old_value = config_manager.get_value(key)
        config_manager.set_value(key, value)
        
        # Auto-save the configuration to make changes persistent
        try:
            # Save to default location
            config_dir = Path.home() / ".config" / "thinkflow"
            config_dir.mkdir(parents=True, exist_ok=True)
            config_path = config_dir / "config.yaml"
            
            config_manager.save_config(config_path)
            console.print(f"[cyan]{key}[/cyan] changed from [yellow]{old_value}[/yellow] to [green]{value}[/green]")
            console.print(f"[dim]Configuration saved to {config_path}[/dim]")
            
        except ImportError:
            console.print(f"[cyan]{key}[/cyan] changed from [yellow]{old_value}[/yellow] to [green]{value}[/green]")
            console.print("[red]PyYAML is required to persist configuration changes[/red]")
            console.print("[yellow]Install with: uv add pyyaml[/yellow]")
            console.print("[yellow]Change will be lost when command exits[/yellow]")
        
    except KeyError:
        console.print(f"[red]Configuration key not found: {key}[/red]")
        console.print("[yellow]Use 'thinkflow config show' to see available keys[/yellow]")
    except ValueError as e:
        console.print(f"[red]Invalid value: {e}[/red]")
    except Exception as e:
        console.print(f"[red]Error setting configuration: {e}[/red]")


@config_app.command("reset")
def config_reset(key: str = typer.Option(None, help="Configuration key to reset (None for all)")):
    """Reset configuration to defaults and save"""
    try:
        config_manager = get_config_manager()
        
        if key:
            config_manager.reset_to_defaults(key)
            
            # Auto-save the reset
            try:
                config_dir = Path.home() / ".config" / "thinkflow"
                config_dir.mkdir(parents=True, exist_ok=True)
                config_path = config_dir / "config.yaml"
                
                config_manager.save_config(config_path)
                console.print(f"[green]Reset {key} to default value[/green]")
                console.print(f"[dim]Configuration saved to {config_path}[/dim]")
                
            except ImportError:
                console.print(f"[green]Reset {key} to default value[/green]")
                console.print("[yellow]PyYAML required to persist - change will be lost when command exits[/yellow]")
        else:
            # Confirm full reset
            confirm = typer.confirm("Reset ALL configuration to defaults?")
            if confirm:
                config_manager.reset_to_defaults()
                
                # Auto-save the full reset
                try:
                    config_dir = Path.home() / ".config" / "thinkflow"
                    config_dir.mkdir(parents=True, exist_ok=True)
                    config_path = config_dir / "config.yaml"
                    
                    config_manager.save_config(config_path)
                    console.print("[green]All configuration reset to defaults[/green]")
                    console.print(f"[dim]Configuration saved to {config_path}[/dim]")
                    
                except ImportError:
                    console.print("[green]All configuration reset to defaults[/green]")
                    console.print("[yellow]PyYAML required to persist - changes will be lost when command exits[/yellow]")
            else:
                console.print("[yellow]Reset cancelled[/yellow]")
                
    except KeyError:
        console.print(f"[red]Configuration key not found: {key}[/red]")
    except Exception as e:
        console.print(f"[red]Error resetting configuration: {e}[/red]")


@config_app.command("edit")
def config_edit():
    """Open configuration file in editor"""
    try:
        config_manager = get_config_manager()
        
        if config_manager.config_file:
            config_path = config_manager.config_file
        else:
            # Create default config file
            config_dir = Path.home() / ".config" / "thinkflow"
            config_dir.mkdir(parents=True, exist_ok=True)
            config_path = config_dir / "config.yaml"
            
            # Save current config to file
            config_manager.save_config(config_path)
            console.print(f"[green]Created configuration file: {config_path}[/green]")
        
        # Open in editor
        editor = os.getenv("EDITOR", "nano")
        try:
            subprocess.run([editor, str(config_path)], check=True)
            console.print("[green]Configuration file saved[/green]")
        except subprocess.CalledProcessError:
            console.print(f"[red]Failed to open editor: {editor}[/red]")
            console.print(f"[yellow]Edit manually: {config_path}[/yellow]")
        except FileNotFoundError:
            console.print(f"[red]Editor not found: {editor}[/red]")
            console.print(f"[yellow]Set EDITOR environment variable or edit manually: {config_path}[/yellow]")
            
    except Exception as e:
        console.print(f"[red]Error opening configuration file: {e}[/red]")


@config_app.command("save")
def config_save(file_path: str = typer.Option(None, help="Path to save configuration file")):
    """Save current configuration to file"""
    try:
        config_manager = get_config_manager()
        
        if file_path:
            config_manager.save_config(file_path)
            console.print(f"[green]Configuration saved to: {file_path}[/green]")
        else:
            # Save to default location
            config_dir = Path.home() / ".config" / "thinkflow"
            config_dir.mkdir(parents=True, exist_ok=True)
            config_path = config_dir / "config.yaml"
            
            config_manager.save_config(config_path)
            console.print(f"[green]Configuration saved to: {config_path}[/green]")
            
    except ImportError:
        console.print("[red]PyYAML is required to save configuration files[/red]")
        console.print("[yellow]Install with: uv add pyyaml[/yellow]")
    except Exception as e:
        console.print(f"[red]Error saving configuration: {e}[/red]")


@config_app.command("validate")
def config_validate():
    """Validate configuration file"""
    try:
        config_manager = get_config_manager()
        config = config_manager.load()
        
        console.print("[green]✓ Configuration is valid[/green]")
        
        # Show some key settings
        console.print("\n[bold]Key Settings:[/bold]")
        console.print(f"  Database: {config.database.url}")
        console.print(f"  Voice Model (GPU): {config.voice.models.gpu_model}")
        console.print(f"  Voice Model (CPU): {config.voice.models.cpu_model}")
        console.print(f"  Audio Sample Rate: {config.audio.sample_rate}")
        console.print(f"  Live Silence Timeout: {config.live_capture.silence_timeout}")
        console.print(f"  Daemon Port: {config.daemon.port}")
        
    except Exception as e:
        console.print(f"[red]✗ Configuration validation failed: {e}[/red]")