from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType


class DeviceState(StrEnum):
    ONLINE = "device"
    OFFLINE = "offline"
    UNAUTHORIZED = "unauthorized"
    UNKNOWN = "unknown"


class ConnectionKind(StrEnum):
    USB = "usb"
    WIFI = "wifi"
    EMULATOR = "emulator"


@dataclass(frozen=True, slots=True)
class AndroidDevice:
    serial: str
    state: DeviceState
    connection: ConnectionKind
    model: str = "Unknown"
    product: str | None = None
    transport_id: str | None = None
    metadata: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
