# Premium Desktop UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a commercial-quality PySide6 application shell with a premium Device Fleet dashboard and three persistent, live-switching themes while preserving all verified device-controller behavior.

**Architecture:** Add a UI-only semantic theme registry and a small injected preference-store boundary, then compose reusable shell, navigation, metric, theme-card, and toast widgets into `MainWindow`. Existing public control attributes and controller signals remain compatible; device work continues through `DeviceController` and the worker/service boundary.

**Tech Stack:** Python 3.12, PySide6, Qt stylesheet tokens, `QSettings`, pytest, pytest-qt, Ruff, mypy

---

## File Map

- Create `src/toksobot/ui/themes.py`: theme identifiers, immutable palette records, registry, and stylesheet generation.
- Create `src/toksobot/ui/theme_store.py`: preference-store protocol and `QSettings` adapter.
- Create `src/toksobot/ui/components.py`: reusable navigation, metric, theme-card, and toast widgets.
- Modify `src/toksobot/ui/main_window.py`: premium shell, page routing, Device Fleet state, live theme application, and compatibility attributes.
- Modify `src/toksobot/app.py`: supply the production theme store during application composition.
- Create `tests/ui/test_themes.py`: semantic palette and stylesheet contracts.
- Create `tests/ui/test_theme_store.py`: persistence adapter behavior without real user settings.
- Create `tests/ui/test_premium_shell.py`: navigation, theme switching, summary, empty/error state, and component behavior.
- Modify `tests/ui/test_main_window.py`: retain the existing device-table contracts and add fleet-summary assertions.
- Modify `docs/PROJECT_STATUS.md`: verified premium UI state and explicit remaining limitations.
- Modify `docs/WORK_LOG.md`: exact RED/GREEN and final verification evidence.

### Task 1: Semantic Theme Registry

**Files:**
- Create: `src/toksobot/ui/themes.py`
- Create: `tests/ui/test_themes.py`

- [ ] **Step 1: Write the failing theme-registry tests**

```python
from toksobot.ui.themes import DEFAULT_THEME, THEMES, ThemeName, build_stylesheet


def test_registry_contains_three_named_themes_with_aurora_default() -> None:
    assert DEFAULT_THEME is ThemeName.OBSIDIAN_AURORA
    assert set(THEMES) == set(ThemeName)


def test_each_theme_builds_semantic_component_styles() -> None:
    for name in ThemeName:
        stylesheet = build_stylesheet(name)
        assert "QMainWindow" in stylesheet
        assert "#sidebar" in stylesheet
        assert "#primaryButton" in stylesheet
        assert "#statusSuccess" in stylesheet
        assert THEMES[name].accent in stylesheet
```

- [ ] **Step 2: Run the focused test and verify RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_themes.py -q`

Expected: FAIL during collection with `ModuleNotFoundError: No module named 'toksobot.ui.themes'`.

- [ ] **Step 3: Implement immutable theme names, palettes, and stylesheet generation**

```python
from dataclasses import dataclass
from enum import StrEnum


class ThemeName(StrEnum):
    OBSIDIAN_AURORA = "obsidian_aurora"
    MIDNIGHT_STEEL = "midnight_steel"
    ADAPTIVE_FROST = "adaptive_frost"


DEFAULT_THEME = ThemeName.OBSIDIAN_AURORA


@dataclass(frozen=True, slots=True)
class ThemePalette:
    display_name: str
    description: str
    background: str
    panel: str
    panel_elevated: str
    text: str
    text_muted: str
    border: str
    accent: str
    accent_hover: str
    success: str
    warning: str
    danger: str


