import struct

import pytest

from toksobot.screens.adb_transport import AdbScreenTransport, UnsupportedScreenCommand
from toksobot.screens.models import (
    NavigationCommand,
    NavigationKey,
    PointerAction,
    PointerCommand,
    ScreenSize,
)


def fake_png(width: int = 1080, height: int = 1920) -> bytes:
    header = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"
    return header + struct.pack(">II", width, height) + b"fake"


class RecordingAdb:
    def __init__(self) -> None:
        self.binary_calls: list[tuple[str, tuple[str, ...], float]] = []
        self.text_calls: list[tuple[str, tuple[str, ...], float]] = []

    def run_device_bytes(self, serial: str, arguments: list[str], *, timeout: float) -> bytes:
        self.binary_calls.append((serial, tuple(arguments), timeout))
        return fake_png()

    def run_device_text(self, serial: str, arguments: list[str], *, timeout: float) -> str:
        self.text_calls.append((serial, tuple(arguments), timeout))
        if arguments == ["shell", "wm", "size"]:
            return "Physical size: 1080x1920"
        return ""


def test_capture_reads_png_dimensions_without_extra_ui_dependency() -> None:
    adb = RecordingAdb()
    transport = AdbScreenTransport("SAFE-DEVICE", adb, clock=lambda: 10.5)

    frame = transport.capture()

    assert frame.png_bytes == fake_png()
    assert frame.size == ScreenSize(1080, 1920)
    assert frame.sequence == 0
    assert adb.binary_calls == [
        ("SAFE-DEVICE", ("exec-out", "screencap", "-p"), 5.0)
    ]


def test_pointer_down_up_sends_projected_tap() -> None:
    adb = RecordingAdb()
    transport = AdbScreenTransport("SAFE-DEVICE", adb)

    transport.send(PointerCommand(PointerAction.DOWN, 0.5, 0.25))
    transport.send(PointerCommand(PointerAction.UP, 0.5, 0.25))

    assert adb.text_calls[-1] == (
        "SAFE-DEVICE",
        ("shell", "input", "tap", "540", "480"),
        5.0,
    )


@pytest.mark.parametrize(
    ("key", "keycode"),
    [(NavigationKey.BACK, "4"), (NavigationKey.HOME, "3"), (NavigationKey.RECENT, "187")],
)
def test_navigation_uses_stable_android_keycodes(key: NavigationKey, keycode: str) -> None:
    adb = RecordingAdb()
    transport = AdbScreenTransport("SAFE-DEVICE", adb)

    transport.send(NavigationCommand(key))

    assert adb.text_calls[-1][1] == ("shell", "input", "keyevent", keycode)


def test_pointer_up_without_down_is_rejected() -> None:
    transport = AdbScreenTransport("SAFE-DEVICE", RecordingAdb())

    with pytest.raises(UnsupportedScreenCommand, match="active pointer"):
        transport.send(PointerCommand(PointerAction.UP, 0.5, 0.5))
