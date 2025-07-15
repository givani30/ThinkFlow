"""
Daemon management commands for ThinkFlow CLI.

This module contains commands for managing the ThinkFlow daemon lifecycle.
"""

import os
import sys
import time
import signal
import subprocess
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

import typer
import httpx
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from ..config import get_config

console = Console()
app = typer.Typer()

# PID file location - use same directory as database
PID_FILE = Path(typer.get_app_dir("thinkflow")) / "thinkflow.daemon.pid"


def get_pid_file_pid() -> Optional[int]:
    """Get daemon PID from PID file if it exists"""
    if PID_FILE.exists():
        try:
            with open(PID_FILE, 'r') as f:
                return int(f.read().strip())
        except (ValueError, OSError):
            return None
    return None


def write_pid_file(pid: int):
    """Write daemon PID to PID file"""
    try:
        with open(PID_FILE, 'w') as f:
            f.write(str(pid))
    except OSError as e:
        console.print(f"[yellow]Warning: Could not write PID file: {e}[/yellow]")


def remove_pid_file():
    """Remove PID file if it exists"""
    try:
        if PID_FILE.exists():
            PID_FILE.unlink()
    except OSError as e:
        console.print(f"[yellow]Warning: Could not remove PID file: {e}[/yellow]")


def is_process_running(pid: int) -> bool:
    """Check if a process with given PID is running"""
    try:
        os.kill(pid, 0)  # Signal 0 doesn't kill but checks if process exists
        return True
    except (OSError, ProcessLookupError):
        return False


async def check_daemon_health(timeout: float = 5.0) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """Check if daemon is running and responsive via HTTP"""
    from ..config import get_config
    
    config = get_config()
    daemon_url = f"http://{config.daemon.host}:{config.daemon.port}"
    
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(f"{daemon_url}/health")
            if response.status_code == 200:
                return True, response.json()
            else:
                return False, None
    except (httpx.RequestError, httpx.TimeoutException):
        return False, None


async def stop_daemon_via_api() -> bool:
    """Stop daemon via shutdown API endpoint"""
    from ..config import get_config
    
    config = get_config()
    daemon_url = f"http://{config.daemon.host}:{config.daemon.port}"
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(f"{daemon_url}/shutdown")
            return response.status_code in [200, 202]
    except (httpx.RequestError, httpx.TimeoutException):
        return False