THEMES: dict[ThemeName, ThemePalette] = {
    ThemeName.OBSIDIAN_AURORA: ThemePalette(
        "Obsidian Aurora", "Dark glass with violet and cyan energy", "#090B14",
        "rgba(19, 22, 39, 232)", "rgba(28, 32, 54, 242)", "#F4F6FF", "#98A2C3",
        "rgba(154, 140, 255, 90)", "#8B7CFF", "#A797FF", "#45E0B8", "#F5B94C", "#FF6B81",
    ),
    ThemeName.MIDNIGHT_STEEL: ThemePalette(
        "Midnight Steel", "Technical dark with electric blue clarity", "#071018",
        "rgba(11, 25, 37, 238)", "rgba(16, 35, 51, 246)", "#F2F8FF", "#8EA6B8",
        "rgba(55, 174, 255, 85)", "#29A8FF", "#58BBFF", "#38D8A0", "#F2B84B", "#FF657A",
    ),
    ThemeName.ADAPTIVE_FROST: ThemePalette(
        "Adaptive Frost", "Bright translucent surfaces with indigo focus", "#EAF0FA",
        "rgba(255, 255, 255, 225)", "rgba(255, 255, 255, 245)", "#172039", "#66708A",
        "rgba(86, 94, 170, 55)", "#5C59E8", "#706DF0", "#1B9D78", "#B97B18", "#D94C64",
    ),
}


def build_stylesheet(name: ThemeName) -> str:
    palette = THEMES[name]
    return f"""
    QMainWindow, QWidget#appRoot {{ background: {palette.background}; color: {palette.text}; }}
    QWidget#sidebar {{ background: {palette.panel}; border-right: 1px solid {palette.border}; }}
    QPushButton#primaryButton {{ background: {palette.accent}; color: #FFFFFF; }}
    QPushButton#primaryButton:hover {{ background: {palette.accent_hover}; }}
    QLabel#statusSuccess {{ color: {palette.success}; }}
    QLabel#statusWarning {{ color: {palette.warning}; }}
    QLabel#statusError {{ color: {palette.danger}; }}
    """
```

In the same `build_stylesheet()` return value, add explicit selectors for `#appRoot`, `#sidebar`,
`#brandMark`, `#navButton`, `#navButton:checked`, `#pageTitle`, `#pageSubtitle`, `#glassCard`,
`#metricCard`, `#metricValue`, `#metricTitle`, `QLineEdit`, `QTableWidget`, `QHeaderView::section`,
`QScrollBar`, `#themeCard`, `#themeCard:checked`, `#toast`, keyboard focus, hover, pressed, and
disabled states. Every color literal in those selectors must come from the selected palette except
for white text placed on the accent button.

- [ ] **Step 4: Run the focused test and verify GREEN**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_themes.py -q`

Expected: `2 passed`.

- [ ] **Step 5: Commit the theme registry**

```powershell
git add src/toksobot/ui/themes.py tests/ui/test_themes.py
git commit -m "feat: add premium UI theme registry"
```

### Task 2: Persistent Theme Preference Boundary

**Files:**
- Create: `src/toksobot/ui/theme_store.py`
- Create: `tests/ui/test_theme_store.py`

- [ ] **Step 1: Write failing persistence tests with an isolated temporary INI file**

```python
from pathlib import Path

from PySide6.QtCore import QSettings

from toksobot.ui.theme_store import QSettingsThemeStore
from toksobot.ui.themes import DEFAULT_THEME, ThemeName


def make_store(path: Path) -> QSettingsThemeStore:
    return QSettingsThemeStore(QSettings(str(path), QSettings.Format.IniFormat))


def test_store_defaults_and_round_trips_theme(tmp_path: Path) -> None:
    path = tmp_path / "appearance.ini"
    assert make_store(path).load() is DEFAULT_THEME
    make_store(path).save(ThemeName.MIDNIGHT_STEEL)
    assert make_store(path).load() is ThemeName.MIDNIGHT_STEEL


def test_store_falls_back_from_unknown_value(tmp_path: Path) -> None:
    settings = QSettings(str(tmp_path / "appearance.ini"), QSettings.Format.IniFormat)
    settings.setValue("appearance/theme", "unknown")
    settings.sync()
    assert QSettingsThemeStore(settings).load() is DEFAULT_THEME
```

- [ ] **Step 2: Run the focused test and verify RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_theme_store.py -q`

Expected: FAIL during collection because `toksobot.ui.theme_store` is absent.

- [ ] **Step 3: Implement the injected store protocol and QSettings adapter**

