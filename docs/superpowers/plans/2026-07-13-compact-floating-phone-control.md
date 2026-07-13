# Compact Floating Phone Control Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the oversized Dashboard device card and page-replacing focus view with a screen-only compact thumbnail and one draggable, workspace-bounded internal control panel.

**Architecture:** Keep `ScreenFleetController` as the single presenter of frames and commands. Split visual responsibilities into a compact `DevicePreviewCard`, a reusable draggable `FloatingFocusPanel`, and `ControlWall` orchestration; all movement remains Qt-only and no UI code invokes processes.

**Tech Stack:** Python 3.12, PySide6 widgets/signals, pytest, pytest-qt, Ruff, mypy

---

### Task 1: Screen-only compact device thumbnail

**Files:**
- Modify: `src/toksobot/ui/device_preview.py`
- Modify: `src/toksobot/ui/themes.py`
- Test: `tests/ui/test_device_preview.py`
- Test: `tests/ui/test_control_wall.py`

- [ ] **Step 1: Write failing compact-presentation tests**

Add tests that require the card to expose only a numeric badge and screen as visible children:

```python
def test_compact_card_shows_only_numeric_alias_and_screen(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01", StreamMode.ADB_FALLBACK)
    qtbot.addWidget(card)
    card.show()

    assert card.number_badge.text() == "01"
    assert card.number_badge.isVisibleTo(card)
    assert card.screen_surface.isVisibleTo(card)
    assert not hasattr(card, "mode_badge")
    assert not hasattr(card, "group_checkbox")
    assert not hasattr(card, "status_label")
    assert not hasattr(card, "fps_label")


def test_compact_card_uses_dense_screen_first_bounds(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)

    assert 110 <= card.minimumWidth() <= 125
    assert card.maximumWidth() == 125
    assert card.layout().contentsMargins().left() <= 3
    assert card.accessibleName() == "Phone 01"
```

Update the single-card wall assertion to expect `maximumWidth() == 125`.

- [ ] **Step 2: Run tests and confirm RED**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest tests/ui/test_device_preview.py::test_compact_card_shows_only_numeric_alias_and_screen tests/ui/test_device_preview.py::test_compact_card_uses_dense_screen_first_bounds tests/ui/test_control_wall.py::test_single_preview_card_stays_compact_and_top_left -q
```

Expected: FAIL because `number_badge` does not exist and the current card is 190-220 px with header/footer widgets.

- [ ] **Step 3: Implement the compact card**

Replace the header/footer layout in `DevicePreviewCard` with an overlay badge and screen:

```python
class DevicePreviewCard(QFrame):
    command_requested = Signal(object)
    focus_requested = Signal()
    reconnect_requested = Signal()

    def __init__(self, alias: str, mode: StreamMode = StreamMode.ADB_FALLBACK) -> None:
        super().__init__()
        del mode
        self.setObjectName("devicePreviewCard")
        self.setAccessibleName(alias)
        self.setMinimumSize(110, 210)
        self.setMaximumSize(125, 250)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        self.screen_surface = ScreenSurface()
        self.screen_surface.setMinimumSize(106, 206)
        layout.addWidget(self.screen_surface)

        self.number_badge = QLabel(alias.rsplit(" ", 1)[-1], self)
        self.number_badge.setObjectName("deviceNumberBadge")
        self.number_badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.number_badge.move(5, 5)
        self.number_badge.raise_()

        self.screen_surface.command_requested.connect(self.command_requested)
        self.screen_surface.focus_requested.connect(self.focus_requested)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() is Qt.MouseButton.LeftButton:
            self.focus_requested.emit()
            event.accept()
            return
        super().mousePressEvent(event)
```

Remove `set_mode()`, `set_status()`, and `set_fps()` from the compact card. Move operational status responsibility to the focused controller in Task 2. Add semantic `#deviceNumberBadge` theme styling and reduce `#devicePreviewCard` radius/padding without hard-coded theme colors.

- [ ] **Step 4: Run focused tests and confirm GREEN**

