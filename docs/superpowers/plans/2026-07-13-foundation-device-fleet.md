# TOKSO BOT Foundation and Device Fleet Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a tested Windows desktop foundation that discovers and monitors multiple Android devices over USB and ADB Wi-Fi without blocking the UI.

**Architecture:** A small PySide6 desktop shell calls a device service through interfaces. The service parses ADB output into immutable domain objects, while a Qt background worker performs polling so the UI thread remains responsive. This milestone deliberately excludes workflow execution and app-specific automation; it establishes the device boundary those later plans consume.

**Tech Stack:** Python 3.12, PySide6, pytest, pytest-qt, Ruff, mypy, standard-library subprocess, Android Platform Tools (ADB)

---

## Milestone Sequence

This is plan 1 of the approved delivery sequence:

1. Foundation and device fleet — this plan.
2. Durable workflow engine and checkpoint state machine.
3. Android inspector, selector strategies, action recorder, and screenshot replay.
4. Kalodata catalog, asset store, product matching, and batch assignment.
5. Google Flow Beta action plugin.
6. TikTok Indonesia affiliate publishing plugin.
7. Multi-device end-to-end orchestration, recovery, and live-mode safeguards.

Each later milestone receives its own reviewed implementation plan after the preceding interfaces have been validated on a real device.

## File Map

- `pyproject.toml` — package metadata, runtime dependencies, and tool configuration.
- `src/toksobot/__init__.py` — package version.
- `src/toksobot/__main__.py` — `python -m toksobot` entry point.
- `src/toksobot/app.py` — QApplication creation and dependency wiring.
- `src/toksobot/devices/models.py` — immutable device status types.
- `src/toksobot/devices/adb_parser.py` — pure parser for `adb devices -l`.
- `src/toksobot/devices/adb_client.py` — subprocess boundary for ADB list/connect operations.
- `src/toksobot/devices/service.py` — device discovery use case and stable labels.
- `src/toksobot/ui/device_worker.py` — non-blocking Qt polling worker.
- `src/toksobot/ui/main_window.py` — first Devices dashboard.
- `tests/devices/` — parser, client, and service unit tests.
- `tests/ui/` — worker and window tests.
- `tests/fixtures/adb/` — deterministic ADB outputs.
- `AGENTS.md` — handoff rules for future AI/developer sessions.
- `README.md` — environment setup and first run.
- `docs/ARCHITECTURE.md` — current implemented boundaries.
- `docs/PROJECT_STATUS.md` — verified current state and next milestone.
- `docs/WORK_LOG.md` — chronological evidence-backed work log.

### Task 1: Establish the Python Package and Quality Gates

**Files:**
- Create: `README.md`
- Create: `pyproject.toml`
- Create: `src/toksobot/__init__.py`
- Create: `tests/test_package.py`

- [ ] **Step 1: Write the failing package smoke test**

```python
# tests/test_package.py
import toksobot


def test_package_exposes_version() -> None:
    assert toksobot.__version__ == "0.1.0"
```

- [ ] **Step 2: Run the test and verify the package does not exist**

Run: `python -m pytest tests/test_package.py -v`

Expected: collection fails with `ModuleNotFoundError: No module named 'toksobot'`.

- [ ] **Step 3: Add package configuration, minimal README, and version**

```markdown
# TOKSO BOT

TOKSO BOT is a Windows/Python project for resilient multi-device Android workflow automation.
The repository currently establishes the package foundation and development quality gates only.

The project is in foundation development; device and workflow features are not implemented yet.
```

```toml
# pyproject.toml
[build-system]
requires = ["hatchling>=1.27"]
build-backend = "hatchling.build"

[project]
name = "toksobot"
version = "0.1.0"
description = "Resilient multi-device Android workflow automation for Windows"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
  "PySide6>=6.8,<7",
]

[project.optional-dependencies]
dev = [
  "mypy>=1.15,<2",
  "pytest>=8.3,<9",
  "pytest-qt>=4.4,<5",
  "ruff>=0.9,<1",
]

[project.scripts]
toksobot = "toksobot.app:main"

[tool.hatch.build.targets.wheel]
packages = ["src/toksobot"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra"

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.mypy]
python_version = "3.12"
strict = true
packages = ["toksobot"]
```

