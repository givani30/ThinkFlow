# ThinkFlow Dashboard: Textual Migration Plan

## 🎯 Migration Overview

**Goal**: Migrate from Rich-based manual dashboard to Textual reactive dashboard  
**Time Estimate**: 4-6 hours total  
**Strategy**: Incremental migration preserving existing data models and services  
**Result**: ~70% less code, better performance, built-in reactivity

---

## 📋 Pre-Migration Setup (15 minutes)

### 1. Install Textual
```bash
# Add to pyproject.toml dependencies
uv add textual

# Or temporarily test
uv add --dev textual
```

### 2. Create Migration Branch
```bash
git checkout -b feature/textual-dashboard
git add . && git commit -m "Pre-textual migration checkpoint"
```

### 3. Backup Current Implementation
```bash
# Keep current implementation as reference
cp -r src/thinkflow/dashboard src/thinkflow/dashboard_rich_backup
```

---

## 🏗️ Phase 1: Core App Structure (1-2 hours)

### Step 1.1: Create New App Base (30 min)

**File**: `src/thinkflow/dashboard/textual_app.py`
```python
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Header, Footer, Static
from textual.binding import Binding

from .textual_components import (
    ThoughtBrowser, 
    ThoughtDetail, 
    FilterPanel,
    ThinkFlowHeader,
    ThinkFlowFooter
)
from ..services import get_thought_service_cached
from .state import DashboardState


class ThinkFlowApp(App):
    """Textual-based ThinkFlow dashboard application."""
    
    CSS_PATH = "thinkflow.tcss"  # We'll create this
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("tab", "focus_next", "Switch Panel"),  
        Binding("shift+tab", "focus_previous", "Switch Panel"),
        Binding("r", "refresh", "Refresh"),
        Binding("question_mark", "help", "Help"),
    ]
    
    def __init__(self):
        super().__init__()
        self.state = DashboardState()  # Keep existing state
        self._thought_service = None
    
    @property 
    def thought_service(self):
        if self._thought_service is None:
            self._thought_service = get_thought_service_cached()
        return self._thought_service
    
    def compose(self) -> ComposeResult:
        """Create the dashboard layout."""
        yield ThinkFlowHeader(id="header")
        
        with Horizontal(id="main"):
            yield ThoughtBrowser(id="thought_browser")
            yield ThoughtDetail(id="thought_detail") 
            
        yield ThinkFlowFooter(id="footer")
    
    def on_mount(self) -> None:
        """Initialize the dashboard."""
        self.load_thoughts()
    
    def load_thoughts(self) -> None:
        """Load thoughts from service (keep existing logic)."""
        # Use your existing service layer - no changes needed
        try:
            dashboard_data = self.thought_service.get_dashboard_data()
            browser = self.query_one("#thought_browser", ThoughtBrowser)
            browser.update_thoughts(dashboard_data)
        except Exception as e:
            self.notify(f"Error loading thoughts: {e}", severity="error")
    
    def action_refresh(self) -> None:
        """Refresh dashboard data."""
        self.load_thoughts()
        self.notify("Dashboard refreshed")
    
    def action_help(self) -> None:
        """Show help dialog."""
        # TODO: Implement help modal in Phase 3
        self.notify("Help: q=quit, tab=switch, r=refresh")
```

### Step 1.2: Create CSS Styling (15 min)

**File**: `src/thinkflow/dashboard/thinkflow.tcss`
```css
/* ThinkFlow Dashboard Styles */

#main {
    height: 1fr;
}

#thought_browser {
    width: 60%;
    border: solid $primary;
}

#thought_detail {
    width: 40%; 
    border: solid $secondary;
}

#header {
    height: 3;
    background: $boost;
}

#footer {
    height: 3;
    background: $boost;
}

.thought-item {
    height: 3;
    padding: 0 1;
}

.thought-item:hover {
    background: $hover;
}

.thought-item.-selected {
    background: $accent;
    color: $text;
}

.time-section {
    margin: 1 0;
    border-top: solid $muted;
}

.filter-active {
    background: $success;
    color: $text;
}

.ai-interaction {
    margin: 1 0;
    padding: 1;
    border: solid $muted;
}
```

### Step 1.3: Update CLI Integration (15 min)

**File**: `src/thinkflow/cli/main.py` (modify existing)
```python
# Replace existing dashboard_command function
def dashboard_command():
    """Launch the Textual-based split-panel dashboard."""
    try:
        from ..dashboard.textual_app import ThinkFlowApp
        app = ThinkFlowApp()
        app.run()
    except Exception as e:
        console.print(f"[red]Dashboard error: {e}[/red]")
        console.print("[dim]Try: uv run thinkflow dash[/dim]")
```

---

## 🧩 Phase 2: Component Migration (2-3 hours)