```python
from typing import Protocol

from PySide6.QtCore import QSettings

from toksobot.ui.themes import DEFAULT_THEME, ThemeName


class ThemeStore(Protocol):
    def load(self) -> ThemeName: ...
    def save(self, theme: ThemeName) -> None: ...


class QSettingsThemeStore:
    KEY = "appearance/theme"

    def __init__(self, settings: QSettings) -> None:
        self._settings = settings

    def load(self) -> ThemeName:
        value = self._settings.value(self.KEY, DEFAULT_THEME.value, type=str)
        try:
            return ThemeName(value)
        except ValueError:
            return DEFAULT_THEME

    def save(self, theme: ThemeName) -> None:
        self._settings.setValue(self.KEY, theme.value)
        self._settings.sync()
```

- [ ] **Step 4: Run the focused test and verify GREEN**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_theme_store.py -q`

Expected: `2 passed`.

- [ ] **Step 5: Commit the preference boundary**

```powershell
git add src/toksobot/ui/theme_store.py tests/ui/test_theme_store.py
git commit -m "feat: persist desktop theme preference"
```

### Task 3: Reusable Premium Components

**Files:**
- Create: `src/toksobot/ui/components.py`
- Create: `tests/ui/test_premium_shell.py`

- [ ] **Step 1: Write failing tests for navigation, metric, theme-card, and toast contracts**

```python
from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot

from toksobot.ui.components import MetricCard, NavButton, ThemeCard, Toast
from toksobot.ui.themes import ThemeName


def test_nav_button_exposes_page_and_checked_state(qtbot: QtBot) -> None:
    button = NavButton("Devices", "devices")
    qtbot.addWidget(button)
    button.setChecked(True)
    assert button.page_key == "devices"
    assert button.isChecked()


def test_metric_and_theme_card_have_accessible_text(qtbot: QtBot) -> None:
    metric = MetricCard("Ready", "0", "ready")
    card = ThemeCard(ThemeName.OBSIDIAN_AURORA)
    qtbot.addWidget(metric)
    qtbot.addWidget(card)
    metric.set_value("3")
    assert metric.value_label.text() == "3"
    assert card.accessibleName() == "Select Obsidian Aurora theme"


def test_toast_can_show_and_clear_message(qtbot: QtBot) -> None:
    toast = Toast()
    qtbot.addWidget(toast)
    toast.show_message("Devices refreshed", "success", timeout_ms=0)
    assert toast.text() == "Devices refreshed"
    assert toast.property("tone") == "success"
    toast.clear_message()
    assert toast.isHidden()
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_premium_shell.py -q`

Expected: FAIL during collection because `toksobot.ui.components` is absent.

- [ ] **Step 3: Implement focused reusable components**

```python
from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout

from toksobot.ui.themes import THEMES, ThemeName


class NavButton(QPushButton):
    def __init__(self, label: str, page_key: str) -> None:
        super().__init__(label)
        self.page_key = page_key
        self.setCheckable(True)
        self.setObjectName("navButton")


class MetricCard(QFrame):
    def __init__(self, title: str, value: str, tone: str) -> None:
        super().__init__()
        self.setObjectName("metricCard")
        self.setProperty("tone", tone)
        self.value_label = QLabel(value)
        self.value_label.setObjectName("metricValue")
        title_label = QLabel(title)
        title_label.setObjectName("metricTitle")
        layout = QVBoxLayout(self)
        layout.addWidget(title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)


class ThemeCard(QPushButton):
    selected = Signal(object)

    def __init__(self, theme: ThemeName) -> None:
        palette = THEMES[theme]
        super().__init__(f"{palette.display_name}\n{palette.description}")
        self.theme = theme
        self.setCheckable(True)
        self.setObjectName("themeCard")
        self.setAccessibleName(f"Select {palette.display_name} theme")
        self.clicked.connect(lambda: self.selected.emit(self.theme))


class Toast(QLabel):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("toast")
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.clear_message)
        self.hide()

    def show_message(self, message: str, tone: str, timeout_ms: int = 3200) -> None:
        self.setText(message)
        self.setProperty("tone", tone)
        self.style().unpolish(self)
        self.style().polish(self)
        self.show()
        if timeout_ms > 0:
            self._timer.start(timeout_ms)

    def clear_message(self) -> None:
        self._timer.stop()
        self.hide()
