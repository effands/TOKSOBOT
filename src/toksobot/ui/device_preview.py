from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QMouseEvent, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from toksobot.screens.geometry import content_rect, normalize_point
from toksobot.screens.models import (
    NavigationCommand,
    NavigationKey,
    PointerAction,
    PointerCommand,
    ScreenSize,
    StreamMode,
)


class ScreenSurface(QWidget):
    command_requested = Signal(object)
    focus_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("screenSurface")
        self.setMinimumSize(108, 192)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self._pixmap = QPixmap()
        self._screen_size: ScreenSize | None = None
        self._pointer_active = False

    @property
    def content_aspect_ratio(self) -> float | None:
        if self._screen_size is None:
            return None
        return self._screen_size.width / self._screen_size.height

    def set_frame(self, png_bytes: bytes) -> bool:
        pixmap = QPixmap()
        if not pixmap.loadFromData(png_bytes) or pixmap.isNull():
            return False
        self._pixmap = pixmap
        self._screen_size = ScreenSize(pixmap.width(), pixmap.height())
        self.update()
        return True

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.GlobalColor.black)
        if self._screen_size is None or self._pixmap.isNull():
            painter.setPen(Qt.GlobalColor.gray)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Waiting for preview…")
            return
        rect = content_rect(self.width(), self.height(), self._screen_size)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(
            QRectF(rect.x, rect.y, rect.width, rect.height),
            self._pixmap,
            QRectF(self._pixmap.rect()),
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() is not Qt.MouseButton.LeftButton:
            return
        point = self._normalized(event)
        if point is None:
            return
        self._pointer_active = True
        self.command_requested.emit(PointerCommand(PointerAction.DOWN, *point))

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._pointer_active:
            return
        point = self._normalized(event)
        if point is not None:
            self.command_requested.emit(PointerCommand(PointerAction.MOVE, *point))

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() is not Qt.MouseButton.LeftButton or not self._pointer_active:
            return
        self._pointer_active = False
        point = self._normalized(event)
        if point is not None:
            self.command_requested.emit(PointerCommand(PointerAction.UP, *point))

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() is Qt.MouseButton.LeftButton:
            self.focus_requested.emit()

    def _normalized(self, event: QMouseEvent) -> tuple[float, float] | None:
        if self._screen_size is None or self.width() <= 0 or self.height() <= 0:
            return None
        rect = content_rect(self.width(), self.height(), self._screen_size)
        position = event.position()
        return normalize_point(position.x(), position.y(), rect)


class DevicePreviewCard(QFrame):
    command_requested = Signal(object)
    focus_requested = Signal()
    reconnect_requested = Signal()

    def __init__(
        self,
        alias: str,
        mode: StreamMode = StreamMode.ADB_FALLBACK,
    ) -> None:
        super().__init__()
        self.setObjectName("devicePreviewCard")
        self.setProperty("selected", False)
        self.setMinimumSize(190, 340)
        self.setMaximumSize(220, 430)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        header = QHBoxLayout()
        self.alias_label = QLabel(alias)
        self.alias_label.setObjectName("deviceAlias")
        self.alias_label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        header.addWidget(self.alias_label, 1)
        self.mode_badge = QLabel()
        self.mode_badge.setObjectName("screenModeBadge")
        header.addWidget(self.mode_badge)
        layout.addLayout(header)

        self.screen_surface = ScreenSurface()
        layout.addWidget(self.screen_surface, 1)

        footer = QHBoxLayout()
        self.group_checkbox = QCheckBox("Group")
        self.status_label = QLabel("Connecting")
        self.status_label.setObjectName("previewStatus")
        self.fps_label = QLabel("— FPS")
        self.fps_label.setObjectName("previewMeta")
        footer.addWidget(self.group_checkbox)
        footer.addStretch()
        footer.addWidget(self.status_label)
        footer.addWidget(self.fps_label)
        layout.addLayout(footer)

        self.screen_surface.command_requested.connect(self.command_requested)
        self.screen_surface.focus_requested.connect(self.focus_requested)
        self.set_mode(mode)

    def set_frame(self, png_bytes: bytes) -> bool:
        return self.screen_surface.set_frame(png_bytes)

    def set_mode(self, mode: StreamMode) -> None:
        self.mode_badge.setText(
            "PRIMARY" if mode is StreamMode.PRIMARY else "ADB FALLBACK"
        )
        self.mode_badge.setProperty("mode", mode.value)
        self.mode_badge.style().unpolish(self.mode_badge)
        self.mode_badge.style().polish(self.mode_badge)

    def set_status(self, text: str, *, error: bool = False) -> None:
        self.status_label.setText(text)
        self.status_label.setProperty("error", error)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def set_fps(self, frames_per_second: float) -> None:
        self.fps_label.setText(f"{frames_per_second:.1f} FPS")


class FocusController(QFrame):
    command_requested = Signal(object)
    close_requested = Signal()
    reconnect_requested = Signal()
    screenshot_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("focusController")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        header = QHBoxLayout()
        self.alias_label = QLabel("Focused device")
        self.alias_label.setObjectName("sectionTitle")
        header.addWidget(self.alias_label, 1)
        self.reconnect_button = QPushButton("↻ Reconnect")
        self.screenshot_button = QPushButton("Screenshot")
        self.close_button = QPushButton("Close")
        header.addWidget(self.reconnect_button)
        header.addWidget(self.screenshot_button)
        header.addWidget(self.close_button)
        layout.addLayout(header)

        self.screen_surface = ScreenSurface()
        self.screen_surface.setMinimumSize(270, 480)
        layout.addWidget(self.screen_surface, 1)

        navigation = QHBoxLayout()
        self.back_button = QPushButton("← Back")
        self.home_button = QPushButton("⌂ Home")
        self.recent_button = QPushButton("▣ Recent")
        navigation.addStretch()
        navigation.addWidget(self.back_button)
        navigation.addWidget(self.home_button)
        navigation.addWidget(self.recent_button)
        navigation.addStretch()
        layout.addLayout(navigation)

        self.screen_surface.command_requested.connect(self.command_requested)
        self.back_button.clicked.connect(
            lambda: self.command_requested.emit(NavigationCommand(NavigationKey.BACK))
        )
        self.home_button.clicked.connect(
            lambda: self.command_requested.emit(NavigationCommand(NavigationKey.HOME))
        )
        self.recent_button.clicked.connect(
            lambda: self.command_requested.emit(NavigationCommand(NavigationKey.RECENT))
        )
        self.close_button.clicked.connect(self.close_requested)
        self.reconnect_button.clicked.connect(self.reconnect_requested)
        self.screenshot_button.clicked.connect(self.screenshot_requested)

    def set_device(self, alias: str, png_bytes: bytes | None = None) -> None:
        self.alias_label.setText(alias)
        if png_bytes is not None:
            self.screen_surface.set_frame(png_bytes)
