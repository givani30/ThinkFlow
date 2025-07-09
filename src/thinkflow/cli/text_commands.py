"""
Text-based commands for ThinkFlow CLI.

This module contains text capture and AI query commands with daemon integration.
"""

import asyncio
import subprocess
from typing import Optional

import typer
from rich.console import Console

from ..database import get_db_session
from ..storage.repository import ThoughtRepository
from ..capture import TextCaptureProvider
from ..daemon_client import try_daemon_ai_enhance
from ..utils import detect_magic_suffix, handle_ai_interaction

console = Console()
thought_repo = ThoughtRepository()


def capture_command(content: str):
    """
    Capture a thought as text
    """
    try:
        # Check for magic suffix using consolidated logic
        has_magic_suffix, cleaned_content = detect_magic_suffix(content)
        
        text_provider = TextCaptureProvider()
        result = text_provider.capture(content=cleaned_content)
        
        if not result.success:
            console.print(f"[red]Error: {result.error}[/red]")
            return
        
        # Save to database using new pattern
        with get_db_session() as session:
            saved_thought = thought_repo.add_thought(
                session, 
                content=result.thought.content,
                source=result.thought.source,
                device=result.thought.device
            )
            console.print(f"✅ Thought captured: {saved_thought.content}")
            
            # If magic suffix was present, trigger AI interaction
            if has_magic_suffix:
                handle_ai_interaction(session, thought_repo, saved_thought, cleaned_content, "Text")
                    
    except Exception as e:
        console.print(f"❌ Error: Could not save thought. {e}")
        raise typer.Abort()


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


def query_command(
    content: Optional[str] = None,
    preset: str = "default",
    id: Optional[str] = None,
    provider: str = "gemini",
    interactive: bool = False
):
    """
    Query AI with text, existing thoughts, or interactive selection
    """
    try:
        from ..ai import get_ai_response, get_preset_names
        
        # Interactive mode: fzf-based selection
        if interactive:
            try:
                thought_id = _select_thought_with_fzf()
                
                # Get thought content
                with get_db_session() as session:
                    thought = thought_repo.get_thought_by_id(session, thought_id)
                    if not thought:
                        console.print(f"❌ Error: Thought with ID {thought_id} not found")
                        raise typer.Abort()
                    
                    thought_content = thought.content
                
                # Select preset using fzf
                preset_names = get_preset_names()
                result = subprocess.run(
                    ['fzf', '--height=40%', '--reverse', '--header=Select AI preset'],
                    input='\n'.join(preset_names),
                    text=True,
                    capture_output=True
                )
                
                if result.returncode != 0:
                    console.print("[yellow]Preset selection cancelled[/yellow]")
                    return
                
                selected_preset = result.stdout.strip()
                
                # Try daemon AI enhancement first
                daemon_success, daemon_result = asyncio.run(
                    try_daemon_ai_enhance(thought_content, selected_preset, provider)
                )
                
                if daemon_success:
                    console.print("[dim]✓ AI processed using daemon[/dim]")
                    ai_response = daemon_result['enhanced_text']
                else:
                    console.print("[dim]⚠ Daemon unavailable, using direct AI processing[/dim]")
                    ai_response = get_ai_response(thought_content, provider, selected_preset)
                
                if ai_response:
                    # Save AI interaction to database
                    with get_db_session() as session:
                        thought_repo.add_ai_interaction(
                            session,
                            thought_id=thought_id,
                            prompt_template=selected_preset,
                            response_text=ai_response,
                            llm_model=provider,
                            user_query=None,
                            llm_metadata=None
                        )
                    
                    console.print(f"[bold green]AI Response ({selected_preset}):[/bold green]")
                    console.print(ai_response)
                    console.print("[dim]Response saved to database[/dim]")
                else:
                    console.print("[red]AI query failed[/red]")
                    
            except FileNotFoundError:
                console.print("❌ Error: 'fzf' command not found. Please install fzf.")
                raise typer.Abort()
            return
        
        # Query existing thought by ID
        if id:
            with get_db_session() as session:
                thought = thought_repo.get_thought_by_id(session, id)
                if not thought:
                    console.print(f"❌ Error: Thought with ID {id} not found")
                    raise typer.Abort()
                
                query_content = thought.content
                
                # If content is provided, use it as additional context
                if content:
                    query_content = f"Original thought: {thought.content}\n\nQuery: {content}"
        
        # Direct text query
        elif content:
            query_content = content
        
        else:
            console.print("❌ Error: Must provide either content, --id, or --interactive")
            raise typer.Abort()
        
        # Try daemon AI enhancement first
        daemon_success, daemon_result = asyncio.run(
            try_daemon_ai_enhance(query_content, preset, provider)
        )
        
        if daemon_success:
            console.print("[dim]✓ AI processed using daemon[/dim]")
            ai_response = daemon_result['enhanced_text']
        else:
            console.print("[dim]⚠ Daemon unavailable, using direct AI processing[/dim]")
            ai_response = get_ai_response(query_content, provider, preset)
        
        if ai_response:
            # If querying existing thought, save the interaction
            if id:
                with get_db_session() as session:
                    thought_repo.add_ai_interaction(
                        session,
                        thought_id=id,
                        prompt_template=preset,
                        response_text=ai_response,
                        llm_model=provider,
                        user_query=content,
                        llm_metadata=None
                    )
                console.print(f"[bold green]AI Response ({preset}):[/bold green]")
                console.print(ai_response)
                console.print("[dim]Response saved to database[/dim]")
            else:
                # Ephemeral query - just output to stdout
                console.print(ai_response)
        else:
            console.print("[red]AI query failed[/red]")
            
    except ImportError:
        console.print("[red]AI module not available[/red]")
        console.print("[yellow]Install dependencies or check AI configuration[/yellow]")
    except Exception as e:
        console.print(f"[red]Query failed: {e}[/red]")
        raise typer.Abort()