### Step 2.1: Thought Browser Component (60 min)

**File**: `src/thinkflow/dashboard/textual_components/thought_browser.py`
```python
from textual.containers import Vertical, Container
from textual.widgets import ListView, ListItem, Static, Label
from textual.message import Message
from textual.binding import Binding
from textual.reactive import reactive
from rich.text import Text

from ...storage.models import Thought


class ThoughtSelected(Message):
    """Message sent when a thought is selected."""
    def __init__(self, thought: Thought) -> None:
        self.thought = thought
        super().__init__()


class ThoughtItem(ListItem):
    """A single thought item in the browser."""
    
    def __init__(self, thought: Thought):
        self.thought = thought
        super().__init__()
    
    def compose(self) -> ComposeResult:
        # Convert your existing thought preview logic
        time_str = self.thought.created_at.strftime("%H:%M")
        icon = "🎤" if self.thought.source == "voice" else "📝"
        content_preview = self.thought.content[:40] + "..." if len(self.thought.content) > 40 else self.thought.content
        
        yield Label(f"[{time_str}] {icon} {content_preview}")


class TimeSection(Container):
    """A collapsible time section (Today, Yesterday, etc.)."""
    
    def __init__(self, title: str, thoughts: list[Thought]):
        self.section_title = title
        self.thoughts = thoughts
        self.expanded = reactive(True)
        super().__init__()
    
    def compose(self) -> ComposeResult:
        yield Static(f"━━ {self.section_title} ({len(self.thoughts)}) ━━", classes="time-section")
        
        if self.expanded:
            for thought in self.thoughts:
                yield ThoughtItem(thought)
    
    def watch_expanded(self, expanded: bool) -> None:
        """React to expansion state changes."""
        self.refresh(recompose=True)


class ThoughtBrowser(ListView):
    """Left panel: browsable list of thoughts organized by time."""
    
    BINDINGS = [
        Binding("j,down", "cursor_down", "Next"),
        Binding("k,up", "cursor_up", "Previous"), 
        Binding("1", "section_today", "Today"),
        Binding("2", "section_yesterday", "Yesterday"),
        Binding("3", "section_week", "This Week"),
        Binding("4", "section_older", "Older"),
        Binding("f", "toggle_filter", "Filter"),
        Binding("space", "toggle_expand", "Expand All"),
        Binding("enter", "select_thought", "Select"),
    ]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dashboard_data = None
        self.filter_mode = reactive(False)
        self.current_filter = reactive("all")
    
    def update_thoughts(self, dashboard_data):
        """Update with new dashboard data."""
        self.dashboard_data = dashboard_data
        self.refresh_display()
    
    def refresh_display(self):
        """Refresh the thought display based on current filter."""
        if not self.dashboard_data:
            return
            
        self.clear()
        
        # Use your existing time-based grouping logic
        sections = [
            ("Today", self.dashboard_data.today),
            ("Yesterday", self.dashboard_data.yesterday), 
            ("This Week", self.dashboard_data.this_week),
            ("Older", self.dashboard_data.older)
        ]
        
        for title, thoughts in sections:
            if thoughts:  # Only show non-empty sections
                section = TimeSection(title, thoughts)
                self.mount(section)
    
    def action_select_thought(self) -> None:
        """Select the current thought and notify other components."""
        if self.highlighted_child and hasattr(self.highlighted_child, 'thought'):
            thought = self.highlighted_child.thought
            self.post_message(ThoughtSelected(thought))
    
    def action_toggle_filter(self) -> None:
        """Toggle filter mode."""
        self.filter_mode = not self.filter_mode
        # TODO: Show filter panel overlay
    
    def action_toggle_expand(self) -> None:
        """Toggle expand all sections."""
        # TODO: Implement section expansion toggle
        pass
```

### Step 2.2: Thought Detail Component (45 min)

