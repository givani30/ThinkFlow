# ThinkFlow Dashboard Design Document
## Split Action Panel Layout with AI Integration

### Overview
This document specifies the complete design for ThinkFlow's terminal dashboard using a 2-pane split layout that integrates existing AI features while providing an intuitive interface for thought management during thesis work.

---

## Layout Architecture

### Core Structure
```
┌─────────────────────────────────────────────────────────────┐
│                    HEADER (3 lines)                        │
├─────────────────────────┬───────────────────────────────────┤
│     LEFT BROWSER        │        RIGHT DETAIL               │
│      (60% width)        │        (40% width)                │
│    (scrollable)         │      (scrollable)                 │
│                         │                                   │
│   [thought browser]     │    [detail sections]              │
│                         │                                   │
│                         │                                   │
│                         │                                   │
│                         │                                   │
├─────────────────────────┴───────────────────────────────────┤
│                    FOOTER (2 lines)                        │
└─────────────────────────────────────────────────────────────┘
```

### Minimum Terminal Requirements
- **Width**: 120 characters minimum, 140+ recommended
- **Height**: 30 lines minimum, 40+ recommended
- **Responsive**: Graceful degradation on smaller terminals

---

## Header Design

```
┌─────────────────────────────────────────────────────────────┐
│  📝 ThinkFlow (47) • Container:🟢 Local:🟢 • Mode: Browse   │
│                                                             │
│  🔍 Search: _________________ • Filter: [All ▼] • Sort: ⏰ │
└─────────────────────────────────────────────────────────────┘
```

### Header Elements
- **App Identity**: Logo, name, total thought count
- **Service Status**: Container and local service health indicators
- **Current Mode**: Browse, Search, AI, Export modes
- **Global Search**: Always accessible input field
- **Filter Dropdown**: Quick categorization (All, Unprocessed, AI-ready, Exported, etc.)
- **Sort Options**: Time, Relevance, Priority

---

## Left Panel: Thought Browser

### Layout Structure
```
┌─────────────────────────┐
│ THOUGHT BROWSER         │
│                         │
│ 📅 TODAY (8) ───────────│
│ ▶ [11:30] 🎤 Remember   │
│   to check thesis...    │
│   [unprocessed] [urgent]│
│                         │
│ • [09:15] 📝 Meeting    │
│   notes: advisor...     │
│   [ai-enhanced] [thesis]│
│                         │
│ • [08:45] 💡 Idea:      │
│   improve method...     │
│   [processed] [idea]    │
│                         │
│ 📅 YESTERDAY (5) ───────│
│ • [18:30] 🎤 Voice note │
│   research paper...     │
│   [voice] [exported]    │
│                         │
│ • [16:20] 📝 Task:      │
│   schedule defense...   │
│   [text] [completed]    │
│                         │
│ 📅 THIS WEEK (12) ──────│
│ • [Mon] 📝 Draft outline│
│   for chapter 3...      │
│                         │
│ • [Tue] 💻 Fix simul... │
│   code debugging        │
│                         │
│ 📅 OLDER (22) [+] ──────│
│                         │
│ ┌─ FILTERS ────────────┐ │
│ │ [1] All (47)         │ │
│ │ [2] Unprocessed (23) │ │
│ │ │   🎤 Voice (8)      │ │
│ │ │   📝 Text (15)      │ │
│ │ [3] AI-ready (12)    │ │
│ │ [4] AI-enhanced (8)  │ │
│ │ [5] Exported (5)     │ │
│ │ [6] Urgent (3)       │ │
│ └─────────────────────┘ │
└─────────────────────────┘
```

### Visual Design Elements

#### Time Section Headers
- **Format**: `📅 SECTION_NAME (count) ───────────`
- **Collapsible**: `[+]` for collapsed, `[-]` for expanded
- **Smart Grouping**: Today, Yesterday, This Week, Last Week, This Month, Older

#### Thought Preview Format
```
[MARKER] [TIME] [ICON] [PREVIEW_TEXT]
         [STATUS_TAGS] [CATEGORY_TAGS]
```

#### Selection Indicators
- **Current Selection**: `▶` with highlighted background
- **Processed Thoughts**: `•` (bullet point)
- **Unprocessed Thoughts**: `▶` (arrow)
- **AI-Enhanced Thoughts**: `🤖` prefix
- **Urgent Thoughts**: `⚡` prefix

