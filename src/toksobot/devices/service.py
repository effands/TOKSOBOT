from typing import Protocol

from toksobot.devices.models import AndroidDevice, DeviceState


class DeviceClient(Protocol):
    def list_devices(self) -> list[AndroidDevice]: ...

    def connect(self, endpoint: str) -> str: ...


class DeviceService:
    def __init__(self, client: DeviceClient) -> None:
        self._client = client

    def discover(self) -> list[AndroidDevice]:
        priority = {
            DeviceState.ONLINE: 0,
            DeviceState.UNAUTHORIZED: 1,
            DeviceState.OFFLINE: 2,
            DeviceState.UNKNOWN: 3,
        }
        return sorted(
            self._client.list_devices(),
            key=lambda device: (priority[device.state], device.serial),
        )

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]:
        message = self._client.connect(endpoint)
        return message, self.discover()
