from itertools import pairwise

import pytest
from PySide6.QtWidgets import QAbstractItemView
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.ui.main_window import MainWindow
from toksobot.ui.themes import ThemeName


def test_window_device_table_is_read_only(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.device_table.editTriggers() == QAbstractItemView.EditTrigger.NoEditTriggers


def test_workflow_page_runs_saved_template_on_selected_ready_device(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    device = AndroidDevice("SAFE-1", DeviceState.ONLINE, ConnectionKind.USB)
    requested: list[tuple[str, str]] = []
    window.quick_workflow_requested.connect(
        lambda serial, template: requested.append((serial, template))
    )

    window.set_devices([device])
    window.nav_buttons["workflows"].click()
    window.workflow_start_button.click()

    assert window.current_page_key == "workflows"
    assert window.workflow_device_combo.currentText() == "Phone 01"
    assert window.workflow_template_combo.currentData() == "tiktok.gallery"
    assert requested == [("SAFE-1", "tiktok.gallery")]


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
    assert window.connected_metric.value_label.text() == "2"
    assert window.ready_metric.value_label.text() == "1"
    assert window.attention_metric.value_label.text() == "1"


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


def test_window_distinguishes_empty_fleet_from_discovery_error(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    window.set_devices([])

    assert window.empty_state.text() == "No Android devices detected"
    assert window.device_table.isHidden()
    assert window.empty_state.property("tone") == "neutral"

    window.show_discovery_error("ADB unavailable")

    assert window.empty_state.text() == "Device discovery failed"
    assert window.empty_state.property("tone") == "error"
    assert window.toast.text() == "Discovery failed: ADB unavailable"
    assert window.toast.property("tone") == "error"


def test_window_wifi_busy_state_updates_button_copy(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    window.set_wifi_connecting(True)

    assert not window.connect_wifi_button.isEnabled()
    assert window.connect_wifi_button.text() == "Connecting..."

    window.set_wifi_connecting(False)

    assert window.connect_wifi_button.isEnabled()
    assert window.connect_wifi_button.text() == "Connect Wi-Fi"


def test_devices_uses_compact_metrics_and_spacing(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.devices_page.layout().spacing() <= 10
    assert window.device_metrics_panel.objectName() == "deviceMetricsPanel"
    assert window.device_metrics_panel.maximumHeight() <= 86
    assert window.connection_card.layout().contentsMargins().top() <= 12
    assert window.connection_card.layout().spacing() <= 7

    window.set_devices(
        [AndroidDevice("USB-1", DeviceState.ONLINE, ConnectionKind.USB)]
    )

    assert window.connected_metric.value_label.text() == "1"
    assert window.ready_metric.value_label.text() == "1"
    assert window.attention_metric.value_label.text() == "0"


def test_dashboard_toolbar_is_compact_and_keeps_actions(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    assert window.dashboard_toolbar.objectName() == "dashboardFleetToolbar"
    assert window.dashboard_toolbar.maximumHeight() <= 58
    assert window.dashboard_refresh_button.text() == "Refresh"
    assert window.dashboard_open_devices_button.text() == "Devices"


def test_dashboard_summaries_use_accessible_semantic_chips(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    chips = [
        (
            window.dashboard_connected_summary,
            "connected",
            window.dashboard_connected_label,
            window.dashboard_connected_value,
        ),
        (
            window.dashboard_ready_summary,
            "ready",
            window.dashboard_ready_label,
            window.dashboard_ready_value,
        ),
        (
            window.dashboard_attention_summary,
            "attention",
            window.dashboard_attention_label,
            window.dashboard_attention_value,
        ),
    ]
    for chip, tone, label, value in chips:
        assert chip.objectName() == "fleetStatusChip"
        assert chip.property("tone") == tone
        assert chip.isAncestorOf(label)
        assert chip.isAncestorOf(value)
        assert label.text()
        assert label.accessibleName()
        assert value.text() == "0"
        assert value.accessibleName()


@pytest.mark.parametrize("theme", list(ThemeName))
def test_dashboard_toolbar_children_fit_at_minimum_window_size(
    qtbot: QtBot, theme: ThemeName
) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.resize(window.minimumSize())
    window.apply_theme(theme, persist=False)
    window._set_dashboard_summary(999, 999, 999)
    window.show()
    qtbot.waitExposed(window)

    children = [
        window.dashboard_connected_summary,
        window.dashboard_ready_summary,
        window.dashboard_attention_summary,
        window.dashboard_refresh_button,
        window.dashboard_open_devices_button,
    ]
    for child in children:
        assert child.width() >= child.sizeHint().width()

    for left, right in pairwise(children):
        assert left.geometry().right() < right.geometry().left()