```

- [ ] **Step 4: Run component tests and verify GREEN**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_premium_shell.py -q`

Expected: `3 passed`.

- [ ] **Step 5: Commit reusable components**

```powershell
git add src/toksobot/ui/components.py tests/ui/test_premium_shell.py
git commit -m "feat: add reusable premium UI components"
```

### Task 4: Premium Shell and Navigation

**Files:**
- Modify: `src/toksobot/ui/main_window.py`
- Modify: `tests/ui/test_premium_shell.py`

- [ ] **Step 1: Add failing tests for the shell, default page, and navigation**

```python
from toksobot.ui.main_window import MainWindow


class MemoryThemeStore:
    def __init__(self, theme: ThemeName = ThemeName.OBSIDIAN_AURORA) -> None:
        self.theme = theme

    def load(self) -> ThemeName:
        return self.theme

    def save(self, theme: ThemeName) -> None:
        self.theme = theme


def test_shell_opens_device_fleet_and_navigates_to_settings(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)
    assert window.current_page_key == "devices"
    assert window.page_title.text() == "Device Fleet"
    window.nav_buttons["settings"].click()
    assert window.current_page_key == "settings"
    assert window.page_title.text() == "Settings"


def test_shell_exposes_truthful_unavailable_pages(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)
    window.nav_buttons["workflows"].click()
    assert "not implemented" in window.page_status.text().lower()
```

- [ ] **Step 2: Run the two tests and verify RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_premium_shell.py -q`

Expected: FAIL because `MainWindow` does not accept a theme store and has no shell navigation.

- [ ] **Step 3: Refactor MainWindow into the premium application shell**

Implement `MainWindow(theme_store: ThemeStore | None = None)` with:

```python
self.root = QWidget(objectName="appRoot")
self.sidebar = QWidget(objectName="sidebar")
self.page_title = QLabel("Device Fleet", objectName="pageTitle")
self.page_subtitle = QLabel("Connect, inspect, and prepare Android devices", objectName="pageSubtitle")
self.page_stack = QStackedWidget(objectName="pageStack")
self.nav_buttons: dict[str, NavButton] = {}
self._page_indexes: dict[str, int] = {}
self.current_page_key = "devices"
```

Create navigation entries for Dashboard, Devices, Workflows, Products, Runs, Logs, and Settings. Devices is the initial implemented page. Dashboard may show a compact verified-state overview. Workflows truthfully reports that the durable backend exists but the visual builder does not. Products, Runs, and Logs use styled roadmap/empty-state cards and never claim platform automation.

Add `_show_page(page_key: str)`, update the checked navigation button, page title/subtitle, stacked index, and `current_page_key`. Retain these existing public members exactly: `refresh_button`, `wifi_endpoint`, `connect_wifi_button`, `status_label`, `device_table`, and `connect_wifi_requested`.

- [ ] **Step 4: Run premium-shell and existing UI tests and verify GREEN**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_premium_shell.py tests/ui/test_main_window.py tests/ui/test_wifi_connect.py -q`

Expected: all selected tests pass.

- [ ] **Step 5: Commit the premium shell**

```powershell
git add src/toksobot/ui/main_window.py tests/ui/test_premium_shell.py
git commit -m "feat: build premium TOKSO BOT application shell"
```

### Task 5: Device Fleet Metrics and Operational States

**Files:**
- Modify: `src/toksobot/ui/main_window.py`
- Modify: `tests/ui/test_main_window.py`
- Modify: `tests/ui/test_premium_shell.py`

- [ ] **Step 1: Add failing fleet-summary and state tests**