```python
# src/toksobot/__init__.py
__version__ = "0.1.0"
```

- [ ] **Step 4: Install the editable package and run quality gates**

Run: `python -m pip install -e ".[dev]"`

Expected: installation completes with `Successfully installed toksobot-0.1.0`.

Run: `python -m pytest tests/test_package.py -v`

Expected: `1 passed`.

Run: `python -m ruff check . && python -m mypy src`

Expected: both commands exit 0.

- [ ] **Step 5: Commit the package foundation**

```powershell
git add pyproject.toml src/toksobot/__init__.py tests/test_package.py
git commit -m "build: establish Python project foundation"
```

### Task 2: Model and Parse ADB Device State

**Files:**
- Create: `src/toksobot/devices/__init__.py`
- Create: `src/toksobot/devices/models.py`
- Create: `src/toksobot/devices/adb_parser.py`
- Create: `tests/fixtures/adb/mixed_devices.txt`
- Create: `tests/devices/test_adb_parser.py`

- [ ] **Step 1: Add a fixture and failing parser tests**

```text
# tests/fixtures/adb/mixed_devices.txt
List of devices attached
R58M123ABCD            device product:a54x model:SM_A546E device:a54x transport_id:1
192.168.1.44:5555      device product:generic model:Pixel_7 device:panther transport_id:2
RF8N999ZZZZ            unauthorized usb:1-2 transport_id:3
emulator-5554          offline transport_id:4
```

```python
# tests/devices/test_adb_parser.py
from pathlib import Path

from toksobot.devices.adb_parser import parse_adb_devices
from toksobot.devices.models import ConnectionKind, DeviceState


def test_parse_adb_devices_preserves_state_and_metadata() -> None:
    output = Path("tests/fixtures/adb/mixed_devices.txt").read_text(encoding="utf-8")

    devices = parse_adb_devices(output)

    assert [device.serial for device in devices] == [
        "R58M123ABCD",
        "192.168.1.44:5555",
        "RF8N999ZZZZ",
        "emulator-5554",
    ]
    assert devices[0].model == "SM A546E"
    assert devices[0].state is DeviceState.ONLINE
    assert devices[0].connection is ConnectionKind.USB
    assert devices[1].connection is ConnectionKind.WIFI
    assert devices[2].state is DeviceState.UNAUTHORIZED
    assert devices[3].state is DeviceState.OFFLINE


def test_parse_adb_devices_ignores_noise_and_empty_lines() -> None:
    assert parse_adb_devices("* daemon started successfully *\n\nList of devices attached\n") == []
```

- [ ] **Step 2: Run the parser tests and verify imports fail**

Run: `python -m pytest tests/devices/test_adb_parser.py -v`

Expected: collection fails because `toksobot.devices.adb_parser` does not exist.

- [ ] **Step 3: Implement immutable device types and the pure parser**

```python
# src/toksobot/devices/__init__.py
"""Android device discovery and control boundaries."""
```

```python
# src/toksobot/devices/models.py
from dataclasses import dataclass, field
from enum import StrEnum


class DeviceState(StrEnum):
    ONLINE = "device"
    OFFLINE = "offline"
    UNAUTHORIZED = "unauthorized"
    UNKNOWN = "unknown"


class ConnectionKind(StrEnum):
    USB = "usb"
    WIFI = "wifi"
    EMULATOR = "emulator"


@dataclass(frozen=True, slots=True)
class AndroidDevice:
    serial: str
    state: DeviceState
    connection: ConnectionKind
    model: str = "Unknown"
    product: str | None = None
    transport_id: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)
```

