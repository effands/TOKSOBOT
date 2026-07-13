import pytest
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMargins, QPoint, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from toksobot.screens.models import PointerAction, StreamMode
from toksobot.ui.device_preview import DevicePreviewCard, FocusController


def fake_png(width: int = 108, height: int = 192) -> bytes:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor("#111827"))
    output = QByteArray()
    buffer = QBuffer(output)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, "PNG")
    return bytes(output)


def test_card_preserves_frame_aspect_ratio_and_truthful_mode(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01", StreamMode.ADB_FALLBACK)
    qtbot.addWidget(card)

    card.set_frame(fake_png())

    assert card.screen_surface.content_aspect_ratio == 108 / 192
    assert card.mode_badge.text() == "ADB FALLBACK"


def test_preview_card_has_bounded_phone_farm_size(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)

    assert 180 <= card.minimumWidth() <= card.maximumWidth() <= 220
    assert card.maximumWidth() == 220
    assert card.minimumHeight() == 340
    assert card.maximumHeight() == 430


def test_focus_controller_uses_compact_external_controls_layout(qtbot: QtBot) -> None:
    controller = FocusController()
    qtbot.addWidget(controller)
    layout = controller.layout()

    assert layout is not None
    assert layout.contentsMargins() == QMargins(8, 8, 8, 8)
    assert layout.spacing() == 6
    controller.resize(800, 700)
    controller.show()
    QApplication.processEvents()
    assert controller.close_button.geometry().bottom() < (
        controller.screen_surface.geometry().top()
    )
    assert controller.screen_surface.geometry().bottom() < (
        controller.back_button.geometry().top()
    )


def test_double_click_requests_focus(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.resize(260, 520)
    card.show()

    with qtbot.waitSignal(card.focus_requested, timeout=1000):
        qtbot.mouseDClick(
            card.screen_surface,
            Qt.MouseButton.LeftButton,
            pos=card.screen_surface.rect().center(),
        )


def test_letterbox_click_emits_no_command(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.screen_surface.resize(300, 300)
    card.set_frame(fake_png())
    commands = QSignalSpy(card.command_requested)

    qtbot.mouseClick(
        card.screen_surface,
        Qt.MouseButton.LeftButton,
        pos=QPoint(5, 150),
    )

    assert commands.count() == 0


def test_content_click_emits_normalized_down_and_up(qtbot: QtBot) -> None:
    card = DevicePreviewCard("Phone 01")
    qtbot.addWidget(card)
    card.screen_surface.resize(300, 300)
    card.set_frame(fake_png())
    commands = QSignalSpy(card.command_requested)

    qtbot.mouseClick(
        card.screen_surface,
        Qt.MouseButton.LeftButton,
        pos=card.screen_surface.rect().center(),
    )

    assert commands.count() == 2
    down = commands.at(0)[0]
    up = commands.at(1)[0]
    assert down.action is PointerAction.DOWN
    assert up.action is PointerAction.UP
    assert down.x == pytest.approx(0.5, abs=0.01)
    assert down.y == pytest.approx(0.5, abs=0.01)
    assert up.x == pytest.approx(0.5, abs=0.01)
    assert up.y == pytest.approx(0.5, abs=0.01)


def test_focus_controller_exposes_android_navigation(qtbot: QtBot) -> None:
    controller = FocusController()
    qtbot.addWidget(controller)
    commands = QSignalSpy(controller.command_requested)

    controller.home_button.click()

    assert commands.count() == 1
