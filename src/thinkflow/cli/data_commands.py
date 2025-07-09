"""
Data management commands for ThinkFlow CLI.

This module contains commands for editing and deleting thoughts.
"""

import os
import subprocess
import tempfile

import typer
from rich.console import Console
from rich.panel import Panel

from ..database import get_db_session
from ..storage.repository import ThoughtRepository

console = Console()
thought_repo = ThoughtRepository()


def _select_thought_with_fzf() -> str:
    """Helper function to select a thought using fzf"""
    try:
        with get_db_session() as session:
            thoughts = thought_repo.get_all_thoughts(session)
            
            if not thoughts:
                console.print("[yellow]No thoughts found[/yellow]")
                raise typer.Abort()
            
            # Prepare fzf input with ID prefix for parsing
            fzf_input = []
            for thought in thoughts:
                timestamp = thought.timestamp.strftime("%Y-%m-%d %H:%M")
                content_preview = thought.content[:80] + "..." if len(thought.content) > 80 else thought.content
                fzf_input.append(f"{thought.id}|[{timestamp}] [{thought.source}] {content_preview}")
            
            # Run fzf while session is still active
            result = subprocess.run(
                ['fzf', '--height=40%', '--reverse', '--header=Select a thought'],
                input='\n'.join(fzf_input),
                text=True,
                capture_output=True
            )
            
            if result.returncode != 0:
                console.print("[yellow]Selection cancelled[/yellow]")
                raise typer.Abort()
                
            # Extract thought ID from selected line
            selected_line = result.stdout.strip()
            thought_id = selected_line.split('|')[0]
            return thought_id
        
    except FileNotFoundError:
        console.print("❌ Error: 'fzf' command not found. Please install fzf.")
        raise typer.Abort()


def edit_command():
    """
    Edit a thought using fzf selection and external editor
    """
    try:
        # Select thought with fzf
        thought_id = _select_thought_with_fzf()
        
        # Get thought content and store it while session is active
        with get_db_session() as session:
            thought = thought_repo.get_thought_by_id(session, thought_id)
            
            if not thought:
                console.print(f"❌ Error: Thought with ID {thought_id} not found")
                raise typer.Abort()
            
            # Extract content while session is active
            original_content = thought.content
        
        # Create temporary file with thought content
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.txt', delete=False) as tmp:
            tmp.write(original_content)
            tmp_path = tmp.name
        
        try:
            # Open in editor (respect $EDITOR environment variable)
            editor = os.getenv('EDITOR', 'nano')
            subprocess.run([editor, tmp_path], check=True)
            
            # Read back the content
            with open(tmp_path, 'r') as f:
                updated_content = f.read().strip()
            
            # Update in database if content changed
            if updated_content != original_content:
                with get_db_session() as session:
                    success = thought_repo.update_thought(session, thought_id, updated_content)
                    
                if success:
                    console.print(f"✅ Thought updated successfully")
                else:
                    console.print(f"❌ Error: Failed to update thought")
            else:
                console.print("[yellow]No changes made[/yellow]")
                
        finally:
            # Clean up temporary file
            os.unlink(tmp_path)
            
    except subprocess.CalledProcessError:
        editor = os.getenv('EDITOR', 'nano')
        console.print(f"❌ Error: Failed to open editor '{editor}'")
        raise typer.Abort()
    except Exception as e:
        console.print(f"❌ Error: Failed to edit thought. {e}")
        raise typer.Abort()


def delete_command():
    """
    Delete a thought using fzf selection with confirmation
    """
    try:
        # Select thought with fzf
        thought_id = _select_thought_with_fzf()
        
        # Get thought data while session is active
        with get_db_session() as session:
            thought = thought_repo.get_thought_by_id(session, thought_id)
            
            if not thought:
                console.print(f"❌ Error: Thought with ID {thought_id} not found")
                raise typer.Abort()
            
            # Extract data while session is active
            thought_content = thought.content
            thought_timestamp = thought.timestamp.strftime('%Y-%m-%d %H:%M')
            thought_source = thought.source
        
        # Show full thought content for confirmation
        console.print("\n[bold red]You are about to delete this thought:[/bold red]")
        console.print(Panel(
            thought_content,
            title=f"Thought from {thought_timestamp} ({thought_source})",
            border_style="red"
        ))
        
        # Confirm deletion
        confirm = typer.confirm("Are you sure you want to delete this thought?", default=False)
        if not confirm:
            console.print("[yellow]Deletion cancelled[/yellow]")
            return
        
        # Delete from database
        with get_db_session() as session:
            success = thought_repo.delete_thought(session, thought_id)
            
        if success:
            console.print("✅ Thought deleted successfully")
        else:
            console.print("❌ Error: Failed to delete thought")
            
    except Exception as e:
        console.print(f"❌ Error: Failed to delete thought. {e}")
        raise typer.Abort()