```python
# src/toksobot/devices/adb_parser.py
from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState


def _connection_kind(serial: str) -> ConnectionKind:
    if serial.startswith("emulator-"):
        return ConnectionKind.EMULATOR
    if ":" in serial:
        return ConnectionKind.WIFI
    return ConnectionKind.USB


def _device_state(raw: str) -> DeviceState:
    try:
        return DeviceState(raw)
    except ValueError:
        return DeviceState.UNKNOWN


def parse_adb_devices(output: str) -> list[AndroidDevice]:
    devices: list[AndroidDevice] = []
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("List of devices", "*")):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, raw_state, *tokens = parts
        metadata = dict(token.split(":", 1) for token in tokens if ":" in token)
        devices.append(
            AndroidDevice(
                serial=serial,
                state=_device_state(raw_state),
                connection=_connection_kind(serial),
                model=metadata.get("model", "Unknown").replace("_", " "),
                product=metadata.get("product"),
                transport_id=metadata.get("transport_id"),
                metadata=metadata,
            )
        )
    return devices
```

- [ ] **Step 4: Run parser tests and static checks**

Run: `python -m pytest tests/devices/test_adb_parser.py -v`

Expected: `2 passed`.

Run: `python -m ruff check src/toksobot/devices tests/devices && python -m mypy src`

Expected: both commands exit 0.

- [ ] **Step 5: Commit ADB parsing**

```powershell
git add src/toksobot/devices tests/devices tests/fixtures/adb
git commit -m "feat: parse Android device fleet from ADB"
```

### Task 3: Add a Tested ADB Process Boundary

**Files:**
- Create: `src/toksobot/devices/adb_client.py`
- Create: `tests/devices/test_adb_client.py`

- [ ] **Step 1: Write failing ADB client tests with no real subprocess**

```python
# tests/devices/test_adb_client.py
import subprocess
from collections.abc import Sequence

import pytest

from toksobot.devices.adb_client import AdbClient, AdbCommandError


class FakeRunner:
    def __init__(self, result: subprocess.CompletedProcess[str]) -> None:
        self.result = result
        self.calls: list[Sequence[str]] = []

    def __call__(self, command: Sequence[str], **_: object) -> subprocess.CompletedProcess[str]:
        self.calls.append(command)
        return self.result


def test_list_devices_calls_adb_with_long_listing() -> None:
    runner = FakeRunner(subprocess.CompletedProcess([], 0, "List of devices attached\n", ""))
    client = AdbClient(runner=runner)

    assert client.list_devices() == []
    assert runner.calls == [["adb", "devices", "-l"]]


def test_connect_validates_endpoint_and_calls_adb() -> None:
    runner = FakeRunner(subprocess.CompletedProcess([], 0, "connected to 192.168.1.44:5555", ""))
    client = AdbClient(runner=runner)

    assert client.connect("192.168.1.44:5555") == "connected to 192.168.1.44:5555"
    assert runner.calls == [["adb", "connect", "192.168.1.44:5555"]]


def test_connect_rejects_non_tcp_endpoint() -> None:
    client = AdbClient()

    with pytest.raises(ValueError, match="IPv4:port"):
        client.connect("phone-name")


def test_failed_command_raises_sanitized_error() -> None:
    runner = FakeRunner(subprocess.CompletedProcess([], 1, "", "adb server unavailable"))
    client = AdbClient(runner=runner)

    with pytest.raises(AdbCommandError, match="adb server unavailable"):
        client.list_devices()
```

- [ ] **Step 2: Run tests and verify the client module is missing**

Run: `python -m pytest tests/devices/test_adb_client.py -v`

Expected: collection fails because `toksobot.devices.adb_client` does not exist.

- [ ] **Step 3: Implement the injectable ADB client**

