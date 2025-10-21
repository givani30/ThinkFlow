# ThinkFlow 2.0 Features Reference

**Purpose:** Extract useful UI/UX ideas from old TUI dashboard plans to apply to the new Web UI

**Note:** This is a reference document - not all features need to be implemented in MVP. Use as inspiration when building the web interface.

---

## 🎨 UI/UX Patterns to Implement

### Time-Based Grouping (High Priority)

**From old dashboard design - very useful for web UI:**

Organize thoughts chronologically with collapsible sections:
- **Today** - Most recent, always expanded
- **Yesterday** - Recent context
- **This Week** - Current work period
- **Last Week** - Recent history
- **This Month** - Broader context
- **Older** - Archive (collapsed by default)

**Implementation notes:**
- Show thought count per section: `TODAY (8)`
- Make sections collapsible: `[+]` collapsed, `[-]` expanded
- Mobile: Only show Today by default, expand on demand

---

## 🏷️ Status & Tag System

### Thought Status Values

The old plan had a well-thought-out status progression:

```
raw → processed → exported
```

**Status meanings:**
- `raw` - Just captured, needs review
- `processed` - Reviewed/edited, ready for export
- `exported` - Sent to Obsidian vault

**Web UI application:**
- **Inbox view:** Show only `status=raw` thoughts
- **Mark for Export button:** Changes `raw → processed`
- **Auto-export worker:** Picks up `status=processed`

### Visual Status Indicators

From old TUI design (adapt for web):

**Color coding:**
- 🔴 `[unprocessed]` - Red/Orange (needs attention)
- 🟢 `[ai-enhanced]` - Green (AI improved)
- 🔵 `[processed]` - Blue (ready for export)
- 🟣 `[exported]` - Purple (done)
- ⚡ `[urgent]` - Red background
- ⚪ `[completed]` - Gray/Dim

**Category tags:**
- `[thesis]`, `[research]`, `[coding]`, `[meeting]`, `[idea]`, `[task]`

**Web UI implementation:**
- Use Tailwind badge classes
- Small colored pills next to thought preview
- Filter by clicking a tag/status

---

## 🔍 Filtering & Search

### Filter Categories (from old design)

The TUI had a hierarchical filter system - adapt for web sidebar:

```
📋 Filters:
├─ [1] All (47)
├─ [2] Unprocessed (23)
│   ├─ 🎤 Voice (8)
│   └─ 📝 Text (15)
├─ [3] AI-ready (12)
├─ [4] AI-enhanced (8)
├─ [5] Exported (5)
└─ [6] Urgent (3)
```

**Web UI implementation:**
- Sidebar with filter options
- Show count for each filter in real-time
- Allow multiple filters (e.g., "Voice + Unprocessed")
- Keyboard shortcuts: Number keys 1-6 for quick access

### Search Features

From old plan:
- **Real-time filtering** as you type
- **Content search** (full-text)
- **Tag search** (e.g., `#thesis`)
- **Date range** filters

**Web UI:**
- Search bar in header (always visible)
- Debounced search (300ms delay)
- Highlight matching text in results
- Clear search button

---

## 🎤 Source Icons & Visual Language

### Icon System (from TUI design)

Use consistent icons to show thought origin:

- **🎤 Voice** - Voice recordings and live capture
- **📝 Text** - Manual text input
- **💡 Idea** - AI-generated thoughts
- **🤖 AI** - AI responses and interactions
- **💻 Code** - Development-related
- **📚 Research** - Academic and thesis work

**Web UI implementation:**
- Small icon next to timestamp
- Tooltip on hover explaining source type
- Filter by source type

---

## 🧠 AI Actions Panel

### AI Preset Actions (from old design)

The TUI had quick AI action buttons - keep this for web:

**Primary presets:**
- `[e] Enhance` - Improve and expand thought
- `[c] Critique` - Provide constructive criticism
- `[s] Summarize` - Create concise summary
- `[q] Custom` - Focus custom prompt input

**Implementation:**
```html
<div class="ai-actions">
  <button onclick="aiAction('enhance')">✨ Enhance</button>
  <button onclick="aiAction('critique')">🔍 Critique</button>
  <button onclick="aiAction('summarize')">📝 Summarize</button>
  <button onclick="toggleCustomPrompt()">💬 Custom</button>

  <div id="customPrompt" class="hidden">
    <textarea placeholder="Ask anything..."></textarea>
    <button onclick="sendCustomPrompt()">Send</button>
  </div>
</div>
```

**Advanced features (Phase 2):**
- Provider selection dropdown (Gemini, Claude, etc.)
- Show loading spinner during AI processing
- Display AI response inline below thought
- Option to save AI response as new thought

---

## 📊 Metadata Display

### Thought Detail View (from old design)

When viewing a single thought, show rich metadata:

