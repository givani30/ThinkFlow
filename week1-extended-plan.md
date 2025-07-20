# ThinkFlow Week 1: Terminal Dashboard with API-Ready Architecture

## 🎯 Overview

**Goal**: Build a powerful terminal dashboard for immediate thesis productivity while creating a service layer foundation that enables seamless Week 2 container integration.

**Strategy**: Implement service layer abstraction from day 1, ensuring the dashboard code remains identical when transitioning to containerized backend.

---

## 📋 Extended 5-Day Implementation Plan

### **Day 1-2: Service Layer Foundation + Core Dashboard**

#### **Service Layer Architecture**
Create abstraction layer that will enable seamless container transition:

```python
# src/thinkflow/services/thought_service.py
class ThoughtService:
    """Business logic layer - same interface for local/API"""
    def get_dashboard_data(self) -> DashboardData
    def search_thoughts(self, query: str) -> List[Thought]
    def update_thought(self, thought_id: str, content: str) -> Thought
    def delete_thought(self, thought_id: str) -> bool

# src/thinkflow/services/models.py  
class DashboardData(BaseModel):
    """Pydantic models for type-safe API contracts"""
    today: List[Thought]
    yesterday: List[Thought]
    this_week: List[Thought]
    older: List[Thought]
```

#### **Core Dashboard Implementation**
- `thinkflow dash` command opens Rich-based terminal UI
- Time-grouped thought display (Today/Yesterday/This Week/Older)
- Keyboard navigation (j/k for up/down, Enter to select, 'q' to quit)
- Basic layout with header, content area, footer with shortcuts
- All data access through `ThoughtService` (preparing for API)

#### **Deliverables Day 1-2:**
- [ ] `ThoughtService` class with dashboard-specific methods
- [ ] `DashboardData` Pydantic models for type safety
- [ ] Basic dashboard UI with Rich layouts
- [ ] Time-based thought grouping logic
- [ ] Keyboard navigation framework
- [ ] Service factory pattern foundation (for Week 2 container switching)

---

### **Day 3-4: Interactive Features via Service Layer**

#### **Live Search Implementation**
- Real-time search filtering as user types
- Fuzzy search with highlighting of matches
- Search state management within dashboard
- Debounced search for performance (250ms delay)

#### **Thought Management Operations**
- **View Details**: Expand thought to show full content, metadata, timestamps
- **Edit Thoughts**: Open in external editor (respect `$EDITOR` environment variable)
- **Delete Thoughts**: Confirmation dialog with 'y/n' prompt
- **Navigation**: Smooth scrolling through large thought collections

#### **Enhanced UI Features**
- Status bar showing total thoughts, search results count
- Loading indicators for operations
- Error handling with user-friendly messages
- Keyboard shortcuts help panel ('h' key)

#### **Deliverables Day 3-4:**
- [ ] Live search functionality with real-time filtering
- [ ] External editor integration for thought editing
- [ ] Delete operations with confirmation workflow
- [ ] Detailed thought view with metadata display
- [ ] Enhanced keyboard shortcuts and help system
- [ ] Error handling and user feedback systems
- [ ] All operations implemented via service layer methods

---

### **Day 5: Polish, Performance & API Readiness**

#### **Performance Optimization**
- Pagination for large thought collections (load more on demand)
- Search result caching and debouncing
- Smooth UI updates and responsive design
- Memory usage optimization for long-running sessions

#### **Configuration Integration**
- Dashboard settings in configuration file
- Customizable keyboard shortcuts
- Configurable display options (date formats, grouping, etc.)
- Default editor preferences

#### **API Transition Preparation**
- Async variants of service methods (ready for HTTP calls)
- HTTP client stub implementation (for Week 2)
- Container health check utilities
- Service factory with fallback logic framework

#### **Testing & Documentation**
- Unit tests for service layer methods
- Integration tests for dashboard operations
- Performance testing with large datasets (1000+ thoughts)
- Updated documentation and CLI help