```python
# src/toksobot/devices/adb_client.py
import re
import subprocess
from collections.abc import Callable, Sequence

from toksobot.devices.adb_parser import parse_adb_devices
from toksobot.devices.models import AndroidDevice

Runner = Callable[..., subprocess.CompletedProcess[str]]
_ENDPOINT = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}:\d{1,5}$")


class AdbCommandError(RuntimeError):
    pass


class AdbClient:
    def __init__(self, executable: str = "adb", runner: Runner = subprocess.run) -> None:
        self._executable = executable
        self._runner = runner

    def _run(self, arguments: Sequence[str], timeout: float = 10.0) -> str:
        command = [self._executable, *arguments]
        try:
            result = self._runner(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except FileNotFoundError as error:
            raise AdbCommandError("ADB executable was not found on PATH") from error
        except subprocess.TimeoutExpired as error:
            raise AdbCommandError(f"ADB command timed out after {timeout:g}s") from error
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "unknown ADB error").strip()
            raise AdbCommandError(detail)
        return result.stdout.strip()

    def list_devices(self) -> list[AndroidDevice]:
        return parse_adb_devices(self._run(["devices", "-l"]))

    def connect(self, endpoint: str) -> str:
        if not _ENDPOINT.fullmatch(endpoint):
            raise ValueError("Wi-Fi endpoint must use IPv4:port format")
        return self._run(["connect", endpoint], timeout=15.0)
```

- [ ] **Step 4: Verify client behavior**

Run: `python -m pytest tests/devices/test_adb_client.py -v`

Expected: `4 passed`.

Run: `python -m ruff check . && python -m mypy src`

Expected: both commands exit 0.

- [ ] **Step 5: Commit the process boundary**

```powershell
git add src/toksobot/devices/adb_client.py tests/devices/test_adb_client.py
git commit -m "feat: add safe ADB client boundary"
```

### Task 4: Build the Device Discovery Service

**Files:**
- Create: `src/toksobot/devices/service.py`
- Create: `tests/devices/test_service.py`

- [ ] **Step 1: Write failing service tests**

```python
# tests/devices/test_service.py
from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.devices.service import DeviceService


class StubClient:
    def __init__(self, devices: list[AndroidDevice]) -> None:
        self.devices = devices
        self.connected: list[str] = []

    def list_devices(self) -> list[AndroidDevice]:
        return self.devices

    def connect(self, endpoint: str) -> str:
        self.connected.append(endpoint)
        return f"connected to {endpoint}"


def test_discover_sorts_online_devices_before_problem_devices() -> None:
    client = StubClient(
        [
            AndroidDevice("B", DeviceState.OFFLINE, ConnectionKind.USB),
            AndroidDevice("A", DeviceState.ONLINE, ConnectionKind.WIFI, model="Pixel 7"),
        ]
    )

    fleet = DeviceService(client).discover()

    assert [device.serial for device in fleet] == ["A", "B"]


def test_connect_wifi_refreshes_the_fleet() -> None:
    device = AndroidDevice("192.168.1.44:5555", DeviceState.ONLINE, ConnectionKind.WIFI)
    client = StubClient([device])
    service = DeviceService(client)

    message, fleet = service.connect_wifi("192.168.1.44:5555")

    assert message == "connected to 192.168.1.44:5555"
    assert fleet == [device]
    assert client.connected == ["192.168.1.44:5555"]
```

- [ ] **Step 2: Run tests and verify the service is missing**

Run: `python -m pytest tests/devices/test_service.py -v`

Expected: collection fails because `toksobot.devices.service` does not exist.

- [ ] **Step 3: Implement the discovery use case behind a protocol**

```python
# src/toksobot/devices/service.py
from typing import Protocol

from toksobot.devices.models import AndroidDevice, DeviceState


class DeviceClient(Protocol):
    def list_devices(self) -> list[AndroidDevice]: ...

    def connect(self, endpoint: str) -> str: ...


class DeviceService:
    def __init__(self, client: DeviceClient) -> None:
        self._client = client

    def discover(self) -> list[AndroidDevice]:
        priority = {
            DeviceState.ONLINE: 0,
            DeviceState.UNAUTHORIZED: 1,
            DeviceState.OFFLINE: 2,
            DeviceState.UNKNOWN: 3,
        }
        return sorted(self._client.list_devices(), key=lambda item: (priority[item.state], item.serial))

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        message = self._client.connect(endpoint)
        return message, self.discover()
```

- [ ] **Step 4: Run service tests and all quality gates**

Run: `python -m pytest tests/devices -v`

Expected: all device tests pass.

Run: `python -m ruff check . && python -m mypy src`