**Voice thoughts:**
```
📊 Meta: 🎤 voice • 11:30 AM
⏱️  15 sec • conf: 0.94
🌐 Language: en
🏷️  Tags: thesis, citations
🔄 Updated: 2 hours ago
```

**Text thoughts:**
```
📊 Meta: 📝 text • 09:15 AM
📏 Word count: 42
🏷️  Tags: meeting, advisor
🔄 Updated: 1 hour ago
```

**Web UI implementation:**
- Metadata section below thought content
- Use icons for visual hierarchy
- Show confidence score for voice (helps identify poor transcriptions)
- Show processing time (useful for debugging)

---

## 🔗 Related Thoughts (Future Feature)

From old TUI design - not MVP but useful later:

**Concept:** Show related thoughts based on:
- Same tags
- Content similarity (semantic search)
- Temporal proximity (same day/week)
- Manual links

**Web UI mockup:**
```
🔗 Related thoughts (2):
• [Yesterday] advisor feedback ch2
• [Monday] methodology approach
```

**Implementation notes:**
- Simple version: Just show thoughts with same tags
- Advanced version: Use embeddings for semantic similarity
- Allow manual linking between thoughts

---

## 🎯 Keyboard Navigation

### Shortcuts from TUI (adapt for web)

**Global:**
- `j/k` or `↓/↑` - Navigate thoughts
- `/` - Focus search input
- `Esc` - Close modals/clear search
- `?` - Show help overlay

**Thought actions:**
- `e` - Edit thought
- `d` - Delete thought
- `Space` - Toggle AI response expansion
- `Enter` - Select thought

**Filters:**
- `1-6` - Quick filter selection
- `g` - Go to first thought
- `G` - Go to last thought

**Web UI implementation:**
- Use JavaScript event listeners
- Show keyboard hint tooltips on hover
- Create help modal with `?` key

---

## 📱 Mobile-Specific Features

### Phone View Priorities

**MVP features for phone:**
1. **Giant record button** - Primary action, full-width
2. **Inbox list** - Simple card list of raw thoughts
3. **Mark processed** - Single tap to mark for export
4. **Basic metadata** - Time, source icon, preview

**Not needed on mobile (desktop only):**
- Complex filtering (just show inbox)
- AI actions (desktop workflow)
- Search (desktop workflow)
- Editing (desktop workflow)

**Mobile UI pattern:**
```html
<!-- Phone view keeps it simple -->
<div class="mobile-view">
  <button class="record-btn">🎤 Press to Record</button>
  <div class="inbox-list">
    <!-- Simple cards, swipe to mark processed -->
  </div>
</div>
```

---

## 🎨 Visual Design System

### Color Scheme (from old design)

Adapt for web with Tailwind:

**Primary colors:**
- **Selection/Focus:** `bg-cyan-500` (Bright cyan)
- **Processed:** `bg-blue-500` (Blue)
- **AI-enhanced:** `bg-green-500` (Green)
- **Warning/Unprocessed:** `bg-orange-500` (Yellow/Orange)
- **Error/Urgent:** `bg-red-500` (Red)
- **Muted/Metadata:** `text-gray-500` (Gray)

**Typography:**
- Headers: `font-bold uppercase`
- Content: Regular weight
- Metadata: `text-sm italic text-gray-500`
- Action buttons: `[Edit] [Delete]` (consistent brackets)

---

## 🔄 Real-Time Updates (Future)

### Live Data Refresh

From old design - useful for multi-device usage:

**Strategies:**
- **Auto-refresh:** Poll every 30 seconds
- **Manual refresh:** Button/keyboard shortcut
- **Smart updates:** Only refresh changed data
- **WebSocket (Phase 2):** Real-time push updates

**Implementation priority:**
- Phase 1: Manual refresh button
- Phase 2: Auto-refresh on interval
- Phase 3: WebSocket for instant updates

---

## 🚀 Performance Considerations

### From old TUI design - apply to web:

**Optimization strategies:**
- **Lazy loading:** Don't load all thoughts at once
- **Virtual scrolling:** For large thought collections (100+)
- **Debounced search:** Avoid excessive API calls
- **Cached data:** Store recent thoughts in localStorage
- **Pagination:** Load 50 thoughts at a time

**Web-specific:**
- Service worker for offline caching
- IndexedDB for local storage
- Optimistic UI updates (update UI before API confirms)

---

## 🎭 State Management

### Application Modes (from old design)

The TUI had different "modes" - consider for web:

1. **Browse Mode** - Default state for navigation
2. **Search Mode** - Active search with filtered results
3. **AI Mode** - Focused on AI interactions
4. **Export Mode** - Batch operations

**Web UI implementation:**
- Use URL hash for mode: `#browse`, `#search`, `#ai`
- Browser back button works correctly
- Shareable URLs for specific views

---

## 💾 Offline Behavior (Critical for Mobile)

### Graceful Degradation