Run the command from Step 2. Expected: PASS.

- [ ] **Step 5: Commit compact thumbnail**

```powershell
git add src/toksobot/ui/device_preview.py src/toksobot/ui/themes.py tests/ui/test_device_preview.py tests/ui/test_control_wall.py
git commit -m "feat: add screen-only compact device thumbnails"
```

### Task 2: Draggable workspace-bounded floating panel

**Files:**
- Create: `src/toksobot/ui/floating_panel.py`
- Create: `tests/ui/test_floating_panel.py`
- Modify: `src/toksobot/ui/themes.py`

- [ ] **Step 1: Write failing geometry and lifecycle tests**

```python
from PySide6.QtCore import QPoint
from pytestqt.qtbot import QtBot

from toksobot.ui.device_preview import FocusController
from toksobot.ui.floating_panel import FloatingFocusPanel


def test_panel_opens_inside_workspace_and_reuses_controller(qtbot: QtBot) -> None:
    workspace = QWidget()
    workspace.resize(1000, 700)
    panel = FloatingFocusPanel(workspace)
    qtbot.addWidget(workspace)
    workspace.show()

    panel.open_for("Phone 01")

    assert panel.isVisibleTo(workspace)
    assert workspace.rect().contains(panel.geometry())
    assert isinstance(panel.controller, FocusController)


def test_panel_move_is_clamped_to_workspace(qtbot: QtBot) -> None:
    workspace = QWidget()
    workspace.resize(800, 600)
    panel = FloatingFocusPanel(workspace)
    qtbot.addWidget(workspace)
    workspace.show()
    panel.open_for("Phone 01")

    panel.move_clamped(QPoint(900, 700))

    assert workspace.rect().contains(panel.geometry())


def test_panel_reclamps_after_workspace_resize(qtbot: QtBot) -> None:
    workspace = QWidget()
    workspace.resize(1000, 700)
    panel = FloatingFocusPanel(workspace)
    qtbot.addWidget(workspace)
    workspace.show()
    panel.open_for("Phone 01")
    panel.move_clamped(QPoint(600, 300))

    workspace.resize(650, 500)
    QApplication.processEvents()

    assert workspace.rect().contains(panel.geometry())
```

- [ ] **Step 2: Run tests and confirm RED**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest tests/ui/test_floating_panel.py -q
```

Expected: collection FAIL because `toksobot.ui.floating_panel` does not exist.

- [ ] **Step 3: Implement drag/clamp without subprocess work**

Create `FloatingFocusPanel` with a dedicated header and the existing controller:

```python
class FloatingFocusPanel(QFrame):
    closed = Signal()

    def __init__(self, workspace: QWidget) -> None:
        super().__init__(workspace)
        self.setObjectName("floatingFocusPanel")
        self.setMinimumSize(330, 520)
        self.resize(390, 620)
        self._drag_offset: QPoint | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.header = FloatingPanelHeader()
        self.header.setObjectName("floatingPanelHeader")
        layout.addWidget(self.header)
        self.controller = FocusController()
        layout.addWidget(self.controller, 1)
        self.controller.close_requested.connect(self.close_panel)
        self.hide()

    def open_for(self, alias: str, png_bytes: bytes | None = None) -> None:
        self.controller.set_device(alias, png_bytes)
        self.resize_to_workspace()
        if not self.isVisible():
            area = self.parentWidget().rect()
            self.move_clamped(QPoint(area.right() - self.width() - 18, 18))
        self.show()
        self.raise_()

    def move_clamped(self, requested: QPoint) -> None:
        area = self.parentWidget().contentsRect()
        x = min(max(requested.x(), area.left()), max(area.left(), area.right() - self.width() + 1))
        y = min(max(requested.y(), area.top()), max(area.top(), area.bottom() - self.height() + 1))
        self.move(x, y)

    def resize_to_workspace(self) -> None:
        area = self.parentWidget().contentsRect()
        self.resize(min(390, area.width()), min(620, area.height()))
        self.move_clamped(self.pos())

    def close_panel(self) -> None:
        self.hide()
        self.closed.emit()