Expected: both commands exit 0.

- [ ] **Step 5: Commit device discovery**

```powershell
git add src/toksobot/devices/service.py tests/devices/test_service.py
git commit -m "feat: add device fleet discovery service"
```

### Task 5: Poll Devices Without Blocking the Qt UI

**Files:**
- Create: `src/toksobot/ui/__init__.py`
- Create: `src/toksobot/ui/device_worker.py`
- Create: `tests/ui/test_device_worker.py`

- [ ] **Step 1: Write failing worker signal tests**

```python
# tests/ui/test_device_worker.py
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.ui.device_worker import DevicePollWorker


class SuccessfulService:
    def discover(self) -> list[AndroidDevice]:
        return [AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB)]


class FailingService:
    def discover(self) -> list[AndroidDevice]:
        raise RuntimeError("ADB unavailable")


def test_worker_emits_discovered_devices(qtbot: QtBot) -> None:
    worker = DevicePollWorker(SuccessfulService())

    with qtbot.waitSignal(worker.devices_ready, timeout=1000) as signal:
        worker.poll_once()

    assert signal.args[0][0].serial == "USB-1"


def test_worker_emits_readable_error(qtbot: QtBot) -> None:
    worker = DevicePollWorker(FailingService())

    with qtbot.waitSignal(worker.poll_failed, timeout=1000) as signal:
        worker.poll_once()

    assert signal.args == ["ADB unavailable"]
```

- [ ] **Step 2: Run tests and verify the worker module is missing**

Run: `python -m pytest tests/ui/test_device_worker.py -v`

Expected: collection fails because `toksobot.ui.device_worker` does not exist.

- [ ] **Step 3: Implement a Qt worker with a narrow service protocol**

```python
# src/toksobot/ui/__init__.py
"""TOKSO BOT desktop widgets and background workers."""
```

```python
# src/toksobot/ui/device_worker.py
from typing import Protocol

from PySide6.QtCore import QObject, Signal, Slot

from toksobot.devices.models import AndroidDevice


class DiscoveryService(Protocol):
    def discover(self) -> list[AndroidDevice]: ...


class DevicePollWorker(QObject):
    devices_ready = Signal(list)
    poll_failed = Signal(str)

    def __init__(self, service: DiscoveryService) -> None:
        super().__init__()
        self._service = service

    @Slot()
    def poll_once(self) -> None:
        try:
            self.devices_ready.emit(self._service.discover())
        except Exception as error:
            self.poll_failed.emit(str(error))
```

- [ ] **Step 4: Run worker tests**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_device_worker.py -v`

Expected: `2 passed`.

Run: `python -m ruff check . && python -m mypy src`

Expected: both commands exit 0.

- [ ] **Step 5: Commit the non-blocking worker boundary**

```powershell
git add src/toksobot/ui tests/ui/test_device_worker.py
git commit -m "feat: poll device fleet through Qt worker"
```

### Task 6: Create the First Devices Dashboard

**Files:**
- Create: `src/toksobot/ui/main_window.py`
- Create: `tests/ui/test_main_window.py`

- [ ] **Step 1: Write failing dashboard rendering tests**

```python
# tests/ui/test_main_window.py
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.ui.main_window import MainWindow


def test_window_renders_device_rows_and_summary(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    devices = [
        AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB, model="SM A546E"),
        AndroidDevice("192.168.1.44:5555", DeviceState.UNAUTHORIZED, ConnectionKind.WIFI),
    ]

    window.set_devices(devices)

    assert window.device_table.rowCount() == 2
    assert window.device_table.item(0, 1).text() == "SM A546E"
    assert window.device_table.item(1, 3).text() == "unauthorized"
    assert window.status_label.text() == "2 device(s) detected · 1 ready"


