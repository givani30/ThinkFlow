# ThinkFlow Week 1: Split-Panel Dashboard with AI Integration
## Complete Rewrite Based on DASHBOARD_DESIGN.md

## 🎯 Overview

**Goal**: Build a sophisticated 2-panel split dashboard for professional thesis productivity with integrated AI workflow, replacing the simple sidebar approach with a comprehensive workspace interface.

**Strategy**: Phased implementation starting with UI structure, then data integration, followed by AI features and advanced interactivity. Maintain service layer abstraction for seamless container transition in Week 2.

---

## 📋 4-Phase Implementation Plan

### **Phase 1: Core Layout and Static UI (Day 1-2)**

#### **Split Panel Architecture**
Implement the foundational 2-panel layout from DASHBOARD_DESIGN.md:

```
┌─────────────────────────────────────────────────────────────┐
│                    HEADER (3 lines)                        │
├─────────────────────────┬───────────────────────────────────┤
│     LEFT BROWSER        │        RIGHT DETAIL               │
│      (60% width)        │        (40% width)                │
│    (scrollable)         │      (scrollable)                 │
└─────────────────────────┴───────────────────────────────────┘
│                    FOOTER (2 lines)                        │
└─────────────────────────────────────────────────────────────┘
```

#### **Header Implementation**
- App identity with thought count: `📝 ThinkFlow (47)`
- Service status indicators: `Container:🟢 Local:🟢`
- Current mode display: `Mode: Browse`
- Global search input field
- Filter dropdown and sort options

#### **Left Panel Structure**
- Time-based sections with collapsible headers
- Thought preview format with icons and status tags
- Filter panel with hierarchical categories
- Selection indicators and navigation markers

#### **Right Panel Framework**
- Static layout for all major sections:
  - Thought content display area
  - Metadata section
  - Related thoughts section
  - AI history section (empty state)
  - AI actions section (static buttons)
  - General actions section

#### **Footer Design**
- Navigation hints and keyboard shortcuts
- Current state display (mode, selection info)
- System status and help access

#### **Deliverables Phase 1:**
- [ ] Split panel layout with responsive sizing (60/40)
- [ ] Complete header with all UI elements (static)
- [ ] Left panel structure with time sections
- [ ] Right panel layout with all sections (static content)
- [ ] Footer with navigation hints
- [ ] Basic keyboard navigation framework (j/k, panel switching)
- [ ] Terminal size detection and minimum requirements (120x30)

---

### **Phase 2: Data Integration and Dynamic Content (Day 2-3)**

#### **Service Layer Integration**
Enhanced service layer building on current foundation:

```python
class ThoughtService:
    def get_dashboard_data(self) -> DashboardData
    def get_thought_details(self, thought_id: str) -> ThoughtWithDetails
    def search_thoughts(self, request: SearchRequest) -> SearchResults
    def get_filter_counts(self) -> FilterCounts
    def get_related_thoughts(self, thought_id: str) -> List[Thought]
```

#### **Enhanced Data Models**
```python
class DashboardData(BaseModel):
    today: List[ThoughtWithStatus]
    yesterday: List[ThoughtWithStatus] 
    this_week: List[ThoughtWithStatus]
    last_week: List[ThoughtWithStatus]
    this_month: List[ThoughtWithStatus]
    older: List[ThoughtWithStatus]
    total_count: int
    unprocessed_count: int

class ThoughtWithStatus(BaseModel):
    thought: Thought
    status_tags: List[str]  # ['unprocessed', 'ai-enhanced', 'urgent']
    category_tags: List[str]  # ['thesis', 'research', 'coding']
    source_icon: str  # '🎤', '📝', '💡', etc.
```

#### **Left Panel Dynamic Features**
- Real thought data display with proper formatting
- Time section grouping with accurate counts
- Status and category tag rendering with colors
- Source icons and selection state management
- Filter panel with real-time counts
- Basic search functionality

#### **Right Panel Data Display**
- Thought content rendering with text wrapping
- Metadata display with formatting
- Related thoughts with navigation
- Dynamic content based on current selection

#### **Navigation Implementation**
- j/k navigation within thought lists
- Tab/h/l for panel switching
- 1-6 number keys for filter quick selection
- g/G for first/last navigation
- Smooth selection updates

#### **Deliverables Phase 2:**
- [ ] Enhanced service layer with all required methods
- [ ] Dynamic thought data display in left panel
- [ ] Time-based grouping with proper counts
- [ ] Status tags and category rendering with colors
- [ ] Filter panel with real-time counts
- [ ] Right panel content display based on selection
- [ ] Complete keyboard navigation implementation
- [ ] Search functionality (basic)
- [ ] Related thoughts detection and display

