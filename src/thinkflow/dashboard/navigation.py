"""
Keyboard navigation handler for the split-panel dashboard.

Uses a context-aware registry pattern for clean, maintainable keybindings.
"""

import sys
import termios
import tty
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Set, Optional

if TYPE_CHECKING:
    from .app import SplitPanelDashboard


@dataclass
class KeyBinding:
    """Represents a keyboard binding with context awareness."""
    key: str
    action: Callable
    contexts: Set[str]
    description: str


class KeyBindingRegistry:
    """Registry for context-aware keyboard bindings."""
    
    def __init__(self):
        self.bindings: list[KeyBinding] = []
    
    def register(self, key: str, action: Callable, contexts: Set[str], desc: str):
        """Register a new keybinding."""
        self.bindings.append(KeyBinding(key, action, contexts, desc))
    
    def get_action(self, key: str, current_contexts: Set[str]) -> Optional[Callable]:
        """Get the action for a key in the current contexts."""
        # Find bindings that match the key and have overlapping contexts
        matching_bindings = [
            b for b in self.bindings 
            if b.key == key and (b.contexts & current_contexts)
        ]
        
        # Return the most specific binding (most contexts matched)
        if matching_bindings:
            return max(matching_bindings, key=lambda b: len(b.contexts & current_contexts)).action
        return None
    
    def get_help_for_contexts(self, contexts: Set[str]) -> dict[str, list[KeyBinding]]:
        """Get help information for current contexts."""
        help_sections = {}
        
        for binding in self.bindings:
            if binding.contexts & contexts:
                # Categorize by primary context
                primary_context = next(iter(binding.contexts & contexts))
                if primary_context not in help_sections:
                    help_sections[primary_context] = []
                help_sections[primary_context].append(binding)
        
        return help_sections


