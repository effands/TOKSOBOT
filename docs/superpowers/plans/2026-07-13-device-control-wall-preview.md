# Device Control Wall Preview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver the first working Device Control Wall vertical slice with real ADB screen previews, compact and focused control, adaptive refresh, and safe leader-follower command broadcast.

**Architecture:** Add Qt-free screen/control values and protocols, an ADB fallback adapter behind the existing subprocess boundary, and per-device Qt workers that poll frames independently. The premium Devices page gains Fleet Table and Control Wall modes; preview widgets render frames and emit normalized commands while a coordinator fans commands out only to eligible group members.

**Tech Stack:** Python 3.12, PySide6, ADB `exec-out screencap`, immutable domain values, pytest, pytest-qt, Ruff, mypy

---

## Scope Boundary

This plan is the first testable slice of the approved Device Control Wall specification. It delivers
real preview and control immediately through the specified ADB fallback because `scrcpy` is not
installed in the current Windows environment. It also adds an explicit scrcpy dependency resolver
and primary/fallback selection state. A later plan will implement the embedded scrcpy server/video
protocol needed for high-FPS primary streaming; this slice never claims fallback polling is scrcpy.

## File Map

- Create `src/toksobot/screens/models.py`: immutable screen, frame, command, and health values.
- Create `src/toksobot/screens/geometry.py`: letterbox mapping and normalized coordinate projection.
- Create `src/toksobot/screens/protocols.py`: Qt-free preview/control transport protocols.
- Create `src/toksobot/screens/adb_transport.py`: validated ADB screenshot and input fallback adapter.
- Create `src/toksobot/screens/group.py`: eligibility decisions and non-blocking group fan-out.
- Create `src/toksobot/ui/screen_worker.py`: independent Qt polling worker per device.
- Create `src/toksobot/ui/device_preview.py`: aspect-ratio preview card and focused controller.
- Create `src/toksobot/ui/control_wall.py`: responsive grid, mode toolbar, selection, and focus host.
- Modify `src/toksobot/devices/adb_client.py`: expose guarded binary-output execution through the sole subprocess boundary.
- Modify `src/toksobot/ui/main_window.py`: add Fleet Table/Control Wall switch and session lifecycle hooks.
- Modify `src/toksobot/app.py`: compose and shut down the preview coordinator.
- Create `tests/screens/`: domain, geometry, fallback transport, and group tests.
- Create `tests/ui/test_device_preview.py`: compact/focus input and rendering tests.
- Create `tests/ui/test_control_wall.py`: wall grid, modes, and lifecycle tests.
- Modify `docs/ARCHITECTURE.md`, `docs/PROJECT_STATUS.md`, and `docs/WORK_LOG.md`: verified behavior and limitations.

### Task 1: Screen and Command Domain

**Files:**
- Create: `src/toksobot/screens/__init__.py`
- Create: `src/toksobot/screens/models.py`
- Create: `src/toksobot/screens/geometry.py`
- Test: `tests/screens/test_models.py`
- Test: `tests/screens/test_geometry.py`

- [ ] **Step 1: Write failing immutable-value and coordinate tests**

```python
from toksobot.screens.geometry import content_rect, normalize_point, project_point
from toksobot.screens.models import PointerAction, PointerCommand, ScreenSize


def test_pointer_command_requires_normalized_coordinates() -> None:
    command = PointerCommand(PointerAction.DOWN, 0.25, 0.75)
    assert command.x == 0.25


def test_letterbox_rejects_points_outside_device_content() -> None:
    rect = content_rect(300, 300, ScreenSize(1080, 1920))
    assert normalize_point(10, 150, rect) is None
    normalized = normalize_point(rect.center().x(), rect.center().y(), rect)
    assert normalized == (0.5, 0.5)


def test_normalized_point_projects_to_follower_resolution() -> None:
    assert project_point(0.5, 0.25, ScreenSize(720, 1280)) == (360, 320)
```

- [ ] **Step 2: Run RED**

Run: `python -m pytest tests/screens/test_models.py tests/screens/test_geometry.py -q`

Expected: collection fails because `toksobot.screens` does not exist.

- [ ] **Step 3: Implement exact immutable values and pure mapping helpers**

```python
from dataclasses import dataclass
from enum import StrEnum


class PointerAction(StrEnum):
    DOWN = "down"
    MOVE = "move"
    UP = "up"


@dataclass(frozen=True, slots=True)
class ScreenSize:
    width: int
    height: int

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("screen dimensions must be positive")


@dataclass(frozen=True, slots=True)
class PointerCommand:
    action: PointerAction
    x: float
    y: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.x <= 1.0 or not 0.0 <= self.y <= 1.0:
            raise ValueError("pointer coordinates must be normalized")
```