---

### **Phase 3: AI Integration and Detail Panel (Day 3-4)**

#### **AI History Implementation**
Complete AI interaction tracking and display:

```python
class AIInteraction(BaseModel):
    id: str
    thought_id: str
    provider: str  # 'gemini', 'claude', etc.
    preset: str    # 'enhance', 'critique', 'summarize', 'custom'
    prompt: str
    response_text: str
    timestamp: datetime
    processing_time_ms: int
    expanded: bool = False
```

#### **AI History Section**
- Display all AI interactions for current thought
- Collapsible/expandable responses
- Provider and preset indicators
- Processing time and timestamp display
- Individual interaction actions (expand, copy, delete)

#### **AI Actions Integration**
- Preset button implementation (enhance, critique, summarize)
- Provider selection dropdown
- Custom prompt input field (multi-line)
- Loading states during AI processing
- Error handling and user feedback

#### **Expanded AI View**
Full AI response display with:
- Complete response text with formatting
- Response metadata (timing, model info)
- Additional actions (copy full, save as thought, delete)
- Scrollable content for long responses

#### **Enhanced Detail Panel**
- Full thought content with scrolling
- Complete metadata display
- Related thoughts with previews
- Improved visual hierarchy

#### **AI Workflow Integration**
- Connect to existing AI functionality in ThinkFlow
- Preserve AI interaction history in database
- Implement AI response caching
- Provider management and configuration

#### **Deliverables Phase 3:**
- [ ] AI interaction data models and storage
- [ ] AI history section with expandable responses
- [ ] AI action buttons with preset integration
- [ ] Custom prompt input and processing
- [ ] Provider selection and configuration
- [ ] AI response expansion/collapse functionality
- [ ] Loading states and error handling for AI operations
- [ ] Integration with existing ThinkFlow AI features
- [ ] AI interaction persistence and retrieval

---

### **Phase 4: Advanced Features and Polish (Day 4-5)**

#### **Advanced Search Implementation**
- Real-time search with debouncing
- Search highlighting in results
- Advanced filters and sorting
- Search history and suggestions

#### **Interactive Features**
- External editor integration ($EDITOR support)
- Delete operations with confirmation
- Thought editing and updating
- Tag management and categorization
- Export functionality

#### **Enhanced UI Features**
- Loading indicators for all operations
- Smooth animations and transitions
- Error messages and user feedback
- Help overlay system
- Keyboard shortcut hints

#### **Responsive Design**
- Terminal size adaptation (120+, 140+, small terminal)
- Dynamic panel resizing
- Content overflow handling
- Graceful degradation

#### **Performance Optimization**
- Lazy loading for large collections
- Virtual scrolling for performance
- Debounced operations
- Memory management

#### **Configuration Integration**
- Dashboard settings in config file
- Customizable keyboard shortcuts
- AI provider preferences
- Display options and themes

#### **Error Handling and Edge Cases**
- AI provider unavailable scenarios
- Network timeout handling
- Empty states and onboarding
- Data synchronization issues

#### **Deliverables Phase 4:**
- [ ] Advanced search with real-time filtering and highlighting
- [ ] External editor integration for thought editing
- [ ] Delete and update operations with confirmation
- [ ] Tag management and categorization
- [ ] Export functionality
- [ ] Comprehensive error handling and user feedback
- [ ] Responsive design for various terminal sizes
- [ ] Performance optimization for large datasets
- [ ] Configuration integration
- [ ] Help system and keyboard shortcut discovery

---

## 🏗️ Technical Architecture

### **Service Layer Pattern (Enhanced)**
```python
# Enhanced service interface for split panel dashboard
class ThoughtService:
    def get_dashboard_data(self) -> DashboardData
    def get_thought_details(self, thought_id: str) -> ThoughtWithDetails
    def search_thoughts(self, request: SearchRequest) -> SearchResults
    def get_filter_counts(self) -> FilterCounts
    def get_related_thoughts(self, thought_id: str) -> List[Thought]
    def get_ai_history(self, thought_id: str) -> List[AIInteraction]
    def send_ai_request(self, request: AIRequest) -> AIInteraction
    def update_ai_interaction(self, interaction_id: str, expanded: bool) -> AIInteraction
    def delete_ai_interaction(self, interaction_id: str) -> bool

# Week 2: Same interface, HTTP backend (dashboard unchanged!)
class APIThoughtService(ThoughtService):
    async def get_dashboard_data(self) -> DashboardData:
        response = await self.client.get("/api/v1/dashboard")
        return DashboardData.parse_obj(response.json())
```

