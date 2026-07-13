from PySide6.QtTest import QSignalSpy
from pytestqt.qtbot import QtBot

from toksobot.screens.models import (
    NavigationCommand,
    NavigationKey,
    ScreenFrame,
    ScreenSize,
)
from toksobot.ui.screen_worker import ScreenPollWorker, ScreenSessionController


def frame(sequence: int = 1) -> ScreenFrame:
    return ScreenFrame(b"png", ScreenSize(108, 192), sequence, float(sequence))


class FakeTransport:
    def __init__(self, *, failure: Exception | None = None) -> None:
        self.failure = failure
        self.capture_calls = 0
        self.commands: list[object] = []
        self.closed = False

    def capture(self) -> ScreenFrame:
        self.capture_calls += 1
        if self.failure is not None:
            raise self.failure
        return frame()

    def send(self, command: object) -> None:
        self.commands.append(command)

    def close(self) -> None:
        self.closed = True


def test_worker_emits_frame_and_capture_duration(qtbot: QtBot) -> None:
    transport = FakeTransport()
    worker = ScreenPollWorker(transport, clock=lambda: 2.0)

    with qtbot.waitSignal(worker.frame_ready, timeout=1000) as signal:
        worker.poll_once()

    assert signal.args[0] == frame()
    assert signal.args[1] == 0.0
    assert transport.capture_calls == 1


def test_worker_failure_is_categorical(qtbot: QtBot) -> None:
    worker = ScreenPollWorker(FakeTransport(failure=RuntimeError("PRIVATE-ID")))

    with qtbot.waitSignal(worker.failed, timeout=1000) as signal:
        worker.poll_once()

    assert signal.args == ["screen capture failed"]


def test_worker_serializes_command_and_close(qtbot: QtBot) -> None:
    transport = FakeTransport()
    worker = ScreenPollWorker(transport)
    completed = QSignalSpy(worker.command_completed)
    command = NavigationCommand(NavigationKey.HOME)

    worker.send_command(command)
    worker.shutdown()

    assert transport.commands == [command]
    assert completed.count() == 1
    assert transport.closed is True


def test_session_controller_starts_and_shuts_down_idempotently(qtbot: QtBot) -> None:
    transport = FakeTransport()
    controller = ScreenSessionController(transport)

    with qtbot.waitSignal(controller.frame_ready, timeout=1000):
        controller.start()

    controller.shutdown()
    controller.shutdown()

    assert controller.is_running is False
    assert transport.closed is True
