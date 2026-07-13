import re
import struct
import time
from collections.abc import Callable

from toksobot.screens.geometry import project_point
from toksobot.screens.models import (
    DeviceCommand,
    NavigationCommand,
    NavigationKey,
    PointerAction,
    PointerCommand,
    ScreenFrame,
    ScreenSize,
    SwipeCommand,
)
from toksobot.screens.protocols import DeviceAdb

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_SIZE_PATTERN = re.compile(r"(\d+)x(\d+)")
_KEYCODES = {
    NavigationKey.BACK: "4",
    NavigationKey.HOME: "3",
    NavigationKey.RECENT: "187",
}


class ScreenCaptureError(RuntimeError):
    """Raised when a fallback frame cannot be validated."""


class UnsupportedScreenCommand(RuntimeError):
    """Raised when the fallback transport cannot execute a command safely."""


class AdbScreenTransport:
    def __init__(
        self,
        serial: str,
        adb: DeviceAdb,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._serial = serial
        self._adb = adb
        self._clock = clock
        self._sequence = 0
        self._size: ScreenSize | None = None
        self._pointer_start: tuple[float, float] | None = None
        self._pointer_latest: tuple[float, float] | None = None

    def capture(self) -> ScreenFrame:
        png_bytes = self._adb.run_device_bytes(
            self._serial, ["exec-out", "screencap", "-p"], timeout=5.0
        )
        size = _png_size(png_bytes)
        self._size = size
        frame = ScreenFrame(png_bytes, size, self._sequence, self._clock())
        self._sequence += 1
        return frame

    def send(self, command: DeviceCommand) -> None:
        if isinstance(command, NavigationCommand):
            self._shell(["input", "keyevent", _KEYCODES[command.key]])
            return
        if isinstance(command, SwipeCommand):
            self._send_swipe(command)
            return
        if not isinstance(command, PointerCommand):
            raise UnsupportedScreenCommand("unsupported fallback command")
        if command.action is PointerAction.DOWN:
            self._pointer_start = (command.x, command.y)
            self._pointer_latest = self._pointer_start
            return
        if command.action is PointerAction.MOVE:
            if self._pointer_start is None:
                raise UnsupportedScreenCommand("pointer move requires active pointer")
            self._pointer_latest = (command.x, command.y)
            return
        if self._pointer_start is None:
            raise UnsupportedScreenCommand("pointer up requires active pointer")
        start = self._pointer_start
        latest = (command.x, command.y)
        self._pointer_start = None
        self._pointer_latest = None
        if abs(start[0] - latest[0]) < 0.01 and abs(start[1] - latest[1]) < 0.01:
            x, y = project_point(*latest, self._ensure_size())
            self._shell(["input", "tap", str(x), str(y)])
            return
        self._send_swipe(SwipeCommand(*start, *latest))

    def close(self) -> None:
        self._pointer_start = None
        self._pointer_latest = None

    def _send_swipe(self, command: SwipeCommand) -> None:
        size = self._ensure_size()
        start_x, start_y = project_point(command.start_x, command.start_y, size)
        end_x, end_y = project_point(command.end_x, command.end_y, size)
        self._shell(
            [
                "input",
                "swipe",
                str(start_x),
                str(start_y),
                str(end_x),
                str(end_y),
                str(command.duration_ms),
            ]
        )

    def _ensure_size(self) -> ScreenSize:
        if self._size is not None:
            return self._size
        output = self._adb.run_device_text(
            self._serial, ["shell", "wm", "size"], timeout=5.0
        )
        matches = _SIZE_PATTERN.findall(output)
        if not matches:
            raise ScreenCaptureError("unable to determine device screen size")
        width, height = matches[-1]
        self._size = ScreenSize(int(width), int(height))
        return self._size

    def _shell(self, arguments: list[str]) -> None:
        self._adb.run_device_text(
            self._serial, ["shell", *arguments], timeout=5.0
        )


def _png_size(png_bytes: bytes) -> ScreenSize:
    if len(png_bytes) < 24 or not png_bytes.startswith(_PNG_SIGNATURE):
        raise ScreenCaptureError("invalid PNG screen frame")
    width, height = struct.unpack(">II", png_bytes[16:24])
    return ScreenSize(width, height)
