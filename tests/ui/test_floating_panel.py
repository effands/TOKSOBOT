from PySide6.QtCore import QBuffer, QByteArray, QEvent, QIODevice, QPoint, QSize, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication, QWidget
from pytestqt.qtbot import QtBot

from toksobot.ui.floating_panel import FloatingFocusPanel
from toksobot.ui.themes import THEMES, ThemeName, build_stylesheet


class MouseTrackingWorkspace(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.mouse_events = 0

    def event(self, event: QEvent) -> bool:
        if event.type() in {
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseMove,
            QEvent.Type.MouseButtonRelease,
        }:
            self.mouse_events += 1
        return super().event(event)


def shown_workspace(qtbot: QtBot, width: int = 900, height: int = 700) -> QWidget:
    workspace = QWidget()
    qtbot.addWidget(workspace)
    workspace.resize(width, height)
    workspace.show()
    QApplication.processEvents()
    return workspace


def assert_inside_workspace(panel: FloatingFocusPanel, workspace: QWidget) -> None:
    bounds = workspace.contentsRect()
    geometry = panel.geometry()

    assert geometry.width() >= 0
    assert geometry.height() >= 0
    assert bounds.contains(geometry.topLeft())
    assert bounds.contains(geometry.bottomRight())


def fake_png(width: int = 108, height: int = 192) -> bytes:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor("#111827"))
    output = QByteArray()
    buffer = QBuffer(output)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    assert image.save(buffer, "PNG")
    return bytes(output)


def test_panel_is_internal_workspace_child_with_safe_semantics(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot)
    panel = FloatingFocusPanel(workspace)

    assert panel.parentWidget() is workspace
    assert not panel.isWindow()
    assert panel.windowType() is Qt.WindowType.Widget
    assert panel.accessibleName() == "Floating phone control panel"
    assert panel.drag_header.accessibleName() == "Phone control drag handle"
    assert panel.controller.accessibleName() == "Phone control"
    assert panel.controller.close_button.accessibleName() == "Close phone control"
    assert panel.controller.reconnect_button.accessibleName() == "Reconnect phone"


def test_open_updates_and_reuses_controller_then_raises_panel(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot)
    panel = FloatingFocusPanel(workspace)
    controller = panel.controller
    covering_sibling = QWidget(workspace)
    covering_sibling.setGeometry(workspace.rect())
    covering_sibling.show()
    covering_sibling.raise_()

    panel.open_for("Phone 07")
    QApplication.processEvents()

    assert panel.isVisibleTo(workspace)
    assert panel.controller is controller
    assert panel.controller.alias_label.text() == "Phone 07"
    assert workspace.childAt(panel.geometry().center()) is not covering_sibling
    assert panel.x() >= workspace.width() // 2
    assert_inside_workspace(panel, workspace)


def test_open_without_frame_clears_previous_device_preview(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot)
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 01", fake_png())
    assert panel.controller.screen_surface.content_aspect_ratio == 108 / 192

    panel.open_for("Phone 02", None)

    assert panel.controller.alias_label.text() == "Phone 02"
    assert panel.controller.screen_surface.content_aspect_ratio is None