#### Source Icons
- **🎤 Voice**: Voice recordings and live capture
- **📝 Text**: Manual text input
- **💡 Idea**: AI-generated or enhanced thoughts
- **🤖 AI**: AI responses and interactions
- **💻 Code**: Development-related thoughts
- **📚 Research**: Academic and thesis-related

#### Status Tags (Color Coded)
- `[unprocessed]` - Red/Orange
- `[ai-enhanced]` - Green
- `[processed]` - Blue
- `[exported]` - Purple
- `[urgent]` - Red background
- `[completed]` - Gray/Dim

#### Category Tags
- `[thesis]`, `[research]`, `[coding]`, `[meeting]`, `[idea]`, `[task]`

#### Filter Panel
- **Hierarchical Structure**: Main categories with sub-filters
- **Count Display**: Real-time count for each filter
- **Keyboard Shortcuts**: Number keys 1-6 for quick access
- **Visual State**: Selected filter highlighted

---

## Right Panel: Detail and Actions

### Full Panel Layout
```
┌───────────────────────────────────┐
│ DETAIL PANEL                      │
│                                   │
│ ╭─ THOUGHT CONTENT ─────────────╮ │
│ │ Remember to check thesis       │ │
│ │ citations for accuracy before  │ │
│ │ final submission. Need to      │ │
│ │ verify APA formatting and      │ │
│ │ ensure all sources are         │ │
│ │ properly cited in Chapter 2.   │ │
│ ╰───────────────────────────────╯ │
│                                   │
│ 📊 Meta: 🎤 voice • 11:30 AM     │
│ ⏱️  15 sec • conf: 0.94          │
│ 🏷️  Tags: thesis, citations      │
│ 📍 Context: Chapter 2 review     │
│ 🔄 Updated: 2 hours ago          │
│                                   │
│ 🔗 Related thoughts (2):         │
│ • [Yest] advisor feedback ch2    │
│ • [Mon] methodology approach     │
│                                   │
│ ╭─ AI HISTORY (2) ─────────────╮ │
│ │ 🤖 [11:35] gemini • enhance  │ │
│ │    "Added structure and       │ │
│ │     actionable steps for..."  │ │
│ │    [↕ Expand] [Copy] [Delete] │ │
│ │                               │ │
│ │ 🧠 [11:40] claude • critique  │ │
│ │    "Consider APA vs IEEE      │ │
│ │     formatting standards..."  │ │
│ │    [↕ Expand] [Copy] [Delete] │ │
│ ╰───────────────────────────────╯ │
│                                   │
│ ╭─ AI ACTIONS ─────────────────╮ │
│ │ [e] Enhance  [c] Critique     │ │
│ │ [s] Summarize [q] Custom      │ │
│ │                               │ │
│ │ Provider: [gemini ▼]          │ │
│ │ ┌─ Custom Prompt ────────────┐│ │
│ │ │ _______________________   ││ │
│ │ └───────────────────────────┘│ │
│ │ [⚡ Quick Process] [🔧 Send] │ │
│ ╰───────────────────────────────╯ │
│                                   │
│ ╭─ ACTIONS ────────────────────╮ │
│ │ [Edit] [Copy] [Export] [Del] │ │
│ │ [Tag]  [Move] [Link]  [More] │ │
│ ╰───────────────────────────────╯ │
└───────────────────────────────────┘
```

### Section Specifications

#### 1. Thought Content Section
- **Purpose**: Display full thought content with proper formatting
- **Scrollable**: For long thoughts (>200 chars)
- **Text Wrapping**: Smart word wrap respecting terminal width
- **Visual Style**: Clean box with rounded corners
- **Max Height**: 8 lines before scrolling

#### 2. Metadata Section
- **Format**: Icon + Label + Value
- **Information Display**:
  - Source type and timestamp
  - Voice: duration, confidence score
  - Processing time if available
  - Word count for long thoughts
  - Tags (comma-separated, color-coded)
  - Context/category information
  - Last updated timestamp

#### 3. Related Thoughts Section
- **Purpose**: Show linked/similar thoughts
- **Display**: Up to 3 related thoughts with preview
- **Navigation**: Click/Enter to jump to related thought
- **Algorithm**: Based on tags, content similarity, temporal proximity

#### 4. AI History Section
- **Purpose**: Display all AI interactions for the current thought
- **Interaction Format**:
  ```
  🤖 [TIMESTAMP] PROVIDER • PRESET
     "RESPONSE_PREVIEW (first 50 chars)"
     [↕ Expand] [Copy] [Delete]
  ```
- **Expandable Responses**: 
  - Collapsed: Show first 50 characters + "..."
  - Expanded: Full response in scrollable area
  - Toggle with `↕ Expand` / `↕ Collapse`
