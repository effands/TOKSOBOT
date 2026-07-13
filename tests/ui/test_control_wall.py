from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication, QStackedWidget
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.screens.models import NavigationCommand, NavigationKey, ScreenFrame, ScreenSize
from toksobot.ui.control_wall import ControlWall, ScreenFleetController
from toksobot.ui.main_window import MainWindow


def safe_device(serial: str = "SAFE-1") -> AndroidDevice:
    return AndroidDevice(serial, DeviceState.ONLINE, ConnectionKind.USB, model="Test Phone")


def test_devices_page_switches_between_table_and_control_wall(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    window.control_wall_button.click()

    assert isinstance(window.devices_stack, QStackedWidget)
    assert window.devices_stack.currentWidget() is window.control_wall
    window.fleet_table_button.click()
    assert window.devices_stack.currentWidget() is window.fleet_table_panel


def test_discovered_devices_create_preview_cards_without_duplicates(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)

    wall.set_devices([safe_device(), safe_device()])

    assert wall.card_count == 1


def test_wall_limits_preview_cards_to_ten(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    devices = [safe_device(f"SAFE-{index}") for index in range(12)]

    wall.set_devices(devices)

    assert wall.card_count == 10


def test_focus_request_opens_large_controller(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device()])
    card = wall.card_for("SAFE-1")

    card.focus_requested.emit()

    assert wall.focus_controller.isVisibleTo(wall)


def test_frame_updates_card_and_focused_surface(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device()])
    wall.open_focus("SAFE-1")
    frame = ScreenFrame(b"not-decoded-here", ScreenSize(108, 192), 1, 1.0)

    wall.update_frame("SAFE-1", frame)

    assert wall.latest_frame("SAFE-1") == frame


class FakeSession(QObject):
    frame_ready = Signal(object, float)
    failed = Signal(str)
    command_failed = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.started = False
        self.stopped = False
        self.commands: list[object] = []

    def start(self) -> None:
        self.started = True

    def send(self, command: object) -> None:
        self.commands.append(command)

    def set_interval(self, interval_ms: int) -> None:
        del interval_ms

    def shutdown(self) -> None:
        self.stopped = True


def test_fleet_controller_starts_and_stops_independent_sessions(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    sessions: list[FakeSession] = []

    def create_session(_transport: object) -> FakeSession:
        session = FakeSession()
        sessions.append(session)
        return session

    controller = ScreenFleetController(
        wall,
        transport_factory=lambda _device: object(),
        session_factory=create_session,
    )
    controller.set_devices([safe_device()])
    controller.set_devices([])

    assert len(sessions) == 1
    assert sessions[0].started is True
    assert sessions[0].stopped is True


def test_checked_group_receives_leader_command_after_compatible_frames(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    sessions: list[FakeSession] = []

    def create_session(_transport: object) -> FakeSession:
        session = FakeSession()
        sessions.append(session)
        return session

    controller = ScreenFleetController(
        wall,
        transport_factory=lambda _device: object(),
        session_factory=create_session,
    )
    controller.set_devices([safe_device("SAFE-1"), safe_device("SAFE-2")])
    compatible = ScreenFrame(b"png", ScreenSize(108, 192), 1, 1.0)
    for session in sessions:
        session.frame_ready.emit(compatible, 0.8)
    QApplication.processEvents()
    wall.card_for("SAFE-1").group_checkbox.setChecked(True)
    wall.card_for("SAFE-2").group_checkbox.setChecked(True)
    command = NavigationCommand(NavigationKey.HOME)

    wall.command_requested.emit("SAFE-1", command)

    assert sessions[0].commands == [command]
    assert sessions[1].commands == [command]
    controller.shutdown()
