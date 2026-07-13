from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication
from pytest import MonkeyPatch
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.screens.models import NavigationCommand, NavigationKey, ScreenFrame, ScreenSize
from toksobot.ui.control_wall import ControlWall, ScreenFleetController
from toksobot.ui.main_window import MainWindow
from toksobot.ui.themes import THEMES, ThemeName, build_stylesheet


def safe_device(serial: str = "SAFE-1") -> AndroidDevice:
    return AndroidDevice(serial, DeviceState.ONLINE, ConnectionKind.USB, model="Test Phone")


def test_devices_page_keeps_table_without_control_wall_switch(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()

    window.nav_buttons["devices"].click()

    assert window.device_table.isVisibleTo(window)
    assert not hasattr(window, "devices_stack")
    assert not hasattr(window, "fleet_table_button")
    assert not hasattr(window, "control_wall_button")


def test_dashboard_actions_refresh_and_open_devices(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    with qtbot.waitSignal(window.refresh_button.clicked, timeout=1000):
        window.dashboard_refresh_button.click()
    window.dashboard_open_devices_button.click()

    assert window.current_page_key == "devices"


def test_dashboard_summary_and_wall_follow_one_device_snapshot(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    devices = [safe_device("SAFE-1"), safe_device("SAFE-2")]

    signal = QSignalSpy(window.devices_changed)
    window.set_devices(devices)

    assert signal.count() == 1
    assert signal.at(0) == [devices]
    assert window.dashboard_connected_value.text() == "2"
    assert window.dashboard_ready_value.text() == "2"
    assert window.dashboard_attention_value.text() == "0"
    assert window.dashboard_control_wall.card_count == 2


def test_discovery_error_clears_dashboard_once(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.set_devices([safe_device()])

    signal = QSignalSpy(window.devices_changed)
    window.show_discovery_error("unavailable")

    assert signal.count() == 1
    assert signal.at(0) == [[]]
    assert window.dashboard_connected_value.text() == "0"
    assert window.dashboard_ready_value.text() == "0"
    assert window.dashboard_attention_value.text() == "0"
    assert window.dashboard_control_wall.card_count == 0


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


def test_single_preview_card_stays_compact_and_top_left(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1200, 700)
    wall.set_devices([safe_device()])

    card = wall.card_for("SAFE-1")

    assert card.maximumWidth() == 125
    assert wall.grid.alignment() & Qt.AlignmentFlag.AlignLeft
    assert wall.grid.alignment() & Qt.AlignmentFlag.AlignTop


def test_compact_badge_style_uses_each_theme_palette() -> None:
    for theme in ThemeName:
        stylesheet = build_stylesheet(theme)
        palette = THEMES[theme]
        badge_rule = stylesheet.split("QLabel#deviceNumberBadge {", 1)[1].split(
            "}", 1
        )[0]

        assert f"color: {palette.accent};" in badge_rule
        assert f"background-color: {palette.accent_soft};" in badge_rule
        assert f"border: 1px solid {palette.border_strong};" in badge_rule


def test_wall_blank_canvas_uses_each_theme_background(qtbot: QtBot) -> None:
    for theme in ThemeName:
        wall = ControlWall()
        qtbot.addWidget(wall)
        wall.setStyleSheet(build_stylesheet(theme))
        wall.resize(800, 500)
        wall.set_devices([safe_device()])
        wall.show()
        QApplication.processEvents()

        viewport = wall.scroll_area.viewport()
        blank_pixel = viewport.grab().toImage().pixelColor(
            viewport.width() - 20, viewport.height() - 20
        )

        assert blank_pixel.name().upper() == THEMES[theme].background_alt


def test_wall_reflows_cards_without_stale_grid_positions(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1200, 700)
    wall.show()
    wall.set_devices([safe_device(f"SAFE-{index}") for index in range(6)])
    QApplication.processEvents()

    sixth = wall.card_for("SAFE-5")
    wide_position = wall.grid.getItemPosition(wall.grid.indexOf(sixth))
    wall.resize(450, 700)
    QApplication.processEvents()
    narrow_positions = {
        wall.grid.getItemPosition(wall.grid.indexOf(wall.card_for(f"SAFE-{index}")))
        for index in range(6)
    }

    assert wide_position[:2] != (2, 1)
    assert narrow_positions == {
        (0, 0, 1, 1),
        (0, 1, 1, 1),
        (1, 0, 1, 1),
        (1, 1, 1, 1),
        (2, 0, 1, 1),
        (2, 1, 1, 1),
    }


def test_dashboard_wall_reflows_with_settled_viewport_width(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.resize(1080, 680)
    window.show()
    QApplication.processEvents()
    window.set_devices([safe_device(f"SAFE-{index}") for index in range(10)])

    observed_columns: list[int] = []
    expected_columns: list[int] = []
    wall = window.dashboard_control_wall
    spacing = wall.grid.horizontalSpacing()
    for size in ((1080, 680), (1280, 800), (1920, 1080)):
        window.resize(*size)
        QApplication.processEvents()
        positions = [
            wall.grid.getItemPosition(wall.grid.indexOf(wall.card_for(f"SAFE-{index}")))
            for index in range(10)
        ]
        observed_columns.append(len({column for row, column, _, _ in positions if row == 0}))
        expected_columns.append(
            min(10, (wall.scroll_area.viewport().width() + spacing) // (200 + spacing))
        )

    assert observed_columns == expected_columns
    assert observed_columns == sorted(observed_columns)
    assert observed_columns[-1] > observed_columns[0]


def test_wall_reflows_when_viewport_resizes_after_layout_settles(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1200, 700)
    wall.show()
    wall.set_devices([safe_device(f"SAFE-{index}") for index in range(10)])
    QApplication.processEvents()

    wall.scroll_area.setFixedWidth(450)
    QApplication.processEvents()
    positions = [
        wall.grid.getItemPosition(wall.grid.indexOf(wall.card_for(f"SAFE-{index}")))
        for index in range(10)
    ]
    columns = len({column for row, column, _, _ in positions if row == 0})
    spacing = wall.grid.horizontalSpacing()
    expected = (wall.scroll_area.viewport().width() + spacing) // (200 + spacing)

    assert columns == expected


def test_focus_request_opens_large_controller(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device()])
    card = wall.card_for("SAFE-1")

    card.focus_requested.emit()

    assert wall.focus_controller.isVisibleTo(wall)


def test_focused_preview_does_not_overlap_controls_at_minimum_window_size(
    qtbot: QtBot,
) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.resize(1080, 680)
    window.show()
    window.set_devices([safe_device()])
    window.dashboard_control_wall.open_focus("SAFE-1")
    QApplication.processEvents()

    controller = window.dashboard_control_wall.focus_controller
    screen_rect = controller.screen_surface.geometry()
    controls = (
        controller.reconnect_button,
        controller.screenshot_button,
        controller.close_button,
        controller.back_button,
        controller.home_button,
        controller.recent_button,
    )

    assert controller.contentsRect().contains(screen_rect)
    assert all(not screen_rect.intersects(button.geometry()) for button in controls)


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


def test_window_presents_each_snapshot_once_while_sessions_reconcile(
    qtbot: QtBot, monkeypatch: MonkeyPatch
) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    sessions: list[FakeSession] = []
    wall_calls: list[list[AndroidDevice]] = []
    original_set_devices = window.control_wall.set_devices

    def record_wall_devices(devices: list[AndroidDevice]) -> None:
        wall_calls.append(devices)
        original_set_devices(devices)

    monkeypatch.setattr(window.control_wall, "set_devices", record_wall_devices)
    controller = ScreenFleetController(
        window.control_wall,
        transport_factory=lambda _device: object(),
        session_factory=lambda _transport: sessions.append(FakeSession()) or sessions[-1],
    )
    window.devices_changed.connect(controller.set_devices)
    device = safe_device()

    window.set_devices([device])

    assert wall_calls == [[device]]
    assert len(sessions) == 1
    assert sessions[0].started is True

    wall_calls.clear()
    window.show_discovery_error("unavailable")

    assert wall_calls == [[]]
    assert sessions[0].stopped is True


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
    devices = [safe_device()]
    wall.set_devices(devices)
    controller.set_devices(devices)
    wall.set_devices([])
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
    devices = [safe_device("SAFE-1"), safe_device("SAFE-2")]
    wall.set_devices(devices)
    controller.set_devices(devices)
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
