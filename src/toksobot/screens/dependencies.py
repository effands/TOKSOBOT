import shutil
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ScreenBackendResolution:
    primary_available: bool
    active_backend: str
    operator_message: str


def resolve_screen_backend(
    *, which: Callable[[str], str | None] = shutil.which
) -> ScreenBackendResolution:
    if which("scrcpy") is None:
        return ScreenBackendResolution(
            False,
            "adb_fallback",
            "scrcpy unavailable · using ADB fallback",
        )
    return ScreenBackendResolution(
        True,
        "adb_fallback",
        "scrcpy detected · embedded backend not enabled",
    )
