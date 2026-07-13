from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState


def _connection_kind(serial: str) -> ConnectionKind:
    if serial.startswith("emulator-"):
        return ConnectionKind.EMULATOR
    if ":" in serial or serial.endswith("._adb-tls-connect._tcp"):
        return ConnectionKind.WIFI
    return ConnectionKind.USB


def _device_state(raw: str) -> DeviceState:
    try:
        return DeviceState(raw)
    except ValueError:
        return DeviceState.UNKNOWN


def parse_adb_devices(output: str) -> list[AndroidDevice]:
    devices: list[AndroidDevice] = []
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("List of devices", "*")):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, raw_state, *tokens = parts
        metadata = dict(token.split(":", 1) for token in tokens if ":" in token)
        devices.append(
            AndroidDevice(
                serial=serial,
                state=_device_state(raw_state),
                connection=_connection_kind(serial),
                model=metadata.get("model", "Unknown").replace("_", " "),
                product=metadata.get("product"),
                transport_id=metadata.get("transport_id"),
                metadata=metadata,
            )
        )
    return devices
