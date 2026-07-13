from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from toksobot.devices.models import AndroidDevice
from toksobot.screens.group import (
    GroupBroadcaster,
    GroupMemberState,
    decide_group_targets,
)
from toksobot.screens.models import (
    DeviceCommand,
    NavigationCommand,
    PointerCommand,
    ScreenFrame,
    SessionHealth,
    StreamMode,
    SwipeCommand,
)
from toksobot.screens.protocols import ScreenTransport
from toksobot.screens.session import AdaptiveRatePolicy
from toksobot.ui.device_preview import DevicePreviewCard
from toksobot.ui.floating_panel import FloatingFocusPanel
from toksobot.ui.screen_worker import ScreenSessionController

_COMPACT_CARD_WIDTH = 125
_COMPACT_CARD_GAP = 6


class ControlWall(QWidget):
    command_requested = Signal(str, object)

    def __init__(self) -> None:
        super().__init__()
        self._cards: dict[str, DevicePreviewCard] = {}
        self._devices: dict[str, AndroidDevice] = {}
        self._frames: dict[str, ScreenFrame] = {}
        self._focused_serial: str | None = None
        self._reflow_pending = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.wall_page = QWidget()
        wall_layout = QVBoxLayout(self.wall_page)
        wall_layout.setContentsMargins(0, 0, 0, 0)
        wall_layout.setSpacing(10)
        self.empty_label = QLabel(
            "Connect an Android device to start a live control preview."
        )
        self.empty_label.setObjectName("emptyState")
        self.empty_label.setMinimumHeight(180)
        wall_layout.addWidget(self.empty_label)
        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("controlWallScroll")
        self.scroll_area.viewport().setObjectName("controlWallViewport")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        self.grid_host = QWidget()
        self.grid_host.setObjectName("controlWallCanvas")
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(_COMPACT_CARD_GAP)
        self.grid.setVerticalSpacing(_COMPACT_CARD_GAP)
        self.grid.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        self.scroll_area.setWidget(self.grid_host)
        self.scroll_area.viewport().installEventFilter(self)
        self.scroll_area.hide()
        wall_layout.addWidget(self.scroll_area, 1)
        layout.addWidget(self.wall_page)

        self.floating_panel = FloatingFocusPanel(self)
        self.floating_panel.closed.connect(self.close_focus)
        self.floating_panel.controller.command_requested.connect(
            self._send_focused_command
        )

    @property
    def card_count(self) -> int:
        return len(self._cards)

    @property
    def focused_serial(self) -> str | None:
        return self._focused_serial

    def card_for(self, serial: str) -> DevicePreviewCard:
        return self._cards[serial]

    def latest_frame(self, serial: str) -> ScreenFrame | None:
        return self._frames.get(serial)

    def set_devices(self, devices: list[AndroidDevice]) -> None:
        unique: dict[str, AndroidDevice] = {}
        for device in devices:
            if device.serial not in unique and len(unique) < 10:
                unique[device.serial] = device
        removed = set(self._cards) - set(unique)
        for serial in removed:
            card = self._cards.pop(serial)
            self._set_card_state(card, "selected", False)
            self.grid.removeWidget(card)
            card.deleteLater()
            self._frames.pop(serial, None)
        self._devices = unique
        for index, (serial, device) in enumerate(unique.items(), start=1):
            if serial not in self._cards:
                self._add_device(device, f"Phone {index:02d}")
        self._reflow()
        has_cards = bool(self._cards)
        self.empty_label.setVisible(not has_cards)
        self.scroll_area.setVisible(has_cards)
        if self._focused_serial not in self._cards:
            self.close_focus()

    def add_device(self, device: AndroidDevice) -> DevicePreviewCard:
        current = list(self._devices.values())
        current.append(device)
        self.set_devices(current)
        return self._cards[device.serial]

    def _add_device(self, device: AndroidDevice, alias: str) -> None:
        card = DevicePreviewCard(alias, StreamMode.ADB_FALLBACK)
        card.setToolTip(device.model)
        card.command_requested.connect(
            lambda command, serial=device.serial: self.command_requested.emit(
                serial, command
            )
        )
        card.focus_requested.connect(
            lambda serial=device.serial: self.open_focus(serial)
        )
        self._cards[device.serial] = card

    def open_focus(self, serial: str) -> None:
        card = self._cards.get(serial)
        if card is None:
            return
        previous_card = self._cards.get(self._focused_serial or "")
        if previous_card is not None and previous_card is not card:
            self._set_card_state(previous_card, "selected", False)
        self._focused_serial = serial
        self._set_card_state(card, "selected", True)
        frame = self._frames.get(serial)
        self.floating_panel.open_for(
            card.accessibleName(), frame.png_bytes if frame is not None else None
        )

    def close_focus(self) -> None:
        serial = self._focused_serial
        self._focused_serial = None
        self.floating_panel.hide()
        if serial is not None and serial in self._cards:
            card = self._cards[serial]
            self._set_card_state(card, "selected", False)
            card.setFocus(Qt.FocusReason.OtherFocusReason)

    def update_frame(self, serial: str, frame: ScreenFrame) -> None:
        card = self._cards.get(serial)
        if card is None:
            return
        self._frames[serial] = frame
        self._set_card_state(card, "degraded", False)
        card.set_frame(frame.png_bytes)
        card.set_status("Live")
        if serial == self._focused_serial:
            self.floating_panel.controller.screen_surface.set_frame(frame.png_bytes)

    def update_status(self, serial: str, message: str, *, error: bool = False) -> None:
        card = self._cards.get(serial)
        if card is not None:
            self._set_card_state(card, "degraded", error)
            card.set_status(message, error=error)

    @staticmethod
    def _set_card_state(card: DevicePreviewCard, name: str, value: bool) -> None:
        if card.property(name) is value:
            return
        card.setProperty(name, value)
        style = card.style()
        style.unpolish(card)
        style.polish(card)
        card.update()

    def selected_group_serials(self) -> tuple[str, ...]:
        return tuple(
            serial
            for serial, card in self._cards.items()
            if card.group_checkbox.isChecked()
        )

    def event(self, event: QEvent) -> bool:
        result = super().event(event)
        if event.type() is QEvent.Type.Resize:
            self._schedule_reflow()
        return result

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.scroll_area.viewport() and event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.Show,
        ):
            self._schedule_reflow()
        return super().eventFilter(watched, event)

    def _schedule_reflow(self) -> None:
        if self._reflow_pending:
            return
        self._reflow_pending = True
        QTimer.singleShot(0, self._run_scheduled_reflow)

    def _run_scheduled_reflow(self) -> None:
        self._reflow_pending = False
        self._reflow()

    def _reflow(self) -> None:
        width = max(1, self.scroll_area.viewport().width())
        columns = max(
            1,
            min(
                10,
                (width + _COMPACT_CARD_GAP)
                // (_COMPACT_CARD_WIDTH + _COMPACT_CARD_GAP),
            ),
        )
        for card in self._cards.values():
            self.grid.removeWidget(card)
        for index, card in enumerate(self._cards.values()):
            self.grid.addWidget(card, index // columns, index % columns)

    def _send_focused_command(self, command: DeviceCommand) -> None:
        if self._focused_serial is not None:
            self.command_requested.emit(self._focused_serial, command)


class ScreenFleetController(QObject):
    """Coordinate independent sessions without exposing transport work to widgets."""

    def __init__(
        self,
        wall: ControlWall,
        transport_factory: Callable[[AndroidDevice], ScreenTransport],
        session_factory: Callable[
            [ScreenTransport], ScreenSessionController
        ] = ScreenSessionController,
    ) -> None:
        super().__init__(wall)
        self._wall = wall
        self._transport_factory = transport_factory
        self._session_factory = session_factory
        self._sessions: dict[str, ScreenSessionController] = {}
        self._health: dict[str, SessionHealth] = {}
        self._rate_policy = AdaptiveRatePolicy()
        self._shutting_down = False
        wall.command_requested.connect(self._route_command)

    def set_devices(self, devices: list[AndroidDevice]) -> None:
        if self._shutting_down:
            return
        desired = {device.serial: device for device in devices[:10]}
        for serial in set(self._sessions) - set(desired):
            self._sessions.pop(serial).shutdown()
            self._health.pop(serial, None)
        for serial, device in desired.items():
            if serial in self._sessions:
                continue
            session = self._session_factory(self._transport_factory(device))
            session.frame_ready.connect(
                lambda frame, duration, current=serial, source=session: self._on_frame(
                    current, source, frame, duration
                )
            )
            session.failed.connect(
                lambda message, current=serial, source=session: self._on_session_error(
                    current, source, message
                )
            )
            session.command_failed.connect(
                lambda message, current=serial, source=session: self._on_session_error(
                    current, source, message
                )
            )
            self._sessions[serial] = session
            session.start()

    def shutdown(self) -> None:
        if self._shutting_down:
            return
        self._shutting_down = True
        for session in self._sessions.values():
            session.shutdown()
        self._sessions.clear()
        self._health.clear()

    def _on_frame(
        self,
        serial: str,
        source_session: object,
        frame: object,
        duration: float,
    ) -> None:
        if not self._is_current_session(serial, source_session):
            return
        if not isinstance(frame, ScreenFrame):
            self._wall.update_status(serial, "invalid screen frame", error=True)
            return
        self._wall.update_frame(serial, frame)
        self._health[serial] = SessionHealth(
            True,
            True,
            frame.size.orientation,
            mode=StreamMode.ADB_FALLBACK,
        )
        session = self._sessions.get(serial)
        if session is not None:
            interval = self._rate_policy.interval_ms(
                StreamMode.ADB_FALLBACK,
                visible=True,
                capture_seconds=max(0.0, duration),
            )
            session.set_interval(interval)
        card = self._wall.card_for(serial)
        card.set_fps(1.0 / duration if duration > 0 else 0.0)

    def _on_session_error(
        self, serial: str, source_session: object, message: str
    ) -> None:
        if self._is_current_session(serial, source_session):
            self._wall.update_status(serial, message, error=True)

    def _is_current_session(self, serial: str, source_session: object) -> bool:
        return (
            not self._shutting_down
            and self._sessions.get(serial) is source_session
        )

    def _route_command(self, leader_serial: str, command: object) -> None:
        if not isinstance(command, (PointerCommand, SwipeCommand, NavigationCommand)):
            return
        leader_session = self._sessions.get(leader_serial)
        if leader_session is None:
            return
        leader_session.send(command)
        selected = self._wall.selected_group_serials()
        leader_health = self._health.get(leader_serial)
        if leader_serial not in selected or leader_health is None:
            return
        leader_alias = self._wall.card_for(leader_serial).alias_label.text()
        leader = GroupMemberState(leader_alias, leader_health)
        followers: list[GroupMemberState] = []
        sinks: dict[str, ScreenSessionController] = {}
        for serial in selected:
            if serial == leader_serial or serial not in self._health:
                continue
            alias = self._wall.card_for(serial).alias_label.text()
            followers.append(GroupMemberState(alias, self._health[serial]))
            session = self._sessions.get(serial)
            if session is not None:
                sinks[alias] = session
        decision = decide_group_targets(leader, followers)
        GroupBroadcaster(sinks).broadcast(decision.eligible, command)