def test_balanced_controller_chrome_fits_panel_under_every_theme(qtbot: QtBot) -> None:
    for theme in ThemeName:
        workspace = shown_workspace(qtbot)
        workspace.setStyleSheet(build_stylesheet(theme))
        panel = FloatingFocusPanel(workspace)
        panel.open_for("Phone 10")
        QApplication.processEvents()
        controller = panel.controller
        actions = (
            (controller.reconnect_button, "Reconnect phone"),
            (controller.screenshot_button, "Screenshot unavailable"),
            (controller.close_button, "Close phone control"),
        )
        buttons = tuple(button for button, _description in actions)
        navigation_actions = (
            (controller.home_button, "Home"),
            (controller.recent_button, "Recent apps"),
            (controller.back_button, "Back"),
            (controller.up_button, "Swipe up"),
            (controller.down_button, "Swipe down"),
        )
        navigation_buttons = tuple(button for button, _description in navigation_actions)

        assert 380 <= panel.width() <= 460
        assert panel.minimumSizeHint().width() <= panel.width()
        assert controller.alias_label.isVisibleTo(panel)
        assert controller.alias_label.width() > 0
        alias_rect = controller.alias_label.rect().translated(
            controller.alias_label.mapTo(controller, QPoint(0, 0))
        )
        assert controller.rect().contains(alias_rect)
        for button, description in actions:
            assert button.isVisibleTo(panel)
            assert button.accessibleName() == description
            assert button.toolTip() == description
            assert button.size() == QSize(28, 28)
            button_rect = button.rect().translated(
                button.mapTo(controller, QPoint(0, 0))
            )
            assert controller.rect().contains(button_rect)
            assert not alias_rect.intersects(button_rect)
        assert not controller.screenshot_button.isEnabled()
        for index, button in enumerate(buttons):
            button_rect = button.rect().translated(
                button.mapTo(controller, QPoint(0, 0))
            )
            assert all(
                not button_rect.intersects(
                    other.rect().translated(other.mapTo(controller, QPoint(0, 0)))
                )
                for other in buttons[index + 1 :]
            )
        for button, description in navigation_actions:
            assert button.isVisibleTo(panel)
            assert button.accessibleName() == description
            assert button.toolTip() == description
            assert button.size() == QSize(28, 28)
            assert button.width() >= button.sizeHint().width()
            button_rect = button.rect().translated(
                button.mapTo(controller, QPoint(0, 0))
            )
            assert controller.rect().contains(button_rect)
        for index, button in enumerate(navigation_buttons):
            button_rect = button.rect().translated(
                button.mapTo(controller, QPoint(0, 0))
            )
            assert all(
                not button_rect.intersects(
                    other.rect().translated(other.mapTo(controller, QPoint(0, 0)))
                )
                for other in navigation_buttons[index + 1 :]
            )


def test_balanced_panel_chrome_and_resize_grip(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot, 1000, 800)
    panel = FloatingFocusPanel(workspace)

    panel.open_for("Phone 01", fake_png(1080, 2400))
    QApplication.processEvents()

    assert 380 <= panel.width() <= 460
    assert panel.controller.top_bar.height() == 36
    assert panel.controller.status_bar.height() == 22
    assert panel.controller.side_toolbar.maximumWidth() == 0
    assert panel.controller.reconnect_button.size() == QSize(28, 28)
    assert panel.controller.screenshot_button.size() == QSize(28, 28)
    assert panel.controller.close_button.size() == QSize(28, 28)
    assert panel.controller.home_button.size() == QSize(28, 28)
    assert panel.resize_grip.isVisibleTo(workspace)
    assert panel.resize_grip.accessibleName() == "Resize phone control panel"


def test_manual_panel_size_survives_workspace_resize_and_reopen(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot, 1000, 850)
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 01", fake_png())
    panel.resize(430, 690)
    QApplication.processEvents()

    workspace.resize(940, 790)
    QApplication.processEvents()
    panel.close_panel()
    panel.open_for("Phone 01", fake_png())
    QApplication.processEvents()

    assert panel.size() == QSize(430, 690)
    assert_inside_workspace(panel, workspace)


def test_resize_grip_changes_panel_size_without_leaving_workspace(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot, 1100, 900)
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 01", fake_png())
    panel.move_clamped(QPoint(80, 40))
    QApplication.processEvents()
    start = panel.size()

    qtbot.mousePress(
        panel.resize_grip,
        Qt.MouseButton.LeftButton,
        pos=panel.resize_grip.rect().center(),
    )
    qtbot.mouseMove(panel.resize_grip, panel.resize_grip.rect().center() + QPoint(45, 35))
    qtbot.mouseRelease(
        panel.resize_grip,
        Qt.MouseButton.LeftButton,
        pos=panel.resize_grip.rect().center() + QPoint(45, 35),
    )

    assert panel.width() > start.width()
    assert panel.height() > start.height()
    assert_inside_workspace(panel, workspace)


def test_move_clamped_keeps_every_edge_inside_workspace(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot, 640, 680)
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 01")

    for requested in (
        QPoint(-10_000, -10_000),
        QPoint(10_000, -10_000),
        QPoint(-10_000, 10_000),
        QPoint(10_000, 10_000),
    ):
        panel.move_clamped(requested)
        assert_inside_workspace(panel, workspace)