@app.command()
def start(
    background: bool = typer.Option(True, help="Run daemon in background"),
    force: bool = typer.Option(False, help="Force start even if daemon appears to be running")
):
    """Start the ThinkFlow JIT caching daemon"""
    
    # Check if daemon is already running
    if not force:
        pid = get_pid_file_pid()
        if pid and is_process_running(pid):
            is_healthy, _ = asyncio.run(check_daemon_health(timeout=2.0))
            if is_healthy:
                console.print("[yellow]Daemon is already running and healthy[/yellow]")
                console.print(f"[dim]PID: {pid}[/dim]")
                return
            else:
                console.print(f"[yellow]Daemon PID file exists ({pid}) but daemon is not responding[/yellow]")
                console.print("[dim]Removing stale PID file...[/dim]")
                remove_pid_file()
    
    from ..config import get_config
    config = get_config()
    daemon_url = f"http://{config.daemon.host}:{config.daemon.port}"
    
    if background:
        # Start daemon as background process
        console.print("[blue]Starting ThinkFlow daemon in background...[/blue]")
        console.print(f"[dim]Daemon will run on {daemon_url}[/dim]")
        
        try:
            # Get current working directory and Python executable
            cwd = Path.cwd()
            python_exe = sys.executable
            
            # Start daemon process
            process = subprocess.Popen(
                [python_exe, "-m", "thinkflow.daemon.main"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=cwd,
                start_new_session=True  # Detach from parent process
            )
            
            # Write PID file
            write_pid_file(process.pid)
            
            # Wait a moment and check if process started successfully
            time.sleep(1.0)
            if process.poll() is not None:
                console.print(f"[red]Daemon failed to start (exit code: {process.returncode})[/red]")
                remove_pid_file()
                raise typer.Abort()
            
            # Wait for daemon to become ready
            console.print("[dim]Waiting for daemon to become ready...[/dim]")
            max_wait = 10.0
            wait_interval = 0.5
            total_waited = 0.0
            
            while total_waited < max_wait:
                is_healthy, _ = asyncio.run(check_daemon_health(timeout=1.0))
                if is_healthy:
                    console.print(f"[green]✓ Daemon started successfully[/green]")
                    console.print(f"[dim]PID: {process.pid}[/dim]")
                    console.print(f"[dim]URL: {daemon_url}[/dim]")
                    return
                
                time.sleep(wait_interval)
                total_waited += wait_interval
            
            # If we get here, daemon didn't become ready in time
            console.print("[red]Daemon started but did not become ready within 10 seconds[/red]")
            console.print("[yellow]It may still be starting up. Check status with 'thinkflow daemon status'[/yellow]")
            
        except Exception as e:
            console.print(f"[red]Error starting daemon: {e}[/red]")
            remove_pid_file()
            raise typer.Abort()
    else:
        # Start daemon in foreground (original behavior)
        console.print("[blue]Starting ThinkFlow daemon in foreground...[/blue]")
        console.print(f"[dim]Daemon will run on {daemon_url}[/dim]")
        console.print("[dim]Press Ctrl+C to stop[/dim]")
        
        try:
            # Write PID file for current process
            write_pid_file(os.getpid())
            
            from ..daemon.main import main as daemon_main
            daemon_main()
        except KeyboardInterrupt:
            console.print("\n[yellow]Daemon stopped[/yellow]")
        except Exception as e:
            console.print(f"[red]Error starting daemon: {e}[/red]")
            raise typer.Abort()
        finally:
            remove_pid_file()


@app.command()
def stop(
    force: bool = typer.Option(False, help="Force stop using SIGKILL if graceful shutdown fails")
):
    """Stop the running ThinkFlow daemon"""
    
    pid = get_pid_file_pid()
    if not pid:
        console.print("[yellow]No daemon PID file found[/yellow]")
        return
    
    if not is_process_running(pid):
        console.print(f"[yellow]Daemon process (PID {pid}) is not running[/yellow]")
        console.print("[dim]Removing stale PID file...[/dim]")
        remove_pid_file()
        return
    
    console.print(f"[blue]Stopping daemon (PID {pid})...[/blue]")
    
    # Try graceful shutdown via API first
    try:
        is_healthy, _ = asyncio.run(check_daemon_health(timeout=2.0))
        if is_healthy:
            console.print("[dim]Attempting graceful shutdown via API...[/dim]")
            success = asyncio.run(stop_daemon_via_api())
            if success:
                # Wait for process to stop
                max_wait = 10.0
                wait_interval = 0.5
                total_waited = 0.0
                
                while total_waited < max_wait:
                    if not is_process_running(pid):
                        console.print("[green]✓ Daemon stopped gracefully[/green]")
                        remove_pid_file()
                        return
                    time.sleep(wait_interval)
                    total_waited += wait_interval
                
                console.print("[yellow]Graceful shutdown timeout, trying SIGTERM...[/yellow]")
    except Exception:
        console.print("[yellow]API shutdown failed, trying SIGTERM...[/yellow]")
    
    # Try SIGTERM
    try:
        os.kill(pid, signal.SIGTERM)
        
        # Wait for process to stop
        max_wait = 5.0
        wait_interval = 0.2
        total_waited = 0.0
        
        while total_waited < max_wait:
            if not is_process_running(pid):
                console.print("[green]✓ Daemon stopped[/green]")
                remove_pid_file()
                return
            time.sleep(wait_interval)
            total_waited += wait_interval
        
        if force:
            console.print("[yellow]SIGTERM timeout, using SIGKILL...[/yellow]")
            os.kill(pid, signal.SIGKILL)
            time.sleep(1.0)
            
            if not is_process_running(pid):
                console.print("[green]✓ Daemon force stopped[/green]")
                remove_pid_file()
                return
            else:
                console.print("[red]Failed to stop daemon even with SIGKILL[/red]")
                raise typer.Abort()
        else:
            console.print("[red]Daemon did not stop within timeout[/red]")
            console.print("[dim]Try again with --force to use SIGKILL[/dim]")
            raise typer.Abort()
            
    except ProcessLookupError:
        console.print("[yellow]Process already stopped[/yellow]")
        remove_pid_file()
    except PermissionError:
        console.print("[red]Permission denied stopping daemon[/red]")
        raise typer.Abort()
    except Exception as e:
        console.print(f"[red]Error stopping daemon: {e}[/red]")
        raise typer.Abort()


@app.command()
def restart(
    background: bool = typer.Option(True, help="Run daemon in background"),
    force: bool = typer.Option(False, help="Force restart even if daemon appears to be running")
):
    """Restart the ThinkFlow daemon"""
    
    console.print("[blue]Restarting ThinkFlow daemon...[/blue]")
    
    # Stop first
    pid = get_pid_file_pid()
    if pid and is_process_running(pid):
        console.print("[dim]Stopping current daemon...[/dim]")
        stop(force=force)
        time.sleep(1.0)  # Brief pause between stop and start
    
    # Start again
    console.print("[dim]Starting daemon...[/dim]")
    start(background=background, force=True)


@app.command()
def status():
    """Check the status of the ThinkFlow daemon"""
    
    from ..config import get_config
    config = get_config()
    daemon_url = f"http://{config.daemon.host}:{config.daemon.port}"
    
    # Check PID file
    pid = get_pid_file_pid()
    process_running = pid and is_process_running(pid) if pid else False
    
    # Check daemon health
    is_healthy, health_data = asyncio.run(check_daemon_health(timeout=3.0))
    
    # Create status table
    table = Table(title="ThinkFlow Daemon Status")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")
    
    # Basic status
    if is_healthy:
        table.add_row("Status", "[green]✓ Running and healthy[/green]")
    elif process_running:
        table.add_row("Status", "[yellow]⚠ Process running but not responding[/yellow]")
    else:
        table.add_row("Status", "[red]✗ Not running[/red]")
    
    table.add_row("URL", daemon_url)
    
    if pid:
        table.add_row("PID", str(pid))
        table.add_row("Process Running", "✓ Yes" if process_running else "✗ No")
    else:
        table.add_row("PID File", "Not found")
    
    # Health check details
    if health_data:
        table.add_row("HTTP Response", "✓ Responsive")
        table.add_row("Daemon Started", "✓ Yes" if health_data.get("daemon_started") else "✗ No")
        table.add_row("Model Loaded", "✓ Yes" if health_data.get("model_loaded") else "✗ No")
        
        if health_data.get("model_info"):
            model_info = health_data["model_info"]
            if isinstance(model_info, dict):
                table.add_row("Model Type", model_info.get("model_type", "Unknown"))
                table.add_row("Model Size", model_info.get("model_size", "Unknown"))
                table.add_row("Device", model_info.get("device", "Unknown"))
    else:
        table.add_row("HTTP Response", "✗ Not responding")
    
    console.print(table)
    
    # Additional status information
    if is_healthy:
        try:
            # Get detailed status
            async def get_detailed_status():
                async with httpx.AsyncClient(timeout=5.0) as client:
                    status_response = await client.get(f"{daemon_url}/status")
                    metrics_response = await client.get(f"{daemon_url}/metrics")
                    return status_response.json(), metrics_response.json()
            
            status_data, metrics_data = asyncio.run(get_detailed_status())
            
            # Status panel
            if status_data.get("uptime_seconds"):
                uptime = status_data["uptime_seconds"]
                hours = int(uptime // 3600)
                minutes = int((uptime % 3600) // 60)
                seconds = int(uptime % 60)
                uptime_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                
                status_text = f"Uptime: {uptime_str}\n"
                status_text += f"Total Requests: {metrics_data.get('requests_total', 0)}\n"
                status_text += f"Transcription Requests: {metrics_data.get('transcription_requests', 0)}\n"
                
                if metrics_data.get("average_processing_time"):
                    avg_time = metrics_data["average_processing_time"]
                    status_text += f"Average Processing Time: {avg_time:.2f}s"
                
                console.print(Panel(status_text, title="Performance Metrics", style="green"))
        
        except Exception:
            pass  # Don't fail if we can't get detailed metrics
    
    # Print suggestions based on status
    if not is_healthy and not process_running:
        console.print("\n[dim]💡 To start the daemon: thinkflow daemon start[/dim]")
    elif process_running and not is_healthy:
        console.print("\n[dim]💡 Daemon process exists but not responding. Try: thinkflow daemon restart[/dim]")


# Legacy command for backward compatibility
def daemon_command():
    """Legacy daemon command - redirects to start"""
    start(background=False, force=False)