```python
def test_window_updates_connected_ready_and_attention_metrics(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)
    window.set_devices([
        AndroidDevice("SAFE-USB", DeviceState.ONLINE, ConnectionKind.USB, model="Studio Phone"),
        AndroidDevice("SAFE-WIFI", DeviceState.UNAUTHORIZED, ConnectionKind.WIFI),
    ])
    assert window.connected_metric.value_label.text() == "2"
    assert window.ready_metric.value_label.text() == "1"
    assert window.attention_metric.value_label.text() == "1"
    assert not window.device_table.isHidden()


def test_empty_and_discovery_error_states_are_distinct(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)
    window.set_devices([])
    assert window.empty_state.text() == "No Android devices detected"
    window.show_discovery_error("ADB unavailable")
    assert window.empty_state.text() == "Device discovery failed"
    assert window.toast.property("tone") == "error"
```

- [ ] **Step 2: Run focused state tests and verify RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_main_window.py tests/ui/test_premium_shell.py -q`

Expected: FAIL because metric cards, empty state, and toast integration are absent.

- [ ] **Step 3: Implement fleet metrics, empty/error states, and busy feedback**

Build the Devices page from three `MetricCard` instances, a glass connection card, a table card, `empty_state`, and `toast`. In `set_devices()` compute:

```python
connected = len(devices)
ready = sum(device.state is DeviceState.ONLINE for device in devices)
attention = connected - ready
self.connected_metric.set_value(str(connected))
self.ready_metric.set_value(str(ready))
self.attention_metric.set_value(str(attention))
```

Populate the table using the existing column order and status strings. For an empty list, show the explicit empty state and hide only the table body. Discovery errors clear stale rows to preserve the verified current contract, reset metrics, show the error empty state, and emit an error toast. Wi-Fi errors preserve the current fleet. `set_wifi_connecting()` updates button enablement and text to `Connecting...`/`Connect Wi-Fi`. Add `set_discovery_busy(bool)` and connect it from controller polling in Task 7 only if lifecycle completion can be represented without changing the worker contract; otherwise keep refresh feedback to the existing non-blocking action state and avoid an incorrect indefinite spinner.

- [ ] **Step 4: Run all UI tests and verify GREEN**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui -q`

Expected: all UI tests pass.

- [ ] **Step 5: Commit Device Fleet visual states**

```powershell
git add src/toksobot/ui/main_window.py tests/ui/test_main_window.py tests/ui/test_premium_shell.py
git commit -m "feat: polish device fleet operational states"
```

### Task 6: Live Theme Selection and Settings Page

**Files:**
- Modify: `src/toksobot/ui/main_window.py`
- Modify: `tests/ui/test_premium_shell.py`

- [ ] **Step 1: Add failing tests for restored, live, and persisted themes**

```python
def test_window_restores_and_switches_theme_without_restart(qtbot: QtBot) -> None:
    store = MemoryThemeStore(ThemeName.MIDNIGHT_STEEL)
    window = MainWindow(store)
    qtbot.addWidget(window)
    assert window.current_theme is ThemeName.MIDNIGHT_STEEL
    window.theme_cards[ThemeName.ADAPTIVE_FROST].click()
    assert window.current_theme is ThemeName.ADAPTIVE_FROST
    assert store.theme is ThemeName.ADAPTIVE_FROST
    assert window.theme_cards[ThemeName.ADAPTIVE_FROST].isChecked()
    assert THEMES[ThemeName.ADAPTIVE_FROST].accent in window.styleSheet()


def test_exactly_one_theme_card_is_checked(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)
    window.theme_cards[ThemeName.MIDNIGHT_STEEL].click()
    assert [card.isChecked() for card in window.theme_cards.values()] == [False, True, False]
```

- [ ] **Step 2: Run the theme-selection tests and verify RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_premium_shell.py -q`

Expected: FAIL because Settings theme cards and `current_theme` are absent.

- [ ] **Step 3: Implement Settings/Appearance and immediate application**

Create one `ThemeCard` per `ThemeName` in enum order and store them in `theme_cards`. Use an exclusive `QButtonGroup`. Implement:

```python
def apply_theme(self, theme: ThemeName, *, persist: bool = True) -> None:
    self.current_theme = theme
    self.setStyleSheet(build_stylesheet(theme))
    self.theme_cards[theme].setChecked(True)
    if persist:
        self._theme_store.save(theme)
