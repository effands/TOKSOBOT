from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from toksobot.ui.themes import THEMES, ThemeName


class AnimatedStackedWidget(QStackedWidget):
    def __init__(self) -> None:
        super().__init__()
        self.animation_duration = 180
        self.animations_enabled = True
        self._animation: QPropertyAnimation | None = None

    def set_animations_enabled(self, enabled: bool) -> None:
        self.animations_enabled = enabled

    def setCurrentIndex(self, index: int) -> None:
        if index == self.currentIndex() or not self.animations_enabled:
            super().setCurrentIndex(index)
            return
        super().setCurrentIndex(index)
        current = self.currentWidget()
        if current is None:
            return
        effect = QGraphicsOpacityEffect(current)
        current.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity", self)
        animation.setDuration(self.animation_duration)
        animation.setStartValue(0.28)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(lambda page=current: self._finish_animation(page))
        self._animation = animation
        animation.start()

    def _finish_animation(self, page: QWidget) -> None:
        effect = page.graphicsEffect()
        if effect is not None:
            effect.setEnabled(False)
        self._animation = None


class NavButton(QPushButton):
    def __init__(self, label: str, page_key: str, icon_text: str) -> None:
        super().__init__(f"{icon_text}   {label}")
        self.page_key = page_key
        self.label_text = label
        self.icon_text = icon_text
        self.setCheckable(True)
        self.setObjectName("navButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"Open {label}")

    def set_collapsed(self, collapsed: bool) -> None:
        self.setText(self.icon_text if collapsed else f"{self.icon_text}   {self.label_text}")


class MetricCard(QFrame):
    def __init__(
        self, title: str, value: str, tone: str, *, compact: bool = False
    ) -> None:
        super().__init__()
        self.setObjectName("metricCard")
        self.setProperty("tone", tone)
        if compact:
            self.setMinimumHeight(58)
            self.setMaximumHeight(62)
        else:
            self.setMinimumHeight(112)

        dot = QLabel("●")
        dot.setObjectName("statusSuccess" if tone == "ready" else "statusWarning")
        title_label = QLabel(title.upper())
        title_label.setObjectName("fleetChipLabel" if compact else "metricTitle")
        title_row = QHBoxLayout()
        title_row.setSpacing(7)
        title_row.addWidget(dot)
        title_row.addWidget(title_label)
        title_row.addStretch()

        self.value_label = QLabel(value)
        self.value_label.setObjectName("fleetChipValue" if compact else "metricValue")
        self.value_label.setAccessibleName(f"{title} count")

        if compact:
            compact_layout = QHBoxLayout(self)
            compact_layout.setContentsMargins(14, 8, 14, 8)
            compact_layout.setSpacing(10)
            compact_layout.addLayout(title_row)
            compact_layout.addWidget(self.value_label)
        else:
            standard_layout = QVBoxLayout(self)
            standard_layout.setContentsMargins(18, 15, 18, 15)
            standard_layout.setSpacing(4)
            standard_layout.addLayout(title_row)
            standard_layout.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)


def _theme_icon(theme: ThemeName) -> QIcon:
    palette = THEMES[theme]
    pixmap = QPixmap(84, 56)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QColor(palette.border_strong))
    painter.setBrush(QColor(palette.background))
    painter.drawRoundedRect(QRectF(1, 1, 82, 54), 9, 9)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(palette.panel_elevated))
    painter.drawRoundedRect(QRectF(8, 8, 20, 40), 5, 5)
    painter.drawRoundedRect(QRectF(34, 8, 42, 23), 5, 5)
    painter.setBrush(QColor(palette.accent))
    painter.drawRoundedRect(QRectF(34, 36, 27, 8), 4, 4)
    painter.setBrush(QColor(palette.success))
    painter.drawEllipse(QRectF(67, 36, 9, 9))
    painter.end()
    return QIcon(pixmap)


class ThemeCard(QPushButton):
    selected = Signal(object)

    def __init__(self, theme: ThemeName) -> None:
        palette = THEMES[theme]
        super().__init__(f"{palette.display_name}\n{palette.description}")
        self.theme = theme
        self.setCheckable(True)
        self.setObjectName("themeCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIcon(_theme_icon(theme))
        self.setIconSize(QSize(84, 56))
        self.setAccessibleName(f"Select {palette.display_name} theme")
        self.clicked.connect(self._emit_selection)

    def _emit_selection(self) -> None:
        self.selected.emit(self.theme)


class StatusBadge(QLabel):
    def __init__(self, text: str, tone: str) -> None:
        super().__init__(f"●  {text}")
        self.setObjectName("statusBadge")
        self.setProperty("tone", tone)
        self.setAccessibleName(f"Status: {text}")


class Toast(QLabel):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("toast")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.clear_message)
        self.hide()

    def show_message(self, message: str, tone: str, timeout_ms: int = 3200) -> None:
        self.setText(message)
        self.setProperty("tone", tone)
        self.style().unpolish(self)
        self.style().polish(self)
        self.show()
        if timeout_ms > 0:
            self._timer.start(timeout_ms)

    def clear_message(self) -> None:
        self._timer.stop()
        self.hide()
