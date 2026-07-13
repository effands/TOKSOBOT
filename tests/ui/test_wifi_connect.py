from PySide6.QtCore import Qt
from PySide6.QtTest import QSignalSpy
from pytestqt.qtbot import QtBot

from toksobot.ui.main_window import MainWindow


def test_wifi_connect_emits_trimmed_endpoint(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.wifi_endpoint.setText(" 192.168.1.44:5555 ")

    with qtbot.waitSignal(window.connect_wifi_requested, timeout=1000) as signal:
        qtbot.mouseClick(window.connect_wifi_button, Qt.MouseButton.LeftButton)

    assert signal.args == ["192.168.1.44:5555"]


def test_wifi_connect_rejects_blank_endpoint_without_emitting(qtbot: QtBot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.wifi_endpoint.setText("   ")
    signal = QSignalSpy(window.connect_wifi_requested)

    qtbot.mouseClick(window.connect_wifi_button, Qt.MouseButton.LeftButton)

    assert signal.count() == 0
    assert window.status_label.text() == "Enter a Wi-Fi endpoint in IPv4:port format"