def test_window_shows_discovery_error(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    window.show_discovery_error("ADB executable was not found on PATH")

    assert window.status_label.text() == "ADB executable was not found on PATH"
```

- [ ] **Step 2: Run tests and verify the window module is missing**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_main_window.py -v`

Expected: collection fails because `toksobot.ui.main_window` does not exist.

- [ ] **Step 3: Implement the minimal device dashboard**

```python
# src/toksobot/ui/main_window.py
from PySide6.QtWidgets import (
    QHeaderView,
    QLabel,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from toksobot.devices.models import AndroidDevice, DeviceState


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("TOKSO BOT")
        self.resize(980, 600)
        self.refresh_button = QPushButton("Refresh Devices")
        self.status_label = QLabel("Device discovery has not run")
        self.device_table = QTableWidget(0, 4)
        self.device_table.setHorizontalHeaderLabels(["Serial", "Model", "Connection", "State"])
        self.device_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout = QVBoxLayout()
        layout.addWidget(self.refresh_button)
        layout.addWidget(self.status_label)
        layout.addWidget(self.device_table)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def set_devices(self, devices: list[AndroidDevice]) -> None:
        self.device_table.setRowCount(len(devices))
        for row, device in enumerate(devices):
            values = [device.serial, device.model, device.connection.value, device.state.value]
            for column, value in enumerate(values):
                self.device_table.setItem(row, column, QTableWidgetItem(value))
        ready = sum(device.state is DeviceState.ONLINE for device in devices)
        self.status_label.setText(f"{len(devices)} device(s) detected · {ready} ready")

    def show_discovery_error(self, message: str) -> None:
        self.status_label.setText(message)
```

- [ ] **Step 4: Run dashboard tests and all tests**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_main_window.py -v`

Expected: `2 passed`.

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v`

Expected: all tests pass.

- [ ] **Step 5: Commit the Devices dashboard**

```powershell
git add src/toksobot/ui/main_window.py tests/ui/test_main_window.py
git commit -m "feat: show Android fleet in desktop dashboard"
```

### Task 7: Wire the Desktop Application and Real Background Refresh

**Files:**
- Create: `src/toksobot/app.py`
- Create: `src/toksobot/__main__.py`
- Create: `tests/ui/test_app.py`

- [ ] **Step 1: Write a failing dependency-wiring test**

```python
# tests/ui/test_app.py
from toksobot.app import build_window


def test_build_window_connects_refresh_button(qtbot) -> None:  # type: ignore[no-untyped-def]
    window, controller = build_window()
    qtbot.addWidget(window)

    assert window.refresh_button.receivers(window.refresh_button.clicked) >= 1
    controller.shutdown()
```

- [ ] **Step 2: Run the wiring test and verify the app module is missing**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_app.py -v`

Expected: collection fails because `toksobot.app` does not exist.

- [ ] **Step 3: Implement app wiring with a dedicated QThread**

```python
# src/toksobot/app.py
import sys

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtWidgets import QApplication

from toksobot.devices.adb_client import AdbClient
from toksobot.devices.service import DeviceService
from toksobot.ui.device_worker import DevicePollWorker
from toksobot.ui.main_window import MainWindow


class DeviceController(QObject):
    request_poll = Signal()

    def __init__(self, window: MainWindow, service: DeviceService) -> None:
        super().__init__()
        self._thread = QThread()
        self._worker = DevicePollWorker(service)
        self._worker.moveToThread(self._thread)
        self.request_poll.connect(self._worker.poll_once)
        self._worker.devices_ready.connect(window.set_devices)
        self._worker.poll_failed.connect(window.show_discovery_error)
        window.refresh_button.clicked.connect(self.request_poll.emit)
        self._thread.start()

    def shutdown(self) -> None:
        self._thread.quit()
        self._thread.wait(3000)


def build_window() -> tuple[MainWindow, DeviceController]:
    window = MainWindow()
    controller = DeviceController(window, DeviceService(AdbClient()))
    return window, controller


def main() -> int:
    application = QApplication.instance() or QApplication(sys.argv)
    window, controller = build_window()
    application.aboutToQuit.connect(controller.shutdown)
    window.show()
    controller.request_poll.emit()
    return application.exec()
```

```python
# src/toksobot/__main__.py
from toksobot.app import main

raise SystemExit(main())
```

- [ ] **Step 4: Verify wiring and launch the application manually**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_app.py -v`

Expected: `1 passed` and no `QThread: Destroyed while thread is still running` message.

Run: `python -m toksobot`

Expected: TOKSO BOT opens, remains responsive, and shows the current ADB fleet after refresh. Close the window to finish the check.

- [ ] **Step 5: Commit the runnable desktop application**

```powershell
git add src/toksobot/app.py src/toksobot/__main__.py tests/ui/test_app.py
git commit -m "feat: run non-blocking TOKSO BOT device dashboard"
```

### Task 8: Add Wi-Fi Connection UI

**Files:**
- Modify: `src/toksobot/ui/main_window.py`
- Modify: `src/toksobot/app.py`
- Create: `tests/ui/test_wifi_connect.py`

- [ ] **Step 1: Write a failing Wi-Fi interaction test**

```python
# tests/ui/test_wifi_connect.py
from PySide6.QtCore import Qt

from toksobot.ui.main_window import MainWindow


def test_wifi_connect_emits_trimmed_endpoint(qtbot) -> None:  # type: ignore[no-untyped-def]
    window = MainWindow()
    qtbot.addWidget(window)
    window.wifi_endpoint.setText(" 192.168.1.44:5555 ")

    with qtbot.waitSignal(window.connect_wifi_requested, timeout=1000) as signal:
        qtbot.mouseClick(window.connect_wifi_button, Qt.MouseButton.LeftButton)

    assert signal.args == ["192.168.1.44:5555"]
```

- [ ] **Step 2: Run the test and verify Wi-Fi widgets are absent**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_wifi_connect.py -v`

Expected: failure because `MainWindow` has no `wifi_endpoint`.

- [ ] **Step 3: Add endpoint input and controller connection handling**

Add these imports and members to `src/toksobot/ui/main_window.py`:

```python
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLineEdit


class MainWindow(QMainWindow):
    connect_wifi_requested = Signal(str)

    def __init__(self) -> None:
        # Keep the existing constructor body, then create these widgets before
        # adding the device table to the existing vertical layout.
        self.wifi_endpoint = QLineEdit()
        self.wifi_endpoint.setPlaceholderText("192.168.1.44:5555")
        self.connect_wifi_button = QPushButton("Connect Wi-Fi")
        self.connect_wifi_button.clicked.connect(
            lambda: self.connect_wifi_requested.emit(self.wifi_endpoint.text().strip())
        )
        wifi_row = QHBoxLayout()
        wifi_row.addWidget(self.wifi_endpoint)
        wifi_row.addWidget(self.connect_wifi_button)
        layout.addLayout(wifi_row)
```

Extend `DeviceController` in `src/toksobot/app.py`:

```python
class WifiConnectWorker(DevicePollWorker):
    def connect_wifi(self, endpoint: str) -> None:
        try:
            _message, devices = self._service.connect_wifi(endpoint)  # type: ignore[attr-defined]
            self.devices_ready.emit(devices)
        except Exception as error:
            self.poll_failed.emit(str(error))


# In DeviceController.__init__, construct WifiConnectWorker instead of DevicePollWorker,
# declare request_wifi = Signal(str) on DeviceController, then connect:
self.request_wifi.connect(self._worker.connect_wifi)
window.connect_wifi_requested.connect(self.request_wifi.emit)
```

Before committing, remove the type-ignore by extending `DiscoveryService` in `device_worker.py` with:

```python
def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]: ...
```

and move `connect_wifi()` directly onto `DevicePollWorker` as a Qt slot:

```python
@Slot(str)
def connect_wifi(self, endpoint: str) -> None:
    try:
        _message, devices = self._service.connect_wifi(endpoint)
        self.devices_ready.emit(devices)
    except Exception as error:
        self.poll_failed.emit(str(error))
