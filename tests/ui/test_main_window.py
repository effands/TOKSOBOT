from PySide6.QtWidgets import QAbstractItemView
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.ui.main_window import MainWindow


def test_window_device_table_is_read_only(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.device_table.editTriggers() == QAbstractItemView.EditTrigger.NoEditTriggers


def test_window_renders_device_rows_and_summary(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    devices = [
        AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB, model="SM A546E"),
        AndroidDevice("192.168.1.44:5555", DeviceState.UNAUTHORIZED, ConnectionKind.WIFI),
    ]

    window.set_devices(devices)

    assert window.device_table.rowCount() == 2
    assert window.device_table.item(0, 1).text() == "SM A546E"
    assert window.device_table.item(1, 3).text() == "unauthorized"
    assert window.status_label.text() == "2 device(s) detected · 1 ready"


def test_window_shows_discovery_error(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.set_devices(
        [AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB)]
    )

    window.show_discovery_error("ADB executable was not found on PATH")

    assert window.device_table.rowCount() == 0
    assert window.status_label.text() == "Discovery failed: ADB executable was not found on PATH"


def test_window_wifi_error_preserves_current_fleet(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.set_devices(
        [AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB)]
    )

    window.show_wifi_error("connection refused")

    assert window.device_table.rowCount() == 1
    assert window.device_table.item(0, 0).text() == "USB-1"
    assert window.status_label.text() == "Wi-Fi connection failed: connection refused"
