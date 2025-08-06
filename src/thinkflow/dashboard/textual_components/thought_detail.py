"""
Thought detail component for the right panel of the dashboard.
"""

from textual.containers import Vertical, Container, Horizontal
from textual.widgets import Static, Label, Button
from textual.message import Message
from textual.binding import Binding
from rich.text import Text
from rich.panel import Panel
from rich.console import RenderableType
from typing import Optional

from ...storage.models import Thought
from ...services import ThoughtWithInteractions
from .thought_browser import ThoughtSelected


class ThoughtDetail(Vertical):
    """Right panel: detailed view of selected thought."""
    
    BINDINGS = [
        Binding("d", "delete_thought", "Delete", show=False),
        Binding("e", "edit_thought", "Edit", show=False), 
        Binding("t", "manage_tags", "Tags", show=False),
        Binding("x", "export_thought", "Export", show=False),
    ]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_thought: Optional[ThoughtWithInteractions] = None
        self.current_thought_content = ""
    
    def compose(self):
        """Compose the detail panel."""
        yield Static("Select a thought to view details", 
                    id="thought_content", 
                    classes="thought-content")
        yield Static("", id="thought_metadata", classes="thought-metadata")
        yield Static("", id="related_thoughts", classes="empty-state")
        yield Static("", id="ai_interactions", classes="empty-state")
        
        with Container(classes="action-buttons"):
            with Horizontal():
                yield Button("Edit", id="edit_btn", classes="action-button")
                yield Button("Delete", id="delete_btn", classes="action-button")
            with Horizontal():
                yield Button("Export", id="export_btn", classes="action-button")
                yield Button("Tags", id="tags_btn", classes="action-button")
    
    def on_thought_selected(self, message: ThoughtSelected) -> None:
        """Handle thought selection from browser."""
        self.current_thought = message.thought
        self.current_thought_content = message.thought.thought.content
        self.update_display()
    
    def update_thought(self, thought_id: str, thought_content: str):
        """Update the detail view with current thought (for external calls)."""
        self.current_thought_content = thought_content
        self.update_display()
    
    def update_display(self) -> None:
        """Update the detail view with current thought."""
        if not self.current_thought:
            return
            
        thought_with_interactions = self.current_thought
        thought = thought_with_interactions.thought  # Access nested thought
        
        # Update content display
        content_widget = self.query_one("#thought_content", Static)
        content_panel = Panel(
            thought.content,
            title="💭 Content",
            border_style="blue"
        )
        content_widget.update(content_panel)
        
        # Update metadata
        metadata_widget = self.query_one("#thought_metadata", Static)
        metadata_text = self._format_metadata(thought)
        metadata_widget.update(metadata_text)
        
        # Update related thoughts (Phase 1: show placeholder)
        related_widget = self.query_one("#related_thoughts", Static)
        related_panel = Panel(
            "🔗 Related thoughts (2):\n• [Yesterday] advisor feedback on ch2\n• [Monday] methodology approach",
            title="Related Thoughts",
            border_style="green"
        )
        related_widget.update(related_panel)
        
        # Update AI interactions (Phase 1: show placeholder)  
        ai_widget = self.query_one("#ai_interactions", Static)
        ai_panel = Panel(
            self._format_mock_ai_interactions(),
            title="🤖 AI History",
            border_style="yellow"
        )
        ai_widget.update(ai_panel)
    
    def _format_metadata(self, thought) -> RenderableType:
        """Format metadata display."""
        source_icon = "🎤" if thought.source == "voice" else "📝"
        timestamp = thought.timestamp.strftime("%Y-%m-%d %H:%M")
        char_count = len(thought.content)
        word_count = len(thought.content.split())
        
        metadata_text = (
            f"📊 Meta: {source_icon} {thought.source} • {timestamp}\n"
            f"⏱️  {char_count} chars • {word_count} words\n"
            f"🏷️  Tags: thesis, research, important\n"
            f"🔄 Updated: Just now"
        )
        
        return Panel(
            metadata_text,
            title="Metadata",
            border_style="cyan"
        )
    
    def _format_mock_ai_interactions(self) -> str:
        """Format mock AI interactions for Phase 1."""
        return (
            "🤖 [11:35] gemini • enhance\n"
            '    "Added structure and actionable steps for..."\n'
            "    [↕ Expand] [Copy] [Delete]\n\n"
            "🧠 [11:40] claude • critique\n"
            '    "Consider APA vs IEEE formatting standards..."\n'
            "    [↕ Expand] [Copy] [Delete]"
        )
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "edit_btn":
            self.action_edit_thought()
        elif event.button.id == "delete_btn":
            self.action_delete_thought()
        elif event.button.id == "export_btn":
            self.action_export_thought()
        elif event.button.id == "tags_btn":
            self.action_manage_tags()
    
    def action_delete_thought(self) -> None:
        """Delete the current thought."""
        if self.current_thought:
            # TODO: Implement delete with confirmation in Phase 2
            self.app.notify(f"Delete functionality coming in Phase 2", severity="warning")
        else:
            self.app.notify("No thought selected", severity="error")
    
    def action_edit_thought(self) -> None:
        """Edit the current thought."""
        if self.current_thought:
            # TODO: Implement edit functionality in Phase 2
            self.app.notify(f"Edit functionality coming in Phase 2", severity="warning")
        else:
            self.app.notify("No thought selected", severity="error")
    
    def action_export_thought(self) -> None:
        """Export the current thought."""
        if self.current_thought:
            # TODO: Implement export functionality in Phase 2
            self.app.notify(f"Export functionality coming in Phase 2", severity="warning")
        else:
            self.app.notify("No thought selected", severity="error")
    
    def action_manage_tags(self) -> None:
        """Manage tags for the current thought."""
        if self.current_thought:
            # TODO: Implement tag management in Phase 2
            self.app.notify(f"Tag management coming in Phase 2", severity="warning")
        else:
            self.app.notify("No thought selected", severity="error")