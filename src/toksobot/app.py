import os
import sys
from typing import cast

from PySide6.QtCore import QObject, QRect, QSettings, QThread, Signal, Slot
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication

from toksobot.devices.adb_client import AdbClient
from toksobot.devices.quick_workflow import QuickWorkflowExecutor
from toksobot.devices.service import DeviceService
from toksobot.screens.adb_transport import AdbScreenTransport
from toksobot.ui.control_wall import ScreenFleetController
from toksobot.ui.device_worker import DevicePollWorker, DiscoveryService
from toksobot.ui.main_window import MainWindow
from toksobot.ui.quick_workflow_worker import QuickWorkflowService, QuickWorkflowWorker
from toksobot.ui.theme_store import QSettingsThemeStore


class DeviceController(QObject):
    """Own the polling thread and coordinate its worker's Qt-thread lifetime."""

    request_poll = Signal()
    request_wifi = Signal(str)
    request_quick_workflow = Signal(str, str)

    def __init__(
        self,
        window: MainWindow,
        service: DiscoveryService,
        screen_fleet: ScreenFleetController | None = None,
        quick_workflow: QuickWorkflowService | None = None,
    ) -> None:
        super().__init__()
        self._window = window
        self._shutting_down = False
        self._wifi_in_flight = False
        self._screen_fleet = screen_fleet
        self._thread = QThread()
        self._worker = DevicePollWorker(service)
        self._worker.moveToThread(self._thread)
        self.request_poll.connect(self._worker.poll_once)
        self.request_wifi.connect(self._worker.connect_wifi)
        self._worker.devices_ready.connect(window.set_devices)
        self._worker.discovery_failed.connect(window.show_discovery_error)
        self._worker.wifi_failed.connect(window.show_wifi_error)
        self._worker.connection_succeeded.connect(window.show_connection_success)
        self._worker.wifi_completed.connect(self._finish_wifi_connect)
        # Qt destroys the worker in its affinity thread; the controller only retains its wrapper.
        self._thread.finished.connect(self._worker.deleteLater)
        window.refresh_button.clicked.connect(self.poll)
        window.connect_wifi_requested.connect(self.connect_wifi)
        self._thread.start()
        self._workflow_thread: QThread | None = None
        self._workflow_worker: QuickWorkflowWorker | None = None
        if quick_workflow is not None:
            self._workflow_thread = QThread()
            self._workflow_worker = QuickWorkflowWorker(quick_workflow)
            self._workflow_worker.moveToThread(self._workflow_thread)
            self.request_quick_workflow.connect(self._workflow_worker.run_once)
            self._workflow_worker.progress.connect(window.show_quick_workflow_progress)
            self._workflow_worker.succeeded.connect(window.show_quick_workflow_success)
            self._workflow_worker.failed.connect(window.show_quick_workflow_error)
            self._workflow_thread.finished.connect(self._workflow_worker.deleteLater)
            window.quick_workflow_requested.connect(self.run_quick_workflow)
            window.quick_workflow_stop_requested.connect(self.stop_quick_workflow)
            window.custom_workflow_saved.connect(self.reload_workflow_templates)
            self._workflow_thread.start()

    @property
    def is_running(self) -> bool:
        return self._thread.isRunning()

    @Slot()
    def poll(self) -> None:
        if not self._shutting_down:
            self.request_poll.emit()

    @Slot(str)
    def connect_wifi(self, endpoint: str) -> None:
        if self._shutting_down or self._wifi_in_flight:
            return
        self._wifi_in_flight = True
        self._window.set_wifi_connecting(True)
        self.request_wifi.emit(endpoint)

    @Slot()
    def _finish_wifi_connect(self) -> None:
        if self._shutting_down:
            return
        self._wifi_in_flight = False
        self._window.set_wifi_connecting(False)

    @Slot(str, str)
    def run_quick_workflow(self, serial: str, template_id: str) -> None:
        if self._shutting_down or self._workflow_worker is None:
            return
        self.request_quick_workflow.emit(serial, template_id)

    @Slot()
    def stop_quick_workflow(self) -> None:
        if self._shutting_down or self._workflow_thread is None:
            return
        if self._workflow_thread.isRunning():
            self._workflow_thread.requestInterruption()

    @Slot()
    def reload_workflow_templates(self) -> None:
        if self._shutting_down or self._workflow_worker is None:
            return
        executor = getattr(self._workflow_worker, "_service", None)
        if executor is not None:
            templates = executor.get_templates()
            self._window.set_workflow_templates(templates)

    def shutdown(self) -> None:
        if self._shutting_down:
            if self._thread.isRunning():
                self._thread.wait()
            return
        self._shutting_down = True
        if self._screen_fleet is not None:
            self._screen_fleet.shutdown()
        self._window.connect_wifi_requested.disconnect(self.connect_wifi)
        self.request_poll.disconnect(self._worker.poll_once)
        self.request_wifi.disconnect(self._worker.connect_wifi)
        if self._workflow_worker is not None and self._workflow_thread is not None:
            self._window.quick_workflow_requested.disconnect(self.run_quick_workflow)
            self._window.quick_workflow_stop_requested.disconnect(self.stop_quick_workflow)
            self.request_quick_workflow.disconnect(self._workflow_worker.run_once)
            self._workflow_thread.requestInterruption()
            self._workflow_thread.quit()
            self._workflow_thread.wait()
        self._thread.requestInterruption()
        self._thread.quit()
        self._thread.wait()


def build_window() -> tuple[MainWindow, DeviceController]:
    settings = QSettings("TOKSO BOT", "TOKSO BOT")
    window = MainWindow(QSettingsThemeStore(settings))
    adb = AdbClient()
    screen_fleet = ScreenFleetController(
        window.control_wall,
        transport_factory=lambda device: AdbScreenTransport(device.serial, adb),
    )
    window.devices_changed.connect(screen_fleet.set_devices)
    executor = QuickWorkflowExecutor(adb)
    window.set_workflow_templates(executor.get_templates())
    controller = DeviceController(
        window,
        DeviceService(adb),
        screen_fleet,
        executor,
    )
    return window, controller


def center_window(window: MainWindow, available_geometry: QRect | None = None) -> None:
    geometry = available_geometry
    if geometry is None:
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if screen is None:
            return
        geometry = screen.availableGeometry()
    frame = window.frameGeometry()
    frame.moveCenter(geometry.center())
    window.move(frame.topLeft())


def main() -> int:
    # Silence the annoying debugpy/VSCode DPI awareness warning
    os.environ["QT_LOGGING_RULES"] = "qt.qpa.window=false"

    instance = QApplication.instance()
    application = cast(QApplication, instance) if instance is not None else QApplication(sys.argv)
    window, controller = build_window()
    application.aboutToQuit.connect(controller.shutdown)
    window.show()
    center_window(window)
    controller.poll()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
