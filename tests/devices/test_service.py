from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.devices.service import DeviceService


class StubClient:
    def __init__(self, devices: list[AndroidDevice]) -> None:
        self.devices = devices
        self.connected: list[str] = []

    def list_devices(self) -> list[AndroidDevice]:
        return self.devices

    def connect(self, endpoint: str) -> str:
        self.connected.append(endpoint)
        return f"connected to {endpoint}"


def test_discover_sorts_by_state_priority_then_serial() -> None:
    client = StubClient(
        [
            AndroidDevice("B", DeviceState.OFFLINE, ConnectionKind.USB),
            AndroidDevice("D", DeviceState.UNKNOWN, ConnectionKind.USB),
            AndroidDevice("C", DeviceState.UNAUTHORIZED, ConnectionKind.USB),
            AndroidDevice(
                "A",
                DeviceState.ONLINE,
                ConnectionKind.WIFI,
                model="Pixel 7",
                metadata={"transport_id": "4"},
            ),
        ]
    )

    fleet = DeviceService(client).discover()

    assert [device.serial for device in fleet] == ["A", "C", "B", "D"]
    assert fleet[0].metadata == {"transport_id": "4"}


def test_connect_wifi_refreshes_the_fleet() -> None:
    device = AndroidDevice("192.168.1.44:5555", DeviceState.ONLINE, ConnectionKind.WIFI)
    client = StubClient([device])
    service = DeviceService(client)

    message, fleet = service.connect_wifi("192.168.1.44:5555")

    assert message == "connected to 192.168.1.44:5555"
    assert fleet == [device]
    assert client.connected == ["192.168.1.44:5555"]