```

`FloatingPanelHeader` implements left-button press/move/release and calls `panel.move_clamped(panel.pos() + delta)`. Install an event filter on the workspace so resize events call `resize_to_workspace()`. Style the panel/header with existing semantic palette values.

- [ ] **Step 4: Run tests and confirm GREEN**

Run `python -m pytest tests/ui/test_floating_panel.py -q` with offscreen Qt. Expected: PASS.

- [ ] **Step 5: Commit floating panel**

```powershell
git add src/toksobot/ui/floating_panel.py src/toksobot/ui/themes.py tests/ui/test_floating_panel.py
git commit -m "feat: add draggable in-app phone control panel"
```

### Task 3: Integrate the floating panel into ControlWall

**Files:**
- Modify: `src/toksobot/ui/control_wall.py`
- Modify: `src/toksobot/ui/device_preview.py`
- Test: `tests/ui/test_control_wall.py`

- [ ] **Step 1: Write failing open, retarget, frame, close, and focus tests**

```python
def test_card_click_opens_one_floating_panel_without_replacing_wall(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1000, 700)
    wall.set_devices([safe_device("SAFE-1")])
    wall.show()

    wall.card_for("SAFE-1").focus_requested.emit()

    assert wall.floating_panel.isVisibleTo(wall)
    assert wall.grid_host.isVisibleTo(wall)
    assert wall.focused_serial == "SAFE-1"


def test_clicking_another_card_retargets_existing_panel(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device("SAFE-1"), safe_device("SAFE-2")])

    wall.open_focus("SAFE-1")
    panel_identity = id(wall.floating_panel)
    wall.open_focus("SAFE-2")

    assert id(wall.floating_panel) == panel_identity
    assert wall.focused_serial == "SAFE-2"


def test_close_focus_keeps_cards_and_returns_keyboard_focus(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device("SAFE-1")])
    card = wall.card_for("SAFE-1")
    wall.open_focus("SAFE-1")

    wall.close_focus()

    assert wall.card_count == 1
    assert wall.floating_panel.isHidden()
    assert card.hasFocus()
```

- [ ] **Step 2: Run tests and confirm RED**

Run the three tests directly. Expected: FAIL because focus still changes the internal `QStackedWidget` page and no `floating_panel` exists.

- [ ] **Step 3: Replace page-switching focus with overlay orchestration**

In `ControlWall.__init__`, remove `QStackedWidget` and add `wall_page` directly to the root layout. Construct `FloatingFocusPanel(self)` after the normal wall layout so it can raise above the grid. Expose a read-only property:

```python
@property
def focused_serial(self) -> str | None:
    return self._focused_serial
```

Update focus methods:

```python
def open_focus(self, serial: str) -> None:
    card = self._cards.get(serial)
    if card is None:
        return
    self._focused_serial = serial
    frame = self._frames.get(serial)
    self.floating_panel.open_for(
        card.accessibleName(),
        frame.png_bytes if frame is not None else None,
    )

def close_focus(self) -> None:
    serial = self._focused_serial
    self._focused_serial = None
    self.floating_panel.hide()
    if serial is not None and serial in self._cards:
        self._cards[serial].setFocus(Qt.FocusReason.OtherFocusReason)