**When server unreachable:**
- Show clear "Offline" indicator
- Queue actions (create, edit, delete)
- Sync when back online
- Show notification when sync completes

**Web implementation:**
```javascript
// Service worker for offline support
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js');
}

// IndexedDB for offline queue
const offlineQueue = [];
function queueAction(action) {
  offlineQueue.push(action);
  localStorage.setItem('offlineQueue', JSON.stringify(offlineQueue));
  showNotification('Saved offline - will sync later');
}
```

---

## 🎁 Nice-to-Have Features (Post-MVP)

### From old plans - consider for future phases:

1. **Bulk operations**
   - Select multiple thoughts
   - Bulk tag/delete/export
   - Keyboard shortcuts for selection

2. **Advanced AI interactions**
   - Chat with thought history
   - AI-suggested tags
   - Automatic categorization

3. **Export options**
   - Multiple export formats (PDF, Markdown, JSON)
   - Custom templates
   - Scheduled exports

4. **Collaboration** (far future)
   - Share thoughts with others
   - Comments on thoughts
   - Team workspaces

5. **Analytics**
   - Thought capture patterns
   - Most used tags
   - Productivity insights

---

## 🎯 MVP Feature Prioritization

Based on old plans + 2.0 goals:

### Phase 1 (Week 1-2): Core Functionality
- ✅ Time-based grouping (Today/Yesterday/Week/Older)
- ✅ Status filters (raw/processed/exported)
- ✅ Basic search
- ✅ Thought detail view with metadata
- ✅ Edit/delete actions
- ✅ Mark for export button

### Phase 2 (Week 3-4): Enhanced UX
- ⏳ AI action buttons (enhance/critique/summarize)
- ⏳ Keyboard navigation
- ⏳ Tag filtering
- ⏳ Source type icons
- ⏳ Color-coded status tags

### Phase 3 (Week 5+): Polish
- ⏳ Related thoughts
- ⏳ Advanced search (date range, multi-filter)
- ⏳ Bulk operations
- ⏳ Real-time updates (WebSocket)
- ⏳ Offline support (Service Worker)

---

## 📝 Implementation Notes

### From Old Container Architecture Plan

**Still relevant for Docker deployment:**

1. **Volume mapping:**
   ```yaml
   volumes:
     - ~/.config/thinkflow:/app/config    # Settings
     - ~/.local/share/thinkflow:/app/data # Database
     - ~/.cache/thinkflow:/app/models     # Whisper models
   ```

2. **Health checks:**
   - Endpoint: `GET /health`
   - Interval: 30s
   - Timeout: 10s

3. **Performance targets:**
   - Startup: <10s
   - API latency: <100ms
   - Memory: +<200MB

---

## 🔍 Search Implementation Ideas

### From old design - useful patterns:

**Search strategies:**
1. **Simple substring match** (MVP)
   ```sql
   SELECT * FROM thoughts
   WHERE content LIKE '%query%'
   ORDER BY timestamp DESC
   ```

2. **Tag search**
   ```sql
   SELECT * FROM thoughts
   WHERE tags LIKE '%thesis%'
   ```

3. **Full-text search** (Phase 2)
   ```sql
   -- SQLite FTS5
   CREATE VIRTUAL TABLE thoughts_fts
   USING fts5(content);
   ```

4. **Semantic search** (Future)
   - Generate embeddings for thoughts
   - Use vector similarity
   - Requires embedding service

---

## 🎨 Component Ideas for Web UI

### Reusable Components (shadcn migration)

When upgrading from vanilla to shadcn, create these components:

**Layout:**
- `<ThoughtList>` - Scrollable list with time grouping
- `<ThoughtCard>` - Individual thought preview
- `<ThoughtDetail>` - Full thought view with metadata
- `<FilterSidebar>` - Filter panel with counts

**Actions:**
- `<AIActionPanel>` - AI preset buttons + custom prompt
- `<StatusBadge>` - Colored status indicators
- `<SourceIcon>` - Source type icons
- `<QuickActions>` - Edit/Delete/Export buttons

**Inputs:**
- `<SearchBar>` - Debounced search with clear button
- `<RecordButton>` - Large record button (mobile)
- `<TagInput>` - Tag management component

**Feedback:**
- `<LoadingSpinner>` - For async operations
- `<Toast>` - Notifications
- `<OfflineIndicator>` - Connection status

---

## 🚀 Quick Wins for MVP

Features from old design that are **easy to implement** and **high value**:

1. ✅ **Time grouping** - Just group by date, very useful
2. ✅ **Status badges** - Simple CSS, big UX improvement
3. ✅ **Source icons** - Easy, helps scan thoughts quickly
4. ✅ **Search bar** - Basic substring match is very useful
5. ✅ **Mark for export** - Single button, critical workflow

---

**Bottom line:** The old TUI dashboard design has TONS of great UX ideas. Use this document as a checklist when building the web UI. Start with the MVP features, then incrementally add polish.
