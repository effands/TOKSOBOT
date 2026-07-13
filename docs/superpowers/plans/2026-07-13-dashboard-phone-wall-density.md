# Dashboard Phone Wall Density Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make Dashboard the compact live phone-wall home while preserving a smaller Devices connection and diagnostics page.

**Architecture:** `MainWindow` will construct the single `ControlWall` inside Dashboard and continue exposing it to the existing `ScreenFleetController`; device discovery ownership and session composition do not change. Pure layout behavior is expressed through bounded preview-card dimensions and a top-left grid policy, while Devices retains its existing controls with reduced presentation spacing.

**Tech Stack:** Python 3.12, PySide6, pytest-qt, QSS, ADB fallback sessions, Ruff, mypy

---

## File Map

- Modify `src/toksobot/ui/main_window.py`: default page, Dashboard toolbar/wall ownership, compact Devices layout, shared fleet summaries.
- Modify `src/toksobot/ui/control_wall.py`: top-left grid alignment, bounded compact cards, responsive columns.
- Modify `src/toksobot/ui/device_preview.py`: compact card size policy and focused-mode spacing.
- Modify `src/toksobot/ui/components.py`: allow compact metric presentation without changing current callers.
- Modify `src/toksobot/ui/themes.py`: semantic compact toolbar/chip and device-page styles for all themes.
- Modify `tests/ui/test_premium_shell.py`: Dashboard default and navigation contracts.
- Modify `tests/ui/test_control_wall.py`: canonical Dashboard wall, single-card bounds, top-left grid, focus regression.
- Modify `tests/ui/test_main_window.py`: compact Devices behavior and discovery regressions.
- Modify `tests/ui/test_app.py`: production composition still uses the Dashboard wall.
- Modify `docs/PROJECT_STATUS.md` and `docs/WORK_LOG.md`: exact verified layout scope and evidence.

### Task 1: Make Dashboard the Canonical Control Wall

**Files:**
- Modify: `src/toksobot/ui/main_window.py`
- Modify: `tests/ui/test_premium_shell.py`
- Modify: `tests/ui/test_control_wall.py`
- Modify: `tests/ui/test_app.py`

- [ ] **Step 1: Write failing Dashboard ownership tests**

Add tests that require Dashboard to be the initial page and the only owner of `window.control_wall`:

```python
def test_shell_starts_on_dashboard_with_live_wall(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)

    assert window.current_page_key == "dashboard"
    assert window.dashboard_control_wall is window.control_wall
    assert window.page_stack.currentWidget() is window.dashboard_page


def test_devices_page_keeps_table_without_control_wall_switch(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    window.nav_buttons["devices"].click()

    assert window.device_table.isVisibleTo(window)
    assert not hasattr(window, "control_wall_button")
```

Update the composition test to assert `ScreenFleetController` receives `window.control_wall`, which
now belongs to Dashboard, without creating another wall.

- [ ] **Step 2: Run the tests to verify RED**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_premium_shell.py tests/ui/test_control_wall.py tests/ui/test_app.py -q
```

Expected: failures show Devices remains the startup page, Dashboard has static content, and the old
Control Wall switch still exists.

- [ ] **Step 3: Implement the Dashboard toolbar and single wall ownership**

In `MainWindow.__init__`, start on Dashboard:

```python
self.current_page_key = "dashboard"
...
self._show_page("dashboard")
```

Replace `_build_dashboard_page()` with a real page. Create `self.control_wall = ControlWall()` only
inside this method, expose `self.dashboard_control_wall = self.control_wall`, and store the returned
page as `self.dashboard_page`. Build one compact toolbar containing three count labels plus Refresh
and an `Open Devices` button. Connect Refresh to the existing public `refresh_button.click()` after
all pages have been constructed, and connect Open Devices to `_show_page("devices")`.

Remove `devices_stack`, `fleet_table_button`, `control_wall_button`, and the Devices-page wall.
Render `fleet_table_panel` directly in the Devices layout. Keep `set_devices()` updating
`self.control_wall` and emitting `devices_changed` exactly once.

- [ ] **Step 4: Run GREEN and regression checks**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_premium_shell.py tests/ui/test_control_wall.py tests/ui/test_app.py tests/ui/test_main_window.py -q
python -m ruff check src/toksobot/ui/main_window.py tests/ui
python -m mypy src
```

Expected: Dashboard ownership tests and existing discovery/session tests pass.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/ui/main_window.py tests/ui/test_premium_shell.py tests/ui/test_control_wall.py tests/ui/test_app.py
git commit -m "feat: move live control wall to dashboard"
```

### Task 2: Bound Preview Cards and Align the Grid Top-Left

**Files:**
- Modify: `src/toksobot/ui/control_wall.py`
- Modify: `src/toksobot/ui/device_preview.py`
- Modify: `tests/ui/test_control_wall.py`
- Modify: `tests/ui/test_device_preview.py`

- [ ] **Step 1: Write failing density tests**

Add explicit size and alignment contracts:

```python
def test_single_preview_card_stays_compact_and_top_left(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1200, 700)
    wall.set_devices([safe_device()])
    card = wall.card_for("SAFE-1")

    assert card.maximumWidth() == 220
    assert wall.grid.alignment() & Qt.AlignmentFlag.AlignLeft
    assert wall.grid.alignment() & Qt.AlignmentFlag.AlignTop


def test_preview_card_has_bounded_phone_farm_width(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)

    assert 180 <= card.minimumWidth() <= card.maximumWidth() <= 220
```

- [ ] **Step 2: Run tests to verify RED**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_control_wall.py tests/ui/test_device_preview.py -q
```

Expected: current card has a 190 minimum but no maximum, and the grid has no top-left alignment.

