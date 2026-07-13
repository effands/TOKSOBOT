import threading
from unittest.mock import patch

from PySide6.QtCore import QRect, QThread
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from toksobot.app import DeviceController, build_window, center_window
from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.ui.control_wall import ControlWall
from toksobot.ui.main_window import MainWindow
from toksobot.ui.themes import DEFAULT_THEME


class RecordingService:
    def __init__(self) -> None:
        self.calls = 0
        self.discovery_thread: QThread | None = None
        self.wifi_calls: list[str] = []
        self.wifi_thread: QThread | None = None

    def discover(self) -> list[AndroidDevice]:
        self.calls += 1
        self.discovery_thread = QThread.currentThread()
        return [AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB)]

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        self.wifi_calls.append(endpoint)
        self.wifi_thread = QThread.currentThread()
        device = AndroidDevice(endpoint, DeviceState.ONLINE, ConnectionKind.WIFI)
        return f"connected to {endpoint}", [device]


class BlockingService:
    def __init__(self) -> None:
        self.started = threading.Event()
        self.release = threading.Event()

    def discover(self) -> list[AndroidDevice]:
        self.started.set()
        if not self.release.wait(timeout=5):
            raise RuntimeError("test discovery gate timed out")
        return []

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        return f"connected to {endpoint}", []


class BlockingWifiService:
    def __init__(self) -> None:
        self.started = threading.Event()
        self.release = threading.Event()
        self.calls: list[str] = []

    def discover(self) -> list[AndroidDevice]:
        return []

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        self.calls.append(endpoint)
        self.started.set()
        if not self.release.wait(timeout=5):
            raise RuntimeError("test Wi-Fi gate timed out")
        return f"connected to {endpoint}", []


class FailingWifiService:
    def discover(self) -> list[AndroidDevice]:
        return []

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        raise RuntimeError(f"failed to connect to {endpoint}")


class FailingDiscoveryService:
    def discover(self) -> list[AndroidDevice]:
        raise RuntimeError("ADB unavailable")

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        return f"connected to {endpoint}", []


def test_build_window_composes_persistent_theme_store(qtbot: QtBot) -> None:
    with patch("toksobot.app.QSettingsThemeStore") as store_type:
        store_type.return_value.load.return_value = DEFAULT_THEME
        window, controller = build_window()
        qtbot.addWidget(window)
        try:
            store_type.assert_called_once()
        finally:
            controller.shutdown()


def test_build_window_uses_one_canonical_dashboard_control_wall(qtbot: QtBot) -> None:
    window, controller = build_window()
    qtbot.addWidget(window)
    try:
        assert controller._screen_fleet is not None
        assert controller._screen_fleet._wall is window.dashboard_control_wall
        assert window.control_wall is window.dashboard_control_wall
        assert len(window.findChildren(ControlWall)) == 1
    finally:
        controller.shutdown()


