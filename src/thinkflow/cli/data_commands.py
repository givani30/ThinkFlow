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


def _select_multiple_thoughts_with_fzf() -> list[str]:
    """Helper function to select multiple thoughts using fzf multi-select"""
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
            
            # Run fzf with multi-select enabled
            result = subprocess.run(
                ['fzf', '-m', '--height=40%', '--reverse', '--header=Select thoughts to delete (TAB to select multiple, ENTER to confirm)'],
                input='\n'.join(fzf_input),
                text=True,
                capture_output=True
            )
            
            if result.returncode != 0:
                console.print("[yellow]Selection cancelled[/yellow]")
                raise typer.Abort()
                
            # Extract thought IDs from selected lines
            selected_lines = result.stdout.strip().split('\n')
            thought_ids = [line.split('|')[0] for line in selected_lines if line.strip()]
            return thought_ids
        
    except FileNotFoundError:
        console.print("❌ Error: 'fzf' command not found. Please install fzf.")
        raise typer.Abort()
    except Exception as e:
        console.print(f"❌ Error: Failed to select thoughts. {e}")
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
    Delete thoughts using fzf selection with confirmation (supports multi-select)
    """
    try:
        # Select thoughts with fzf (multi-select)
        thought_ids = _select_multiple_thoughts_with_fzf()
        
        if not thought_ids:
            console.print("[yellow]No thoughts selected[/yellow]")
            return
        
        # Get thought data while session is active
        thoughts_data = []
        with get_db_session() as session:
            for thought_id in thought_ids:
                thought = thought_repo.get_thought_by_id(session, thought_id)
                if thought:
                    thoughts_data.append({
                        'id': thought_id,
                        'content': thought.content,
                        'timestamp': thought.timestamp.strftime('%Y-%m-%d %H:%M'),
                        'source': thought.source
                    })
                else:
                    console.print(f"❌ Warning: Thought with ID {thought_id} not found")
        
        if not thoughts_data:
            console.print("[yellow]No valid thoughts found to delete[/yellow]")
            return
        
        # Show thoughts to be deleted
        console.print(f"\n[bold red]You are about to delete {len(thoughts_data)} thought(s):[/bold red]")
        for i, thought_data in enumerate(thoughts_data, 1):
            console.print(f"\n[bold]{i}. Thought from {thought_data['timestamp']} ({thought_data['source']}):[/bold]")
            console.print(Panel(
                thought_data['content'],
                border_style="red"
            ))
        
        # Confirm deletion
        confirm_msg = f"Are you sure you want to delete these {len(thoughts_data)} thought(s)?"
        confirm = typer.confirm(confirm_msg, default=False)
        if not confirm:
            console.print("[yellow]Deletion cancelled[/yellow]")
            return
        
        # Delete from database
        with get_db_session() as session:
            deletion_results = thought_repo.delete_multiple_thoughts(session, [t['id'] for t in thoughts_data])
            
        # Report results
        successful_deletions = [tid for tid, success in deletion_results.items() if success]
        failed_deletions = [tid for tid, success in deletion_results.items() if not success]
        
        if successful_deletions:
            console.print(f"✅ Successfully deleted {len(successful_deletions)} thought(s)")
        
        if failed_deletions:
            console.print(f"❌ Failed to delete {len(failed_deletions)} thought(s): {', '.join(failed_deletions)}")
            
    except Exception as e:
        console.print(f"❌ Error: Failed to delete thoughts. {e}")
        raise typer.Abort()