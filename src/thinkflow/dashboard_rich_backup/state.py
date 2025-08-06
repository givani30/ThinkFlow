"""
Dashboard state management for the split-panel interface.
"""

from dataclasses import dataclass, field
from typing import Optional, Set, Literal
from ..services import DashboardData, ThoughtWithInteractions, SearchResult


@dataclass
class DashboardState:
    """Main application state for the split-panel dashboard."""
    
    # Panel and mode state
    current_panel: Literal["left", "right"] = "left"
    current_mode: Literal["browse", "search", "ai", "export"] = "browse"
    
    # Data state
    dashboard_data: Optional[DashboardData] = None
    search_results: Optional[SearchResult] = None
    detailed_thought: Optional[ThoughtWithInteractions] = None
    
    # Selection state  
    selected_section: str = "today"  # today, yesterday, this_week, older
    selected_index: int = 0
    selected_thought_id: Optional[str] = None
    
    # Filter and search state
    selected_filter: str = "all"
    filter_mode_active: bool = False
    search_query: str = ""
    
    # Section expand/collapse state
    all_sections_expanded: bool = False
    
    # AI interaction state
    expanded_ai_interactions: Set[str] = field(default_factory=set)
    ai_prompt_focused: bool = False
    custom_prompt: str = ""
    
    # UI state
    terminal_width: int = 120
    terminal_height: int = 30


@dataclass 
class LeftPanelState:
    """State specific to the left browser panel."""
    scroll_position: int = 0
    collapsed_sections: Set[str] = field(default_factory=set)
    filter_panel_expanded: bool = True


@dataclass
class RightPanelState:
    """State specific to the right detail panel."""
    scroll_position: int = 0
    content_scroll_position: int = 0
    ai_history_scroll_position: int = 0