Add `NavigationCommand`, `SwipeCommand`, `ScreenFrame`, `SessionHealth`, `Orientation`, and
`StreamMode` with validation. Implement `content_rect()`, `normalize_point()`, and `project_point()`
using integer-safe aspect-ratio math and rejecting letterbox input.

- [ ] **Step 4: Run GREEN and static checks**

Run: `python -m pytest tests/screens/test_models.py tests/screens/test_geometry.py -q`

Run: `python -m ruff check src/toksobot/screens tests/screens; python -m mypy src/toksobot/screens`

Expected: focused tests pass and both static checks succeed.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/screens tests/screens
git commit -m "feat: add screen control domain values"
```

### Task 2: Guarded Binary ADB Boundary and Fallback Transport

**Files:**
- Modify: `src/toksobot/devices/adb_client.py`
- Create: `src/toksobot/screens/protocols.py`
- Create: `src/toksobot/screens/adb_transport.py`
- Test: `tests/devices/test_adb_client.py`
- Test: `tests/screens/test_adb_transport.py`

- [ ] **Step 1: Write failing binary screenshot and command tests**

```python
def test_capture_decodes_png_without_exposing_subprocess_to_ui() -> None:
    runner = RecordingBinaryRunner(PNG_BYTES)
    transport = AdbScreenTransport("SAFE-DEVICE", runner)
    frame = transport.capture()
    assert frame.png_bytes == PNG_BYTES
    assert runner.calls == [("SAFE-DEVICE", ("exec-out", "screencap", "-p"))]


def test_pointer_tap_projects_normalized_coordinates() -> None:
    runner = RecordingBinaryRunner(PNG_BYTES, size=ScreenSize(1080, 1920))
    transport = AdbScreenTransport("SAFE-DEVICE", runner)
    transport.send(PointerCommand(PointerAction.DOWN, 0.5, 0.25))
    transport.send(PointerCommand(PointerAction.UP, 0.5, 0.25))
    assert runner.shell_calls == [("input", "tap", "540", "480")]
```

- [ ] **Step 2: Run RED**

Run: `python -m pytest tests/devices/test_adb_client.py tests/screens/test_adb_transport.py -q`

Expected: tests fail because binary execution and `AdbScreenTransport` are absent.

- [ ] **Step 3: Extend only the ADB client subprocess boundary**

Add a guarded `run_bytes(serial, arguments, timeout)` method using the same executable resolution,
serial validation, timeout, startup flags, and categorical errors as text commands. It returns copied
bytes and never logs command output.

Define Qt-free protocols:

```python
class ScreenTransport(Protocol):
    def capture(self) -> ScreenFrame: ...
    def send(self, command: DeviceCommand) -> None: ...
    def close(self) -> None: ...
```

Implement `AdbScreenTransport` with `exec-out screencap -p`, cached `wm size`, tap from a completed
down/up pair, swipe from pointer movement, and Home/Back/Recent keyevents. Reject text and clipboard
commands in this first slice with a stable `UnsupportedScreenCommand`; the UI disables unsupported
buttons instead of pretending success.

- [ ] **Step 4: Run GREEN and static checks**

Run: `python -m pytest tests/devices/test_adb_client.py tests/screens/test_adb_transport.py -q`

Run: `python -m ruff check src/toksobot/devices/adb_client.py src/toksobot/screens; python -m mypy src`

Expected: focused tests pass and static checks succeed.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/devices/adb_client.py src/toksobot/screens tests/devices/test_adb_client.py tests/screens/test_adb_transport.py
git commit -m "feat: add guarded ADB screen fallback"
```

### Task 3: Session State, Adaptive Polling, and Group Eligibility

**Files:**
- Create: `src/toksobot/screens/session.py`
- Create: `src/toksobot/screens/group.py`
- Test: `tests/screens/test_session.py`
- Test: `tests/screens/test_group.py`

- [ ] **Step 1: Write failing independent-session and fan-out tests**

```python
def test_latest_frame_replaces_stale_frame() -> None:
    buffer = LatestFrameBuffer()
    buffer.put(frame(1))
    buffer.put(frame(2))
    assert buffer.take().sequence == 2
    assert buffer.take() is None


def test_group_skips_orientation_and_health_mismatch() -> None:
    decision = decide_group_targets(leader_state(), [ready_follower(), landscape_follower(), offline_follower()])
    assert [target.alias for target in decision.eligible] == ["ready"]
    assert decision.skipped == {"landscape": "orientation mismatch", "offline": "offline"}
```

- [ ] **Step 2: Run RED**

