from typing import Protocol

from toksobot.screens.models import DeviceCommand, ScreenFrame


class DeviceAdb(Protocol):
    def run_device_bytes(
        self, serial: str, arguments: list[str], *, timeout: float
    ) -> bytes: ...

    def run_device_text(
        self, serial: str, arguments: list[str], *, timeout: float
    ) -> str: ...


class ScreenTransport(Protocol):
    def capture(self) -> ScreenFrame: ...

    def send(self, command: DeviceCommand) -> None: ...

    def close(self) -> None: ...