```

Route focused commands through `floating_panel.controller`. Update `update_frame()` so it always refreshes the card and additionally refreshes the panel only for the focused serial. Replace compact-card status/FPS method calls with panel-level status methods or remove them until a focused panel is open.

- [ ] **Step 4: Run the focused ControlWall suite**

Run:

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest tests/ui/test_control_wall.py tests/ui/test_floating_panel.py tests/ui/test_device_preview.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit integration**

```powershell
git add src/toksobot/ui/control_wall.py src/toksobot/ui/device_preview.py tests/ui/test_control_wall.py
git commit -m "feat: open phone control in floating dashboard panel"
```

### Task 4: Dense grid, themes, accessibility, and regression coverage

**Files:**
- Modify: `src/toksobot/ui/control_wall.py`
- Modify: `src/toksobot/ui/themes.py`
- Modify: `tests/ui/test_control_wall.py`
- Modify: `tests/ui/test_themes.py`
- Modify: `tests/ui/test_premium_shell.py`

- [ ] **Step 1: Write failing density and theme-contract tests**

```python
def test_ten_compact_cards_fit_dense_dashboard_row_at_wide_size(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1280, 760)
    wall.show()
    wall.set_devices([safe_device(f"SAFE-{index}") for index in range(10)])
    QApplication.processEvents()

    positions = [
        wall.grid.getItemPosition(wall.grid.indexOf(wall.card_for(f"SAFE-{index}")))
        for index in range(10)
    ]
    assert len({column for row, column, _, _ in positions if row == 0}) >= 8


def test_themes_style_compact_badge_and_floating_panel() -> None:
    for theme in ThemeName:
        stylesheet = build_stylesheet(theme)
        assert "#deviceNumberBadge" in stylesheet
        assert "#floatingFocusPanel" in stylesheet
        assert "#floatingPanelHeader" in stylesheet
```

- [ ] **Step 2: Run tests and confirm RED**

Expected: density assertion or semantic selector assertions fail.

- [ ] **Step 3: Update reflow and semantic styles**

Use a single shared card pitch constant in `ControlWall`:

```python
_COMPACT_CARD_WIDTH = 125
_COMPACT_CARD_GAP = 6

columns = max(
    1,
    min(10, (width + _COMPACT_CARD_GAP) // (_COMPACT_CARD_WIDTH + _COMPACT_CARD_GAP)),
)
```

Set grid spacing to 6 px. Add selected, degraded, badge, floating panel, and drag-header selectors using `ThemePalette` values. Preserve the theme-aware canvas fix and disabled main page fade.

- [ ] **Step 4: Run all UI tests**

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest tests/ui -q
```

Expected: PASS.

- [ ] **Step 5: Commit polish and regression coverage**

```powershell
git add src/toksobot/ui/control_wall.py src/toksobot/ui/themes.py tests/ui/test_control_wall.py tests/ui/test_themes.py tests/ui/test_premium_shell.py
git commit -m "test: lock compact floating control presentation"
```

### Task 5: Native Windows acceptance and documentation

**Files:**
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`

- [ ] **Step 1: Run full automated gates before native testing**

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest
python -m ruff check .
python -m mypy src
git diff --check
```

Expected: all commands exit 0.

- [ ] **Step 2: Run authorized aggregate-only Windows smoke**

Launch TOKSO BOT, verify one connected device yields one compact screen-only thumbnail, click once to open the internal panel, drag to all four workspace edges, resize the application, retarget if a second authorized device is available, close, and switch sidebar pages rapidly. Do not retain or document device identity or screen content.

Acceptance: no external window, no overlap outside workspace, no stale page buffer, thumbnail stream continues, and close returns to the grid.

- [ ] **Step 3: Update project evidence**

Record exact test counts/timings and aggregate native results. State explicitly that ADB fallback latency remains until the companion scrcpy compatibility plan is executed; do not claim 15/30 FPS here.

- [ ] **Step 4: Run post-documentation gates**

Repeat all commands from Step 1. Expected: all exit 0.

- [ ] **Step 5: Commit verified UI milestone**

```powershell
git add docs/PROJECT_STATUS.md docs/WORK_LOG.md
git commit -m "docs: verify compact floating phone control"
```

### Task 6: Hand off to the low-latency backend compatibility plan

**Files:**
- Reference: `docs/superpowers/plans/2026-07-13-scrcpy-compatibility-spike.md`

- [ ] **Step 1: Confirm the UI milestone is clean**

Run `git status --short`. Expected: no output.

- [ ] **Step 2: Execute the scrcpy compatibility spike**

Follow the companion plan exactly. Do not alter production transport selection until that plan has measured an official scrcpy build on the authorized Windows/device setup and produced a reviewed implementation plan for the selected protocol adapter.