Run: `python -m pytest tests/screens/test_session.py tests/screens/test_group.py -q`

Expected: imports fail because session/group modules are absent.

- [ ] **Step 3: Implement bounded latest-frame state and group policy**

Implement `LatestFrameBuffer` with one locked optional frame, `AdaptiveRatePolicy` returning 8 FPS
for visible cards, 2 FPS for background cards, and 1 FPS for ADB fallback when capture duration
requires it. Add immutable `GroupMemberState`, `GroupDecision`, and pure `decide_group_targets()`.

Implement `GroupBroadcaster` over a mapping of `CommandSink` protocols. It sends to eligible sinks
independently, records categorical failures by alias, and never includes raw identifiers or command
payload text in its result.

- [ ] **Step 4: Run GREEN**

Run: `python -m pytest tests/screens/test_session.py tests/screens/test_group.py -q`

Expected: focused tests pass.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/screens/session.py src/toksobot/screens/group.py tests/screens/test_session.py tests/screens/test_group.py
git commit -m "feat: add adaptive screen sessions and group policy"
```

### Task 4: Independent Qt Preview Workers

**Files:**
- Create: `src/toksobot/ui/screen_worker.py`
- Test: `tests/ui/test_screen_worker.py`

- [ ] **Step 1: Write failing worker lifecycle tests**

```python
def test_worker_emits_frame_and_reschedules(qtbot: QtBot) -> None:
    transport = FakeTransport([frame(1)])
    worker = ScreenPollWorker(transport, interval_ms=125)
    with qtbot.waitSignal(worker.frame_ready, timeout=1000):
        worker.poll_once()
    assert transport.capture_calls == 1


def test_worker_failure_is_categorical_and_does_not_include_identifier(qtbot: QtBot) -> None:
    worker = ScreenPollWorker(FailingTransport("PRIVATE-ID"), interval_ms=1000)
    with qtbot.waitSignal(worker.failed, timeout=1000) as signal:
        worker.poll_once()
    assert signal.args == ["screen capture failed"]
```

- [ ] **Step 2: Run RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_screen_worker.py -q`

Expected: module import fails.

- [ ] **Step 3: Implement worker and controller ownership**

`ScreenPollWorker` runs capture and control on its affinity `QThread`. `ScreenSessionController` owns
one thread/worker per selected device, exposes Qt signals for frame/status, changes polling interval,
serializes commands, and performs idempotent shutdown. Threads are never created by preview cards.

- [ ] **Step 4: Run GREEN and existing worker regression tests**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_screen_worker.py tests/ui/test_device_worker.py tests/ui/test_app.py -q`

Expected: all selected tests pass.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/ui/screen_worker.py tests/ui/test_screen_worker.py
git commit -m "feat: add isolated screen preview workers"
```

### Task 5: Preview Card and Focus Controller

**Files:**
- Create: `src/toksobot/ui/device_preview.py`
- Modify: `src/toksobot/ui/themes.py`
- Test: `tests/ui/test_device_preview.py`

- [ ] **Step 1: Write failing rendering and input tests**

```python
def test_card_preserves_frame_aspect_ratio(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.set_frame(fake_png(108, 192))
    assert card.screen_surface.content_aspect_ratio == 108 / 192


def test_double_click_requests_focus(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    with qtbot.waitSignal(card.focus_requested, timeout=1000):
        qtbot.mouseDClick(card.screen_surface, Qt.MouseButton.LeftButton)


def test_letterbox_click_emits_no_command(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.resize(300, 300)
    card.set_frame(fake_png(108, 192))
    spy = QSignalSpy(card.command_requested)
    qtbot.mouseClick(card.screen_surface, Qt.MouseButton.LeftButton, pos=QPoint(5, 150))
    assert spy.count() == 0
```

- [ ] **Step 2: Run RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_device_preview.py -q`

Expected: module import fails.

- [ ] **Step 3: Implement themed card and focus panel**

Create `ScreenSurface` that decodes validated PNG bytes into `QPixmap`, paints into a calculated
content rectangle, and emits normalized pointer commands. `DevicePreviewCard` adds alias, status,
FPS, fallback badge, group checkbox, pause, and reconnect intent. `FocusController` reuses the same
surface and provides Back, Home, Recent, screenshot, reconnect, fullscreen, and close actions.

Add semantic QSS selectors for cards, selected/group states, screen letterbox, status overlays, and
focus toolbar across all three themes.

- [ ] **Step 4: Run GREEN and UI regressions**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_device_preview.py tests/ui/test_premium_shell.py tests/ui/test_themes.py -q`