- **Actions per Interaction**:
  - **Expand/Collapse**: Toggle full response view
  - **Copy**: Copy response to clipboard
  - **Delete**: Remove specific AI interaction
- **Scrollable**: For multiple interactions
- **Empty State**: "No AI interactions yet" with suggestion to use AI actions

#### 5. AI Actions Section
- **Preset Buttons**: 
  - `[e] Enhance` - Improve and expand thought
  - `[c] Critique` - Provide constructive criticism  
  - `[s] Summarize` - Create concise summary
  - `[q] Custom` - Focus custom prompt input
- **Provider Selection**: Dropdown showing available CLI tools
- **Custom Prompt Input**:
  - Multi-line text input (3 lines)
  - Placeholder: "Enter custom prompt..."
  - Auto-focus when `[q] Custom` pressed
- **Action Buttons**:
  - `[⚡ Quick Process]` - Use selected preset
  - `[🔧 Send]` - Send custom prompt
- **Loading States**: Show spinner/progress during AI processing
- **Error Handling**: Display clear error messages

#### 6. General Actions Section
- **Primary Actions**:
  - `[Edit]` - Open in external editor ($EDITOR)
  - `[Copy]` - Copy thought content to clipboard
  - `[Export]` - Quick export to configured destinations
  - `[Del]` - Delete thought (with confirmation)
- **Secondary Actions** (More menu):
  - `[Tag]` - Add/edit tags
  - `[Move]` - Change thought category
  - `[Link]` - Link to other thoughts
  - `[More]` - Additional context menu

### AI Interaction Expanded View

When an AI response is expanded:
```
╭─ AI INTERACTION: gemini enhance ─────────────────────────╮
│ 🕐 Today 11:35 AM • Response time: 2.3s                 │
│ ┌─ Full Response ─────────────────────────────────────┐ │
│ │ Here's an enhanced version of your thought with     │ │
│ │ actionable suggestions:                             │ │
│ │                                                     │ │
│ │ # Thesis Citation Review Checklist                 │ │
│ │                                                     │ │
│ │ ## Immediate Actions:                               │ │
│ │ 1. Review Chapter 2 citations for APA compliance   │ │
│ │ 2. Cross-reference bibliography with in-text cites │ │
│ │ 3. Verify all sources are accessible/current       │ │
│ │                                                     │ │
│ │ ## Quality Checks:                                  │ │
│ │ - Ensure proper page numbers for direct quotes     │ │
│ │ - Check DOI links are working                       │ │
│ │ - Verify author name spellings                      │ │
│ │                                                     │ │
│ │ This systematic approach will ensure your thesis   │ │
│ │ meets academic standards before final submission.   │ │
│ └─────────────────────────────────────────────────────┘ │
│                                                         │
│ [↕ Collapse] [📋 Copy Full] [💾 Save as Thought] [🗑️ Del] │
╰─────────────────────────────────────────────────────────╯
```

#### Expanded View Features
- **Full Response Display**: Complete AI response with formatting
- **Scrollable Content**: For very long responses
- **Additional Actions**:
  - `[📋 Copy Full]` - Copy entire response
  - `[💾 Save as Thought]` - Create new thought from AI response
  - `[🗑️ Del]` - Delete this AI interaction
- **Response Metadata**: Timestamp, processing time, model info

---

## Footer Design

```
┌─────────────────────────────────────────────────────────────┐
│ Navigate: j/k/↕ • Select: Enter/→ • Filter: 1-6 • AI: e/c/s │
│ Mode: Browse • Selection: 3/8 TODAY • Sync: 2m ago • ?: Help│
└─────────────────────────────────────────────────────────────┘
```

### Footer Elements
- **Navigation Hints**: Core keyboard shortcuts
- **Current State**: Active mode, current selection info
- **System Status**: Last sync time, connection status
- **Help Access**: Quick help shortcut

---

## Keyboard Navigation

### Global Shortcuts
- **`j/k` or `↓/↑`**: Navigate thoughts up/down
- **`h/l` or `←/→`**: Switch between left/right panels
- **`Enter`**: Select/activate current item
- **`Tab`**: Cycle through interactive elements
- **`Esc`**: Cancel current action/return to browse mode
- **`q`**: Quit application
- **`?`**: Show help overlay

### Browsing Shortcuts  
- **`1-6`**: Quick filter selection
- **`g`**: Go to first thought
- **`G`**: Go to last thought
- **`/`**: Focus search input
- **`r`**: Refresh data
- **`n`**: Next section
- **`p`**: Previous section

