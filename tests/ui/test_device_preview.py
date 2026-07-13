import pytest
from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QEvent,
    QIODevice,
    QMargins,
    QPoint,
    Qt,
)
from PySide6.QtGui import QColor, QImage, QKeyEvent
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget
from pytestqt.qtbot import QtBot

from toksobot.screens.models import PointerAction, StreamMode
from toksobot.ui.device_preview import DevicePreviewCard, FocusController
from toksobot.ui.themes import ThemeName, build_stylesheet


def fake_png(width: int = 108, height: int = 192) -> bytes:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor("#111827"))
    output = QByteArray()
    buffer = QBuffer(output)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, "PNG")
    return bytes(output)


def test_compact_card_shows_only_numeric_alias_and_screen(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01", StreamMode.ADB_FALLBACK)
    qtbot.addWidget(card)
    card.show()
    QApplication.processEvents()

    assert card.number_badge.text() == "01"
    assert card.number_badge.isVisibleTo(card)
    assert card.screen_surface.isVisibleTo(card)
    assert not hasattr(card, "mode_badge")
    assert not hasattr(card, "status_label")
    assert not hasattr(card, "fps_label")
    assert not card.group_checkbox.isVisibleTo(card)
    assert not card.alias_label.isVisibleTo(card)


@pytest.mark.parametrize("theme", list(ThemeName))
def test_numeric_badge_refits_after_theme_is_applied(
    qtbot: QtBot, theme: ThemeName
) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.show()

    card.setStyleSheet(build_stylesheet(theme))
    QApplication.processEvents()

    assert card.number_badge.text() == "01"
    assert card.number_badge.width() >= card.number_badge.sizeHint().width()
    assert card.number_badge.height() >= card.number_badge.sizeHint().height()


def test_compact_cards_are_tab_reachable_and_activate_once_from_keyboard(
    qtbot: QtBot,
) -> None:
    wall = QWidget()
    layout = QHBoxLayout(wall)
    first = DevicePreviewCard("Phone 01")
    second = DevicePreviewCard("Phone 02")
    layout.addWidget(first)
    layout.addWidget(second)
    qtbot.addWidget(wall)
    wall.show()
    first.setFocus()
    QApplication.processEvents()

    assert first.hasFocus()

    qtbot.keyClick(first, Qt.Key.Key_Tab)
    assert second.hasFocus()

    focused = QSignalSpy(second.focus_requested)
    commands = QSignalSpy(second.command_requested)
    for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
        qtbot.keyClick(second, key)
    qtbot.keyClick(second, Qt.Key.Key_Down)

    assert focused.count() == 3
    assert commands.count() == 0


@pytest.mark.parametrize(
    "key,text",
    (
        (Qt.Key.Key_Return, "\r"),
        (Qt.Key.Key_Enter, "\r"),
        (Qt.Key.Key_Space, " "),
    ),
)
def test_compact_card_ignores_auto_repeat_activation(
    qtbot: QtBot, key: Qt.Key, text: str
) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    focused = QSignalSpy(card.focus_requested)
    repeated = QKeyEvent(
        QEvent.Type.KeyPress,
        key,
        Qt.KeyboardModifier.NoModifier,
        text,
        True,
        2,
    )

    QApplication.sendEvent(card, repeated)

    assert focused.count() == 0


def test_compact_card_uses_dense_screen_first_bounds(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    layout = card.layout()

    assert 110 <= card.minimumWidth() <= 125
    assert card.maximumWidth() == 125
    assert layout is not None
    assert layout.contentsMargins().left() <= 3
    assert layout.contentsMargins().top() <= 3
    assert card.accessibleName() == "Phone 01"


def test_compact_card_alias_can_be_renumbered_without_exposing_other_metadata(
    qtbot: QtBot,
) -> None:
    card = DevicePreviewCard("Phone 09")
    qtbot.addWidget(card)

    card.set_alias("Phone 02")

    assert card.accessibleName() == "Phone 02"
    assert card.alias_label.text() == "Phone 02"
    assert card.number_badge.text() == "02"
    assert card.toolTip() == ""


def test_compact_card_preserves_frame_aspect_ratio(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)

    card.set_frame(fake_png())

    assert card.screen_surface.content_aspect_ratio == 108 / 192


def test_focus_controller_uses_compact_external_controls_layout(qtbot: QtBot) -> None:
    controller = FocusController()
    qtbot.addWidget(controller)
    layout = controller.layout()

    assert layout is not None
    assert layout.contentsMargins() == QMargins(0, 0, 0, 0)
    assert layout.spacing() == 0
    controller.resize(800, 700)
    controller.show()
    QApplication.processEvents()
    screen_top_left = controller.screen_surface.mapTo(controller, QPoint(0, 0))
    screen_right = screen_top_left.x() + controller.screen_surface.width()
    close_bottom = (
        controller.close_button.mapTo(controller, QPoint(0, 0)).y()
        + controller.close_button.height()
    )
    back_bottom = (
        controller.back_button.mapTo(controller, QPoint(0, 0)).y()
        + controller.back_button.height()
    )

    assert close_bottom <= screen_top_left.y()
    assert back_bottom <= screen_top_left.y()


def test_focus_controller_exposes_status_mode_group_and_truthful_actions(
    qtbot: QtBot,
) -> None:
    controller = FocusController()
    qtbot.addWidget(controller)
    controller.show()

    controller.set_mode(StreamMode.ADB_FALLBACK)
    controller.set_status("Preview unavailable", error=True)

    assert controller.status_label.text() == "Preview unavailable"
    assert controller.status_label.property("error") is True
    assert controller.status_label.accessibleName() == (
        "Focused phone status: Preview unavailable"
    )
    assert controller.mode_badge.text() == "ADB FALLBACK"
    assert controller.mode_badge.accessibleName() == "Transport mode: ADB fallback"
    assert controller.group_checkbox.isVisibleTo(controller)
    assert controller.group_checkbox.accessibleName() == "Include phone in group control"
    assert controller.reconnect_button.isEnabled()
    assert controller.reconnect_button.accessibleName() == "Reconnect phone"
    assert not controller.screenshot_button.isEnabled()
    assert controller.screenshot_button.toolTip() == "Screenshot unavailable"


def test_one_click_anywhere_requests_focus_without_android_command(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.show()
    card.set_frame(fake_png())
    focus = QSignalSpy(card.focus_requested)
    commands = QSignalSpy(card.command_requested)

    qtbot.mouseClick(
        card.screen_surface,
        Qt.MouseButton.LeftButton,
        pos=card.screen_surface.rect().center(),
    )

    assert focus.count() == 1
    assert commands.count() == 0


def test_real_double_click_sequence_requests_focus_once_without_command(
    qtbot: QtBot,
) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.show()
    focus = QSignalSpy(card.focus_requested)
    commands = QSignalSpy(card.command_requested)
    position = card.screen_surface.rect().center()

    qtbot.mousePress(
        card.screen_surface, Qt.MouseButton.LeftButton, pos=position
    )
    qtbot.mouseRelease(
        card.screen_surface, Qt.MouseButton.LeftButton, pos=position
    )
    qtbot.mouseDClick(
        card.screen_surface,
        Qt.MouseButton.LeftButton,
        pos=position,
    )
    qtbot.mouseRelease(
        card.screen_surface, Qt.MouseButton.LeftButton, pos=position
    )

    assert focus.count() == 1
    assert commands.count() == 0


def test_click_on_compact_card_frame_requests_focus_once(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.show()
    focus = QSignalSpy(card.focus_requested)

    qtbot.mouseClick(card, Qt.MouseButton.LeftButton, pos=QPoint(0, 0))

    assert focus.count() == 1


def test_real_double_click_on_card_frame_requests_focus_once(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.show()
    focus = QSignalSpy(card.focus_requested)
    position = QPoint(0, 0)

    qtbot.mousePress(card, Qt.MouseButton.LeftButton, pos=position)
    qtbot.mouseRelease(card, Qt.MouseButton.LeftButton, pos=position)
    qtbot.mouseDClick(card, Qt.MouseButton.LeftButton, pos=position)
    qtbot.mouseRelease(card, Qt.MouseButton.LeftButton, pos=position)

    assert focus.count() == 1


def test_letterbox_click_requests_focus_and_emits_no_command(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.screen_surface.resize(300, 300)
    card.set_frame(fake_png())
    focus = QSignalSpy(card.focus_requested)
    commands = QSignalSpy(card.command_requested)

    qtbot.mouseClick(
        card.screen_surface,
        Qt.MouseButton.LeftButton,
        pos=QPoint(5, 150),
    )

    assert focus.count() == 1
    assert commands.count() == 0


def test_focus_controller_exposes_android_navigation(qtbot: QtBot) -> None:
    controller = FocusController()
    qtbot.addWidget(controller)
    commands = QSignalSpy(controller.command_requested)

    controller.home_button.click()

    assert commands.count() == 1


def test_focus_controller_screen_remains_interactive(qtbot: QtBot) -> None:
    controller = FocusController()
    qtbot.addWidget(controller)
    controller.screen_surface.resize(300, 300)
    controller.screen_surface.set_frame(fake_png())
    commands = QSignalSpy(controller.command_requested)

    qtbot.mouseClick(
        controller.screen_surface,
        Qt.MouseButton.LeftButton,
        pos=controller.screen_surface.rect().center(),
    )

    assert commands.count() == 2
    assert commands.at(0)[0].action is PointerAction.DOWN
    assert commands.at(1)[0].action is PointerAction.UP
    assert commands.at(0)[0].x == pytest.approx(0.5, abs=0.01)
    assert commands.at(0)[0].y == pytest.approx(0.5, abs=0.01)
