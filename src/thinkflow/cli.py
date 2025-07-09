from thinkflow.database import get_db_session, init_db
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from .storage.repository import ThoughtRepository
from .capture import TextCaptureProvider, VoiceCaptureProvider
from .config import get_config_manager, get_config
import subprocess
import tempfile
import os
from pathlib import Path

console = Console()
app = typer.Typer()

# Initialize repository instance
thought_repo = ThoughtRepository()

# Create config subcommand
config_app = typer.Typer(name="config", help="Configuration management commands")
app.add_typer(config_app, name="config")


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    init_db()
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())


@app.command()
def capture(content: str):
    """
    Capture a thought as text
    """
    try:
        from .utils import detect_magic_suffix, handle_ai_interaction
        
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


@app.command()
def voice(
    max_duration: float = typer.Option(None, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """
    Capture a thought from voice recording
    """
    try:
        # Get configuration defaults
        config = get_config()
        
        # Use config defaults if not provided
        if max_duration is None:
            max_duration = config.cli.max_duration
        if force_cpu is None:
            force_cpu = config.cli.force_cpu
        if language is None:
            language = config.cli.language
        
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        # Show model info
        model_info = voice_provider.get_model_info()
        console.print(f"[blue]Ready with {model_info['model']} on {model_info['device']}[/blue]")
        
        result = voice_provider.capture(
            max_duration=max_duration,
            language=language
        )
        
        if not result.success:
            console.print(f"[red]Error: {result.error}[/red]")
            return
        
        # Check for magic suffix in transcribed content
        from .utils import detect_magic_suffix, handle_ai_interaction
        has_magic_suffix, cleaned_content = detect_magic_suffix(result.thought.content)
        
        # Save to database using new pattern (with cleaned content if magic suffix found)
        with get_db_session() as session:
            saved_thought = thought_repo.add_thought(
                session,
                content=cleaned_content,  # Use cleaned content
                source=result.thought.source,
                device=result.thought.device
            )
            console.print(f"[green]✅ Voice thought captured: {saved_thought.content}[/green]")
            
            # If magic suffix was present, trigger AI interaction
            if has_magic_suffix:
                handle_ai_interaction(session, thought_repo, saved_thought, cleaned_content, "Voice")
        
        # Show performance info
        metadata = result.metadata
        console.print(f"[dim]Language: {metadata.get('detected_language')} "
                     f"({metadata.get('language_confidence', 0):.3f})[/dim]")
        console.print(f"[dim]Speed: {metadata.get('speed_ratio', 0):.2f}x real-time[/dim]")
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio[/yellow]")
    except Exception as e:
        console.print(f"[red]Voice capture failed: {e}[/red]")


@app.command() 
def voice_file(
    audio_path: str = typer.Argument(help="Path to audio file"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """
    Capture a thought from an audio file
    """
    try:
        # Get configuration defaults
        config = get_config()
        
        # Use config defaults if not provided
        if force_cpu is None:
            force_cpu = config.cli.force_cpu
        if language is None:
            language = config.cli.language
        
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        result = voice_provider.capture_from_file(
            audio_path=audio_path,
            language=language
        )
        
        if not result.success:
            console.print(f"[red]Error: {result.error}[/red]")
            return
        
        # Check for magic suffix in transcribed content
        from .utils import detect_magic_suffix, handle_ai_interaction
        has_magic_suffix, cleaned_content = detect_magic_suffix(result.thought.content)
        
        # Save to database using new pattern (with cleaned content if magic suffix found)
        with get_db_session() as session:
            saved_thought = thought_repo.add_thought(
                session,
                content=cleaned_content,  # Use cleaned content
                source=result.thought.source,
                device=result.thought.device
            )
            console.print(f"[green]✅ Audio file thought captured: {saved_thought.content}[/green]")
            
            # If magic suffix was present, trigger AI interaction
            if has_magic_suffix:
                handle_ai_interaction(session, thought_repo, saved_thought, cleaned_content, "Audio file")
        
        # Show performance info
        metadata = result.metadata
        console.print(f"[dim]Language: {metadata.get('detected_language')} "
                     f"({metadata.get('language_confidence', 0):.3f})[/dim]")
        console.print(f"[dim]Speed: {metadata.get('speed_ratio', 0):.2f}x real-time[/dim]")
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio[/yellow]")
    except Exception as e:
        console.print(f"[red]Audio file transcription failed: {e}[/red]")


@app.command()
def live(
    silence_timeout: float = typer.Option(None, help="Seconds of silence before auto-stop"),
    chunk_duration: float = typer.Option(None, help="Duration of chunks for live transcription"),
    max_duration: float = typer.Option(None, help="Maximum recording duration in seconds"),
    language: str = typer.Option(None, help="Language code (None for auto-detect)"),
    force_cpu: bool = typer.Option(None, help="Force CPU usage even if GPU available")
):
    """
    Live voice capture with real-time transcription and auto-stop
    
    Workflow:
    1. Start recording with live transcription feedback
    2. Auto-stop after silence timeout 
    3. Final high-accuracy transcription
    4. User confirmation before saving
    """
    try:
        # Get configuration defaults
        config = get_config()
        
        # Use config defaults if not provided
        if max_duration is None:
            max_duration = config.cli.max_duration
        if silence_timeout is None:
            silence_timeout = config.cli.silence_timeout
        if chunk_duration is None:
            chunk_duration = config.cli.chunk_duration
        if force_cpu is None:
            force_cpu = config.cli.force_cpu
        if language is None:
            language = config.cli.language
        
        voice_provider = VoiceCaptureProvider(force_cpu=force_cpu)
        
        # Show model info
        model_info = voice_provider.get_model_info()
        console.print(f"[blue]Ready with {model_info['model']} on {model_info['device']}[/blue]")
        
        result = voice_provider.capture_live(
            max_duration=max_duration,
            silence_timeout=silence_timeout,
            chunk_duration=chunk_duration,
            language=language
        )
        
        if not result.success:
            console.print(f"[red]Error: {result.error}[/red]")
            return
        
        # Check for magic suffix in transcribed content
        from .utils import detect_magic_suffix, handle_ai_interaction
        has_magic_suffix, cleaned_content = detect_magic_suffix(result.thought.content)
        
        # Save to database using new pattern (with cleaned content if magic suffix found)
        with get_db_session() as session:
            saved_thought = thought_repo.add_thought(
                session,
                content=cleaned_content,  # Use cleaned content
                source=result.thought.source,
                device=result.thought.device
            )
            console.print(f"[green]✅ Live thought captured: {saved_thought.content}[/green]")
            
            # If magic suffix was present, trigger AI interaction
            if has_magic_suffix:
                handle_ai_interaction(session, thought_repo, saved_thought, cleaned_content, "Live")
        
        # Show performance info
        metadata = result.metadata
        console.print(f"[dim]Language: {metadata.get('detected_language')} "
                     f"({metadata.get('language_confidence', 0):.3f})[/dim]")
        console.print(f"[dim]Total time: {metadata.get('total_recording_time', 0):.1f}s, "
                     f"Speed: {metadata.get('speed_ratio', 0):.2f}x real-time[/dim]")
        console.print(f"[dim]VAD: {metadata.get('vad_method')}[/dim]")
        
    except ImportError as e:
        console.print(f"[red]Missing dependencies: {e}[/red]")
        console.print("[yellow]Install with: uv add faster-whisper pyaudio numpy[/yellow]")
    except Exception as e:
        console.print(f"[red]Live voice capture failed: {e}[/red]")


@app.command()
def query(
    content: str = typer.Argument(None, help="Text to query AI with"),
    preset: str = typer.Option("default", help="AI preset to use"),
    id: str = typer.Option(None, help="Thought ID to query about"),
    provider: str = typer.Option("gemini", help="LLM provider to use"),
    interactive: bool = typer.Option(False, help="Use interactive fzf selection")
):
    """
    Query AI with text, existing thoughts, or interactive selection
    
    Examples:
      thinkflow query "What is machine learning?"
      thinkflow query --preset enhance --id abc123
      thinkflow query --interactive
    """
    try:
        from .ai import get_ai_response, get_preset_names
        
        # Interactive mode: fzf-based selection
        if interactive:
            # Select a thought using fzf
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
                
                # Call AI with selected thought and preset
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
        
        # Call AI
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
                        user_query=content,  # Additional query context if provided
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


@app.command()
def show(
    limit: int = typer.Option(10, help="Number of thoughts to display"),
    query: str = typer.Option(None, help="Search query to filter thoughts")
):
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


@app.command()
def today():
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


# Data management commands
@app.command()
def list():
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


@app.command()
def search(query: str):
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


def _select_thought_with_fzf() -> str:
    """Helper function to select a thought using fzf"""
    try:
        with get_db_session() as session:
            thoughts = thought_repo.get_all_thoughts(session)
            
            if not thoughts:
                console.print("[yellow]No thoughts found[/yellow]")
                raise typer.Abort()
            
            # Prepare fzf input with ID prefix for parsing
            # Keep session open while accessing thought properties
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


@app.command()
def edit():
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
        console.print(f"❌ Error: Failed to open editor '{editor}'")
        raise typer.Abort()
    except Exception as e:
        console.print(f"❌ Error: Failed to edit thought. {e}")
        raise typer.Abort()


@app.command()
def delete():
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


# Configuration management commands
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
        
    except Exception as e:
        console.print(f"[red]✗ Configuration validation failed: {e}[/red]")


@app.command()
def daemon():
    """
    Start the ThinkFlow JIT caching daemon
    """
    try:
        from .daemon.main import main as daemon_main
        console.print("[blue]Starting ThinkFlow JIT caching daemon...[/blue]")
        console.print("[dim]The daemon will run on http://127.0.0.1:8000[/dim]")
        console.print("[dim]Press Ctrl+C to stop[/dim]")
        daemon_main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Daemon stopped[/yellow]")
    except Exception as e:
        console.print(f"[red]Error starting daemon: {e}[/red]")
        raise typer.Abort()


if __name__ == "__main__":
    app()