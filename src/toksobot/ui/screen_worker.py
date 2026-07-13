import time
from collections.abc import Callable

from PySide6.QtCore import QEventLoop, QObject, QThread, QTimer, Signal, Slot

from toksobot.screens.models import DeviceCommand
from toksobot.screens.protocols import ScreenTransport


class ScreenPollWorker(QObject):
    frame_ready = Signal(object, float)
    failed = Signal(str)
    command_completed = Signal()
    command_failed = Signal(str)
    shutdown_completed = Signal()

    def __init__(
        self,
        transport: ScreenTransport,
        *,
        interval_ms: int = 1000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__()
        if interval_ms <= 0:
            raise ValueError("poll interval must be positive")
        self._transport = transport
        self._interval_ms = interval_ms
        self._clock = clock
        self._timer: QTimer | None = None
        self._closed = False

    @Slot()
    def start(self) -> None:
        if self._closed or self._timer is not None:
            return
        self._timer = QTimer(self)
        self._timer.setInterval(self._interval_ms)
        self._timer.timeout.connect(self.poll_once)
        self._timer.start()
        self.poll_once()

    @Slot()
    def poll_once(self) -> None:
        if self._closed:
            return
        started_at = self._clock()
        try:
            frame = self._transport.capture()
        except Exception:
            self.failed.emit("screen capture failed")
            return
        duration = max(0.0, self._clock() - started_at)
        self.frame_ready.emit(frame, duration)

    @Slot(object)
    def send_command(self, command: DeviceCommand) -> None:
        if self._closed:
            self.command_failed.emit("screen session closed")
            return
        try:
            self._transport.send(command)
        except Exception:
            self.command_failed.emit("command failed")
        else:
            self.command_completed.emit()

    @Slot(int)
    def set_interval(self, interval_ms: int) -> None:
        if interval_ms <= 0:
            return
        self._interval_ms = interval_ms
        if self._timer is not None:
            self._timer.setInterval(interval_ms)

    @Slot()
    def shutdown(self) -> None:
        if self._closed:
            self.shutdown_completed.emit()
            return
        self._closed = True
        if self._timer is not None:
            self._timer.stop()
        self._transport.close()
        self.shutdown_completed.emit()


class ScreenSessionController(QObject):
    """Own one isolated worker thread for a single Android screen session."""

    frame_ready = Signal(object, float)
    failed = Signal(str)
    command_failed = Signal(str)
    request_command = Signal(object)
    request_interval = Signal(int)
    request_shutdown = Signal()

    def __init__(self, transport: ScreenTransport, *, interval_ms: int = 1000) -> None:
        super().__init__()
        self._thread = QThread(self)
        self._worker = ScreenPollWorker(transport, interval_ms=interval_ms)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.start)
        self.request_command.connect(self._worker.send_command)
        self.request_interval.connect(self._worker.set_interval)
        self.request_shutdown.connect(self._worker.shutdown)
        self._worker.frame_ready.connect(self.frame_ready)
        self._worker.failed.connect(self.failed)
        self._worker.command_failed.connect(self.command_failed)
        self._thread.finished.connect(self._worker.deleteLater)
        self._shutting_down = False

    @property
    def is_running(self) -> bool:
        return self._thread.isRunning()

    def start(self) -> None:
        if not self._shutting_down and not self._thread.isRunning():
            self._thread.start()

    def send(self, command: DeviceCommand) -> None:
        if not self._shutting_down:
            self.request_command.emit(command)

    def set_interval(self, interval_ms: int) -> None:
        if not self._shutting_down:
            self.request_interval.emit(interval_ms)

    def shutdown(self) -> None:
        if self._shutting_down:
            if self._thread.isRunning():
                self._thread.wait()
            return
        self._shutting_down = True
        if self._thread.isRunning():
            wait_loop = QEventLoop()
            self._worker.shutdown_completed.connect(wait_loop.quit)
            self.request_shutdown.emit()
            wait_loop.exec()
            self._worker.shutdown_completed.disconnect(wait_loop.quit)
            self._thread.quit()
            self._thread.wait()
