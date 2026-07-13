from PySide6.QtCore import QEvent, QObject, QPoint, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QFrame, QVBoxLayout, QWidget

from toksobot.ui.device_preview import FocusController


class FloatingPanelHeader(QFrame):
    """Dedicated drag surface for an in-workspace floating panel."""

    def __init__(self, panel: "FloatingFocusPanel") -> None:
        super().__init__(panel)
        self._panel = panel
        self._last_global_position: QPoint | None = None
        self.setObjectName("floatingPanelHeader")
        self.setAccessibleName("Phone control drag handle")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFixedHeight(24)
        self.setCursor(Qt.CursorShape.SizeAllCursor)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() is not Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        self._last_global_position = event.globalPosition().toPoint()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._last_global_position is None:
            super().mouseMoveEvent(event)
            return
        current_position = event.globalPosition().toPoint()
        self._panel.move_clamped(self._panel.pos() + current_position - self._last_global_position)
        self._last_global_position = current_position
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() is not Qt.MouseButton.LeftButton or self._last_global_position is None:
            super().mouseReleaseEvent(event)
            return
        self._last_global_position = None
        event.accept()


class FloatingFocusPanel(QFrame):
    """Reusable phone controller that floats inside its workspace parent."""

    closed = Signal()

    _DEFAULT_WIDTH = 390
    _DEFAULT_HEIGHT = 620
    _EDGE_MARGIN = 18

    def __init__(self, workspace: QWidget) -> None:
        super().__init__(workspace, Qt.WindowType.Widget)
        self._workspace = workspace
        self.setObjectName("floatingFocusPanel")
        self.setAccessibleName("Floating phone control panel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.drag_header = FloatingPanelHeader(self)
        layout.addWidget(self.drag_header)

        self.controller = FocusController()
        self.controller.setAccessibleName("Phone control")
        self.controller.close_button.setAccessibleName("Close phone control")
        self.controller.reconnect_button.setAccessibleName("Reconnect phone")
        layout.addWidget(self.controller, 1)

        self.controller.close_requested.connect(self.close_panel)
        self._workspace.installEventFilter(self)
        self.hide()

    def open_for(self, alias: str, png_bytes: bytes | None = None) -> None:
        self.controller.screen_surface.clear_frame()
        self.controller.set_device(alias, png_bytes)
        self._resize_to_workspace()
        if self.isHidden():
            area = self._workspace.contentsRect()
            self.move_clamped(
                QPoint(
                    area.right() - self.width() - self._EDGE_MARGIN + 1,
                    area.top() + self._EDGE_MARGIN,
                )
            )
        else:
            self.move_clamped(self.pos())
        self.show()
        self.raise_()

    def move_clamped(self, requested: QPoint) -> None:
        area = self._workspace.contentsRect()
        maximum_x = max(area.left(), area.right() - self.width() + 1)
        maximum_y = max(area.top(), area.bottom() - self.height() + 1)
        x = min(max(requested.x(), area.left()), maximum_x)
        y = min(max(requested.y(), area.top()), maximum_y)
        self.move(x, y)

    def close_panel(self) -> None:
        if self.isHidden():
            return
        self.hide()
        self.closed.emit()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        workspace = getattr(self, "_workspace", None)
        if workspace is None:
            return False
        if watched is workspace and event.type() is QEvent.Type.Resize:
            self._resize_to_workspace()
        return super().eventFilter(watched, event)

    def _resize_to_workspace(self) -> None:
        area = self._workspace.contentsRect()
        width = min(self._DEFAULT_WIDTH, max(1, area.width()))
        height = min(self._DEFAULT_HEIGHT, max(1, area.height()))
        self.resize(width, height)
        self.move_clamped(self.pos())