class KeyboardHandler:
    """Handles keyboard input for the split-panel dashboard."""
    
    def __init__(self, app: "SplitPanelDashboard"):
        self.app = app
        self.registry = KeyBindingRegistry()
        self._setup_keybindings()
    
    def _setup_keybindings(self):
        """Setup all keyboard bindings with contexts."""
        # Global bindings (work everywhere)
        self.registry.register('q', self._quit, {'global'}, "Quit dashboard")
        self.registry.register('?', self._show_help, {'global'}, "Show help")
        self.registry.register('r', self._refresh_data, {'global'}, "Refresh data")
        
        # Panel switching (global)
        self.registry.register('h', self._focus_left_panel, {'global'}, "Focus left panel")
        self.registry.register('\\x1b[D', self._focus_left_panel, {'global'}, "Focus left panel")
        self.registry.register('l', self._focus_right_panel, {'global'}, "Focus right panel")
        self.registry.register('\\x1b[C', self._focus_right_panel, {'global'}, "Focus right panel")
        self.registry.register('\\t', self._switch_panel, {'global'}, "Switch panels")
        
        # Left panel navigation
        self.registry.register('j', lambda: self._move_selection(1), {'left_panel'}, "Move down")
        self.registry.register('\\x1b[B', lambda: self._move_selection(1), {'left_panel'}, "Move down")
        self.registry.register('k', lambda: self._move_selection(-1), {'left_panel'}, "Move up")
        self.registry.register('\\x1b[A', lambda: self._move_selection(-1), {'left_panel'}, "Move up")
        self.registry.register('g', self._move_to_first, {'left_panel'}, "Go to first")
        self.registry.register('G', self._move_to_last, {'left_panel'}, "Go to last")
        
        # Section switching (left panel)
        self.registry.register('1', lambda: self._switch_section('today'), {'left_panel'}, "Today section")
        self.registry.register('2', lambda: self._switch_section('yesterday'), {'left_panel'}, "Yesterday section")
        self.registry.register('3', lambda: self._switch_section('this_week'), {'left_panel'}, "This week section")
        self.registry.register('4', lambda: self._switch_section('older'), {'left_panel'}, "Older section")
        
        # Filters (left panel)
        self.registry.register('5', lambda: self._set_filter('exported'), {'left_panel'}, "Exported filter")
        self.registry.register('6', lambda: self._set_filter('urgent'), {'left_panel'}, "Urgent filter")
        
        # Open detailed view (left panel)
        self.registry.register('\\n', self._open_selected_thought, {'left_panel'}, "Open details")
        self.registry.register('\\r', self._open_selected_thought, {'left_panel'}, "Open details")
        self.registry.register('\\x1b[C', self._open_selected_thought, {'left_panel'}, "Open details")
        
        # AI actions (right panel)
        self.registry.register('e', self._enhance_with_ai, {'right_panel'}, "Enhance with AI")
        self.registry.register('c', self._critique_with_ai, {'right_panel'}, "Critique with AI")
        self.registry.register('s', self._summarize_with_ai, {'right_panel'}, "Summarize with AI")
        self.registry.register('q', self._focus_custom_prompt, {'right_panel'}, "Custom AI prompt")
        
        # Thought actions (right panel)
        self.registry.register('d', self._delete_thought, {'right_panel'}, "Delete thought")
        self.registry.register('t', self._edit_tags, {'right_panel'}, "Edit tags")
        self.registry.register('x', self._quick_export, {'right_panel'}, "Quick export")
        
        # Search mode (when implemented)
        self.registry.register('/', self._start_search, {'browse_mode'}, "Start search")
        self.registry.register('\\x1b', self._escape_search, {'search_mode'}, "Cancel search")
    
    def get_char(self) -> str:
        """Get a single character from stdin using termios."""
        try:
            # Store original terminal settings
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            
            try:
                # Set terminal to raw mode
                tty.setraw(fd)
                
                # Read a single character
                char = sys.stdin.read(1)
                
                # Handle special characters
                if ord(char) == 27:  # ESC sequence
                    # Read the next two characters for arrow keys
                    next_char = sys.stdin.read(1)
                    if next_char == '[':
                        direction = sys.stdin.read(1)
                        if direction == 'A':
                            return '\\x1b[A'  # Up arrow
                        elif direction == 'B':
                            return '\\x1b[B'  # Down arrow
                        elif direction == 'C':
                            return '\\x1b[C'  # Right arrow
                        elif direction == 'D':
                            return '\\x1b[D'  # Left arrow
                    return '\\x1b'  # ESC
                elif ord(char) == 3:  # Ctrl+C
                    return 'q'  # Treat as quit
                elif ord(char) == 9:  # Tab
                    return '\\t'
                elif ord(char) == 13:  # Enter
                    return '\\n'
                
                return char.lower()
                
            finally:
                # Restore original terminal settings
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
                
        except (EOFError, KeyboardInterrupt):
            return 'q'  # Graceful exit
        except Exception:
            # Fallback for non-Unix systems or other issues
            try:
                response = input("Command (q to quit): ")
                if not response:
                    return ''
                return response.lower()[0]
            except:
                return 'q'
    
    def handle_key(self, key: str) -> bool:
        """Handle keyboard input using the registry. Returns False to quit."""
        # Get current contexts
        contexts = self._get_current_contexts()
        
        # Find and execute action
        action = self.registry.get_action(key, contexts)
        if action:
            return action()
        
        return True  # Continue running if no action found
    
    def _get_current_contexts(self) -> Set[str]:
        """Get the current context set based on application state."""
        state = self.app.state
        contexts = {'global'}
        
        # Panel context
        contexts.add(f"{state.current_panel}_panel")
        
        # Mode context
        contexts.add(f"{state.current_mode}_mode")
        
        # Additional contexts based on state
        if state.detailed_thought:
            contexts.add('thought_selected')
        
        if state.ai_prompt_focused:
            contexts.add('ai_prompt_active')
        
        return contexts
    
    # Action methods
    def _quit(self) -> bool:
        """Quit the application."""
        return False
    
    def _show_help(self) -> bool:
        """Show context-aware help."""
        contexts = self._get_current_contexts()
        help_sections = self.registry.get_help_for_contexts(contexts)
        
        help_content = "[bold cyan]ThinkFlow Split-Panel Dashboard Help[/bold cyan]\\n\\n"
        
        # Organize help by context
        context_names = {
            'global': 'Global Navigation',
            'left_panel': 'Left Panel (Thought Browser)',
            'right_panel': 'Right Panel (Details & Actions)',
            'browse_mode': 'Browse Mode',
            'search_mode': 'Search Mode'
        }
        
        for context, bindings in help_sections.items():
            if context in context_names:
                help_content += f"[bold]{context_names[context]}:[/bold]\\n"
                for binding in bindings:
                    # Format key display
                    key_display = binding.key
                    if key_display == '\\t':
                        key_display = 'Tab'
                    elif key_display.startswith('\\x1b['):
                        arrow_keys = {'\\x1b[A': '↑', '\\x1b[B': '↓', '\\x1b[C': '→', '\\x1b[D': '←'}
                        key_display = arrow_keys.get(key_display, key_display)
                    elif key_display in ['\\n', '\\r']:
                        key_display = 'Enter'
                    
                    help_content += f"  {key_display:<12} {binding.description}\\n"
                help_content += "\\n"
        
        help_content += "[dim]Press any key to continue...[/dim]"
        
        self.app.console.print(help_content)
        try:
            self.get_char()  # Wait for any key
        except:
            pass
        return True
    
    def _refresh_data(self) -> bool:
        """Refresh dashboard data."""
        self.app.refresh_data()
        return True
    
    def _focus_left_panel(self) -> bool:
        """Focus the left panel."""
        self.app.state.current_panel = "left"
        return True
    
    def _focus_right_panel(self) -> bool:
        """Focus the right panel."""
        self.app.state.current_panel = "right"
        return True
    
    def _switch_panel(self) -> bool:
        """Switch between panels."""
        state = self.app.state
        state.current_panel = "right" if state.current_panel == "left" else "left"
        return True
    
    def _move_selection(self, delta: int) -> bool:
        """Move selection within current section."""
        state = self.app.state
        section_data = self.app.get_current_section_data()
        
        if not section_data:
            return True
        
        old_index = state.selected_index
        state.selected_index = max(0, min(len(section_data) - 1, state.selected_index + delta))
        
        # Update detailed thought if selection changed
        if state.selected_index != old_index:
            state.detailed_thought = section_data[state.selected_index]
        
        return True
    
    def _move_to_first(self) -> bool:
        """Move selection to first item."""
        state = self.app.state
        section_data = self.app.get_current_section_data()
        
        if section_data:
            state.selected_index = 0
            state.detailed_thought = section_data[0]
        return True
    
    def _move_to_last(self) -> bool:
        """Move selection to last item."""
        state = self.app.state
        section_data = self.app.get_current_section_data()
        
        if section_data:
            state.selected_index = len(section_data) - 1
            state.detailed_thought = section_data[-1]
        return True
    
    def _switch_section(self, section: str) -> bool:
        """Switch to different time section."""
        state = self.app.state
        state.selected_section = section
        state.selected_index = 0
        
        # Update detailed thought
        section_data = self.app.get_current_section_data()
        if section_data:
            state.detailed_thought = section_data[0]
        else:
            state.detailed_thought = None
        return True
    
    def _set_filter(self, filter_name: str) -> bool:
        """Set the current filter."""
        self.app.state.selected_filter = filter_name
        # TODO: Implement actual filtering in Phase 2
        return True
    
    def _open_selected_thought(self) -> bool:
        """Open the currently selected thought in detail view."""
        state = self.app.state
        section_data = self.app.get_current_section_data()
        
        if 0 <= state.selected_index < len(section_data):
            state.detailed_thought = section_data[state.selected_index]
            state.current_panel = "right"  # Switch to right panel
        return True
    
    # AI action placeholders (Phase 3)
    def _enhance_with_ai(self) -> bool:
        """Enhance thought with AI."""
        # TODO: Implement in Phase 3
        return True
    
    def _critique_with_ai(self) -> bool:
        """Critique thought with AI."""
        # TODO: Implement in Phase 3
        return True
    
    def _summarize_with_ai(self) -> bool:
        """Summarize thought with AI."""
        # TODO: Implement in Phase 3
        return True
    
    def _focus_custom_prompt(self) -> bool:
        """Focus the custom AI prompt input."""
        self.app.state.ai_prompt_focused = True
        # TODO: Implement in Phase 3
        return True
    
    # General action placeholders (Phase 4)
    def _delete_thought(self) -> bool:
        """Delete the current thought."""
        # TODO: Implement in Phase 4
        return True
    
    def _edit_tags(self) -> bool:
        """Edit thought tags."""
        # TODO: Implement in Phase 4
        return True
    
    def _quick_export(self) -> bool:
        """Quick export current thought."""
        # TODO: Implement in Phase 4
        return True
    
    # Search mode placeholders (Phase 2)
    def _start_search(self) -> bool:
        """Start search mode."""
        # TODO: Implement in Phase 2
        return True
    
    def _escape_search(self) -> bool:
        """Cancel search mode."""
        # TODO: Implement in Phase 2
        return True