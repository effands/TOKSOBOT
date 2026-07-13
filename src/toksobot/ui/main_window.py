from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QFrame,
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
from toksobot.ui.components import (
    AnimatedStackedWidget,
    MetricCard,
    NavButton,
    StatusBadge,
    ThemeCard,
    Toast,
)
from toksobot.ui.control_wall import ControlWall
from toksobot.ui.theme_store import ThemeStore
from toksobot.ui.themes import DEFAULT_THEME, THEMES, ThemeName, build_stylesheet


class _SessionThemeStore:
    def load(self) -> ThemeName:
        return DEFAULT_THEME

    def save(self, theme: ThemeName) -> None:
        del theme


class MainWindow(QMainWindow):
    connect_wifi_requested = Signal(str)
    devices_changed = Signal(list)
    quick_workflow_requested = Signal(str, str)

    _PAGE_META = {
        "dashboard": ("Dashboard", "Automation command center"),
        "devices": ("Device Fleet", "Connect, inspect, and prepare Android devices"),
        "workflows": ("Workflows", "Design and manage reusable automation templates"),
        "products": ("Products", "Prepare affiliate product inputs and media"),
        "runs": ("Runs", "Monitor automation execution across devices"),
        "logs": ("Logs", "Review operational events and diagnostics"),
        "settings": ("Settings", "Personalize TOKSO BOT for your workspace"),
    }

    def __init__(self, theme_store: ThemeStore | None = None) -> None:
        super().__init__()
        self._theme_store = theme_store or _SessionThemeStore()
        self.current_theme = self._theme_store.load()
        self.current_page_key = "dashboard"
        self.nav_buttons: dict[str, NavButton] = {}
        self._page_indexes: dict[str, int] = {}

        self.setWindowTitle("TOKSO BOT")
        self.setMinimumSize(1080, 680)
        self.resize(1280, 800)
        self._build_shell()
        self._show_page("dashboard")
        self.apply_theme(self.current_theme, persist=False)

    def _build_shell(self) -> None:
        self.root = QWidget()
        self.root.setObjectName("appRoot")
        shell_layout = QHBoxLayout(self.root)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        shell_layout.addWidget(self._build_sidebar())
        shell_layout.addWidget(self._build_workspace(), 1)
        self.setCentralWidget(self.root)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(228)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 20, 18, 18)
        layout.setSpacing(8)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(11)
        brand_mark = QLabel("T")
        brand_mark.setObjectName("brandMark")
        brand_mark.setFixedSize(34, 34)
        brand_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        brand_name = QLabel("TOKSO BOT")
        brand_name.setObjectName("brandName")
        brand_caption = QLabel("AUTOMATION STUDIO")
        brand_caption.setObjectName("brandCaption")
        brand_text.addWidget(brand_name)
        brand_text.addWidget(brand_caption)
        brand_row.addWidget(brand_mark)
        brand_row.addLayout(brand_text)
        layout.addLayout(brand_row)
        layout.addSpacing(22)

        sections = [
            ("dashboard", "Dashboard", "⌂"),
            ("devices", "Devices", "▣"),
            ("workflows", "Workflows", "◇"),
            ("products", "Products", "▤"),
            ("runs", "Runs", "▶"),
            ("logs", "Logs", "≡"),
        ]
        for key, label, icon in sections:
            layout.addWidget(self._make_nav_button(key, label, icon))

        layout.addStretch()
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setObjectName("sidebarDivider")
        layout.addWidget(divider)
        layout.addWidget(self._make_nav_button("settings", "Settings", "⚙"))
        self.sidebar_badge = StatusBadge("Desktop ready", "success")
        layout.addWidget(self.sidebar_badge)
        return sidebar

    def _make_nav_button(self, key: str, label: str, icon: str) -> NavButton:
        button = NavButton(label, key, icon)
        button.clicked.connect(lambda _checked=False, page_key=key: self._show_page(page_key))
        self.nav_buttons[key] = button
        return button

    def _build_workspace(self) -> QWidget:
        workspace = QWidget()
        workspace.setObjectName("ambientSurface")
        layout = QVBoxLayout(workspace)
        layout.setContentsMargins(30, 22, 30, 24)
        layout.setSpacing(18)

        header = QHBoxLayout()
        title_column = QVBoxLayout()
        title_column.setSpacing(2)
        self.page_title = QLabel()
        self.page_title.setObjectName("pageTitle")
        self.page_subtitle = QLabel()
        self.page_subtitle.setObjectName("pageSubtitle")
        title_column.addWidget(self.page_title)
        title_column.addWidget(self.page_subtitle)
        header.addLayout(title_column)
        header.addStretch()
        self.page_status = StatusBadge("Live device operations", "success")
        header.addWidget(self.page_status, alignment=Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(header)

        self.page_stack = AnimatedStackedWidget()
        self.page_stack.setObjectName("pageStack")
        self.page_stack.set_animations_enabled(False)
        self._add_page("dashboard", self._build_dashboard_page())
        self._add_page("devices", self._build_devices_page())
        self.dashboard_refresh_button.clicked.connect(self.refresh_button.click)
        self.dashboard_open_devices_button.clicked.connect(
            lambda: self._show_page("devices")
        )
        self._add_page(
            "workflows",
            self._build_workflows_page(),
        )
        self._add_page(
            "products",
            self._build_placeholder_page(
                "Product workspace reserved",
                "Product ingestion and affiliate catalog actions are not implemented yet.",
            ),
        )
        self._add_page(
            "runs",
            self._build_placeholder_page(
                "Run monitoring reserved",
                "Multi-device scheduling and platform execution are not implemented yet.",
            ),
        )
        self._add_page(
            "logs",
            self._build_placeholder_page(
                "Operational logs reserved",
                "The desktop log viewer is not implemented yet.",
            ),
        )
        self._add_page("settings", self._build_settings_page())
        layout.addWidget(self.page_stack, 1)

        self.toast = Toast()
        layout.addWidget(self.toast, alignment=Qt.AlignmentFlag.AlignHCenter)
        return workspace

    def _add_page(self, key: str, page: QWidget) -> None:
        self._page_indexes[key] = self.page_stack.addWidget(page)

    def _build_dashboard_page(self) -> QWidget:
        self.dashboard_page = QWidget()
        layout = QVBoxLayout(self.dashboard_page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self.dashboard_toolbar = QFrame()
        self.dashboard_toolbar.setObjectName("dashboardFleetToolbar")
        self.dashboard_toolbar.setMaximumHeight(58)
        toolbar_layout = QHBoxLayout(self.dashboard_toolbar)
        toolbar_layout.setContentsMargins(12, 7, 12, 7)
        toolbar_layout.setSpacing(8)
        (
            self.dashboard_connected_summary,
            self.dashboard_connected_label,
            self.dashboard_connected_value,
        ) = self._build_fleet_status_chip("Connected", "connected")
        (
            self.dashboard_ready_summary,
            self.dashboard_ready_label,
            self.dashboard_ready_value,
        ) = self._build_fleet_status_chip("Ready", "ready")
        (
            self.dashboard_attention_summary,
            self.dashboard_attention_label,
            self.dashboard_attention_value,
        ) = self._build_fleet_status_chip("Attention", "attention")
        self.dashboard_refresh_button = QPushButton("Refresh")
        self.dashboard_refresh_button.setAccessibleName("Refresh Android devices")
        self.dashboard_refresh_button.setToolTip("Refresh Android devices")
        self.dashboard_open_devices_button = QPushButton("Devices")
        self.dashboard_open_devices_button.setAccessibleName("Open Devices page")
        self.dashboard_open_devices_button.setToolTip("Open Devices page")
        toolbar_layout.addWidget(self.dashboard_connected_summary)
        toolbar_layout.addWidget(self.dashboard_ready_summary)
        toolbar_layout.addWidget(self.dashboard_attention_summary)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(self.dashboard_refresh_button)
        toolbar_layout.addWidget(self.dashboard_open_devices_button)
        layout.addWidget(self.dashboard_toolbar)

        self.dashboard_control_wall = ControlWall()
        self.control_wall = self.dashboard_control_wall
        layout.addWidget(self.dashboard_control_wall, 1)
        return self.dashboard_page

    def _build_fleet_status_chip(
        self, label_text: str, tone: str
    ) -> tuple[QFrame, QLabel, QLabel]:
        chip = QFrame()
        chip.setObjectName("fleetStatusChip")
        chip.setProperty("tone", tone)
        chip.setAccessibleName(f"{label_text}: 0")
        chip_layout = QHBoxLayout(chip)
        chip_layout.setContentsMargins(7, 4, 7, 4)
        chip_layout.setSpacing(4)

        value = QLabel("0")
        value.setObjectName("fleetStatusValue")
        value.setAccessibleName(f"{label_text} count")
        label = QLabel(label_text)
        label.setObjectName("fleetStatusLabel")
        label.setAccessibleName(f"{label_text} status")
        chip_layout.addWidget(value)
        chip_layout.addWidget(label)
        return chip, label, value

    def _build_placeholder_page(self, heading: str, message: str) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame()
        card.setObjectName("glassCard")
        card.setMinimumHeight(240)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(28, 28, 28, 28)
        card_layout.setSpacing(10)
        eyebrow = QLabel("WORKSPACE")
        eyebrow.setObjectName("sectionEyebrow")
        title = QLabel(heading)
        title.setObjectName("sectionTitle")
        description = QLabel(message)
        description.setObjectName("mutedText")
        description.setWordWrap(True)
        card_layout.addWidget(eyebrow)
        card_layout.addWidget(title)
        card_layout.addWidget(description)
        card_layout.addStretch()
        outer.addWidget(card)
        outer.addStretch()
        return page

    def _build_workflows_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        card = QFrame()
        card.setObjectName("glassCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(10)
        title = QLabel("Quick Workflow")
        title.setObjectName("sectionTitle")
        description = QLabel(
            "Run a saved Android automation template on one connected phone."
        )
        description.setObjectName("mutedText")
        card_layout.addWidget(title)
        card_layout.addWidget(description)

        controls = QHBoxLayout()
        controls.setSpacing(10)
        self.workflow_device_combo = QComboBox()
        self.workflow_device_combo.setAccessibleName("Workflow device")
        self.workflow_template_combo = QComboBox()
        self.workflow_template_combo.setAccessibleName("Workflow template")
        self.workflow_template_combo.addItem(
            "TikTok · Open Gallery", "tiktok.gallery"
        )
        self.workflow_start_button = QPushButton("▶  Start Workflow")
        self.workflow_start_button.setObjectName("primaryButton")
        self.workflow_start_button.setEnabled(False)
        self.workflow_start_button.clicked.connect(self._request_quick_workflow)
        controls.addWidget(self.workflow_device_combo, 1)
        controls.addWidget(self.workflow_template_combo, 2)
        controls.addWidget(self.workflow_start_button)
        card_layout.addLayout(controls)

        self.workflow_status_label = QLabel("Connect a ready phone to start")
        self.workflow_status_label.setObjectName("mutedText")
        self.workflow_status_label.setWordWrap(True)
        card_layout.addWidget(self.workflow_status_label)
        layout.addWidget(card)
        layout.addStretch()
        return page

    def _request_quick_workflow(self) -> None:
        serial = self.workflow_device_combo.currentData()
        template_id = self.workflow_template_combo.currentData()
        if not isinstance(serial, str) or not isinstance(template_id, str):
            return
        self.set_quick_workflow_running(True)
        self.quick_workflow_requested.emit(serial, template_id)

    def set_quick_workflow_running(self, running: bool) -> None:
        self.workflow_start_button.setEnabled(
            not running and self.workflow_device_combo.count() > 0
        )
        self.workflow_start_button.setText(
            "Running..." if running else "▶  Start Workflow"
        )

    def show_quick_workflow_progress(self, message: str) -> None:
        self.workflow_status_label.setText(message)

    def show_quick_workflow_success(self, message: str) -> None:
        self.set_quick_workflow_running(False)
        self.workflow_status_label.setText(message)
        self.toast.show_message(message, "success")

    def show_quick_workflow_error(self, message: str) -> None:
        self.set_quick_workflow_running(False)
        rendered = f"Workflow stopped: {message}"
        self.workflow_status_label.setText(rendered)
        self.toast.show_message(rendered, "error")

    def _build_devices_page(self) -> QWidget:
        self.devices_page = QWidget()
        layout = QVBoxLayout(self.devices_page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.device_metrics_panel = QFrame()
        self.device_metrics_panel.setObjectName("deviceMetricsPanel")
        self.device_metrics_panel.setMaximumHeight(86)
        metrics = QHBoxLayout(self.device_metrics_panel)
        metrics.setContentsMargins(0, 0, 0, 0)
        metrics.setSpacing(14)
        self.connected_metric = MetricCard("Connected", "0", "neutral", compact=True)
        self.ready_metric = MetricCard("Ready", "0", "ready", compact=True)
        self.attention_metric = MetricCard("Attention", "0", "attention", compact=True)
        metrics.addWidget(self.connected_metric)
        metrics.addWidget(self.ready_metric)
        metrics.addWidget(self.attention_metric)
        layout.addWidget(self.device_metrics_panel)

        self.connection_card = QFrame()
        self.connection_card.setObjectName("glassCard")
        connection_layout = QVBoxLayout(self.connection_card)
        connection_layout.setContentsMargins(14, 10, 14, 10)
        connection_layout.setSpacing(7)
        connection_header = QHBoxLayout()
        connection_title = QLabel("Connect device")
        connection_title.setObjectName("sectionTitle")
        connection_hint = QLabel("USB auto-detect · Wi-Fi via endpoint")
        connection_hint.setObjectName("mutedText")
        self.refresh_button = QPushButton("↻  Refresh Devices")
        self.refresh_button.setAccessibleName("Refresh Android devices")
        connection_header.addWidget(connection_title)
        connection_header.addWidget(connection_hint)
        connection_header.addStretch()
        connection_header.addWidget(self.refresh_button)
        connection_layout.addLayout(connection_header)

        wifi_row = QHBoxLayout()
        wifi_row.setSpacing(10)
        self.wifi_endpoint = QLineEdit()
        self.wifi_endpoint.setPlaceholderText("192.168.x.x:5555")
        self.wifi_endpoint.setAccessibleName("Android Wi-Fi endpoint")
        self.connect_wifi_button = QPushButton("Connect Wi-Fi")
        self.connect_wifi_button.setObjectName("primaryButton")
        self.connect_wifi_button.clicked.connect(self._request_wifi_connection)
        wifi_row.addWidget(self.wifi_endpoint, 1)
        wifi_row.addWidget(self.connect_wifi_button)
        connection_layout.addLayout(wifi_row)
        self.status_label = QLabel("Device discovery has not run")
        self.status_label.setObjectName("deviceStatus")
        self.status_label.setProperty("tone", "neutral")
        connection_layout.addWidget(self.status_label)
        layout.addWidget(self.connection_card)

        self.fleet_table_panel = QFrame()
        self.fleet_table_panel.setObjectName("tableCard")
        table_layout = QVBoxLayout(self.fleet_table_panel)
        table_layout.setContentsMargins(1, 1, 1, 1)
        table_layout.setSpacing(0)
        self.device_table = QTableWidget(0, 4)
        self.device_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.device_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.device_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.device_table.setAlternatingRowColors(True)
        self.device_table.setShowGrid(False)
        self.device_table.verticalHeader().setVisible(False)
        self.device_table.setHorizontalHeaderLabels(["Device", "Model", "Connection", "State"])
        self.device_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.empty_state = QLabel("No Android devices detected")
        self.empty_state.setObjectName("emptyState")
        self.empty_state.setProperty("tone", "neutral")
        self.empty_state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_state.setMinimumHeight(190)
        self.empty_state.hide()
        table_layout.addWidget(self.device_table)
        table_layout.addWidget(self.empty_state)
        layout.addWidget(self.fleet_table_panel, 1)
        return self.devices_page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(16)

        card = QFrame()
        card.setObjectName("settingsCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 22, 24, 24)
        card_layout.setSpacing(12)

        eyebrow = QLabel("APPEARANCE")
        eyebrow.setObjectName("sectionEyebrow")
        title = QLabel("Choose your workspace atmosphere")
        title.setObjectName("sectionTitle")
        description = QLabel(
            "Switch instantly between three complete TOKSO BOT themes. "
            "Your selection is restored at the next launch."
        )
        description.setObjectName("mutedText")
        description.setWordWrap(True)
        card_layout.addWidget(eyebrow)
        card_layout.addWidget(title)
        card_layout.addWidget(description)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(12)
        self.theme_cards: dict[ThemeName, ThemeCard] = {}
        self.theme_group = QButtonGroup(self)
        self.theme_group.setExclusive(True)
        for theme in ThemeName:
            theme_card = ThemeCard(theme)
            theme_card.selected.connect(self._on_theme_selected)
            self.theme_group.addButton(theme_card)
            self.theme_cards[theme] = theme_card
            theme_row.addWidget(theme_card)
        card_layout.addLayout(theme_row)
        outer.addWidget(card)

        privacy_card = QFrame()
        privacy_card.setObjectName("glassCard")
        privacy_layout = QHBoxLayout(privacy_card)
        privacy_layout.setContentsMargins(20, 16, 20, 16)
        privacy_title = QLabel("Local-only preference")
        privacy_title.setObjectName("sectionTitle")
        privacy_copy = QLabel(
            "Only the selected theme name is stored—never device or account data."
        )
        privacy_copy.setObjectName("mutedText")
        privacy_copy.setWordWrap(True)
        privacy_layout.addWidget(privacy_title)
        privacy_layout.addSpacing(18)
        privacy_layout.addWidget(privacy_copy, 1)
        outer.addWidget(privacy_card)
        outer.addStretch()
        return page

    def _show_page(self, page_key: str) -> None:
        title, subtitle = self._PAGE_META[page_key]
        self.current_page_key = page_key
        self.page_title.setText(title)
        self.page_subtitle.setText(subtitle)
        self.page_stack.setCurrentIndex(self._page_indexes[page_key])
        for key, button in self.nav_buttons.items():
            button.setChecked(key == page_key)
        status_text, tone = self._page_status_for(page_key)
        self.page_status.setText(f"●  {status_text}")
        self.page_status.setProperty("tone", tone)

    @staticmethod
    def _page_status_for(page_key: str) -> tuple[str, str]:
        if page_key == "devices":
            return "Live device operations", "success"
        if page_key == "settings":
            return "Local preferences", "success"
        if page_key == "dashboard":
            return "Foundation ready", "success"
        if page_key == "workflows":
            return "Backend ready · visual builder not implemented", "warning"
        return "Not implemented", "warning"

    def apply_theme(self, theme: ThemeName, *, persist: bool = True) -> None:
        self.current_theme = theme
        self.setStyleSheet(build_stylesheet(theme))
        self.theme_cards[theme].setChecked(True)
        if persist:
            self._theme_store.save(theme)

    def _on_theme_selected(self, selected: object) -> None:
        if not isinstance(selected, ThemeName):
            return
        self.apply_theme(selected)
        display_name = THEMES[selected].display_name
        self.toast.show_message(f"Theme changed to {display_name}", "success")

    def _request_wifi_connection(self) -> None:
        endpoint = self.wifi_endpoint.text().strip()
        if not endpoint:
            self._set_status("Enter a Wi-Fi endpoint in IPv4:port format", "warning")
            self.toast.show_message("Enter a Wi-Fi endpoint in IPv4:port format", "warning")
            return
        self.connect_wifi_requested.emit(endpoint)

    def set_devices(self, devices: list[AndroidDevice]) -> None:
        self.device_table.setRowCount(len(devices))
        for row, device in enumerate(devices):
            values = [device.serial, device.model, device.connection.value, device.state.value]
            for column, value in enumerate(values):
                self.device_table.setItem(row, column, QTableWidgetItem(value))

        ready = sum(device.state is DeviceState.ONLINE for device in devices)
        connected = len(devices)
        attention = connected - ready
        self.connected_metric.set_value(str(connected))
        self.ready_metric.set_value(str(ready))
        self.attention_metric.set_value(str(attention))
        self._set_dashboard_summary(connected, ready, attention)
        self._set_status(f"{connected} device(s) detected · {ready} ready", "success")
        if devices:
            self.empty_state.hide()
            self.device_table.show()
        else:
            self._show_empty_state("No Android devices detected", "neutral")
        self.control_wall.set_devices(devices)
        self._set_workflow_devices(devices)
        self.devices_changed.emit(devices)

    def _set_workflow_devices(self, devices: list[AndroidDevice]) -> None:
        selected = self.workflow_device_combo.currentData()
        self.workflow_device_combo.clear()
        ready = [device for device in devices if device.state is DeviceState.ONLINE]
        for index, device in enumerate(ready, start=1):
            self.workflow_device_combo.addItem(f"Phone {index:02d}", device.serial)
        if isinstance(selected, str):
            selected_index = self.workflow_device_combo.findData(selected)
            if selected_index >= 0:
                self.workflow_device_combo.setCurrentIndex(selected_index)
        self.workflow_start_button.setEnabled(bool(ready))
        if not ready:
            self.workflow_status_label.setText("Connect a ready phone to start")

    def show_discovery_error(self, message: str) -> None:
        self.device_table.setRowCount(0)
        self.connected_metric.set_value("0")
        self.ready_metric.set_value("0")
        self.attention_metric.set_value("0")
        self._set_dashboard_summary(0, 0, 0)
        rendered = f"Discovery failed: {message}"
        self._set_status(rendered, "error")
        self._show_empty_state("Device discovery failed", "error")
        self.toast.show_message(rendered, "error")
        self.control_wall.set_devices([])
        self.devices_changed.emit([])

    def show_wifi_error(self, message: str) -> None:
        rendered = f"Wi-Fi connection failed: {message}"
        self._set_status(rendered, "error")
        self.toast.show_message(rendered, "error")

    def show_connection_success(self, message: str) -> None:
        self._set_status(message, "success")
        self.toast.show_message(message, "success")

    def set_wifi_connecting(self, connecting: bool) -> None:
        self.connect_wifi_button.setEnabled(not connecting)
        self.connect_wifi_button.setText("Connecting..." if connecting else "Connect Wi-Fi")

    def _show_empty_state(self, message: str, tone: str) -> None:
        self.empty_state.setText(message)
        self.empty_state.setProperty("tone", tone)
        self.empty_state.style().unpolish(self.empty_state)
        self.empty_state.style().polish(self.empty_state)
        self.device_table.hide()
        self.empty_state.show()

    def _set_dashboard_summary(self, connected: int, ready: int, attention: int) -> None:
        summaries = (
            (self.dashboard_connected_summary, self.dashboard_connected_value, connected),
            (self.dashboard_ready_summary, self.dashboard_ready_value, ready),
            (self.dashboard_attention_summary, self.dashboard_attention_value, attention),
        )
        for chip, value_label, count in summaries:
            value_label.setText(str(count))
            chip.setAccessibleName(f"{value_label.accessibleName()}: {count}")

    def _set_status(self, message: str, tone: str) -> None:
        self.status_label.setText(message)
        self.status_label.setProperty("tone", tone)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
