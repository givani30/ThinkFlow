"""
Display commands for ThinkFlow CLI.

This module contains commands for displaying thoughts and search results.
"""

import typer
from rich.console import Console
from rich.panel import Panel

from ..database import get_db_session
from ..storage.repository import ThoughtRepository

console = Console()
thought_repo = ThoughtRepository()


def show_command(limit: int = 10, query: str = None):
    """
    Display thoughts with their AI interactions in a rich format
    """
    try:
        with get_db_session() as session:
            if query:
                thoughts_data = thought_repo.search_thoughts_with_interactions(session, query)
            else:
                thoughts_data = thought_repo.get_thoughts_with_interactions(session, limit)
            
            if not thoughts_data:
                if query:
                    console.print(f"[yellow]No thoughts found matching '{query}'[/yellow]")
                else:
                    console.print("[yellow]No thoughts found[/yellow]")
                return
            
            # Display thoughts with interactions
            for item in thoughts_data:
                thought = item['thought']
                interactions = item['interactions']
                
                # Create panel for each thought
                timestamp = thought.timestamp.strftime("%Y-%m-%d %H:%M")
                panel_title = f"[{timestamp}] [{thought.source}] {thought.id[:8]}..."
                
                # Build content with interactions
                content = f"[bold]{thought.content}[/bold]\n"
                
                if interactions:
                    content += "\n[dim]🤖 AI Interactions:[/dim]\n"
                    for interaction in interactions:
                        interaction_time = interaction.timestamp.strftime("%H:%M")
                        content += f"[cyan]• {interaction.prompt_template}[/cyan] ({interaction_time})\n"
                        # Truncate long responses
                        response_preview = interaction.response_text[:100] + "..." if len(interaction.response_text) > 100 else interaction.response_text
                        content += f"  {response_preview}\n"
                
                console.print(Panel(content, title=panel_title, border_style="blue"))
                console.print()  # Add spacing between thoughts
                
    except Exception as e:
        console.print(f"❌ Error: Failed to display thoughts. {e}")
        raise typer.Abort()


def today_command():
    """
    Display today's thoughts with their AI interactions
    """
    try:
        with get_db_session() as session:
            thoughts_data = thought_repo.get_today_thoughts_with_interactions(session)
            
            if not thoughts_data:
                console.print("[yellow]No thoughts captured today[/yellow]")
                return
            
            console.print(f"[bold green]Today's Thoughts ({len(thoughts_data)} total)[/bold green]\n")
            
            # Display thoughts with interactions
            for item in thoughts_data:
                thought = item['thought']
                interactions = item['interactions']
                
                # Create panel for each thought
                timestamp = thought.timestamp.strftime("%H:%M")
                panel_title = f"[{timestamp}] [{thought.source}] {thought.id[:8]}..."
                
                # Build content with interactions
                content = f"[bold]{thought.content}[/bold]\n"
                
                if interactions:
                    content += "\n[dim]🤖 AI Interactions:[/dim]\n"
                    for interaction in interactions:
                        interaction_time = interaction.timestamp.strftime("%H:%M")
                        content += f"[cyan]• {interaction.prompt_template}[/cyan] ({interaction_time})\n"
                        # Truncate long responses
                        response_preview = interaction.response_text[:100] + "..." if len(interaction.response_text) > 100 else interaction.response_text
                        content += f"  {response_preview}\n"
                
                console.print(Panel(content, title=panel_title, border_style="green"))
                console.print()  # Add spacing between thoughts
                
    except Exception as e:
        console.print(f"❌ Error: Failed to display today's thoughts. {e}")
        raise typer.Abort()


def list_command():
    """
    List all thoughts in fzf-compatible format
    """
    try:
        with get_db_session() as session:
            thoughts = thought_repo.get_all_thoughts(session)
            
            if not thoughts:
                console.print("[yellow]No thoughts found[/yellow]")
                return
                
            # Access all thought properties while session is active
            for thought in thoughts:
                # Format: [timestamp] [source] content_preview
                timestamp = thought.timestamp.strftime("%Y-%m-%d %H:%M")
                content_preview = thought.content[:80] + "..." if len(thought.content) > 80 else thought.content
                print(f"[{timestamp}] [{thought.source}] {content_preview}")
            
    except Exception as e:
        console.print(f"❌ Error: Failed to list thoughts. {e}")
        raise typer.Abort()


def search_command(query: str):
    """
    Search thoughts by content and display in fzf-compatible format
    """
    try:
        with get_db_session() as session:
            thoughts = thought_repo.search_thoughts(session, query)
            
            if not thoughts:
                console.print(f"[yellow]No thoughts found matching '{query}'[/yellow]")
                return
                
            # Access all thought properties while session is active
            for thought in thoughts:
                # Format: [timestamp] [source] content_preview
                timestamp = thought.timestamp.strftime("%Y-%m-%d %H:%M")
                content_preview = thought.content[:80] + "..." if len(thought.content) > 80 else thought.content
                print(f"[{timestamp}] [{thought.source}] {content_preview}")
            
    except Exception as e:
        console.print(f"❌ Error: Failed to search thoughts. {e}")
        raise typer.Abort()