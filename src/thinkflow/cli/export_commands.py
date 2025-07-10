"""
Export commands for ThinkFlow CLI.

This module contains commands for exporting thoughts to various formats,
particularly Obsidian vault integration.
"""

import os
from pathlib import Path
from typing import Optional
from datetime import datetime

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..config import get_config
from ..database import get_db_session
from ..storage.repository import ThoughtRepository
from ..export.obsidian import ObsidianExporter

console = Console()
thought_repo = ThoughtRepository()


def _find_obsidian_vault(config_path: Optional[str] = None) -> Optional[Path]:
    """Find Obsidian vault automatically or use configured path."""
    if config_path:
        vault_path = Path(config_path).expanduser()
        if vault_path.exists() and (vault_path / ".obsidian").exists():
            return vault_path
        else:
            console.print(f"[yellow]Warning: Configured vault path not found: {config_path}[/yellow]")
    
    # Common Obsidian vault locations
    common_locations = [
        Path.home() / "Documents" / "Obsidian" / "Notes",
        Path.home() / "Documents" / "Obsidian",
        Path.home() / "obsidian",
        Path.home() / "vault",
        Path.home() / "notes",
        Path.cwd() / "vault",
        Path.cwd() / "notes",
    ]
    
    for location in common_locations:
        if location.exists() and (location / ".obsidian").exists():
            return location
    
    return None


def _validate_and_prepare_vault(vault_path: Path, target_folder: str, auto_create: bool = True) -> Path:
    """Validate vault structure and prepare target directory."""
    # Check if it's a valid Obsidian vault
    if not (vault_path / ".obsidian").exists():
        raise typer.BadParameter(f"Directory is not an Obsidian vault (missing .obsidian folder): {vault_path}")
    
    # Prepare target directory
    target_dir = vault_path / target_folder
    
    if not target_dir.exists():
        if auto_create:
            console.print(f"[blue]Creating directory: {target_dir}[/blue]")
            target_dir.mkdir(parents=True, exist_ok=True)
        else:
            raise typer.BadParameter(f"Target directory does not exist: {target_dir}")
    
    if not target_dir.is_dir():
        raise typer.BadParameter(f"Target path is not a directory: {target_dir}")
    
    return target_dir


