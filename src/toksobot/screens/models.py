import math
from dataclasses import dataclass
from enum import StrEnum


class PointerAction(StrEnum):
    DOWN = "down"
    MOVE = "move"
    UP = "up"


class NavigationKey(StrEnum):
    BACK = "back"
    HOME = "home"
    RECENT = "recent"


class Orientation(StrEnum):
    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"


class StreamMode(StrEnum):
    PRIMARY = "primary"
    ADB_FALLBACK = "adb_fallback"


@dataclass(frozen=True, slots=True)
class ScreenSize:
    width: int
    height: int

    def __post_init__(self) -> None:
        if isinstance(self.width, bool) or isinstance(self.height, bool):
            raise TypeError("screen dimensions must be integers")
        if not isinstance(self.width, int) or not isinstance(self.height, int):
            raise TypeError("screen dimensions must be integers")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("screen dimensions must be positive")

    @property
    def is_portrait(self) -> bool:
        return self.height >= self.width

    @property
    def orientation(self) -> Orientation:
        return Orientation.PORTRAIT if self.is_portrait else Orientation.LANDSCAPE


@dataclass(frozen=True, slots=True)
class ScreenFrame:
    png_bytes: bytes
    size: ScreenSize
    sequence: int
    captured_at: float

    def __post_init__(self) -> None:
        if not isinstance(self.png_bytes, bytes) or not self.png_bytes:
            raise ValueError("screen frame must contain PNG bytes")
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int):
            raise TypeError("frame sequence must be an integer")
        if self.sequence < 0:
            raise ValueError("frame sequence cannot be negative")
        if not math.isfinite(self.captured_at) or self.captured_at < 0:
            raise ValueError("capture timestamp must be finite and non-negative")


@dataclass(frozen=True, slots=True)
class PointerCommand:
    action: PointerAction
    x: float
    y: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.x) or not math.isfinite(self.y):
            raise ValueError("pointer coordinates must be finite and normalized")
        if not 0.0 <= self.x <= 1.0 or not 0.0 <= self.y <= 1.0:
            raise ValueError("pointer coordinates must be normalized")


@dataclass(frozen=True, slots=True)
class SwipeCommand:
    start_x: float
    start_y: float
    end_x: float
    end_y: float
    duration_ms: int = 300

    def __post_init__(self) -> None:
        coordinates = (self.start_x, self.start_y, self.end_x, self.end_y)
        if any(not math.isfinite(value) or not 0.0 <= value <= 1.0 for value in coordinates):
            raise ValueError("swipe coordinates must be normalized")
        if isinstance(self.duration_ms, bool) or not isinstance(self.duration_ms, int):
            raise TypeError("swipe duration must be an integer")
        if not 1 <= self.duration_ms <= 10_000:
            raise ValueError("swipe duration is out of range")


@dataclass(frozen=True, slots=True)
class NavigationCommand:
    key: NavigationKey


type DeviceCommand = PointerCommand | SwipeCommand | NavigationCommand


@dataclass(frozen=True, slots=True)
class SessionHealth:
    online: bool
    controllable: bool
    orientation: Orientation
    foreground_package: str | None = None
    mode: StreamMode = StreamMode.ADB_FALLBACK

    def __post_init__(self) -> None:
        if self.foreground_package is not None and not self.foreground_package.strip():
            raise ValueError("foreground package cannot be blank")
