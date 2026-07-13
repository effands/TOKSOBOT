from typing import Protocol

from PySide6.QtCore import QObject, Signal, Slot

from toksobot.devices.models import AndroidDevice


class DiscoveryService(Protocol):
    def discover(self) -> list[AndroidDevice]: ...

    def connect_wifi(self, endpoint: str) -> tuple[str, list[AndroidDevice]]: ...


class DevicePollWorker(QObject):
    devices_ready = Signal(list)
    discovery_failed = Signal(str)
    wifi_failed = Signal(str)
    connection_succeeded = Signal(str)
    wifi_completed = Signal()

    def __init__(self, service: DiscoveryService) -> None:
        super().__init__()
        self._service = service

    @Slot()
    def poll_once(self) -> None:
        try:
            self.devices_ready.emit(self._service.discover())
        except Exception as error:
            self.discovery_failed.emit(str(error))

    @Slot(str)
    def connect_wifi(self, endpoint: str) -> None:
        try:
            message, devices = self._service.connect_wifi(endpoint)
            self.devices_ready.emit(devices)
            self.connection_succeeded.emit(message)
        except Exception as error:
            self.wifi_failed.emit(str(error))
        finally:
            self.wifi_completed.emit()