def test_workspace_resize_shrinks_and_reclamps_visible_panel(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot, 900, 760)
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 02")
    panel.move_clamped(QPoint(800, 700))

    workspace.resize(330, 470)
    QApplication.processEvents()

    assert panel.width() <= workspace.contentsRect().width()
    assert panel.height() <= workspace.contentsRect().height()
    assert_inside_workspace(panel, workspace)


def test_small_workspace_never_produces_negative_or_out_of_bounds_geometry(
    qtbot: QtBot,
) -> None:
    workspace = shown_workspace(qtbot, 220, 360)
    panel = FloatingFocusPanel(workspace)

    panel.open_for("Phone 03")
    QApplication.processEvents()

    assert panel.geometry().x() >= 0
    assert panel.geometry().y() >= 0
    assert 0 < panel.width() <= workspace.contentsRect().width()
    assert 0 < panel.height() <= workspace.contentsRect().height()
    assert_inside_workspace(panel, workspace)


def test_left_drag_uses_only_header_and_does_not_leak_to_workspace(qtbot: QtBot) -> None:
    workspace = MouseTrackingWorkspace()
    qtbot.addWidget(workspace)
    workspace.resize(900, 900)
    workspace.show()
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 04")
    panel.move_clamped(QPoint(80, 20))
    QApplication.processEvents()
    start = panel.pos()

    qtbot.mousePress(
        panel.drag_header,
        Qt.MouseButton.LeftButton,
        pos=QPoint(20, 10),
    )
    qtbot.mouseMove(panel.drag_header, QPoint(95, 55))
    qtbot.mouseRelease(
        panel.drag_header,
        Qt.MouseButton.LeftButton,
        pos=QPoint(95, 55),
    )

    assert panel.pos() != start
    assert panel.x() > start.x()
    assert panel.y() > start.y()
    assert workspace.mouse_events == 0
    assert_inside_workspace(panel, workspace)


def test_non_header_drag_does_not_move_panel(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot)
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 05")
    start = panel.pos()

    qtbot.mousePress(
        panel.controller.alias_label,
        Qt.MouseButton.LeftButton,
        pos=panel.controller.alias_label.rect().center(),
    )
    qtbot.mouseMove(panel.controller.alias_label, QPoint(1, 1))
    qtbot.mouseRelease(
        panel.controller.alias_label,
        Qt.MouseButton.LeftButton,
        pos=QPoint(1, 1),
    )

    assert panel.pos() == start


def test_close_hides_emits_once_and_preserves_controller(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot)
    panel = FloatingFocusPanel(workspace)
    controller = panel.controller
    closed = QSignalSpy(panel.closed)
    panel.open_for("Phone 06")

    controller.close_button.click()
    controller.close_button.click()

    assert closed.count() == 1
    assert panel.isHidden()
    assert panel.controller is controller
    assert controller.parentWidget() is panel

    panel.open_for("Phone 08")
    assert panel.controller is controller
    assert panel.controller.alias_label.text() == "Phone 08"


def test_workspace_filter_is_safe_after_panel_deletion(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot)
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 09")

    panel.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    workspace.resize(700, 500)
    QApplication.processEvents()

    assert workspace.isVisible()


def test_drag_header_participates_in_keyboard_focus_traversal(qtbot: QtBot) -> None:
    workspace = shown_workspace(qtbot)
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 11")
    panel.drag_header.setFocus()
    QApplication.processEvents()

    assert panel.drag_header.focusPolicy() is Qt.FocusPolicy.StrongFocus
    assert panel.drag_header.hasFocus()

    qtbot.keyClick(panel.drag_header, Qt.Key.Key_Tab)

    assert panel.controller.home_button.hasFocus()


def test_floating_panel_selectors_use_every_theme_palette() -> None:
    for theme in ThemeName:
        stylesheet = build_stylesheet(theme)
        palette = THEMES[theme]
        panel_rule = stylesheet.split("QFrame#floatingFocusPanel {", 1)[1].split(
            "}", 1
        )[0]
        header_rule = stylesheet.split("QFrame#floatingPanelHeader {", 1)[1].split(
            "}", 1
        )[0]
        header_focus_rule = stylesheet.split(
            "QFrame#floatingPanelHeader:focus {", 1
        )[1].split("}", 1)[0]

        assert palette.panel_elevated in panel_rule
        assert palette.border_strong in panel_rule
        assert palette.accent_soft in header_rule
        assert palette.border in header_rule
        assert palette.accent in header_focus_rule