def export_obsidian(
    format: str = typer.Option("daily_batch", help="Export format: daily_batch, weekly_review, individual"),
    days: int = typer.Option(7, help="Number of days for daily_batch export"),
    date: Optional[str] = typer.Option(None, help="Specific date for individual export (YYYY-MM-DD)"),
    thought_id: Optional[str] = typer.Option(None, help="Specific thought ID for individual export"),
    vault_path: Optional[str] = typer.Option(None, help="Path to Obsidian vault (auto-detect if not specified)"),
    folder: Optional[str] = typer.Option(None, help="Target folder within vault (default from config)"),
    output_file: Optional[str] = typer.Option(None, help="Output to single file instead of vault"),
    overwrite: bool = typer.Option(False, help="Overwrite existing files"),
    include_full_thoughts: bool = typer.Option(False, help="Include all thoughts in weekly review (not just summaries)"),
    export_daily_files: bool = typer.Option(False, help="Also export individual daily files for each day in the week"),
):
    """
    Export thoughts to Obsidian vault in various formats.
    
    This command exports your ThinkFlow thoughts to your Obsidian vault
    in different formats suitable for different workflows.
    """
    
    # Load configuration
    config = get_config()
    export_config = config.export
    
    # Determine vault path
    vault_path_resolved = None
    if output_file:
        # Single file output mode
        output_path = Path(output_file).expanduser()
        console.print(f"[blue]Exporting to single file: {output_path}[/blue]")
    else:
        # Vault output mode
        vault_path_resolved = _find_obsidian_vault(vault_path or export_config.obsidian_vault_path)
        
        if not vault_path_resolved:
            console.print("[red]Error: Could not find Obsidian vault.[/red]")
            console.print("Searched locations:")
            console.print("  - ~/Documents/Obsidian/Notes")
            console.print("  - ~/Documents/Obsidian")
            console.print("  - ~/obsidian")
            console.print("  - ~/vault")
            console.print("  - ~/notes")
            console.print("  - ./vault")
            console.print("  - ./notes")
            console.print("\nSpecify vault path with --vault-path or configure in settings:")
            console.print("  thinkflow config set export.obsidian_vault_path /path/to/vault")
            raise typer.Abort()
        
        # Prepare target directory
        target_folder = folder or export_config.obsidian_folder
        target_dir = _validate_and_prepare_vault(
            vault_path_resolved, 
            target_folder, 
            export_config.auto_create_directories
        )
        
        console.print(f"[green]Using Obsidian vault: {vault_path_resolved}[/green]")
        console.print(f"[blue]Target folder: {target_folder}[/blue]")
    
    # Validate format and parameters
    if format == "individual" and not date and not thought_id:
        raise typer.BadParameter("Individual format requires either --date or --thought-id")
    
    if format not in ["daily_batch", "weekly_review", "individual"]:
        raise typer.BadParameter(f"Invalid format: {format}. Use: daily_batch, weekly_review, individual")
    
    # Export thoughts
    try:
        with get_db_session() as session:
            exporter = ObsidianExporter(thought_repo)
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True
            ) as progress:
                
                task = progress.add_task("Exporting thoughts...", total=None)
                
                if output_file:
                    # Single file export
                    if format == "individual":
                        content = exporter.export(session, format, date=date, thought_id=thought_id)
                    elif format == "daily_batch":
                        content = exporter.export(session, format, days=days)
                    else:  # weekly_review
                        content = exporter.export(session, format, include_full_thoughts=include_full_thoughts)
                    
                    # Write to file
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(output_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    
                    progress.update(task, description="✅ Export complete")
                    
                    console.print(Panel(
                        f"[green]✅ Successfully exported to:[/green]\n{output_path}",
                        title="Export Complete",
                        border_style="green"
                    ))
                    
                else:
                    # Vault export with file writing
                    if format == "individual":
                        content = exporter.export(session, format, date=date, thought_id=thought_id)
                        
                        if "No thoughts found" in content or "not found" in content:
                            progress.update(task, description="❌ No thoughts found")
                            console.print(f"[yellow]{content}[/yellow]")
                            return
                        
                        # For individual exports, create multiple files
                        if date:
                            try:
                                target_date = datetime.strptime(date, "%Y-%m-%d")
                                thoughts = thought_repo.get_thoughts_by_date(session, target_date)
                                
                                if not thoughts:
                                    console.print(f"[yellow]No thoughts found for {date}[/yellow]")
                                    return
                                
                                files_created = []
                                for thought in thoughts:
                                    filename = exporter._generate_individual_filename(thought)
                                    file_path = target_dir / filename
                                    
                                    if file_path.exists() and not overwrite:
                                        console.print(f"[yellow]Skipping existing file: {filename}[/yellow]")
                                        continue
                                    
                                    individual_content = exporter._generate_individual_markdown(thought)
                                    with open(file_path, 'w', encoding='utf-8') as f:
                                        f.write(individual_content)
                                    files_created.append(filename)
                                
                                progress.update(task, description="✅ Individual files created")
                                console.print(Panel(
                                    f"[green]✅ Created {len(files_created)} individual files in:[/green]\n{target_dir}\n\n" +
                                    "\n".join(f"• {file}" for file in files_created[:5]) +
                                    (f"\n... and {len(files_created) - 5} more" if len(files_created) > 5 else ""),
                                    title="Export Complete",
                                    border_style="green"
                                ))
                                
                            except ValueError:
                                console.print(f"[red]Invalid date format: {date}. Use YYYY-MM-DD[/red]")
                                return
                        
                        elif thought_id:
                            thought = thought_repo.get_thought_by_id(session, thought_id)
                            if not thought:
                                console.print(f"[yellow]Thought with ID {thought_id} not found[/yellow]")
                                return
                            
                            filename = exporter._generate_individual_filename(thought)
                            file_path = target_dir / filename
                            
                            if file_path.exists() and not overwrite:
                                console.print(f"[yellow]File already exists: {filename}[/yellow]")
                                console.print("Use --overwrite to replace existing file")
                                return
                            
                            individual_content = exporter._generate_individual_markdown(thought)
                            with open(file_path, 'w', encoding='utf-8') as f:
                                f.write(individual_content)
                            
                            progress.update(task, description="✅ Individual file created")
                            console.print(Panel(
                                f"[green]✅ Created individual file:[/green]\n{file_path}",
                                title="Export Complete",
                                border_style="green"
                            ))
                    
                    else:
                        # Daily batch or weekly review - single file
                        if format == "daily_batch":
                            content = exporter.export(session, format, days=days)
                            filename = f"{export_config.file_prefix}Daily-{datetime.now().strftime('%Y-%m-%d')}.md"
                        else:  # weekly_review
                            content = exporter.export(session, format, include_full_thoughts=include_full_thoughts)
                            week_num = datetime.now().isocalendar()[1]
                            filename = f"{export_config.file_prefix}Weekly-{datetime.now().year}-W{week_num:02d}.md"
                        
                        # Initialize for all formats
                        daily_files_created = []
                        
                        # If export_daily_files is enabled for weekly review, also create daily files
                        if format == "weekly_review" and export_daily_files:
                            progress.update(task, description="Creating daily files...")
                            
                            # Get thoughts and group by date
                            weekly_thoughts = thought_repo.get_thoughts_last_n_days(session, 7)
                            grouped_by_date = exporter._group_thoughts_by_date(weekly_thoughts)
                            
                            for date, day_thoughts in grouped_by_date.items():
                                daily_filename = f"{export_config.file_prefix}Daily-{date}.md"
                                daily_file_path = target_dir / daily_filename
                                
                                if daily_file_path.exists() and not overwrite:
                                    continue  # Skip existing files
                                
                                daily_content = exporter._generate_daily_markdown(date, day_thoughts)
                                with open(daily_file_path, 'w', encoding='utf-8') as f:
                                    f.write(daily_content)
                                daily_files_created.append(daily_filename)
                        
                        if "No thoughts found" in content:
                            progress.update(task, description="❌ No thoughts found")
                            console.print(f"[yellow]{content}[/yellow]")
                            return
                        
                        file_path = target_dir / filename
                        
                        if file_path.exists() and not overwrite:
                            console.print(f"[yellow]File already exists: {filename}[/yellow]")
                            console.print("Use --overwrite to replace existing file")
                            return
                        
                        with open(file_path, 'w', encoding='utf-8') as f:
                            f.write(content)
                        
                        progress.update(task, description="✅ Export complete")
                        
                        # Build success message
                        success_message = f"[green]✅ Successfully exported to:[/green]\n{file_path}"
                        
                        if format == "weekly_review" and export_daily_files and daily_files_created:
                            success_message += f"\n\n[blue]📅 Also created {len(daily_files_created)} daily files:[/blue]\n"
                            success_message += "\n".join(f"• {file}" for file in daily_files_created[:3])
                            if len(daily_files_created) > 3:
                                success_message += f"\n• ... and {len(daily_files_created) - 3} more"
                        
                        console.print(Panel(
                            success_message,
                            title="Export Complete",
                            border_style="green"
                        ))
    
    except Exception as e:
        console.print(f"[red]Error during export: {e}[/red]")
        raise typer.Abort()


# Create export app
export_app = typer.Typer()
export_app.command("obsidian")(export_obsidian)