def test_center_window_places_frame_in_available_screen_geometry(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    screen_geometry = QRect(120, 80, 1600, 900)

    center_window(window, screen_geometry)

    assert window.frameGeometry().center() == screen_geometry.center()


def test_refresh_button_requests_device_discovery(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    service = RecordingService()
    controller = DeviceController(window, service)

    try:
        window.refresh_button.click()

        qtbot.waitUntil(lambda: service.calls == 1)
        qtbot.waitUntil(lambda: window.device_table.rowCount() == 1)
    finally:
        controller.shutdown()


def test_discovery_runs_on_controller_worker_thread(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    service = RecordingService()
    gui_thread = QApplication.instance().thread()  # type: ignore[union-attr]
    controller = DeviceController(window, service)

    try:
        controller.poll()

        qtbot.waitUntil(lambda: service.discovery_thread is not None)
        assert service.discovery_thread is not gui_thread
        assert service.discovery_thread is not QThread.currentThread()
    finally:
        controller.shutdown()


def test_discovery_failure_clears_stale_fleet(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.set_devices(
        [AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB)]
    )
    controller = DeviceController(window, FailingDiscoveryService())

    try:
        controller.poll()

        qtbot.waitUntil(lambda: window.device_table.rowCount() == 0)
        assert window.status_label.text() == "Discovery failed: ADB unavailable"
    finally:
        controller.shutdown()


def test_wifi_connect_runs_on_controller_worker_thread(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    service = RecordingService()
    gui_thread = QApplication.instance().thread()  # type: ignore[union-attr]
    controller = DeviceController(window, service)

    try:
        window.wifi_endpoint.setText("192.168.1.44:5555")
        window.connect_wifi_button.click()

        qtbot.waitUntil(lambda: service.wifi_thread is not None)
        qtbot.waitUntil(lambda: window.device_table.rowCount() == 1)
        qtbot.waitUntil(window.connect_wifi_button.isEnabled)
        assert service.wifi_calls == ["192.168.1.44:5555"]
        assert service.wifi_thread is not gui_thread
        assert service.wifi_thread is not QThread.currentThread()
        assert window.status_label.text() == "connected to 192.168.1.44:5555"
    finally:
        controller.shutdown()


def test_shutdown_is_idempotent_and_ignores_later_poll_requests(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    service = RecordingService()
    controller = DeviceController(window, service)

    controller.shutdown()
    controller.shutdown()
    controller.poll()
    window.refresh_button.click()
    QApplication.processEvents()

    assert not controller.is_running
    assert service.calls == 0


def test_shutdown_ignores_later_wifi_connect_requests(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    service = RecordingService()
    controller = DeviceController(window, service)

    controller.shutdown()
    controller.connect_wifi("192.168.1.44:5555")
    window.connect_wifi_requested.emit("192.168.1.45:5555")
    QApplication.processEvents()

    assert not controller.is_running
    assert service.wifi_calls == []


def test_duplicate_wifi_requests_are_ignored_while_connect_is_in_flight(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    service = BlockingWifiService()
    controller = DeviceController(window, service)

    try:
        window.wifi_endpoint.setText("192.168.1.44:5555")
        window.connect_wifi_button.click()
        controller.connect_wifi("192.168.1.45:5555")
        window.connect_wifi_button.click()

        assert service.started.wait(timeout=1)
        assert not window.connect_wifi_button.isEnabled()
        assert service.calls == ["192.168.1.44:5555"]

        service.release.set()
        qtbot.waitUntil(window.connect_wifi_button.isEnabled)
        assert service.calls == ["192.168.1.44:5555"]
    finally:
        service.release.set()
        controller.shutdown()


def test_wifi_error_reenables_connect_button(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.set_devices(
        [AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB)]
    )
    controller = DeviceController(window, FailingWifiService())

    try:
        controller.connect_wifi("192.168.1.44:5555")

        qtbot.waitUntil(
            lambda: window.status_label.text()
            == "Wi-Fi connection failed: failed to connect to 192.168.1.44:5555"
        )
        qtbot.waitUntil(window.connect_wifi_button.isEnabled)
        assert window.device_table.rowCount() == 1
        assert window.device_table.item(0, 0).text() == "USB-1"
    finally:
        controller.shutdown()


def test_shutdown_waits_for_in_flight_wifi_connect(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    service = BlockingWifiService()
    controller = DeviceController(window, service)

    try:
        controller.connect_wifi("192.168.1.44:5555")
        assert service.started.wait(timeout=1)
        release_timer = threading.Timer(0.1, service.release.set)
        release_timer.start()

        controller.shutdown()

        release_timer.join(timeout=1)
        QApplication.processEvents()
        assert service.release.is_set()
        assert not controller.is_running
        assert not window.connect_wifi_button.isEnabled()
    finally:
        service.release.set()
        controller.shutdown()


def test_shutdown_waits_for_in_flight_discovery(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    service = BlockingService()
    controller = DeviceController(window, service)

    try:
        controller.poll()
        assert service.started.wait(timeout=1)
        release_timer = threading.Timer(0.1, service.release.set)
        release_timer.start()

        controller.shutdown()

        release_timer.join(timeout=1)
        assert service.release.is_set()
        assert not controller.is_running
    finally:
        service.release.set()
        controller.shutdown()
