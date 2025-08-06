"""
Filter modal component for the ThinkFlow dashboard.
"""

from textual.containers import Vertical, Container
from textual.widgets import OptionList, Static
from textual.screen import ModalScreen
from textual.binding import Binding
from textual import events
from textual.widgets._option_list import Option


class FilterModal(ModalScreen):
    """Modal filter selection screen."""
    
    BINDINGS = [
        Binding("escape,f", "close_modal", "Close"),
        Binding("1", "select_filter('all')", "All"),
        Binding("2", "select_filter('unprocessed')", "Unprocessed"),
        Binding("3", "select_filter('voice')", "Voice"),
        Binding("4", "select_filter('text')", "Text"), 
        Binding("5", "select_filter('exported')", "Exported"),
        Binding("6", "select_filter('urgent')", "Urgent"),
        Binding("enter", "select_current", "Select"),
    ]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.filter_options = [
            ("All thoughts", "all"),
            ("Unprocessed", "unprocessed"),
            ("Voice notes", "voice"),
            ("Text notes", "text"),
            ("Exported", "exported"),
            ("Urgent", "urgent"),
        ]
    
    def compose(self):
        """Compose the filter modal."""
        with Container(classes="filter-modal"):
            yield Static("🔍 FILTER MODE", classes="filter-title")
            
            # Create options for the OptionList
            options = []
            for i, (label, value) in enumerate(self.filter_options, 1):
                # Add number prefix for keyboard shortcuts
                option_text = f"{i}. {label}"
                options.append(Option(option_text, id=value))
            
            yield OptionList(*options, id="filter_options")
            
            yield Static("\nPress 1-6 or Enter to select, Esc/f to close", classes="help-text")
    
    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        """Handle option selection."""
        if event.option.id:
            self.dismiss(event.option.id)
    
    def action_select_filter(self, filter_name: str) -> None:
        """Select a specific filter by name."""
        self.dismiss(filter_name)
    
    def action_select_current(self) -> None:
        """Select the currently highlighted filter."""
        option_list = self.query_one("#filter_options", OptionList)
        if option_list.highlighted is not None:
            selected_option = option_list.get_option_at_index(option_list.highlighted)
            if selected_option and selected_option.id:
                self.dismiss(selected_option.id)
    
    def action_close_modal(self) -> None:
        """Close the modal without selecting."""
        self.dismiss(None)
    
    def on_key(self, event: events.Key) -> None:
        """Handle key presses."""
        # Handle number key shortcuts
        if event.key in "123456":
            try:
                index = int(event.key) - 1
                if 0 <= index < len(self.filter_options):
                    _, filter_value = self.filter_options[index]
                    self.dismiss(filter_value)
                    event.prevent_default()
            except (ValueError, IndexError):
                pass