### Thought Actions
- **`e`**: Edit thought in external editor
- **`d`**: Delete thought (with confirmation)
- **`c`**: Copy thought content
- **`t`**: Edit tags
- **`x`**: Quick export

### AI Actions (when in right panel)
- **`e`**: Enhance with AI
- **`c`**: Critique with AI  
- **`s`**: Summarize with AI
- **`q`**: Custom AI prompt
- **`Space`**: Toggle AI response expansion
- **`y`**: Copy AI response

### Panel Navigation
- **`Tab`**: Switch focus between panels
- **`Shift+Tab`**: Reverse panel focus
- **`Ctrl+h/l`**: Resize panels (if supported)

---

## Visual Design System

### Color Scheme
- **Primary**: Bright cyan for selection/focus
- **Secondary**: Blue for processed items
- **Accent**: Green for AI-enhanced items
- **Warning**: Yellow/Orange for unprocessed
- **Error**: Red for errors/urgent items
- **Muted**: Gray for metadata/timestamps

### Typography
- **Headers**: Bold, uppercase
- **Content**: Regular weight, readable
- **Metadata**: Dim/italic
- **UI Elements**: Consistent brackets for actions

### Spacing and Layout
- **Consistent Margins**: 1 space around panels
- **Visual Grouping**: Clear section separation
- **Information Hierarchy**: Size and color for importance
- **Breathing Room**: Adequate spacing between elements

---

## Responsive Behavior

### Terminal Size Adaptations

#### Small Terminal (< 120 chars)
- Collapse right panel to overlay mode
- Simplify header to single line
- Hide non-essential metadata
- Stack AI actions vertically

#### Medium Terminal (120-140 chars)
- Standard layout as specified
- All features available
- Optimal user experience

#### Large Terminal (> 140 chars)
- Utilize extra space for content
- Show more thought preview text
- Expand AI response previews
- Additional metadata display

### Performance Considerations
- **Lazy Loading**: Load thought details on demand
- **Virtual Scrolling**: For very large thought collections
- **Debounced Search**: Avoid excessive queries
- **Cached AI Data**: Store recent AI responses locally

---

## State Management

### Application Modes
1. **Browse Mode**: Default state for thought navigation
2. **Search Mode**: Active search with filtered results
3. **AI Mode**: Focused on AI interactions
4. **Export Mode**: Batch operations and export options

### Selection State
- **Current Thought**: Highlighted in left panel
- **Current Panel**: Left or right panel focus
- **Current Section**: Today, Yesterday, etc.
- **Filter State**: Active filters and search terms

### Data Refresh Strategy
- **Auto-refresh**: Background updates every 30 seconds
- **Manual Refresh**: `r` key for immediate update
- **Smart Updates**: Only refresh changed data
- **Offline Handling**: Graceful degradation when services unavailable

---

## Error Handling and Edge Cases

### AI Integration Errors
- **Provider Unavailable**: Clear error message, fallback suggestions
- **Request Timeout**: Progress indication, cancellation option
- **Invalid Response**: Error display, retry option
- **Rate Limiting**: User notification, retry timing

### Data Errors
- **Empty States**: Helpful messages for no thoughts/no AI responses
- **Load Failures**: Error indication with retry options
- **Sync Issues**: Clear status indication
- **Database Errors**: Graceful degradation with user notification

### UI Edge Cases
- **Very Long Thoughts**: Scrolling and truncation
- **Many AI Responses**: Pagination or scrolling
- **No Thoughts**: Onboarding suggestions
- **Terminal Resize**: Dynamic layout adjustment

---

## Implementation Notes

### Technical Requirements
- **Rich Library**: For terminal UI components
- **Async Support**: For non-blocking AI requests
- **Signal Handling**: Graceful shutdown and cleanup
- **Memory Management**: Efficient caching and cleanup

### Integration Points
- **Service Layer**: Use existing `ThoughtService` and models
- **AI Module**: Integrate with current `ai.py` implementation
- **Repository**: Leverage existing database operations
- **Configuration**: Respect user configuration settings

### Future Extensibility
- **Plugin System**: Hooks for additional AI providers
- **Theme Support**: Customizable color schemes
- **Custom Actions**: User-defined quick actions
- **Workflow Integration**: External tool connections

This design provides a comprehensive foundation for implementing the split action panel dashboard while maintaining compatibility with thinkflow's existing architecture and preparing for future enhancements.
