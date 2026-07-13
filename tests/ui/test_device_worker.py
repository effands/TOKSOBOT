from PySide6.QtTest import QSignalSpy
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.ui.device_worker import DevicePollWorker


class SuccessfulService:
    def discover(self) -> list[AndroidDevice]:
        return [AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB)]

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        device = AndroidDevice(endpoint, DeviceState.ONLINE, ConnectionKind.WIFI)
        return f"connected to {endpoint}", [device]


class FailingService:
    def discover(self) -> list[AndroidDevice]:
        raise RuntimeError("ADB unavailable")

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        raise RuntimeError(f"could not connect to {endpoint}")


def test_worker_emits_discovered_devices(qtbot: QtBot) -> None:
    worker = DevicePollWorker(SuccessfulService())

    with qtbot.waitSignal(worker.devices_ready, timeout=1000) as signal:
        worker.poll_once()

    assert signal.args[0][0].serial == "USB-1"


def test_worker_emits_discovery_error_on_discovery_channel(qtbot: QtBot) -> None:
    worker = DevicePollWorker(FailingService())
    wifi_errors = QSignalSpy(worker.wifi_failed)

    with qtbot.waitSignal(worker.discovery_failed, timeout=1000) as signal:
        worker.poll_once()

    assert signal.args == ["ADB unavailable"]
    assert wifi_errors.count() == 0


def test_worker_emits_refreshed_devices_after_wifi_connect(qtbot: QtBot) -> None:
    worker = DevicePollWorker(SuccessfulService())
    order: list[str] = []
    devices_seen: list[list[AndroidDevice]] = []
    messages: list[str] = []
    worker.devices_ready.connect(
        lambda devices: (order.append("devices"), devices_seen.append(devices))
    )
    worker.connection_succeeded.connect(
        lambda message: (order.append("success"), messages.append(message))
    )
    worker.wifi_completed.connect(lambda: order.append("completed"))

    with qtbot.waitSignal(worker.wifi_completed, timeout=1000):
        worker.connect_wifi("192.168.1.44:5555")

    assert devices_seen[0][0].serial == "192.168.1.44:5555"
    assert messages == ["connected to 192.168.1.44:5555"]
    assert order == ["devices", "success", "completed"]


def test_worker_emits_wifi_connect_error(qtbot: QtBot) -> None:
    worker = DevicePollWorker(FailingService())
    completed = QSignalSpy(worker.wifi_completed)
    discovery_errors = QSignalSpy(worker.discovery_failed)

    with qtbot.waitSignal(worker.wifi_failed, timeout=1000) as signal:
        worker.connect_wifi("192.168.1.44:5555")

    assert signal.args == ["could not connect to 192.168.1.44:5555"]
    assert completed.count() == 1
    assert discovery_errors.count() == 0
