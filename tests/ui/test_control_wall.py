from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QPoint, Qt, Signal
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication, QStackedWidget
from pytest import MonkeyPatch
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.screens.models import (
    NavigationCommand,
    NavigationKey,
    ScreenFrame,
    ScreenSize,
    SwipeCommand,
)
from toksobot.ui.control_wall import ControlWall, ScreenFleetController
from toksobot.ui.floating_panel import FloatingFocusPanel
from toksobot.ui.main_window import MainWindow
from toksobot.ui.themes import THEMES, ThemeName, build_stylesheet


def safe_device(serial: str = "SAFE-1") -> AndroidDevice:
    return AndroidDevice(serial, DeviceState.ONLINE, ConnectionKind.USB, model="Test Phone")


def fake_png(width: int = 108, height: int = 192) -> bytes:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor("#111827"))
    output = QByteArray()
    buffer = QBuffer(output)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, "PNG")
    return bytes(output)


def test_devices_page_keeps_table_without_control_wall_switch(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()

    window.nav_buttons["devices"].click()

    assert window.device_table.isVisibleTo(window)
    assert not hasattr(window, "devices_stack")
    assert not hasattr(window, "fleet_table_button")
    assert not hasattr(window, "control_wall_button")


def test_devices_page_owns_refresh_and_navigation(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    with qtbot.waitSignal(window.refresh_button.clicked, timeout=1000):
        window.refresh_button.click()
    window.nav_buttons["devices"].click()

    assert window.current_page_key == "devices"
    assert not hasattr(window, "dashboard_refresh_button")
    assert not hasattr(window, "dashboard_open_devices_button")


def test_dashboard_summary_and_wall_follow_one_device_snapshot(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    devices = [safe_device("SAFE-1"), safe_device("SAFE-2")]

    signal = QSignalSpy(window.devices_changed)
    window.set_devices(devices)

    assert signal.count() == 1
    assert signal.at(0) == [devices]
    assert window.connected_metric.value_label.text() == "2"
    assert window.ready_metric.value_label.text() == "2"
    assert window.attention_metric.value_label.text() == "0"
    assert window.dashboard_control_wall.card_count == 2


def test_discovery_error_clears_dashboard_once(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.set_devices([safe_device()])

    signal = QSignalSpy(window.devices_changed)
    window.show_discovery_error("unavailable")

    assert signal.count() == 1
    assert signal.at(0) == [[]]
    assert window.connected_metric.value_label.text() == "0"
    assert window.ready_metric.value_label.text() == "0"
    assert window.attention_metric.value_label.text() == "0"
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


def test_compact_card_does_not_expose_device_model_tooltip(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device()])

    assert wall.card_for("SAFE-1").toolTip() == ""


def test_reconciliation_renumbers_survivors_and_new_cards_without_alias_collision(
    qtbot: QtBot,
) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    first = safe_device("SAFE-1")
    survivor = safe_device("SAFE-2")
    newcomer = safe_device("SAFE-3")
    wall.set_devices([first, survivor])
    wall.open_focus("SAFE-2")

    wall.set_devices([survivor, newcomer])

    survivor_card = wall.card_for("SAFE-2")
    newcomer_card = wall.card_for("SAFE-3")
    assert survivor_card.accessibleName() == "01 - Test Phone"
    assert survivor_card.number_badge.text() == "01"
    assert newcomer_card.accessibleName() == "02 - Test Phone"
    assert newcomer_card.number_badge.text() == "02"
    assert wall.floating_panel.controller.alias_label.text() == "01 - Test Phone"


def test_single_preview_card_stays_compact_and_top_left(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1200, 700)
    wall.set_devices([safe_device()])

    card = wall.card_for("SAFE-1")

    assert card.maximumWidth() == 125
    assert wall.grid.alignment() & Qt.AlignmentFlag.AlignLeft
    assert wall.grid.alignment() & Qt.AlignmentFlag.AlignTop


def test_ten_compact_cards_fit_dense_dashboard_row_at_wide_size(
    qtbot: QtBot,
) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1280, 760)
    wall.show()
    wall.set_devices([safe_device(f"SAFE-{index}") for index in range(10)])
    QApplication.processEvents()

    positions = [
        wall.grid.getItemPosition(wall.grid.indexOf(wall.card_for(f"SAFE-{index}")))
        for index in range(10)
    ]

    assert len({column for row, column, _, _ in positions if row == 0}) >= 8
    assert wall.grid.horizontalSpacing() == 6
    assert wall.grid.verticalSpacing() == 6
    assert wall.grid.contentsMargins().left() == 0
    assert wall.grid.contentsMargins().top() == 0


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


def test_focus_and_health_drive_runtime_card_semantic_states(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    first = safe_device("SAFE-1")
    second = safe_device("SAFE-2")
    wall.set_devices([first, second])
    first_card = wall.card_for("SAFE-1")
    second_card = wall.card_for("SAFE-2")

    wall.open_focus("SAFE-1")
    assert first_card.property("selected") is True
    assert second_card.property("selected") is False

    wall.open_focus("SAFE-2")
    assert first_card.property("selected") is False
    assert second_card.property("selected") is True

    wall.update_status("SAFE-2", "capture unavailable", error=True)
    assert second_card.property("degraded") is True

    wall.update_frame(
        "SAFE-2", ScreenFrame(fake_png(), ScreenSize(108, 192), 1, 1.0)
    )
    assert second_card.property("degraded") is False

    wall.close_focus()
    assert second_card.property("selected") is False

    wall.open_focus("SAFE-1")
    wall.set_devices([second])
    assert first_card.property("selected") is False
    assert wall.focused_serial is None


def test_runtime_semantic_borders_render_from_each_theme_palette(qtbot: QtBot) -> None:
    for theme in ThemeName:
        wall = ControlWall()
        qtbot.addWidget(wall)
        wall.setStyleSheet(build_stylesheet(theme))
        wall.resize(400, 500)
        wall.set_devices([safe_device()])
        wall.show()
        wall.open_focus("SAFE-1")
        QApplication.processEvents()
        card = wall.card_for("SAFE-1")

        selected_border = card.grab().toImage().pixelColor(0, card.height() // 2)
        assert selected_border.name().upper() == THEMES[theme].accent.upper()

        wall.update_status("SAFE-1", "capture unavailable", error=True)
        QApplication.processEvents()
        degraded_border = card.grab().toImage().pixelColor(0, card.height() // 2)
        assert degraded_border.name().upper() == THEMES[theme].warning.upper()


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
        (0, 2, 1, 1),
        (1, 0, 1, 1),
        (1, 1, 1, 1),
        (1, 2, 1, 1),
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
            min(10, (wall.scroll_area.viewport().width() + spacing) // (125 + spacing))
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
    expected = min(
        10, (wall.scroll_area.viewport().width() + spacing) // (125 + spacing)
    )

    assert columns == expected


def test_card_click_opens_one_internal_panel_without_leaving_dashboard(
    qtbot: QtBot,
) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.resize(1080, 680)
    window.show()
    window.set_devices([safe_device()])
    wall = window.dashboard_control_wall
    card = wall.card_for("SAFE-1")

    qtbot.mouseClick(card, Qt.MouseButton.LeftButton)

    assert window.current_page_key == "dashboard"
    assert wall.floating_panel.isVisibleTo(wall)
    assert wall.grid_host.isVisibleTo(wall)
    assert wall.focused_serial == "SAFE-1"
    assert wall.floating_panel.parentWidget() is wall
    assert wall.findChildren(FloatingFocusPanel) == [wall.floating_panel]
    assert wall.findChildren(QStackedWidget) == []


def test_clicking_another_card_retargets_panel_and_clears_stale_frame(
    qtbot: QtBot,
) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device("SAFE-1"), safe_device("SAFE-2")])
    wall.update_frame(
        "SAFE-1", ScreenFrame(fake_png(), ScreenSize(108, 192), 1, 1.0)
    )
    wall.open_focus("SAFE-1")
    panel_identity = id(wall.floating_panel)
    controller_identity = id(wall.floating_panel.controller)

    wall.open_focus("SAFE-2")

    assert id(wall.floating_panel) == panel_identity
    assert id(wall.floating_panel.controller) == controller_identity
    assert wall.focused_serial == "SAFE-2"
    assert wall.floating_panel.controller.screen_surface.content_aspect_ratio is None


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

    controller = window.dashboard_control_wall.floating_panel.controller
    screen_rect = controller.screen_surface.rect().translated(
        controller.screen_surface.mapTo(controller, QPoint(0, 0))
    )
    controls = (
        controller.reconnect_button,
        controller.screenshot_button,
        controller.close_button,
        controller.back_button,
        controller.home_button,
        controller.recent_button,
    )

    assert controller.contentsRect().contains(screen_rect)
    control_rects = [
        button.rect().translated(button.mapTo(controller, QPoint(0, 0)))
        for button in controls
    ]
    assert all(not screen_rect.intersects(rect) for rect in control_rects)


def test_focused_viewer_uses_dense_phone_first_layout(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1000, 700)
    wall.set_devices([safe_device()])
    wall.show()
    wall.open_focus("SAFE-1")
    wall.update_frame(
        "SAFE-1", ScreenFrame(fake_png(120, 260), ScreenSize(120, 260), 1, 1.0)
    )
    QApplication.processEvents()

    panel = wall.floating_panel
    controller = panel.controller
    margins = controller.layout().contentsMargins()

    assert panel.drag_header.height() <= 10
    assert 380 <= panel.width() <= 460
    assert margins.left() == margins.top() == margins.right() == margins.bottom() == 0
    assert controller.top_bar.maximumHeight() == 36
    assert controller.status_bar.maximumHeight() == 22
    assert controller.side_toolbar.maximumWidth() == 58
    assert controller.screen_surface.height() > controller.top_bar.height() * 8


def test_focus_side_toolbar_emits_working_vertical_swipes(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device()])
    wall.open_focus("SAFE-1")
    requested = QSignalSpy(wall.command_requested)

    wall.floating_panel.controller.up_button.click()
    wall.floating_panel.controller.down_button.click()

    assert requested.count() == 2
    assert requested.at(0) == ["SAFE-1", SwipeCommand(0.5, 0.75, 0.5, 0.25)]
    assert requested.at(1) == ["SAFE-1", SwipeCommand(0.5, 0.25, 0.5, 0.75)]


def test_frame_updates_card_and_only_matching_focused_surface(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device("SAFE-1"), safe_device("SAFE-2")])
    wall.open_focus("SAFE-1")
    other_frame = ScreenFrame(fake_png(100, 100), ScreenSize(100, 100), 1, 1.0)
    focused_frame = ScreenFrame(fake_png(108, 192), ScreenSize(108, 192), 2, 2.0)

    wall.update_frame("SAFE-2", other_frame)

    assert wall.latest_frame("SAFE-2") == other_frame
    assert wall.card_for("SAFE-2").screen_surface.content_aspect_ratio == 1.0
    assert wall.floating_panel.controller.screen_surface.content_aspect_ratio is None

    wall.update_frame("SAFE-1", focused_frame)

    assert wall.latest_frame("SAFE-1") == focused_frame
    assert wall.card_for("SAFE-1").screen_surface.content_aspect_ratio == 108 / 192
    assert (
        wall.floating_panel.controller.screen_surface.content_aspect_ratio == 108 / 192
    )


def test_focused_command_routes_once_to_selected_serial(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.set_devices([safe_device("SAFE-1"), safe_device("SAFE-2")])
    wall.open_focus("SAFE-2")
    requested = QSignalSpy(wall.command_requested)

    wall.floating_panel.controller.home_button.click()

    assert requested.count() == 1
    assert requested.at(0) == ["SAFE-2", NavigationCommand(NavigationKey.HOME)]


def test_focus_panel_tracks_safe_status_mode_and_group_state(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1000, 700)
    wall.set_devices([safe_device("SAFE-1"), safe_device("SAFE-2")])
    first_card = wall.card_for("SAFE-1")
    first_card.group_checkbox.setChecked(True)
    wall.show()

    wall.open_focus("SAFE-1")
    controller = wall.floating_panel.controller

    assert controller.status_label.text() == "Waiting for preview"
    assert controller.mode_badge.text() == "ADB FALLBACK"
    assert controller.group_checkbox.isChecked()

    controller.group_checkbox.setChecked(False)
    assert not first_card.group_checkbox.isChecked()

    wall.update_status(
        "SAFE-1", "private transport detail must not be rendered", error=True
    )
    assert controller.status_label.text() == "Preview unavailable"
    assert "private" not in controller.status_label.accessibleName().lower()
    assert controller.status_label.property("error") is True

    wall.update_frame(
        "SAFE-1", ScreenFrame(fake_png(), ScreenSize(108, 192), 1, 1.0)
    )
    assert controller.status_label.text() == "Live"
    assert controller.status_label.property("error") is False

    wall.open_focus("SAFE-2")
    assert not controller.group_checkbox.isChecked()
    controller.group_checkbox.setChecked(True)
    assert wall.card_for("SAFE-2").group_checkbox.isChecked()
    assert not first_card.group_checkbox.isChecked()


def test_close_focus_hides_panel_keeps_card_and_returns_keyboard_focus(
    qtbot: QtBot,
) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    wall.resize(1000, 700)
    wall.set_devices([safe_device()])
    wall.show()
    card = wall.card_for("SAFE-1")
    wall.open_focus("SAFE-1")

    wall.floating_panel.controller.close_button.click()
    QApplication.processEvents()

    assert wall.focused_serial is None
    assert wall.floating_panel.isHidden()
    assert wall.card_count == 1
    assert wall.card_for("SAFE-1") is card
    assert card.hasFocus()


def test_removing_focused_device_closes_panel_but_other_removal_does_not(
    qtbot: QtBot,
) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    first = safe_device("SAFE-1")
    second = safe_device("SAFE-2")
    wall.set_devices([first, second])
    wall.open_focus("SAFE-1")

    wall.set_devices([first])

    assert wall.focused_serial == "SAFE-1"
    assert not wall.floating_panel.isHidden()

    wall.set_devices([])

    assert wall.focused_serial is None
    assert wall.floating_panel.isHidden()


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


class FinalFrameOnShutdownSession(FakeSession):
    def shutdown(self) -> None:
        super().shutdown()
        self.frame_ready.emit(
            ScreenFrame(fake_png(), ScreenSize(108, 192), 99, 99.0), 0.8
        )


def test_removing_focused_session_ignores_final_shutdown_frame(qtbot: QtBot) -> None:
    wall = ControlWall()
    qtbot.addWidget(wall)
    device = safe_device()
    session = FinalFrameOnShutdownSession()
    controller = ScreenFleetController(
        wall,
        transport_factory=lambda _device: object(),
        session_factory=lambda _transport: session,
    )
    wall.set_devices([device])
    controller.set_devices([device])
    wall.open_focus("SAFE-1")

    wall.set_devices([])
    controller.set_devices([])

    assert session.stopped is True
    assert wall.card_count == 0
    assert wall.focused_serial is None
    assert wall.floating_panel.isHidden()


def test_replaced_same_serial_session_ignores_old_frame_callback(qtbot: QtBot) -> None:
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
    device = safe_device()
    wall.set_devices([device])
    controller.set_devices([device])
    old_session = sessions[0]
    wall.set_devices([])
    controller.set_devices([])
    wall.set_devices([device])
    controller.set_devices([device])
    current_session = sessions[1]
    current_frame = ScreenFrame(fake_png(), ScreenSize(108, 192), 2, 2.0)
    stale_frame = ScreenFrame(fake_png(100, 100), ScreenSize(100, 100), 1, 1.0)

    current_session.frame_ready.emit(current_frame, 0.8)
    old_session.frame_ready.emit(stale_frame, 0.8)

    assert wall.latest_frame("SAFE-1") == current_frame
    controller.shutdown()


def test_reconnect_button_restarts_only_focused_session_and_rejects_stale_frame(
    qtbot: QtBot,
) -> None:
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
    old_focused_session = sessions[1]
    wall.open_focus("SAFE-2")

    wall.floating_panel.controller.reconnect_button.click()

    assert len(sessions) == 3
    assert sessions[0].stopped is False
    assert old_focused_session.stopped is True
    replacement = sessions[2]
    assert replacement.started is True

    current_frame = ScreenFrame(fake_png(), ScreenSize(108, 192), 2, 2.0)
    stale_frame = ScreenFrame(fake_png(100, 100), ScreenSize(100, 100), 1, 1.0)
    replacement.frame_ready.emit(current_frame, 0.8)
    old_focused_session.frame_ready.emit(stale_frame, 0.8)
    assert wall.latest_frame("SAFE-2") == current_frame

    wall.close_focus()
    wall.floating_panel.controller.reconnect_button.click()
    controller.reconnect("MISSING")
    assert len(sessions) == 3
    controller.shutdown()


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
