# Documentation Cleanup Plan

**Date:** 2025-10-21
**Purpose:** Clean up outdated planning documentation after creating ThinkFlow 2.0 plan

---

## 📋 Summary of Changes

We've created a new, comprehensive **THINKFLOW_2.0_PLAN.md** that is:
- ✅ Aligned with actual codebase
- ✅ Based on real pain points and decisions
- ✅ Has concrete implementation phases
- ✅ Includes migration strategy

The following old planning docs are now **superseded** and should be archived.

---

## 🗂️ Documents to Archive

### High Priority (Archive Now)

#### 1. **futureplan.md**
**Status:** Superseded by THINKFLOW_2.0_PLAN.md

**Why archive:**
- Focuses on TUI dashboard (Week 1) which we're now abandoning
- Container architecture is covered better in new plan
- SSE streaming (Week 3) is not immediate priority
- AI enhancement (Week 4) is already implemented

**Action:** Move to `Archive/old_plans/futureplan.md`

---

#### 2. **week1-extended-plan.md**
**Status:** Likely TUI dashboard implementation details

**Why archive:**
- Week 1 was supposed to be TUI dashboard
- We're pivoting away from TUI entirely
- Details are no longer relevant

**Action:** Move to `Archive/old_plans/week1-extended-plan.md`

---

#### 3. **DASHBOARD_DESIGN.md**
**Status:** Detailed TUI dashboard spec

**Why archive:**
- Comprehensive design for Rich/Textual dashboard
- Very detailed (503 lines of TUI design)
- We're building web UI instead
- May be useful as reference for web UI features

**Action:** Move to `Archive/old_plans/DASHBOARD_DESIGN.md`
**Note:** Reference this when building web UI features (filtering, AI actions, etc.)

---

#### 4. **DASHBOARD_STATUS.md**
**Status:** Status updates on TUI dashboard work

**Why archive:**
- Tracks TUI dashboard implementation progress
- No longer relevant with web UI pivot

**Action:** Move to `Archive/old_plans/DASHBOARD_STATUS.md`

---

#### 5. **thinkflow2.md** (Blueprint)
**Status:** Raw brainstorming output

**Why archive:**
- Good historical record of decision-making
- But superseded by formal THINKFLOW_2.0_PLAN.md
- Keep for reference to understand the "why"

**Action:** Move to `Archive/old_plans/thinkflow2_brainstorm.md`
**Note:** Rename to make it clear this was brainstorming

---

### Medium Priority (Review Before Archive)

#### 6. **ThinkFlow-Sidebar-Integration.md**
**Status:** Unknown content (should review)

**Action:** Review content first, then decide

---

#### 7. **PITCH.md**
**Status:** Project pitch/marketing document

**Why keep (for now):**
- Good for explaining project to others
- Hardware context is useful
- Vision section is still relevant

**Action:** Keep, but may need update to reflect 2.0 architecture

---

#### 8. **CAMPAIGN_PLAN.md**
**Status:** Unknown content (should review)

**Action:** Review content first, then decide

---

### Keep (Core Documentation)

#### 9. **README.md** ✅ KEEP
**Why:** Primary user-facing documentation
**Action:** Will need updates for ThinkFlow 2.0, but keep current version

---

#### 10. **CLAUDE.md** ✅ KEEP
**Why:** AI assistant context (auto-loaded by Claude Code)
**Action:** Update to reflect 2.0 architecture after Phase 1 complete

---

#### 11. **GEMINI.md** ✅ KEEP
**Why:** AI assistant context (if used)
**Action:** May need updates

---

#### 12. **docs/** directory ✅ KEEP
**Why:** Technical documentation
**Files:**
- `docs/CONFIGURATION.md` - Still valid
- `docs/DAEMON.md` - Still valid (daemon is core to 2.0)
- `docs/DEVELOPMENT.md` - Still valid
- `docs/systemd-service-setup.md` - Useful for homelab deployment
- `docs/textual_dash.md` - Should archive

---

## 🎯 Recommended Actions

### Step 1: Move to Archive
```bash
# From ThinkFlow root directory
mv futureplan.md Archive/old_plans/
mv week1-extended-plan.md Archive/old_plans/
mv DASHBOARD_DESIGN.md Archive/old_plans/
mv DASHBOARD_STATUS.md Archive/old_plans/
mv thinkflow2.md Archive/old_plans/thinkflow2_brainstorm.md
```

### Step 2: Review These Files
```bash
# Read and decide
cat ThinkFlow-Sidebar-Integration.md
cat CAMPAIGN_PLAN.md
```

### Step 3: Archive TUI Dashboard Code (Later)
**Do NOT delete yet** - might be useful reference

But after Web UI is stable:
```bash
# Archive the TUI dashboard implementation
mv src/thinkflow/dashboard/ Archive/code_backups/dashboard_textual/
mv src/thinkflow/dashboard_rich_backup/ Archive/code_backups/dashboard_rich/
```

### Step 4: Update Core Docs (After Phase 1)
- [ ] Update README.md with 2.0 architecture
- [ ] Update CLAUDE.md with new context
- [ ] Update PITCH.md if project vision changed

---

## 📝 New Documentation Structure

After cleanup:

```
ThinkFlow/
├── README.md                          # User-facing docs
├── THINKFLOW_2.0_PLAN.md             # ⭐ New comprehensive plan
├── CLAUDE.md                          # AI context
├── GEMINI.md                          # AI context
├── PITCH.md                           # Project pitch
├── docs/
│   ├── CONFIGURATION.md               # Config guide
│   ├── DAEMON.md                      # Daemon guide
│   ├── DEVELOPMENT.md                 # Dev guide
│   └── systemd-service-setup.md       # Deployment
└── Archive/
    ├── old_plans/
    │   ├── futureplan.md
    │   ├── week1-extended-plan.md
    │   ├── DASHBOARD_DESIGN.md
    │   ├── DASHBOARD_STATUS.md
    │   └── thinkflow2_brainstorm.md
    └── code_backups/
        ├── dashboard_textual/         # (later)
        └── dashboard_rich/            # (already exists)
```

---

## 🚨 Important Notes

1. **Don't delete anything** - just move to Archive
2. **Git history preserved** - can always retrieve
3. **DASHBOARD_DESIGN.md** has good feature ideas - reference when building web UI
4. **thinkflow2_brainstorm.md** has the decision-making context - useful to understand "why"

---

## ✅ Checklist

Before starting ThinkFlow 2.0 implementation:

- [ ] Move old plans to Archive/old_plans/
- [ ] Review ThinkFlow-Sidebar-Integration.md
- [ ] Review CAMPAIGN_PLAN.md
- [ ] Create git commit: "Archive outdated planning docs, create ThinkFlow 2.0 plan"
- [ ] Begin Phase 1: Server API implementation

---

## 🎯 Next Steps

1. **Execute cleanup** (run the mv commands above)
2. **Review THINKFLOW_2.0_PLAN.md** for final approval
3. **Start Phase 1** when ready

---

*This cleanup reflects the pivot from TUI-first to API-first architecture, guided by real workflow needs and pain points.*