```

- [ ] **Step 4: Run the Wi-Fi test, full suite, and static checks**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_wifi_connect.py -v`

Expected: `1 passed`.

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v`

Expected: all tests pass.

Run: `python -m ruff check . && python -m mypy src`

Expected: both commands exit 0 with no remaining type-ignore for the Wi-Fi service.

- [ ] **Step 5: Commit Wi-Fi connection support**

```powershell
git add src/toksobot/ui/main_window.py src/toksobot/ui/device_worker.py src/toksobot/app.py tests/ui/test_wifi_connect.py
git commit -m "feat: connect Android devices over ADB Wi-Fi"
```

### Task 9: Create Durable Handoff Documentation

**Files:**
- Modify: `README.md`
- Create: `AGENTS.md`
- Create: `docs/ARCHITECTURE.md`
- Create: `docs/PROJECT_STATUS.md`
- Create: `docs/WORK_LOG.md`
- Create: `CHANGELOG.md`

- [ ] **Step 1: Add a failing documentation contract test**

```python
# tests/test_documentation.py
from pathlib import Path


def test_handoff_documents_exist_and_are_not_empty() -> None:
    paths = [
        "README.md",
        "AGENTS.md",
        "docs/ARCHITECTURE.md",
        "docs/PROJECT_STATUS.md",
        "docs/WORK_LOG.md",
        "CHANGELOG.md",
    ]
    for path in paths:
        content = Path(path).read_text(encoding="utf-8")
        assert len(content.strip()) >= 100, path