- [ ] **Step 3: Implement bounded density**

Set the grid alignment once:

```python
self.grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
```

Give `DevicePreviewCard` a bounded phone-farm policy:

```python
self.setMinimumWidth(180)
self.setMaximumWidth(220)
self.setMinimumHeight(340)
self.setMaximumHeight(430)
self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
```

Change `_reflow()` to derive columns from a 200 px target plus spacing and cap at ten. Clear layout
positions before re-adding cards so resizing never leaves stale cells. Keep scroll behavior and the
ten-device limit.

Reduce focused-controller margins from 14 px to 8 px and spacing from 10 px to 6 px. Do not overlay
navigation buttons on the phone content.

- [ ] **Step 4: Run GREEN and screen regressions**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_control_wall.py tests/ui/test_device_preview.py tests/ui/test_screen_worker.py -q
python -m ruff check src/toksobot/ui/control_wall.py src/toksobot/ui/device_preview.py tests/ui
python -m mypy src
```

Expected: density and existing input/focus tests pass.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/ui/control_wall.py src/toksobot/ui/device_preview.py tests/ui/test_control_wall.py tests/ui/test_device_preview.py
git commit -m "feat: compact phone wall preview grid"
```

### Task 3: Compact Devices and Dashboard Chrome

**Files:**
- Modify: `src/toksobot/ui/main_window.py`
- Modify: `src/toksobot/ui/components.py`
- Modify: `src/toksobot/ui/themes.py`
- Modify: `tests/ui/test_main_window.py`
- Modify: `tests/ui/test_premium_shell.py`
- Modify: `tests/ui/test_themes.py`

- [ ] **Step 1: Write failing compact-layout tests**

Add stable object names and dimension assertions rather than screenshot-only expectations:

```python
def test_devices_uses_compact_metrics_and_spacing(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.device_metrics_panel.maximumHeight() <= 86
    assert window.devices_page.layout().spacing() <= 10
    assert window.connection_card.layout().contentsMargins().top() <= 12


def test_dashboard_toolbar_is_compact(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.dashboard_toolbar.maximumHeight() <= 58
    assert window.dashboard_toolbar.objectName() == "dashboardFleetToolbar"
```

- [ ] **Step 2: Run tests to verify RED**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_main_window.py tests/ui/test_premium_shell.py tests/ui/test_themes.py -q
```

Expected: named compact panels do not exist and current Devices spacing is 16 px.

- [ ] **Step 3: Implement compact panels and theme selectors**

Store `devices_page`, `connection_card`, `device_metrics_panel`, and `dashboard_toolbar` as public UI
test anchors. Use a horizontal frame for compact Device metrics with a maximum height of 86 px;
keep each count visible through text plus color. Set Devices outer spacing to 10 px, connection-card
margins to `14, 10, 14, 10`, and internal spacing to 7 px.

Add QSS selectors:

```css
QFrame#dashboardFleetToolbar, QFrame#deviceMetricsPanel {
    background-color: PANEL;
    border: 1px solid BORDER;
    border-radius: 12px;
}
QLabel#fleetChipValue { font-size: 13pt; font-weight: 750; }
QLabel#fleetChipLabel { color: TEXT_MUTED; font-size: 8pt; }
```

Generate the real palette values through the existing `build_stylesheet()` f-string. Keep all three
themes structurally identical.

- [ ] **Step 4: Run GREEN and all UI tests**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui -q
python -m ruff check src/toksobot/ui tests/ui
python -m mypy src
```

Expected: all UI tests pass and themes retain complete selectors.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/ui/main_window.py src/toksobot/ui/components.py src/toksobot/ui/themes.py tests/ui
git commit -m "style: compact dashboard and device controls"
```

### Task 4: Native Review, Real Preview, Documentation, and Final Gate

**Files:**
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`

- [ ] **Step 1: Render synthetic layouts outside the repository**

Use PySide6 offscreen rendering with fictional `SYNTH-*` identities and generated PNG frames. Render
one, four, and ten devices on Dashboard plus focused mode under Obsidian Aurora, Midnight Steel, and
Adaptive Frost. Save temporary images under the Windows temp directory, inspect them, and delete or
leave them outside the repository. Verify cards begin at upper-left, one card stays narrow, toolbar
height is compact, text does not clip, and focus controls do not cover screen content.

- [ ] **Step 2: Correct visual defects through focused RED/GREEN tests**

For every stable defect found, first add a failing assertion to `tests/ui/test_control_wall.py`,
`tests/ui/test_device_preview.py`, or `tests/ui/test_main_window.py`; reproduce RED, apply the minimum
layout change, and rerun GREEN. Do not encode transient pixel colors or device content in tests.

- [ ] **Step 3: Run an aggregate-only authorized-device smoke**

Launch the installed GUI without a console, allow discovery to populate Dashboard, and verify one
live preview arrives when an authorized device is present. Do not retain or document serials,
models, screenshots, foreground content, or command payloads. Confirm Devices navigation still
shows connection controls and the read-only table.

- [ ] **Step 4: Update project history**

Add a verified section to `docs/PROJECT_STATUS.md` and `docs/WORK_LOG.md` covering Dashboard ownership,
compact card bounds, device-page compaction, visual matrix results, aggregate hardware result, and
the unchanged ADB fallback/scrcpy limitation. Keep roadmap behavior explicitly unimplemented.

- [ ] **Step 5: Run the mandatory final gate**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest
python -m ruff check .
python -m mypy src
git diff --check
```

Expected: every command exits 0.

- [ ] **Step 6: Commit documentation**

```powershell
git add docs/PROJECT_STATUS.md docs/WORK_LOG.md
git commit -m "docs: verify compact dashboard phone wall"
```
