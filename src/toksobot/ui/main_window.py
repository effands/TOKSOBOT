from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from toksobot.devices.models import AndroidDevice, DeviceState


class MainWindow(QMainWindow):
    connect_wifi_requested = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("TOKSO BOT")
        self.resize(980, 600)
        self.refresh_button = QPushButton("Refresh Devices")
        self.wifi_endpoint = QLineEdit()
        self.wifi_endpoint.setPlaceholderText("192.168.1.44:5555")
        self.connect_wifi_button = QPushButton("Connect Wi-Fi")
        self.connect_wifi_button.clicked.connect(self._request_wifi_connection)
        self.status_label = QLabel("Device discovery has not run")
        self.device_table = QTableWidget(0, 4)
        self.device_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.device_table.setHorizontalHeaderLabels(["Serial", "Model", "Connection", "State"])
        self.device_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        layout = QVBoxLayout()
        layout.addWidget(self.refresh_button)
        layout.addWidget(self.status_label)
        wifi_row = QHBoxLayout()
        wifi_row.addWidget(self.wifi_endpoint)
        wifi_row.addWidget(self.connect_wifi_button)
        layout.addLayout(wifi_row)
        layout.addWidget(self.device_table)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def _request_wifi_connection(self) -> None:
        endpoint = self.wifi_endpoint.text().strip()
        if not endpoint:
            self.status_label.setText("Enter a Wi-Fi endpoint in IPv4:port format")
            return
        self.connect_wifi_requested.emit(endpoint)

    def set_devices(self, devices: list[AndroidDevice]) -> None:
        self.device_table.setRowCount(len(devices))
        for row, device in enumerate(devices):
            values = [device.serial, device.model, device.connection.value, device.state.value]
            for column, value in enumerate(values):
                self.device_table.setItem(row, column, QTableWidgetItem(value))

        ready = sum(device.state is DeviceState.ONLINE for device in devices)
        self.status_label.setText(f"{len(devices)} device(s) detected · {ready} ready")

    def show_discovery_error(self, message: str) -> None:
        self.device_table.setRowCount(0)
        self.status_label.setText(f"Discovery failed: {message}")

    def show_wifi_error(self, message: str) -> None:
        self.status_label.setText(f"Wi-Fi connection failed: {message}")

    def show_connection_success(self, message: str) -> None:
        self.status_label.setText(message)

    def set_wifi_connecting(self, connecting: bool) -> None:
        self.connect_wifi_button.setEnabled(not connecting)