### **State Management Architecture**
```python
class DashboardState:
    current_panel: Literal["left", "right"] = "left"
    current_mode: Literal["browse", "search", "ai", "export"] = "browse"
    selected_thought_id: Optional[str] = None
    selected_filter: str = "all"
    search_query: str = ""
    expanded_ai_interactions: Set[str] = field(default_factory=set)
    
class PanelState:
    left_panel: LeftPanelState
    right_panel: RightPanelState
    
class LeftPanelState:
    scroll_position: int = 0
    selected_index: int = 0
    collapsed_sections: Set[str] = field(default_factory=set)
    
class RightPanelState:
    scroll_position: int = 0
    ai_prompt_focused: bool = False
    custom_prompt: str = ""
```

### **UI Component Architecture**
```python
# Component-based UI architecture
class SplitPanelDashboard:
    def __init__(self):
        self.header = HeaderComponent()
        self.left_panel = LeftPanelComponent()
        self.right_panel = RightPanelComponent()
        self.footer = FooterComponent()
        self.state = DashboardState()
        
class LeftPanelComponent:
    def __init__(self):
        self.thought_browser = ThoughtBrowserComponent()
        self.filter_panel = FilterPanelComponent()
        
class RightPanelComponent:
    def __init__(self):
        self.content_section = ContentSectionComponent()
        self.metadata_section = MetadataSectionComponent()
        self.related_section = RelatedThoughtsComponent()
        self.ai_history_section = AIHistoryComponent()
        self.ai_actions_section = AIActionsComponent()
        self.general_actions = GeneralActionsComponent()
```

---

## 🎮 Dashboard User Experience

### **Sophisticated Navigation Flow**
```
thinkflow dash
    ↓
┌─────────────────────────────────────────────────────────────┐
│  📝 ThinkFlow (47) • Container:🟢 Local:🟢 • Mode: Browse   │
│                                                             │
│  🔍 Search: _________________ • Filter: [All ▼] • Sort: ⏰ │
├─────────────────────────┬───────────────────────────────────┤
│ THOUGHT BROWSER         │ DETAIL PANEL                      │
│                         │                                   │
│ 📅 TODAY (8) ───────────│ ╭─ THOUGHT CONTENT ─────────────╮ │
│ ▶ [11:30] 🎤 Remember   │ │ Remember to check thesis       │ │
│   to check thesis...    │ │ citations for accuracy...      │ │
│   [unprocessed] [urgent]│ ╰───────────────────────────────╯ │
│                         │                                   │
│ • [09:15] 📝 Meeting    │ 📊 Meta: 🎤 voice • 11:30 AM     │
│   notes: advisor...     │ 🏷️  Tags: thesis, citations      │
│   [ai-enhanced] [thesis]│                                   │
│                         │ ╭─ AI HISTORY (2) ─────────────╮ │
│ 📅 YESTERDAY (5) ───────│ │ 🤖 [11:35] gemini • enhance  │ │
│ • [18:30] 🎤 Voice note │ │    "Added structure and..."   │ │
│   research paper...     │ │    [↕ Expand] [Copy] [Delete] │ │
│                         │ ╰───────────────────────────────╯ │
│ ┌─ FILTERS ────────────┐ │                                   │
│ │ [1] All (47)         │ │ ╭─ AI ACTIONS ─────────────────╮ │
│ │ [2] Unprocessed (23) │ │ │ [e] Enhance  [c] Critique     │ │
│ │ [3] AI-ready (12)    │ │ │ [s] Summarize [q] Custom      │ │
│ │ [4] AI-enhanced (8)  │ │ │ Provider: [gemini ▼]          │ │
│ └─────────────────────┘ │ ╰───────────────────────────────╯ │
├─────────────────────────┴───────────────────────────────────┤
│ Navigate: j/k/↕ • Select: Enter/→ • Filter: 1-6 • AI: e/c/s │
│ Mode: Browse • Selection: 3/8 TODAY • Sync: 2m ago • ?: Help│
└─────────────────────────────────────────────────────────────┘
```

### **Comprehensive Keyboard Shortcuts**
#### **Global Navigation**
- `j/k` or `↓/↑`: Navigate thoughts in left panel
- `Tab` or `h/l`: Switch between left/right panels
- `Enter`: Select/activate current item
- `Esc`: Cancel action/return to browse mode
- `q`: Quit application
- `?`: Show help overlay

