from pathlib import Path

from toksobot.devices.adb_parser import parse_adb_devices
from toksobot.devices.models import ConnectionKind, DeviceState


def test_parse_adb_devices_preserves_state_and_metadata() -> None:
    output = Path("tests/fixtures/adb/mixed_devices.txt").read_text(encoding="utf-8")

    devices = parse_adb_devices(output)

    assert [device.serial for device in devices] == [
        "R58M123ABCD",
        "192.168.1.44:5555",
        "RF8N999ZZZZ",
        "emulator-5554",
    ]
    assert devices[0].model == "SM A546E"
    assert devices[0].product == "a54x"
    assert devices[0].transport_id == "1"
    assert devices[0].metadata == {
        "product": "a54x",
        "model": "SM_A546E",
        "device": "a54x",
        "transport_id": "1",
    }
    assert devices[0].state is DeviceState.ONLINE
    assert devices[0].connection is ConnectionKind.USB
    assert devices[1].connection is ConnectionKind.WIFI
    assert devices[2].state is DeviceState.UNAUTHORIZED
    assert devices[3].state is DeviceState.OFFLINE
    assert devices[3].connection is ConnectionKind.EMULATOR


def test_parse_adb_devices_ignores_noise_and_empty_lines() -> None:
    assert parse_adb_devices("* daemon started successfully *\n\nList of devices attached\n") == []


def test_parse_adb_devices_classifies_wireless_debugging_mdns_serial() -> None:
    devices = parse_adb_devices("adb-ABC123._adb-tls-connect._tcp device transport_id:5\n")

    assert devices[0].connection is ConnectionKind.WIFI


def test_parse_adb_devices_uses_unknown_state_and_skips_malformed_lines() -> None:
    devices = parse_adb_devices("malformed\nUSB-1 recovery transport_id:6\n")

    assert len(devices) == 1
    assert devices[0].serial == "USB-1"
    assert devices[0].state is DeviceState.UNKNOWN
    assert devices[0].transport_id == "6"
