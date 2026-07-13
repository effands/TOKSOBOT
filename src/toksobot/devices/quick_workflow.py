import re
import time
from collections.abc import Callable
from typing import Protocol


class DeviceAdb(Protocol):
    def run_device_text(
        self, serial: str, arguments: list[str], *, timeout: float
    ) -> str: ...


class QuickWorkflowError(RuntimeError):
    pass


class QuickWorkflowExecutor:
    """Execute small, operator-visible Android templates through injected ADB."""

    _TIKTOK_PACKAGE = "com.ss.android.ugc.trill"

    def __init__(
        self,
        adb: DeviceAdb,
        *,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._adb = adb
        self._sleep = sleep

    def run(
        self,
        serial: str,
        template_id: str,
        progress: Callable[[str], None] = lambda _message: None,
    ) -> str:
        if template_id != "tiktok.gallery":
            raise QuickWorkflowError("Unknown workflow template")

        progress("Opening TikTok")
        self._adb.run_device_text(
            serial,
            ["shell", "am", "force-stop", self._TIKTOK_PACKAGE],
            timeout=8,
        )
        self._adb.run_device_text(
            serial,
            [
                "shell",
                "monkey",
                "-p",
                self._TIKTOK_PACKAGE,
                "-c",
                "android.intent.category.LAUNCHER",
                "1",
            ],
            timeout=15,
        )
        self._sleep(2.0)
        width, height = self._screen_size(serial)

        progress("Opening creator")
        self._tap(serial, width // 2, round(height * 0.945))
        self._sleep(3.0)

        progress("Opening gallery")
        self._tap(serial, round(width * 0.08), round(height * 0.945))
        self._sleep(1.0)
        result = "TikTok gallery is open"
        progress(result)
        return result

    def _screen_size(self, serial: str) -> tuple[int, int]:
        output = self._adb.run_device_text(
            serial, ["shell", "wm", "size"], timeout=8
        )
        matches = re.findall(r"(\d+)x(\d+)", output)
        if not matches:
            raise QuickWorkflowError("Android screen size could not be read")
        width, height = (int(value) for value in matches[-1])
        return width, height

    def _tap(self, serial: str, x: int, y: int) -> None:
        self._adb.run_device_text(
            serial,
            ["shell", "input", "tap", str(x), str(y)],
            timeout=8,
        )
