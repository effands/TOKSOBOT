import threading

from toksobot.screens.models import ScreenFrame, StreamMode


class LatestFrameBuffer:
    """A thread-safe single-frame mailbox that drops stale preview frames."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._frame: ScreenFrame | None = None

    def put(self, frame: ScreenFrame) -> None:
        with self._lock:
            self._frame = frame

    def take(self) -> ScreenFrame | None:
        with self._lock:
            frame = self._frame
            self._frame = None
            return frame


class AdaptiveRatePolicy:
    """Select a conservative target rate without allowing capture overlap."""

    def frames_per_second(
        self,
        mode: StreamMode,
        *,
        visible: bool,
        capture_seconds: float = 0.0,
    ) -> int:
        if capture_seconds < 0:
            raise ValueError("capture duration cannot be negative")
        if mode is StreamMode.PRIMARY:
            return 8 if visible else 2
        if not visible or capture_seconds >= 0.5:
            return 1
        return 2

    def interval_ms(
        self,
        mode: StreamMode,
        *,
        visible: bool,
        capture_seconds: float = 0.0,
    ) -> int:
        fps = self.frames_per_second(
            mode, visible=visible, capture_seconds=capture_seconds
        )
        return 1000 // fps
