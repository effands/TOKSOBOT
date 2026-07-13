from PySide6.QtCore import QEvent, QPoint, Qt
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
    workspace.resize(900, 700)
    workspace.show()
    panel = FloatingFocusPanel(workspace)
    panel.open_for("Phone 04")
    panel.move_clamped(QPoint(80, 70))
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

        assert palette.panel_elevated in panel_rule
        assert palette.border_strong in panel_rule
        assert palette.accent_soft in header_rule
        assert palette.border in header_rule
