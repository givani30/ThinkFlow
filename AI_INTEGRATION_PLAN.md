# ThinkFlow: Final AI Implementation & System Upgrade Plan

This document provides the final, consolidated implementation plan for integrating a sophisticated, multi-layered AI querying system and essential data management features into the ThinkFlow application.

## 1. Guiding Principles

The entire system architecture is built upon three core principles:

**Zero-Friction Capture**: The act of capturing a thought remains the highest priority. It must be instantaneous and atomic, without introducing new steps or decisions.

**Enrichment, Not Replacement**: AI-generated content is treated as a distinct layer of analysis that augments original thoughts. The user's raw input is immutable.

**Trust, but Verify Later**: The system will optimize for capture speed, assuming transcriptions are "good enough." Correction is an asynchronous management task.

## 2. Final Architecture & Design

### 2.1. Database Schema (SQLite)

A relational model will be used to ensure data integrity and scalability.

#### Table 1: thoughts
The core repository for all user-captured ideas.

```sql
CREATE TABLE IF NOT EXISTS thoughts (
    id INTEGER PRIMARY KEY,
    content TEXT NOT NULL,
    source TEXT NOT NULL, -- 'cli', 'voice', 'live'
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### Table 2: ai_interactions
Stores every AI response as a distinct, linked annotation.

```sql
CREATE TABLE IF NOT EXISTS ai_interactions (
    id INTEGER PRIMARY KEY,
    thought_id INTEGER NOT NULL,
    prompt_template TEXT NOT NULL, -- 'enhance', 'critique', 'custom_question', etc.
    user_query TEXT,             -- The custom text prompt from the user, if any
    response_text TEXT NOT NULL,
    llm_model TEXT NOT NULL,
    metadata TEXT,               -- JSON blob for cost, tokens, etc.
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (thought_id) REFERENCES thoughts (id) ON DELETE CASCADE
);

-- Recommended Index for performance
CREATE INDEX IF NOT EXISTS idx_thought_interactions ON ai_interactions(thought_id, timestamp);
```

### 2.2. AI Interaction Model: A Hybrid Approach

The system will combine several UX models to provide both ease-of-use and power-user efficiency.

**Primary Interaction (fzf Two-Stage Selection)**: This is the main workflow for interacting with existing thoughts. It's discoverable and powerful.
- Command: `thinkflow list | fzf | thinkflow query --preset $(echo "enhance\nsummarize\ncritique..." | fzf)`
- Flow: The user selects a thought, then is immediately prompted to select a preset action from a second fzf menu.

**Immediate Query (Magic Suffix)**: For instant analysis of a new thought during capture.
- Text: `thinkflow capture "How does GARCH work??"`
- Voice: A trigger phrase (e.g., "...question.") is transcribed to the ?? suffix, enabling a seamless voice-to-AI-response loop.

**Power-User Shortcuts (Post-MVP)**:
- Suffix-Based Presets: `thinkflow query --id 123 "++critique"`
- Command Aliases: `thinkflow critique --id 123`

### 2.3. Preset Prompt System

A configurable set of preset prompts will provide structured, repeatable analysis.

**Initial Presets**: enhance, critique, summarize, question, connect, implement, thesis.

**Implementation**: A dictionary or configuration file will map preset names to prompt templates.

```python
PRESET_PROMPTS = {
    "critique": "Critically analyze this idea. What are potential weaknesses...: {content}",
    # ... other presets
}
```

## 3. Implementation Roadmap

### Part 1: Foundational System Upgrades

These prerequisites must be completed before starting on AI features.

**Implement Data Management Commands**:
- `thinkflow list`: Outputs ID | CONTENT for piping.
- `thinkflow edit`: fzf search -> open in $EDITOR.
- `thinkflow delete`: fzf search -> confirm and delete.

**Remove Confirmation Dialogs**:
- Modify `thinkflow voice` and `thinkflow live` to save transcriptions immediately and unconditionally to the thoughts table.

### Part 2: Phased AI Feature Rollout (MVP)

**Phase 1: Build the Foundational AI Engine**
- Create the core `thinkflow query` command. It must handle a text prompt and stream the LLM response to stdout. Unattached queries will be ephemeral (not saved).

**Phase 2: Implement Seamless Capture & Query**
- **Magic Suffix**: Implement ?? detection in `thinkflow capture`.
- **Voice Trigger**: Implement trigger phrase detection (e.g., "question") in `thinkflow voice` to append the ?? suffix.

**Phase 3: Implement the Interactive Knowledge Base**
- **Preset Flag**: Add a `--preset [PRESET_NAME]` flag to `thinkflow query`.
- **Contextual Pipe**: Enhance `thinkflow query` to handle an `--id` flag.
- **fzf Two-Stage**: Create the Hyprland hotkey and shell script to implement the primary two-stage fzf workflow.

### Part 3: Post-MVP Enhancements

**Power-User Features**: Implement suffix-based presets (++critique) and command aliases (thinkflow critique).

**LLM Provider Strategy**: Abstract the LLM API calls into a class or module to easily support multiple providers (OpenAI, Anthropic, local Ollama) in the future. For the MVP, start with a single provider to prove value quickly.

**Preset Management**: `thinkflow presets add/edit/list`.

## 4. Current Implementation Status

### 4.1. Existing CLI LLM Wrapper (ai.py)
The current `ai.py` module using `subprocess` calls to CLI LLM tools is the **ideal foundation** for this architecture. Key advantages:
- **Tool-agnostic**: Works with any CLI LLM (gemini, claude, gpt, etc.)
- **Zero dependencies**: No API client libraries needed
- **Simple error handling**: Standard subprocess patterns
- **Perfect for preset system**: Easy to pass formatted prompts

### 4.2. TaskMaster Integration
This plan has been integrated into TaskMaster with the following task structure:
- **Task 7**: Enhance CLI-Based LLM Abstraction Layer
- **Task 8**: Implement Zero-Friction AI Capture with Magic Suffix
- **Task 9**: Implement Advanced Retrieval and AI Interaction Commands
- **Task 10**: Hyprland Integration and Obsidian Export

### 4.3. Implementation Phases
Following the TaskMaster roadmap, implementation will proceed in this order:
1. **Database schema migration** (ai_interactions table)
2. **Remove voice confirmation dialogs**
3. **Implement preset prompt system**
4. **Magic suffix detection and processing**
5. **fzf-based interactive commands**
6. **Hyprland integration and export features**

## 5. User Experience Flow

```
Voice/Text Capture → Automatic Save to thoughts table
                           ↓
                    Magic Suffix (??) Detection
                           ↓
                    AI Processing with Default Preset
                           ↓
                    Save AI Response to ai_interactions table
                           ↓
                    Continue with zero-friction workflow

Alternative Flow:
Existing Thought → fzf Selection → Preset Selection → AI Processing → Save Annotation
```

This final plan provides a clear, robust, and phased path to building a truly innovative AI-powered thinking tool that maintains the core principle of zero-friction capture while providing powerful AI enhancement capabilities.