**File**: `src/thinkflow/dashboard/textual_components/thought_detail.py`
```python
from textual.containers import Vertical, Container
from textual.widgets import Static, Label, Button
from textual.message import Message
from rich.text import Text
from rich.panel import Panel

from ...storage.models import Thought
from .thought_browser import ThoughtSelected


class ThoughtDetail(Vertical):
    """Right panel: detailed view of selected thought."""
    
    BINDINGS = [
        ("d", "delete_thought", "Delete"),
        ("e", "edit_thought", "Edit"), 
        ("t", "manage_tags", "Tags"),
        ("x", "export_thought", "Export"),
    ]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_thought = None
    
    def compose(self) -> ComposeResult:
        yield Static("Select a thought to view details", id="thought_content")
        yield Static("", id="thought_metadata")
        yield Static("", id="related_thoughts")  
        yield Static("", id="ai_interactions")
        yield Container(
            Button("Edit", id="edit_btn"),
            Button("Delete", id="delete_btn"), 
            Button("Export", id="export_btn"),
            Button("Tags", id="tags_btn"),
            id="action_buttons"
        )
    
    def on_thought_selected(self, message: ThoughtSelected) -> None:
        """Handle thought selection from browser."""
        self.current_thought = message.thought
        self.update_display()
    
    def update_display(self) -> None:
        """Update the detail view with current thought."""
        if not self.current_thought:
            return
            
        thought = self.current_thought
        
        # Update content display (reuse your existing logic)
        content_widget = self.query_one("#thought_content", Static)
        content_widget.update(Panel(thought.content, title="Content"))
        
        # Update metadata (reuse your existing metadata formatting)
        metadata_widget = self.query_one("#thought_metadata", Static)
        metadata_text = self._format_metadata(thought)
        metadata_widget.update(metadata_text)
        
        # TODO: Update related thoughts and AI interactions
    
    def _format_metadata(self, thought: Thought) -> str:
        """Format metadata display (reuse existing logic)."""
        source_icon = "🎤" if thought.source == "voice" else "📝"
        timestamp = thought.created_at.strftime("%Y-%m-%d %H:%M")
        return f"{source_icon} {timestamp} • {len(thought.content)} chars"
    
    def action_delete_thought(self) -> None:
        """Delete the current thought."""
        # TODO: Implement delete with confirmation
        self.notify("Delete functionality coming in Phase 3")
    
    def action_edit_thought(self) -> None:
        """Edit the current thought."""
        # TODO: Implement edit functionality  
        self.notify("Edit functionality coming in Phase 3")
```

### Step 2.3: Header and Footer Components (30 min)

**File**: `src/thinkflow/dashboard/textual_components/header_footer.py`
```python
from textual.widgets import Header, Footer, Static
from textual.containers import Horizontal
from rich.text import Text


class ThinkFlowHeader(Static):
    """Custom header with app info and status."""
    
    def compose(self) -> ComposeResult:
        yield Horizontal(
            Static("📝 ThinkFlow", classes="app-title"),
            Static("🟢 Local", classes="status-indicator"),
            Static("Search: _______", classes="search-box"),
            Static("Filter: All", classes="filter-indicator")
        )
    
    def update_status(self, thought_count: int, filter_name: str = "All"):
        """Update header status information."""
        title = self.query_one(".app-title", Static)
        title.update(f"📝 ThinkFlow ({thought_count})")
        
        filter_indicator = self.query_one(".filter-indicator", Static) 
        filter_indicator.update(f"Filter: {filter_name}")


class ThinkFlowFooter(Static):
    """Custom footer with context-aware shortcuts."""
    
    def compose(self) -> ComposeResult:
        yield Static(self._get_shortcuts_text())
    
    def _get_shortcuts_text(self) -> str:
        """Generate shortcuts text based on context."""
        return "j/k:navigate • Tab:switch • f:filter • Space:expand • q:quit"
    
    def update_context(self, panel: str, mode: str = "browse"):
        """Update footer based on current context."""
        if panel == "left":
            if mode == "filter":
                shortcuts = "1-6:select filter • f/Esc:exit • q:quit"
            else:
                shortcuts = "j/k:navigate • Enter:select • f:filter • Space:expand"
        else:  # right panel
            shortcuts = "e:edit • d:delete • t:tags • x:export • Tab:switch"
            
        self.update(shortcuts)
```

---

## ⚡ Phase 3: Enhanced Features (1-2 hours)

### Step 3.1: Reactive State Management (30 min)

**File**: `src/thinkflow/dashboard/textual_components/__init__.py`
```python
# Component exports
from .thought_browser import ThoughtBrowser, ThoughtSelected
from .thought_detail import ThoughtDetail  
from .header_footer import ThinkFlowHeader, ThinkFlowFooter
from .filter_panel import FilterPanel  # Create in next step

__all__ = [
    "ThoughtBrowser", "ThoughtDetail", "ThinkFlowHeader", "ThinkFlowFooter",
    "FilterPanel", "ThoughtSelected"
]
```

### Step 3.2: Filter Panel Modal (30 min)