#### **Browsing and Filtering**
- `1-6`: Quick filter selection
- `g/G`: Go to first/last thought
- `/`: Focus search input
- `r`: Refresh data
- `n/p`: Next/previous section

#### **AI Integration**
- `e`: Enhance with AI (when thought selected)
- `c`: Critique with AI
- `s`: Summarize with AI
- `q`: Focus custom AI prompt
- `Space`: Toggle AI response expansion
- `y`: Copy AI response

#### **Thought Management**
- `Enter`: View details (left panel) / Activate (right panel)
- `e`: Edit in external editor
- `d`: Delete with confirmation
- `t`: Edit tags
- `x`: Quick export

---

## ✅ Success Criteria

### **Professional Thesis Workflow (Day 5)**
- [ ] Dashboard provides comprehensive thought management for thesis work
- [ ] AI integration enables thought enhancement and analysis workflow
- [ ] Split panel design maximizes information density and workflow efficiency
- [ ] Search and filtering enable quick thought discovery in large collections
- [ ] External editor integration supports detailed thought development

### **Sophisticated UI Experience (Day 5)**
- [ ] 2-panel layout works smoothly on 120+ character terminals
- [ ] All UI elements render correctly with proper spacing and colors
- [ ] Keyboard navigation covers all functionality without mouse dependency
- [ ] AI interactions provide immediate feedback and clear result display
- [ ] Error handling guides users through edge cases and failures

### **API-Ready Architecture (Day 5)**
- [ ] Service layer abstracts all data operations for container transition
- [ ] Enhanced data models support all dashboard features
- [ ] AI integration layer ready for containerized deployment
- [ ] Zero breaking changes required for Week 2 container migration

---

## 🛠️ Implementation Notes

### **Rich UI Components for Split Panel**
- `Layout` with sophisticated row/column splits for 2-panel design
- `Live` for real-time updates without flicker
- `Panel` with rounded corners for section grouping
- `Table` for structured thought display
- `Text` with markup for colored tags and status indicators
- `Scrollable` for large content areas

### **AI Integration Architecture**
```python
# AI interaction tracking
class AIManager:
    def __init__(self, thought_service: ThoughtService):
        self.thought_service = thought_service
        self.providers = self._load_ai_providers()
    
    async def enhance_thought(self, thought_id: str, provider: str) -> AIInteraction:
        thought = await self.thought_service.get_thought(thought_id)
        response = await self._call_ai_provider(provider, "enhance", thought.content)
        return await self.thought_service.save_ai_interaction(thought_id, response)
```

### **Performance for Large Collections**
- Virtual scrolling for 1000+ thoughts
- Lazy loading of AI interactions
- Debounced search and filtering
- Efficient state management with minimal redraws

---

## 📚 Enhanced File Structure

```
src/thinkflow/
├── services/
│   ├── __init__.py
│   ├── thought_service.py      # Enhanced business logic
│   ├── ai_service.py           # AI interaction management
│   ├── models.py               # Complete data models
│   └── factory.py              # Service factory
├── dashboard/
│   ├── __init__.py
│   ├── app.py                  # Main dashboard application
│   ├── state.py                # State management
│   ├── components/             # UI component modules
│   │   ├── __init__.py
│   │   ├── header.py           # Header component
│   │   ├── left_panel.py       # Left panel components
│   │   ├── right_panel.py      # Right panel components
│   │   ├── footer.py           # Footer component
│   │   └── ai_components.py    # AI-specific UI components
│   ├── navigation.py           # Keyboard handling
│   └── utils.py                # Dashboard utilities
├── cli/
│   └── dashboard_commands.py   # Enhanced CLI command
└── utils/
    ├── editor.py               # External editor integration
    ├── ai_integration.py       # AI provider management
    └── terminal.py             # Terminal size detection
```

---

## 🚀 Next Steps

1. **Phase 1 Start**: Implement split panel layout with static UI components
2. **Iterative Development**: Test each phase thoroughly with real thesis thoughts
3. **AI Integration Focus**: Ensure seamless integration with existing AI functionality
4. **User Experience Priority**: Optimize for daily thesis productivity workflow
5. **Container Readiness**: Maintain service layer abstraction for Week 2 transition

This sophisticated dashboard will transform ThinkFlow into a professional thesis productivity workspace while maintaining architectural excellence for future containerized deployment.