```

Load the store once during initialization and call `apply_theme(restored, persist=False)`. Theme-card selection calls `apply_theme(theme)` and shows a success toast. The Settings page contains a heading, explanatory text, three preview cards, and a privacy note explaining that only appearance preference is stored.

- [ ] **Step 4: Run theme and complete UI tests and verify GREEN**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_themes.py tests/ui/test_theme_store.py tests/ui -q`

Expected: all selected tests pass.

- [ ] **Step 5: Commit live theme selection**

```powershell
git add src/toksobot/ui/main_window.py tests/ui/test_premium_shell.py
git commit -m "feat: add live three-theme appearance settings"
```

### Task 7: Production Composition and Regression Safety

**Files:**
- Modify: `src/toksobot/app.py`
- Modify: `tests/ui/test_app.py`

- [ ] **Step 1: Add a failing composition test for the production QSettings store**

```python
from unittest.mock import patch

from toksobot.ui.theme_store import QSettingsThemeStore


def test_build_window_composes_persistent_theme_store(qtbot: QtBot) -> None:
    with patch("toksobot.app.QSettingsThemeStore") as store_type:
        window, controller = build_window()
        qtbot.addWidget(window)
        try:
            store_type.assert_called_once()
        finally:
            controller.shutdown()
```

- [ ] **Step 2: Run the focused composition test and verify RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_app.py::test_build_window_composes_persistent_theme_store -q`

Expected: FAIL because `build_window()` does not compose a theme store.

- [ ] **Step 3: Compose QSettings only at the application boundary**

```python
from PySide6.QtCore import QSettings

from toksobot.ui.theme_store import QSettingsThemeStore


def build_window() -> tuple[MainWindow, DeviceController]:
    settings = QSettings("TOKSO BOT", "TOKSO BOT")
    window = MainWindow(QSettingsThemeStore(settings))
    controller = DeviceController(window, DeviceService(AdbClient()))
    return window, controller
```

Preserve all controller connections, worker-thread behavior, serialized Wi-Fi requests, and deterministic shutdown.

- [ ] **Step 4: Run the full offscreen test suite and verify GREEN**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q`

Expected: full suite passes with no regressions.

- [ ] **Step 5: Commit production composition**

```powershell
git add src/toksobot/app.py tests/ui/test_app.py
git commit -m "feat: compose persistent UI appearance settings"
```

### Task 8: Visual Smoke Review and Documentation Handoff

**Files:**
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`

- [ ] **Step 1: Run an offscreen render smoke test**

Run a short Qt script that creates `MainWindow` with a memory theme store, populates only fictional devices, renders each theme to a temporary PNG outside the repository, and closes the window.

Expected: all three renders complete without Qt exceptions; no real device serial/model appears in the images.

- [ ] **Step 2: Inspect all three rendered themes visually**

Check shell hierarchy, sidebar contrast, card depth, table readability, focus/selection states, truncation, and Adaptive Frost readability. Correct visual defects through a new focused RED/GREEN test whenever the defect has a stable programmatic contract; otherwise make the smallest stylesheet/layout correction and re-render all themes.

- [ ] **Step 3: Update verified project documentation**

Add a dated status section that says the premium shell, Device Fleet UI, and three-theme Settings page are implemented and verified. Retain explicit limitations: visual workflow builder, Android actions, TikTok/Shopee/Google Labs actions, multi-device scheduler, and publishing automation remain unimplemented. Record exact test counts and command outputs in `docs/WORK_LOG.md`.

- [ ] **Step 4: Run the mandatory final verification gate**

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest
python -m ruff check .
python -m mypy src
git diff --check
```

Expected: pytest passes, Ruff reports `All checks passed!`, mypy reports no issues, and `git diff --check` exits 0.

- [ ] **Step 5: Review final diff and commit documentation**

```powershell
git diff --stat d11931b..HEAD
git diff --check d11931b..HEAD
git add docs/PROJECT_STATUS.md docs/WORK_LOG.md
git commit -m "docs: record premium desktop UI verification"
```

Expected: only intentional premium UI scope is present, sensitive device identifiers are absent, and the final documentation commit succeeds.