**File**: `src/thinkflow/dashboard/textual_components/filter_panel.py`
```python
from textual.containers import Vertical
from textual.widgets import OptionList, Static
from textual.screen import ModalScreen
from textual.binding import Binding


class FilterModal(ModalScreen):
    """Modal filter selection screen."""
    
    BINDINGS = [
        Binding("escape,f", "close_modal", "Close"),
        Binding("1", "select_filter('all')", "All"),
        Binding("2", "select_filter('unprocessed')", "Unprocessed"),
        Binding("3", "select_filter('ai-ready')", "AI Ready"),
        Binding("4", "select_filter('ai-enhanced')", "AI Enhanced"), 
        Binding("5", "select_filter('exported')", "Exported"),
        Binding("6", "select_filter('urgent')", "Urgent"),
    ]
    
    def compose(self) -> ComposeResult:
        with Vertical(id="filter_dialog"):
            yield Static("FILTER MODE", classes="filter-title")
            yield OptionList(
                ("All thoughts", "all"),
                ("Unprocessed", "unprocessed"), 
                ("AI ready", "ai-ready"),
                ("AI enhanced", "ai-enhanced"),
                ("Exported", "exported"),
                ("Urgent", "urgent"),
                id="filter_options"
            )
    
    def action_select_filter(self, filter_name: str) -> None:
        """Select a filter and close modal."""
        self.dismiss(filter_name)
    
    def action_close_modal(self) -> None:
        """Close without selecting."""
        self.dismiss(None)
```

### Step 3.3: Message System Integration (30 min)

Update `textual_app.py` to handle messages:

```python
# Add to ThinkFlowApp class

def on_thought_selected(self, message: ThoughtSelected) -> None:
    """Handle thought selection across the app."""
    # Update state
    self.state.selected_thought_id = message.thought.id
    
    # Update header with thought count if needed
    header = self.query_one("#header", ThinkFlowHeader)
    # header.update_selection_info(message.thought)

async def action_toggle_filter(self) -> None:
    """Show filter modal."""
    def handle_filter_result(filter_name: str | None):
        if filter_name:
            browser = self.query_one("#thought_browser", ThoughtBrowser)
            browser.set_filter(filter_name)
            self.notify(f"Filter: {filter_name}")
    
    self.push_screen(FilterModal(), handle_filter_result)
```

---

## 🔄 Phase 4: Integration & Testing (30-60 min)

### Step 4.1: Service Layer Integration (15 min)

Ensure all existing services work unchanged:

```python
# In textual_app.py - verify service integration
def load_thoughts(self) -> None:
    """Load thoughts using existing service layer."""
    try:
        # This should work unchanged from your current code
        dashboard_data = self.thought_service.get_dashboard_data()
        browser = self.query_one("#thought_browser", ThoughtBrowser)
        browser.update_thoughts(dashboard_data)
    except Exception as e:
        self.notify(f"Service error: {e}", severity="error")
```

### Step 4.2: Clean Up Old Code (15 min)

```bash
# Remove old Rich-based files (keep as backup)
mv src/thinkflow/dashboard/app.py src/thinkflow/dashboard_rich_backup/
mv src/thinkflow/dashboard/navigation.py src/thinkflow/dashboard_rich_backup/
mv src/thinkflow/dashboard/components src/thinkflow/dashboard_rich_backup/

# Update __init__.py
cat > src/thinkflow/dashboard/__init__.py << EOF
"""Textual-based dashboard for ThinkFlow."""

from .textual_app import ThinkFlowApp

__all__ = ["ThinkFlowApp"]
EOF
```

### Step 4.3: Test Migration (30 min)

```bash
# Test the new dashboard
uv run thinkflow dash

# Verify all functionality:
# ✅ Dashboard launches without errors
# ✅ Thoughts display in left panel  
# ✅ Keyboard navigation works (j/k, Tab)
# ✅ Thought selection updates right panel
# ✅ Basic filters work
# ✅ Quit works properly (q)
```

---

## 📊 Migration Benefits Summary

**Code Reduction:**
- ❌ `navigation.py` (200+ lines) → ✅ Built-in Textual bindings
- ❌ Manual state coordination → ✅ Reactive system
- ❌ termios/tty complexity → ✅ Built-in key handling  
- ❌ Manual layout calculations → ✅ CSS-based styling

**New Capabilities:**
- ✅ **Modal dialogs** for filters/help (built-in)
- ✅ **Smooth animations** and transitions
- ✅ **Better focus management** and accessibility  
- ✅ **CSS-based theming** for easy customization
- ✅ **Built-in scrolling** and overflow handling
- ✅ **Message system** for clean component communication

**Preserved Assets:**
- ✅ All existing **service layer** code unchanged
- ✅ **Data models** and database integration intact
- ✅ **Configuration system** unchanged
- ✅ **CLI integration** preserved

---

## 🚀 Post-Migration Next Steps

After successful migration:

1. **Phase 2 Features** (now easier to implement):
   - Real AI integration in right panel
   - Live search with highlighting
   - Edit modal with external editor
   - Export functionality

2. **Enhanced UX**:
   - Themes and dark mode
   - Smooth transitions
   - Better error handling
   - Help system

3. **Performance**:
   - Virtual scrolling for large thought collections
   - Async loading indicators
   - Background refresh

**Estimated Total Time: 4-6 hours for complete migration**

The migration preserves all your excellent architectural decisions while dramatically simplifying the UI layer. Your service-oriented approach makes this migration clean and low-risk.