#### **Deliverables Day 5:**
- [ ] Performance optimization for large thought collections
- [ ] Configuration integration for dashboard settings
- [ ] Async service method variants (API-ready)
- [ ] Container health check and fallback utilities
- [ ] Comprehensive testing suite
- [ ] Updated documentation and CLI help
- [ ] Production-ready dashboard for thesis productivity

---

## 🏗️ API-Ready Architecture Design

### **Service Layer Pattern**
```python
# Week 1: Internal service calls
class ThoughtService:
    def __init__(self, session_factory: Callable):
        self.session_factory = session_factory
        self.repository = ThoughtRepository()
    
    def get_dashboard_data(self) -> DashboardData:
        with self.session_factory() as session:
            recent = self.repository.get_recent_thoughts(session, limit=100)
            return self._group_by_time(recent)

# Week 2: Same interface, HTTP backend (dashboard code unchanged!)
class APIThoughtService:
    def __init__(self, base_url: str):
        self.client = httpx.AsyncClient(base_url=base_url)
    
    async def get_dashboard_data(self) -> DashboardData:
        response = await self.client.get("/api/v1/thoughts/dashboard")
        return DashboardData.parse_obj(response.json())
```

### **Service Factory for Seamless Transition**
```python
def get_thought_service() -> ThoughtService:
    """Factory that chooses local vs API service based on container availability"""
    config = get_config()
    if config.use_container and container_is_healthy():
        return APIThoughtService(config.container_url)
    else:
        return ThoughtService(get_db_session)

# Dashboard code (same in Week 1 and Week 2):
service = get_thought_service()
dashboard_data = service.get_dashboard_data()
```

### **Data Models for API Contract**
```python
# Pydantic models ensure type safety across local/API boundaries
class DashboardData(BaseModel):
    today: List[Thought]
    yesterday: List[Thought] 
    this_week: List[Thought]
    older: List[Thought]
    total_count: int
    search_count: Optional[int] = None

class SearchRequest(BaseModel):
    query: str
    limit: int = 50
    filters: Optional[Dict[str, Any]] = None

class ThoughtUpdateRequest(BaseModel):
    content: str
    tags: Optional[List[str]] = None
```

---

## 🎮 Dashboard User Experience

### **Navigation Flow**
```
thinkflow dash
    ↓
┌─────────────────────────────────────────────────────────────┐
│ ThinkFlow Dashboard | 127 thoughts | Press 'h' for help     │
├─────────────────────────────────────────────────────────────┤
│ 🔍 Search: [type to filter]                                │
├─────────────────────────────────────────────────────────────┤
│ 📅 Today (3)                                               │
│   ▶ Remember to check thesis citations                     │
│   ▶ Meeting notes: advisor feedback on chapter 2           │
│   ▶ Idea: improve methodology section                      │
│                                                             │
│ 📅 Yesterday (5)                                           │
│   ▶ Voice note: research paper summary                     │
│   ▶ Task: schedule defense presentation                    │
│   ...                                                       │
├─────────────────────────────────────────────────────────────┤
│ j/k: navigate | Enter: view | e: edit | d: delete | q: quit│
└─────────────────────────────────────────────────────────────┘
```

### **Keyboard Shortcuts**
- `j/k` or `↓/↑`: Navigate thoughts
- `Enter`: View full thought details
- `e`: Edit selected thought in external editor
- `d`: Delete thought (with confirmation)
- `/`: Focus search input
- `Esc`: Clear search, return to full list
- `h`: Show help panel
- `r`: Refresh dashboard data
- `q`: Quit dashboard

### **Search Experience**
- Type anywhere to start searching
- Real-time filtering with highlighted matches
- Search in content, tags, and metadata
- Clear with `Esc` or delete all search text

---

## 🔄 Container Transition Strategy

### **Week 1 → Week 2 Migration Path**

#### **What Changes:**
- Service implementation (internal → HTTP client)
- Data source (direct database → API calls)
- Async/await patterns for network operations

#### **What Stays Identical:**
- Dashboard UI code and user experience
- Service method signatures and return types
- Configuration and keyboard shortcuts
- All CLI commands and workflows