Expected: selected tests pass.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/ui/device_preview.py src/toksobot/ui/themes.py tests/ui/test_device_preview.py
git commit -m "feat: add compact and focused device preview controls"
```

### Task 6: Control Wall Integration and Real Preview

**Files:**
- Create: `src/toksobot/ui/control_wall.py`
- Modify: `src/toksobot/ui/main_window.py`
- Modify: `src/toksobot/app.py`
- Test: `tests/ui/test_control_wall.py`
- Modify: `tests/ui/test_app.py`

- [ ] **Step 1: Write failing wall integration tests**

```python
def test_devices_page_switches_between_table_and_control_wall(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.control_wall_button.click()
    assert window.devices_stack.currentWidget() is window.control_wall


def test_discovered_devices_create_preview_cards_without_duplicates(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.set_devices([safe_device(), safe_device()])
    assert window.control_wall.card_count == 1


def test_focus_request_opens_large_controller(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    card = wall.add_device(safe_device())
    card.focus_requested.emit()
    assert wall.focus_controller.isVisible()
```

- [ ] **Step 2: Run RED**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_control_wall.py -q`

Expected: imports or attributes fail.

- [ ] **Step 3: Integrate the wall without changing device discovery ownership**

Add `Fleet Table` and `Control Wall` segmented buttons and a `devices_stack`. `set_devices()` updates
both the existing table and wall membership. `ScreenFleetController` receives device snapshots,
starts one preview session per online device, stops removed devices, maps frame/status signals to
cards, routes individual commands, and performs group eligibility/broadcast.

`build_window()` composes the screen controller using `AdbScreenTransport`; shutdown stops screen
sessions before the existing device worker. When a scrcpy executable is unavailable, every active
card displays `ADB FALLBACK` rather than claiming high-FPS primary mode.

- [ ] **Step 4: Run UI suite and full offscreen suite**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui -q`

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q`

Expected: all tests pass and existing refresh/Wi-Fi behavior remains unchanged.

- [ ] **Step 5: Commit**

```powershell
git add src/toksobot/ui/control_wall.py src/toksobot/ui/main_window.py src/toksobot/app.py tests/ui
git commit -m "feat: integrate live device control wall"
```

### Task 7: Dependency Resolution, Visual Review, Real-Device Smoke, and Handoff

**Files:**
- Create: `src/toksobot/screens/dependencies.py`
- Test: `tests/screens/test_dependencies.py`
- Modify: `docs/ARCHITECTURE.md`
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`

- [ ] **Step 1: Write failing explicit resolver tests**

```python
def test_missing_scrcpy_selects_named_fallback() -> None:
    result = resolve_screen_backend(which=lambda _name: None)
    assert result.primary_available is False
    assert result.active_backend == "adb_fallback"
    assert result.operator_message == "scrcpy unavailable · using ADB fallback"
```

- [ ] **Step 2: Run RED, then implement resolver and GREEN**

Run: `python -m pytest tests/screens/test_dependencies.py -q`

Implement a pure resolver over injected executable lookup. It never downloads or installs software,
never guesses paths, and exposes truthful primary/fallback availability to the UI.

Run: `python -m pytest tests/screens/test_dependencies.py -q`

Expected: focused test passes.

- [ ] **Step 3: Perform native Windows visual review with synthetic frames**

Render Fleet Table, two-card Control Wall, ten-card Control Wall, and Focus Controller under all
three themes using synthetic identities and frames. Store temporary PNGs outside the repository.
Inspect aspect ratios, grid reflow, text truncation, fallback/error overlays, selection, group state,
and focus controls. Correct stable defects through focused RED/GREEN tests.

- [ ] **Step 4: Perform one authorized-device smoke test**

Use aggregate-only ADB discovery. Launch the GUI without a console, open Control Wall, confirm one
real preview frame arrives, and exercise a non-destructive navigation action only when the operator's
current device state makes it safe. Do not retain screenshots, identifiers, model names, foreground
content, or command payloads.

- [ ] **Step 5: Update documentation with exact verified boundaries**

Record the implemented ADB fallback preview/control, independent workers, compact/focus UI, group
policy, installed dependency state, real-device aggregate evidence, and explicit limitation that the
embedded scrcpy primary transport remains unimplemented until its next plan.

- [ ] **Step 6: Run the mandatory final gate**

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest
python -m ruff check .
python -m mypy src
git diff --check
```

Expected: all commands succeed.

- [ ] **Step 7: Commit documentation**

```powershell
git add src/toksobot/screens/dependencies.py tests/screens/test_dependencies.py docs/ARCHITECTURE.md docs/PROJECT_STATUS.md docs/WORK_LOG.md
git commit -m "docs: record control wall preview verification"
```
