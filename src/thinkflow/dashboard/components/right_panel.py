"""
Right panel component for the split-panel dashboard.

Contains thought details, metadata, AI history, AI actions, and general actions.
"""

from rich.panel import Panel
from rich.text import Text
from rich.layout import Layout
from rich import box
from typing import Optional

from ..state import DashboardState
from ...services import ThoughtWithInteractions


class RightPanelComponent:
    """Renders the right panel with detailed thought view and actions."""
    
    def render(self, state: DashboardState) -> Layout:
        """Render the complete right panel layout."""
        if not state.detailed_thought:
            return Layout(self._render_empty_state())
        
        layout = Layout()
        layout.split_column(
            Layout(name="content", size=8),
            Layout(name="metadata", size=5),
            Layout(name="related", size=4),
            Layout(name="ai_history", ratio=1),
            Layout(name="ai_actions", size=6),
            Layout(name="general_actions", size=3)
        )
        
        layout["content"].update(self._render_thought_content(state.detailed_thought))
        layout["metadata"].update(self._render_metadata(state.detailed_thought))
        layout["related"].update(self._render_related_thoughts())
        layout["ai_history"].update(self._render_ai_history(state.detailed_thought))
        layout["ai_actions"].update(self._render_ai_actions(state))
        layout["general_actions"].update(self._render_general_actions())
        
        return layout
    
    def _render_empty_state(self) -> Panel:
        """Render empty state when no thought is selected."""
        content = Text()
        content.append("Select a thought from the left panel\n", style="dim")
        content.append("to view details and AI interactions", style="dim")
        
        return Panel(
            content,
            title="📄 DETAIL PANEL",
            style="bright_blue",
            box=box.ROUNDED
        )
    
    def _render_thought_content(self, thought_data: ThoughtWithInteractions) -> Panel:
        """Render the main thought content section."""
        thought = thought_data.thought
        
        # Format content with proper wrapping
        content = Text()
        content.append(thought.content, style="bright_white")
        
        return Panel(
            content,
            title="📝 THOUGHT CONTENT",
            style="bright_blue",
            box=box.ROUNDED,
            padding=(1, 1)
        )
    
    def _render_metadata(self, thought_data: ThoughtWithInteractions) -> Panel:
        """Render metadata section with icons and formatting."""
        thought = thought_data.thought
        
        content = Text()
        
        # Source and timestamp
        source_icon = self._get_source_icon(thought.source)
        content.append("📊 Meta: ", style="bold")
        content.append(f"{source_icon} {thought.source}", style="cyan")
        content.append(f" • {thought.timestamp.strftime('%H:%M %p')}\n", style="dim")
        
        # Voice-specific metadata
        if thought.source == "voice":
            if thought.processing_time:
                content.append("⏱️  ", style="bold")
                content.append(f"{thought.processing_time:.1f} sec", style="dim")
            if thought.confidence:
                content.append(f" • conf: {thought.confidence:.2f}\n", style="dim")
            else:
                content.append("\n")
        
        # Tags (mock data for Phase 1)
        content.append("🏷️  Tags: ", style="bold")
        content.append("thesis, citations\n", style="cyan")
        
        # Context info
        content.append("📍 Context: ", style="bold")
        content.append("Chapter 2 review\n", style="dim")
        
        # Last updated
        content.append("🔄 Updated: ", style="bold")
        content.append("2 hours ago", style="green")
        
        return Panel(
            content,
            title=None,
            style="",
            box=box.MINIMAL,
            padding=(0, 1)
        )
    
    def _render_related_thoughts(self) -> Panel:
        """Render related thoughts section."""
        content = Text()
        content.append("🔗 Related thoughts (2):\n", style="bold")
        content.append("• [Yest] advisor feedback ch2\n", style="cyan")
        content.append("• [Mon] methodology approach", style="cyan")
        
        return Panel(
            content,
            title=None,
            style="",
            box=box.MINIMAL,
            padding=(0, 1)
        )
    
    def _render_ai_history(self, thought_data: ThoughtWithInteractions) -> Panel:
        """Render AI interaction history section."""
        content = Text()
        
        if not thought_data.interactions:
            content.append("No AI interactions yet\n", style="dim")
            content.append("Use AI actions below to enhance this thought", style="dim")
        else:
            content.append(f"AI HISTORY ({len(thought_data.interactions)})\n", style="bold")
            
            for i, interaction in enumerate(thought_data.interactions, 1):
                # AI interaction entry
                content.append(f"🤖 ", style="bold")
                content.append(f"[{interaction.timestamp.strftime('%H:%M')}] ", style="dim")
                content.append(f"{interaction.llm_model} • enhance\n", style="cyan")
                
                # Response preview
                preview = interaction.response_text[:50] + "..." if len(interaction.response_text) > 50 else interaction.response_text
                content.append(f"   \"{preview}\"\n", style="white")
                
                # Action buttons
                content.append("   ", style="dim")
                content.append("[↕ Expand] ", style="cyan")
                content.append("[Copy] ", style="green")
                content.append("[Delete]\n", style="red")
                
                if i < len(thought_data.interactions):
                    content.append("\n")
        
        return Panel(
            content,
            title="🤖 AI HISTORY",
            style="bright_blue",
            box=box.ROUNDED,
            padding=(1, 1)
        )
    
    def _render_ai_actions(self, state: DashboardState) -> Panel:
        """Render AI actions section with preset buttons and custom prompt."""
        content = Text()
        
        # Preset action buttons
        content.append("[e] Enhance  ", style="bold green")
        content.append("[c] Critique\n", style="bold yellow")
        content.append("[s] Summarize ", style="bold blue")
        content.append("[q] Custom\n\n", style="bold cyan")
        
        # Provider selection
        content.append("Provider: ", style="dim")
        content.append("[gemini ▼]\n", style="cyan")
        
        # Custom prompt area
        content.append("┌─ Custom Prompt ────────────┐\n", style="dim")
        if state.custom_prompt:
            content.append(f"│ {state.custom_prompt:<27} │\n", style="white")
        else:
            content.append(f"│ {'_'*27} │\n", style="dim")
        content.append("└─────────────────────────────┘\n", style="dim")
        
        # Action buttons
        content.append("[⚡ Quick Process] ", style="bold green")
        content.append("[🔧 Send]", style="bold cyan")
        
        return Panel(
            content,
            title="🚀 AI ACTIONS",
            style="bright_blue", 
            box=box.ROUNDED,
            padding=(1, 1)
        )
    
    def _render_general_actions(self) -> Panel:
        """Render general action buttons."""
        content = Text()
        
        # Primary actions
        content.append("[Edit] ", style="bold yellow")
        content.append("[Copy] ", style="bold green") 
        content.append("[Export] ", style="bold blue")
        content.append("[Del]\n", style="bold red")
        
        # Secondary actions  
        content.append("[Tag]  ", style="cyan")
        content.append("[Move] ", style="cyan")
        content.append("[Link]  ", style="cyan")
        content.append("[More]", style="cyan")
        
        return Panel(
            content,
            title="⚙️ ACTIONS",
            style="bright_blue",
            box=box.ROUNDED,
            padding=(0, 1)
        )
    
    def _get_source_icon(self, source: str) -> str:
        """Get emoji icon for thought source."""
        icons = {
            "voice": "🎤",
            "text": "📝",
            "ai": "🤖", 
            "code": "💻",
            "idea": "💡"
        }
        return icons.get(source, "📝")