```

- [ ] **Step 2: Run the documentation test and verify files are absent**

Run: `python -m pytest tests/test_documentation.py -v`

Expected: failure on the first missing document.

- [ ] **Step 3: Write documents with verified milestone content**

Expand `README.md` to contain prerequisites (Windows, Python 3.12, ADB), editable installation, `adb devices -l`, test commands, and `python -m toksobot` launch instructions.

`AGENTS.md` must require future workers to read the approved design, current plan, project status, and work log; preserve user changes; use TDD; run tests/Ruff/mypy; update status/work log at handoff; and avoid storing credentials or bypassing CAPTCHA/OTP.

`docs/ARCHITECTURE.md` must document the implemented dependency direction:

```text
PySide6 UI -> DeviceController -> DeviceService protocol -> AdbClient -> adb.exe
                    |
                    +-> DevicePollWorker on QThread
```

It must also state that UI modules cannot call `subprocess` directly and domain parsers cannot import Qt.

`docs/PROJECT_STATUS.md` must list exact verified commands and results from this milestone, connected-device evidence, open blockers, and identify milestone 2 as the next planned work.

`docs/WORK_LOG.md` must start with a dated 2026-07-13 entry listing commits created by Tasks 1-8 and the verification performed. Do not claim a real device was connected unless `adb devices -l` showed it during execution.

`CHANGELOG.md` must contain an `Unreleased` section describing the device fleet foundation without claiming workflow or TikTok automation exists.

- [ ] **Step 4: Verify documentation and the complete milestone**

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v`

Expected: all tests pass, including the documentation contract.

Run: `python -m ruff check . && python -m mypy src && git diff --check`

Expected: all commands exit 0.

Run: `adb devices -l`

Expected: command succeeds. Record the exact fleet output in `docs/PROJECT_STATUS.md`; an empty fleet is a documented hardware/setup blocker, not a test failure.

- [ ] **Step 5: Commit and push the completed milestone**

```powershell
git add README.md AGENTS.md docs/ARCHITECTURE.md docs/PROJECT_STATUS.md docs/WORK_LOG.md CHANGELOG.md tests/test_documentation.py
git commit -m "docs: add durable TOKSO BOT project handoff"
git push origin main
```

## Milestone Completion Gate

Do not mark this plan complete until all of the following evidence exists:

- `python -m pytest -v` passes with the offscreen Qt platform.
- `python -m ruff check .` passes.
- `python -m mypy src` passes.
- `git diff --check` passes.
- `python -m toksobot` opens a responsive Devices dashboard on Windows.
- USB discovery shows the actual result of `adb devices -l`, even if the fleet is empty.
- ADB Wi-Fi endpoint validation is covered by tests; real Wi-Fi connection is recorded only if a device is available and configured.
- Documentation states what is verified versus still planned.
- All milestone commits are pushed to `origin/main`.
