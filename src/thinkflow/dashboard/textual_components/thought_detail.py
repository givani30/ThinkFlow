"""
Thought detail component for the right panel of the dashboard.
"""

from textual.containers import Vertical, Container, Horizontal
from textual.widgets import Static, Button
from textual.reactive import reactive
from rich.panel import Panel
from typing import Optional

from ...services import ThoughtWithInteractions
from .thought_browser import ThoughtSelected


class ThoughtDetail(Vertical):
    """Right panel: detailed view of selected thought."""
    
    BINDINGS = [
        ("d", "delete_thought", "Delete"),
        ("e", "edit_thought", "Edit"), 
        ("t", "manage_tags", "Tags"),
        ("x", "export_thought", "Export"),
    ]
    
    # Reactive state
    current_thought = reactive(None)
    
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
    
    def watch_current_thought(self, thought: Optional[ThoughtWithInteractions]) -> None:
        """React to thought changes."""
        if not thought:
            # Show empty state
            self.query_one("#thought_content", Static).update("Select a thought to view details")
            self.query_one("#thought_metadata", Static).update("")
            self.query_one("#related_thoughts", Static).update("")
            self.query_one("#ai_interactions", Static).update("")
            return
            
        # Update all sections
        self._update_content(thought)
        self._update_metadata(thought) 
        self._update_related_thoughts()
        self._update_ai_interactions()
    
    def _update_content(self, thought_with_interactions: ThoughtWithInteractions) -> None:
        """Update the main content display."""
        thought = thought_with_interactions.thought
        content_panel = Panel(
            thought.content,
            title="💭 Content",
            border_style="blue"
        )
        self.query_one("#thought_content", Static).update(content_panel)
    
    def _update_metadata(self, thought_with_interactions: ThoughtWithInteractions) -> None:
        """Update the metadata display."""
        thought = thought_with_interactions.thought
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
        
        metadata_panel = Panel(
            metadata_text,
            title="Metadata",
            border_style="cyan"
        )
        self.query_one("#thought_metadata", Static).update(metadata_panel)
    
    def _update_related_thoughts(self) -> None:
        """Update related thoughts display (placeholder for now)."""
        related_panel = Panel(
            "🔗 Related thoughts (2):\n• [Yesterday] advisor feedback on ch2\n• [Monday] methodology approach",
            title="Related Thoughts",
            border_style="green"
        )
        self.query_one("#related_thoughts", Static).update(related_panel)
    
    def _update_ai_interactions(self) -> None:
        """Update AI interactions display (placeholder for now)."""
        ai_content = (
            "🤖 [11:35] gemini • enhance\n"
            '    "Added structure and actionable steps for..."\n'
            "    [↕ Expand] [Copy] [Delete]\n\n"
            "🧠 [11:40] claude • critique\n"
            '    "Consider APA vs IEEE formatting standards..."\n'
            "    [↕ Expand] [Copy] [Delete]"
        )
        ai_panel = Panel(
            ai_content,
            title="🤖 AI History",
            border_style="yellow"
        )
        self.query_one("#ai_interactions", Static).update(ai_panel)
    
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
            self.app.notify("Delete functionality coming in Phase 2", severity="warning")
        else:
            self.app.notify("No thought selected", severity="error")
    
    def action_edit_thought(self) -> None:
        """Edit the current thought."""
        if self.current_thought:
            self.app.notify("Edit functionality coming in Phase 2", severity="warning")
        else:
            self.app.notify("No thought selected", severity="error")
    
    def action_export_thought(self) -> None:
        """Export the current thought."""
        if self.current_thought:
            self.app.notify("Export functionality coming in Phase 2", severity="warning")
        else:
            self.app.notify("No thought selected", severity="error")
    
    def action_manage_tags(self) -> None:
        """Manage tags for the current thought."""
        if self.current_thought:
            self.app.notify("Tag management coming in Phase 2", severity="warning")
        else:
            self.app.notify("No thought selected", severity="error")