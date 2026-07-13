from PySide6.QtCore import QEvent, QRectF, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QKeyEvent, QMouseEvent, QPainter, QPaintEvent, QPixmap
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
    SwipeCommand,
)


class ScreenSurface(QWidget):
    command_requested = Signal(object)
    focus_requested = Signal()
    aspect_ratio_changed = Signal(float)

    def __init__(self, *, interactive: bool = True) -> None:
        super().__init__()
        self.setObjectName("screenSurface")
        self.setMinimumSize(108, 192)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self._pixmap = QPixmap()
        self._screen_size: ScreenSize | None = None
        self._pointer_active = False
        self._interactive = interactive

    @property
    def content_aspect_ratio(self) -> float | None:
        if self._screen_size is None:
            return None
        return self._screen_size.width / self._screen_size.height

    def set_frame(self, png_bytes: bytes) -> bool:
        pixmap = QPixmap()
        if not pixmap.loadFromData(png_bytes) or pixmap.isNull():
            return False
        previous_ratio = self.content_aspect_ratio
        self._pixmap = pixmap
        self._screen_size = ScreenSize(pixmap.width(), pixmap.height())
        current_ratio = self.content_aspect_ratio
        if current_ratio is not None and current_ratio != previous_ratio:
            self.aspect_ratio_changed.emit(current_ratio)
        self.update()
        return True

    def clear_frame(self) -> None:
        self._pixmap = QPixmap()
        self._screen_size = None
        self._pointer_active = False
        self.update()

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
        if not self._interactive:
            self.focus_requested.emit()
            event.accept()
            return
        point = self._normalized(event)
        if point is None:
            return
        self._pointer_active = True
        self.command_requested.emit(PointerCommand(PointerAction.DOWN, *point))

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._interactive:
            event.accept()
            return
        if not self._pointer_active:
            return
        point = self._normalized(event)
        if point is not None:
            self.command_requested.emit(PointerCommand(PointerAction.MOVE, *point))

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if not self._interactive:
            if event.button() is Qt.MouseButton.LeftButton:
                event.accept()
            return
        if event.button() is not Qt.MouseButton.LeftButton or not self._pointer_active:
            return
        self._pointer_active = False
        point = self._normalized(event)
        if point is not None:
            self.command_requested.emit(PointerCommand(PointerAction.UP, *point))

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if not self._interactive:
            if event.button() is Qt.MouseButton.LeftButton:
                event.accept()
            return
        if event.button() is Qt.MouseButton.LeftButton:
            self.focus_requested.emit()
            event.accept()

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
        del mode
        self.setObjectName("devicePreviewCard")
        self.setProperty("selected", False)
        self.setProperty("degraded", False)
        self.setAccessibleName(alias)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(110, 210)
        self.setMaximumSize(125, 250)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)

        self.screen_surface = ScreenSurface(interactive=False)
        self.screen_surface.setMinimumSize(106, 206)
        layout.addWidget(self.screen_surface)

        num = alias.split(" - ", 1)[0] if " - " in alias else alias.rsplit(" ", 1)[-1]
        self.number_badge = QLabel(num, self)
        self.number_badge.setObjectName("deviceNumberBadge")
        self.number_badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._refit_number_badge()

        # Compatibility-only state retained until ControlWall integration moves group
        # selection and operational telemetry out of the compact thumbnail.
        self.alias_label = QLabel(alias, self)
        self.alias_label.hide()
        self.group_checkbox = QCheckBox("Group")
        self.group_checkbox.setParent(self)
        self.group_checkbox.hide()

        self.screen_surface.command_requested.connect(self.command_requested)
        self.screen_surface.focus_requested.connect(self.focus_requested)

    def set_frame(self, png_bytes: bytes) -> bool:
        return self.screen_surface.set_frame(png_bytes)

    def set_alias(self, alias: str) -> None:
        self.setAccessibleName(alias)
        self.alias_label.setText(alias)
        num = alias.split(" - ", 1)[0] if " - " in alias else alias.rsplit(" ", 1)[-1]
        self.number_badge.setText(num)
        self._refit_number_badge()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange) and hasattr(
            self, "number_badge"
        ):
            self._refit_number_badge()

    def _refit_number_badge(self) -> None:
        self.number_badge.adjustSize()
        self.number_badge.move(5, 5)
        self.number_badge.raise_()

    def set_mode(self, mode: StreamMode) -> None:
        del mode

    def set_status(self, text: str, *, error: bool = False) -> None:
        del text, error

    def set_fps(self, frames_per_second: float) -> None:
        del frames_per_second

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter,
            Qt.Key.Key_Space,
        ):
            if not event.isAutoRepeat():
                self.focus_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() is Qt.MouseButton.LeftButton:
            self.focus_requested.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() is Qt.MouseButton.LeftButton:
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() is Qt.MouseButton.LeftButton:
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class FocusController(QFrame):
    command_requested = Signal(object)
    close_requested = Signal()
    reconnect_requested = Signal()
    screenshot_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("focusController")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.top_bar = QFrame()
        self.top_bar.setObjectName("focusTopBar")
        self.top_bar.setFixedHeight(36)
        header = QHBoxLayout(self.top_bar)
        header.setContentsMargins(6, 3, 4, 3)
        header.setSpacing(3)
        self.number_badge = QLabel("00")
        self.number_badge.setObjectName("focusNumberBadge")
        header.addWidget(self.number_badge)
        header.addStretch(1)

        # Navigation buttons in top bar — icon only, 28×28
        self.home_button = QPushButton("⌂")
        self.recent_button = QPushButton("▦")
        self.back_button = QPushButton("←")
        self.up_button = QPushButton("↑")
        self.down_button = QPushButton("↓")
        navigation_actions = (
            (self.home_button, "Home"),
            (self.recent_button, "Recent apps"),
            (self.back_button, "Back"),
            (self.up_button, "Swipe up"),
            (self.down_button, "Swipe down"),
        )
        for button, description in navigation_actions:
            button.setObjectName("focusNavigationAction")
            button.setAccessibleName(description)
            button.setToolTip(description)
            button.setFixedSize(28, 28)
            header.addWidget(button)

        self.reconnect_button = QPushButton("↻")
        self.screenshot_button = QPushButton("▣")
        self.close_button = QPushButton("×")
        header_actions = (
            (self.reconnect_button, "Reconnect phone"),
            (self.screenshot_button, "Screenshot unavailable"),
            (self.close_button, "Close phone control"),
        )
        for button, description in header_actions:
            button.setObjectName("focusHeaderAction")
            button.setAccessibleName(description)
            button.setToolTip(description)
            button.setFixedSize(28, 28)
        header.addWidget(self.reconnect_button)
        header.addWidget(self.screenshot_button)
        header.addWidget(self.close_button)
        layout.addWidget(self.top_bar)

        self.status_bar = QFrame()
        self.status_bar.setObjectName("focusStatusBar")
        self.status_bar.setFixedHeight(22)
        metadata = QHBoxLayout(self.status_bar)
        metadata.setContentsMargins(8, 0, 6, 0)
        metadata.setSpacing(5)
        self.status_label = QLabel("Waiting for preview")
        self.status_label.setObjectName("focusStatus")
        metadata.addWidget(self.status_label)
        self.alias_label = QLabel("Focused device")
        self.alias_label.setObjectName("focusAlias")
        metadata.addWidget(self.alias_label, 1)
        self.mode_badge = QLabel()
        self.mode_badge.setObjectName("focusModeBadge")
        metadata.addWidget(self.mode_badge)
        self.group_checkbox = QCheckBox("Group")
        self.group_checkbox.setObjectName("focusGroupControl")
        self.group_checkbox.setAccessibleName("Include phone in group control")
        metadata.addWidget(self.group_checkbox)
        layout.addWidget(self.status_bar)
        self.set_status("Waiting for preview")
        self.set_mode(StreamMode.ADB_FALLBACK)

        body = QWidget()
        body.setObjectName("focusBody")
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        self.screen_surface = ScreenSurface()
        self.screen_surface.setMinimumSize(120, 220)
        body_layout.addWidget(self.screen_surface, 1)

        # Keep side_toolbar in tree (for test compatibility) but truly hidden
        self.side_toolbar = QFrame()
        self.side_toolbar.setObjectName("focusSideToolbar")
        self.side_toolbar.setMaximumWidth(0)  # width=0, screen fills full width
        body_layout.addWidget(self.side_toolbar)
        layout.addWidget(body, 1)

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
        self.up_button.clicked.connect(
            lambda: self.command_requested.emit(SwipeCommand(0.5, 0.75, 0.5, 0.25))
        )
        self.down_button.clicked.connect(
            lambda: self.command_requested.emit(SwipeCommand(0.5, 0.25, 0.5, 0.75))
        )
        self.close_button.clicked.connect(self.close_requested)
        self.reconnect_button.clicked.connect(self.reconnect_requested)
        self.screenshot_button.setEnabled(False)
        self.screenshot_button.clicked.connect(self.screenshot_requested)

    def set_device(self, alias: str, png_bytes: bytes | None = None) -> None:
        num = alias.split(" - ", 1)[0] if " - " in alias else "00"
        self.number_badge.setText(num)
        self.alias_label.setText(alias)
        if png_bytes is not None:
            self.screen_surface.set_frame(png_bytes)

    def set_status(self, text: str, *, error: bool = False) -> None:
        self.status_label.setText(text)
        self.status_label.setAccessibleName(f"Focused phone status: {text}")
        self.status_label.setProperty("error", error)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def set_mode(self, mode: StreamMode) -> None:
        text = "PRIMARY" if mode is StreamMode.PRIMARY else "ADB FALLBACK"
        description = "Primary" if mode is StreamMode.PRIMARY else "ADB fallback"
        self.mode_badge.setText(text)
        self.mode_badge.setAccessibleName(f"Transport mode: {description}")
        self.mode_badge.setProperty("mode", mode.value)
        self.mode_badge.style().unpolish(self.mode_badge)
        self.mode_badge.style().polish(self.mode_badge)

    def set_group_checked(self, checked: bool) -> None:
        blocker = QSignalBlocker(self.group_checkbox)
        self.group_checkbox.setChecked(checked)
        del blocker