#### **Fallback Strategy:**
- Container health monitoring
- Automatic fallback to local service if container unavailable
- Graceful degradation with user notification
- Manual override option in configuration

### **Smart Volume Strategy for Week 2**
```yaml
# docker-compose.yml preparation
volumes:
  - ~/.config/thinkflow:/app/config:ro    # Read-only config sharing
  - ~/.local/share/thinkflow:/app/data    # Database persistence  
  - ~/.cache/thinkflow:/app/models        # Whisper model caching
```

**Benefits:**
- Zero data migration required
- Single config file shared between CLI and container
- Whisper models persist across container restarts
- Easy rollback (stop container, CLI works locally)

---

## ✅ Success Criteria

### **Immediate Thesis Productivity (Day 5)**
- [ ] Dashboard opens instantly with `thinkflow dash`
- [ ] Can browse 100+ thoughts smoothly with responsive UI
- [ ] Search finds relevant thoughts in <1 second
- [ ] Edit operations launch external editor seamlessly
- [ ] Delete operations work reliably with clear confirmation
- [ ] Becomes primary method for thought management during thesis work

### **API Readiness (Day 5)**
- [ ] Service layer abstracts all data operations
- [ ] Pydantic models define clear API contracts
- [ ] Async service method variants implemented
- [ ] Container health check utilities ready
- [ ] Service factory supports fallback logic
- [ ] Zero breaking changes required for Week 2 transition

### **Code Quality (Day 5)**
- [ ] Comprehensive test coverage for service layer
- [ ] Performance optimized for large thought collections
- [ ] Clean separation between UI, business logic, and data access
- [ ] Configuration integration with sensible defaults
- [ ] Error handling provides clear user feedback

---

## 🛠️ Implementation Notes

### **Rich UI Components**
- Use Rich's `Layout` for responsive design
- `Live` for real-time search updates
- `Panel` for grouped content sections
- `Table` for structured thought display
- `Progress` for loading operations

### **External Editor Integration**
```python
# Respect user's preferred editor
import subprocess
import tempfile

def edit_thought_content(content: str) -> str:
    editor = os.environ.get('EDITOR', 'nano')
    with tempfile.NamedTemporaryFile(mode='w+', suffix='.md', delete=False) as f:
        f.write(content)
        f.flush()
        subprocess.run([editor, f.name])
        f.seek(0)
        return f.read()
```

### **Search Implementation**
- Fuzzy matching with `fuzzywuzzy` or similar
- Search in content, tags, and metadata fields
- Highlight search terms in results
- Debounced search to avoid excessive database queries

### **Performance Considerations**
- Lazy loading for large thought collections
- Cache recent dashboard data
- Efficient database queries through repository
- Memory-conscious UI updates

---

## 📚 File Structure

```
src/thinkflow/
├── services/
│   ├── __init__.py
│   ├── thought_service.py      # Business logic abstraction
│   ├── models.py               # Pydantic models for API contracts
│   └── factory.py              # Service factory for local/API switching
├── ui/
│   ├── __init__.py
│   ├── dashboard.py            # Rich-based dashboard implementation
│   ├── components.py           # Reusable UI components
│   └── keybindings.py          # Keyboard shortcut handling
├── cli/
│   └── dashboard_commands.py   # CLI command for dashboard
└── utils/
    ├── editor.py               # External editor integration
    └── container_health.py     # Container status checking
```

---

## 🚀 Next Steps

1. **Start Day 1**: Create service layer foundation and basic dashboard layout
2. **Continuous Testing**: Test with real thesis thoughts throughout development
3. **User Experience Focus**: Prioritize smooth, fast interactions for daily use
4. **API Preparation**: Ensure every service call can become an HTTP request
5. **Week 2 Readiness**: Complete Week 1 with zero breaking changes required for container transition

This plan delivers immediate thesis productivity while building the foundation for a robust, containerized architecture that will serve ThinkFlow's long-term growth.