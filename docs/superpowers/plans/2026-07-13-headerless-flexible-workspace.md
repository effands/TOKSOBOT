# Headerless Flexible Workspace Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove redundant page headers and Dashboard fleet chrome, then make the focused phone panel proportionate and user-resizable.

**Architecture:** Keep navigation context in the checked sidebar button and operational state inside page-owned components. Extend the existing in-workspace `FloatingFocusPanel` with Qt resize handling and preserve the `ScreenSurface` aspect behavior; no device or subprocess boundary changes.

**Tech Stack:** Python 3.12, PySide6, pytest-qt, existing theme system.

---

### Task 1: Remove redundant workspace chrome

**Files:**
- Modify: `tests/ui/test_premium_shell.py`
- Modify: `tests/ui/test_main_window.py`
- Modify: `src/toksobot/ui/main_window.py`

- [ ] **Step 1: Write the failing layout tests**

Add tests asserting `MainWindow` has no `page_title`, `page_subtitle`, `page_status`, or
`dashboard_toolbar`; Dashboard contains only the `ControlWall`; Devices still exposes
`connected_metric`, `refresh_button`, and `connection_card`; and each page stack widget begins at the
same top coordinate.

- [ ] **Step 2: Verify RED**

Run:
`$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_main_window.py tests/ui/test_premium_shell.py -q`

Expected: failures because the shared header and Dashboard toolbar still exist.

- [ ] **Step 3: Implement the minimal removal**

In `_build_workspace()`, remove construction of the shared header and keep only `page_stack` plus
toast. In `_build_dashboard_page()`, remove the toolbar and add `ControlWall` directly. Remove the
now-unused dashboard forwarding connections, status-summary helpers, and `_show_page()` assignments
to removed labels. Keep Devices refresh wiring unchanged.

- [ ] **Step 4: Verify GREEN**

Run the focused command from Step 2 and expect all selected tests to pass.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/ui/main_window.py tests/ui/test_main_window.py tests/ui/test_premium_shell.py
git commit -m "fix: remove redundant workspace headers"
```

### Task 2: Make the phone panel balanced and resizable

**Files:**
- Modify: `tests/ui/test_floating_panel.py`
- Modify: `tests/ui/test_device_preview.py`
- Modify: `src/toksobot/ui/floating_panel.py`
- Modify: `src/toksobot/ui/device_preview.py`
- Modify: `src/toksobot/ui/themes.py`

- [ ] **Step 1: Write the failing geometry tests**

Add contracts for 28-pixel header actions, a 58-pixel toolbar, a default panel width that includes
balanced chrome, minimum/maximum clamping, preservation of a manually selected size after workspace
resize and reopen, and edge/corner drag resizing that never leaves the Dashboard workspace.

- [ ] **Step 2: Verify RED**

Run:
`$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_floating_panel.py tests/ui/test_device_preview.py -q`

Expected: failures showing 34-pixel header actions, 48-pixel toolbar, and no resize interaction.

- [ ] **Step 3: Implement resize geometry**

Add an internal resize-edge detector with an 8-pixel hit zone. Track the press geometry and resize
edges on left-button press; update geometry on move; clamp minimum size and all four sides to the
workspace contents rectangle; restore the normal cursor on release. Preserve `_user_resized` size
across `open_for()` and workspace resize. Use a balanced first-open target derived from phone aspect
plus the 58-pixel toolbar, clamped to the available workspace.

- [ ] **Step 4: Rebalance controller chrome**

Set header height to 36, header action buttons to 28x28, status height to 22, toolbar width to 58,
navigation buttons to 54x54, and update `_FIXED_CHROME_HEIGHT`/`_TOOLBAR_WIDTH` consistently. Keep
the existing disabled screenshot semantics and normalized Android commands.

- [ ] **Step 5: Verify GREEN**

Run the focused command from Step 2 and expect all selected tests to pass.

- [ ] **Step 6: Commit**

```powershell
git add src/toksobot/ui/floating_panel.py src/toksobot/ui/device_preview.py src/toksobot/ui/themes.py tests/ui/test_floating_panel.py tests/ui/test_device_preview.py
git commit -m "fix: rebalance resizable phone panel"
```

### Task 3: Verify and document the result

**Files:**
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`

- [ ] **Step 1: Run complete verification**

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest
python -m ruff check .
python -m mypy src
git diff --check
```

- [ ] **Step 2: Run the app and inspect the connected-device layout**

Confirm Dashboard starts with phone thumbnails, Devices starts with metrics, Workflows starts with
its content, the phone panel opens at a balanced size, resizes from edges/corners, remains clamped,
and keeps the phone image proportional.

- [ ] **Step 3: Record fresh evidence and commit**

Update status and work log with exact command output and verified behavior, then commit:

```powershell
git add docs/PROJECT_STATUS.md docs/WORK_LOG.md
git commit -m "docs: record workspace layout verification"
```
