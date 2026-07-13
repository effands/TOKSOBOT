import pytest

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState


def test_android_device_metadata_rejects_mutation() -> None:
    device = AndroidDevice(
        "USB-1",
        DeviceState.ONLINE,
        ConnectionKind.USB,
        metadata={"model": "Pixel_7"},
    )

    with pytest.raises(TypeError):
        device.metadata["model"] = "Changed"


def test_android_device_copies_constructor_metadata() -> None:
    metadata = {"model": "Pixel_7"}
    device = AndroidDevice(
        "USB-1",
        DeviceState.ONLINE,
        ConnectionKind.USB,
        metadata=metadata,
    )

    metadata["model"] = "Changed"

    assert device.metadata["model"] == "Pixel_7"
