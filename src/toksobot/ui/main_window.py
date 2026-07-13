import os

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QSplitter,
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
from toksobot.ui.library_page import LibraryPage


class _SessionThemeStore:
    def load(self) -> ThemeName:
        return DEFAULT_THEME

    def save(self, theme: ThemeName) -> None:
        del theme


class LibSubButton(QPushButton):
    def __init__(self, label: str, category_key: str, icon_text: str = "•") -> None:
        super().__init__(f"{icon_text}   {label}")
        self.category_key = category_key
        self.label_text = label
        self.icon_text = icon_text
        self.setCheckable(True)
        self.setObjectName("libSubButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"Open library {label}")

    def set_collapsed(self, collapsed: bool) -> None:
        self.setText(self.icon_text if collapsed else f"{self.icon_text}   {self.label_text}")


class MainWindow(QMainWindow):
    connect_wifi_requested = Signal(str)
    devices_changed = Signal(list)
    quick_workflow_requested = Signal(str, str)
    quick_workflow_stop_requested = Signal()
    custom_workflow_saved = Signal()

    workflow_device_combo: QComboBox
    workflow_template_combo: QComboBox
    workflow_template_list: QListWidget
    workflow_start_button: QPushButton
    workflow_stop_button: QPushButton
    workflow_status_label: QLabel
    logs_table: QTableWidget
    custom_workflow_id: QLineEdit
    custom_workflow_name: QLineEdit
    custom_workflow_editor: QPlainTextEdit
    prop_type_combo: QComboBox
    prop_package_input: QLineEdit
    prop_activity_input: QLineEdit
    prop_timeout_input: QSpinBox
    prop_info_card: QLabel
    dev_info_model: QLabel
    dev_info_badge: QLabel
    dev_info_sub: QLabel
    nav_button_list: list[NavButton]
    sidebar_headers: list[QLabel]
    sidebar_widget: QWidget
    sidebar_brand_container: QWidget
    sidebar_badge: StatusBadge
    collapse_btn: QPushButton
    top_toolbar: QWidget
    status_bar: QWidget
    status_metric_devices: QLabel
    status_metric_adb: QLabel
    status_metric_workflow: QLabel
    tb_theme_btn: QPushButton
    theme_cards: dict[ThemeName, ThemeCard]

    def __init__(self, theme_store: ThemeStore | None = None) -> None:
        super().__init__()
        self._theme_store = theme_store or _SessionThemeStore()
        self.current_theme = self._theme_store.load()
        self.current_page_key = "dashboard"
        self.nav_buttons: dict[str, NavButton] = {}
        self._page_indexes: dict[str, int] = {}

        self.workflow_device_combo = None  # type: ignore
        self.workflow_template_combo = None  # type: ignore
        self.workflow_template_list = None  # type: ignore
        self.workflow_start_button = None  # type: ignore
        self.workflow_stop_button = None  # type: ignore
        self.workflow_status_label = None  # type: ignore
        self.logs_table = None  # type: ignore
        self.custom_workflow_id = None  # type: ignore
        self.custom_workflow_name = None  # type: ignore
        self.custom_workflow_editor = None  # type: ignore
        self.prop_type_combo = None  # type: ignore
        self.prop_package_input = None  # type: ignore
        self.prop_activity_input = None  # type: ignore
        self.prop_timeout_input = None  # type: ignore
        self.prop_info_card = None  # type: ignore
        self.dev_info_model = None  # type: ignore
        self.dev_info_badge = None  # type: ignore
        self.dev_info_sub = None  # type: ignore
        self.nav_button_list = []
        self.sidebar_headers = []
        self.tb_theme_btn = None  # type: ignore
        self.status_metric_devices = None  # type: ignore
        self.status_metric_adb = None  # type: ignore
        self.status_metric_workflow = None  # type: ignore

        self.setWindowTitle("TOKSO BOT")
        self.setMinimumSize(1080, 680)
        self.resize(1280, 800)
        self._build_shell()
        self._show_page("dashboard")
        self.apply_theme(self.current_theme, persist=False)

    def _build_shell(self) -> None:
        self.root = QWidget()
        self.root.setObjectName("appRoot")

        outer_layout = QVBoxLayout(self.root)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # 1. Top Toolbar (VSCode/Figma style)
        self.top_toolbar = self._build_top_toolbar()
        outer_layout.addWidget(self.top_toolbar)

        # 2. Main content area
        content_widget = QWidget()
        content_widget.setObjectName("appContent")
        content_layout = QHBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.sidebar_widget = self._build_sidebar()
        self.workspace_widget = self._build_workspace()

        content_layout.addWidget(self.sidebar_widget)
        content_layout.addWidget(self.workspace_widget, 1)
        outer_layout.addWidget(content_widget, 1)

        # 3. Bottom Status Bar (VSCode style)
        self.status_bar = self._build_status_bar()
        outer_layout.addWidget(self.status_bar)

        self.setCentralWidget(self.root)

    def _build_top_toolbar(self) -> QWidget:
        toolbar = QWidget()
        toolbar.setObjectName("topToolbar")
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(8, 2, 8, 2)
        layout.setSpacing(8)

        # Far left: Sidebar toggle icon
        self.sidebar_toggle_btn = QPushButton("☰")
        self.sidebar_toggle_btn.setFixedSize(28, 28)
        self.sidebar_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sidebar_toggle_btn.setStyleSheet(
            "QPushButton { border: none; background: transparent; "
            "font-size: 11pt; color: #EEF0FF; }\n"
            "QPushButton:hover { background-color: rgba(255,255,255,10); "
            "border-radius: 4px; }"
        )
        self.sidebar_toggle_btn.clicked.connect(self._toggle_sidebar)
        layout.addWidget(self.sidebar_toggle_btn)

        # Brand / Logo
        logo_label = QLabel()
        logo_label.setObjectName("brandMark")
        logo_label.setFixedSize(20, 20)
        logo_path = os.path.join(os.path.dirname(__file__), "assets", "logo.png")
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            logo_label.setPixmap(
                pixmap.scaled(
                    20, 20,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            logo_label.setText("T")
        layout.addWidget(logo_label)

        logo_text = QLabel("TOKSO BOT")
        logo_text.setStyleSheet(
            "font-weight: 800; font-size: 9.5pt; color: #EEF0FF; margin-right: 15px;"
        )
        layout.addWidget(logo_text)

        # Quick Workflow Inline Toolbar Controls (mirrors mockup!)
        qw_label = QLabel("Quick Workflow:")
        qw_label.setStyleSheet("color: #7D8AAB; font-size: 8.5pt; font-weight: bold;")
        layout.addWidget(qw_label)

        self.workflow_device_combo = QComboBox()
        from PySide6.QtWidgets import QListView
        self.workflow_device_combo.setView(QListView())
        self.workflow_device_combo.setAccessibleName("Workflow device")
        self.workflow_device_combo.setFixedWidth(160)
        self.workflow_device_combo.setStyleSheet(
            "min-height: 24px; max-height: 24px; font-size: 8.5pt; padding: 0 4px;"
        )
        self.workflow_device_combo.currentIndexChanged.connect(self._sync_device_info)
        layout.addWidget(self.workflow_device_combo)

        self.workflow_template_combo = QComboBox()
        self.workflow_template_combo.setView(QListView())
        self.workflow_template_combo.setAccessibleName("Workflow template")
        self.workflow_template_combo.addItem("TikTok · Open Gallery", "tiktok.gallery")
        self.workflow_template_combo.setFixedWidth(180)
        self.workflow_template_combo.setStyleSheet(
            "min-height: 24px; max-height: 24px; font-size: 8.5pt; padding: 0 4px;"
        )
        self.workflow_template_combo.currentIndexChanged.connect(
            self._on_template_combo_selection_changed
        )
        layout.addWidget(self.workflow_template_combo)

        # Start Workflow Button (Mockup Accent Green/Blue)
        self.workflow_start_button = QPushButton("▶  Start Workflow")
        self.workflow_start_button.setObjectName("primaryButton")
        self.workflow_start_button.setEnabled(False)
        self.workflow_start_button.clicked.connect(self._request_quick_workflow)
        layout.addWidget(self.workflow_start_button)

        # Stop Button
        self.workflow_stop_button = QPushButton("■  Stop")
        self.workflow_stop_button.setObjectName("stopButton")
        self.workflow_stop_button.setEnabled(False)
        self.workflow_stop_button.clicked.connect(self.quick_workflow_stop_requested.emit)
        layout.addWidget(self.workflow_stop_button)

        # Temp status label for quick-workflow feedback
        self.workflow_status_label = QLabel("")
        self.workflow_status_label.setVisible(False)
        layout.addWidget(self.workflow_status_label)

        layout.addStretch()

        # Right side: Mocks
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(6)

        self.tb_import_btn = QPushButton("📥 Import")
        self.tb_import_btn.setFixedSize(85, 24)
        self.tb_import_btn.setStyleSheet(
            "QPushButton { background: transparent; border: 1px solid "
            "rgba(255,255,255,20); border-radius: 4px; color: #EEF0FF; font-size: 8pt; }\n"
            "QPushButton:hover { background: rgba(255,255,255,10); }"
        )
        actions_layout.addWidget(self.tb_import_btn)

        self.tb_export_btn = QPushButton("📤 Export")
        self.tb_export_btn.setFixedSize(85, 24)
        self.tb_export_btn.setStyleSheet(
            "QPushButton { background: transparent; border: 1px solid "
            "rgba(255,255,255,20); border-radius: 4px; color: #EEF0FF; font-size: 8pt; }\n"
            "QPushButton:hover { background: rgba(255,255,255,10); }"
        )
        actions_layout.addWidget(self.tb_export_btn)

        # Settings gear icon
        self.tb_settings_btn = QPushButton("⚙️")
        self.tb_settings_btn.setFixedSize(26, 26)
        self.tb_settings_btn.setStyleSheet(
            "border: none; background: transparent; font-size: 10pt; color: #EEF0FF;"
        )
        self.tb_settings_btn.clicked.connect(lambda: self._show_page("settings"))
        actions_layout.addWidget(self.tb_settings_btn)

        # Theme Toggle button (Moon/Sun icon)
        self.tb_theme_btn = QPushButton("🌙")
        self.tb_theme_btn.setFixedSize(26, 26)
        self.tb_theme_btn.setStyleSheet(
            "border: none; background: transparent; font-size: 11pt; color: #EEF0FF;"
        )
        self.tb_theme_btn.clicked.connect(self._toggle_theme)
        actions_layout.addWidget(self.tb_theme_btn)

        # Notification bell
        self.tb_bell_btn = QPushButton("🔔")
        self.tb_bell_btn.setFixedSize(26, 26)
        self.tb_bell_btn.setStyleSheet(
            "border: none; background: transparent; font-size: 10pt; color: #EEF0FF;"
        )
        actions_layout.addWidget(self.tb_bell_btn)

        # Profile avatar
        profile_container = QWidget()
        profile_layout = QHBoxLayout(profile_container)
        profile_layout.setContentsMargins(0, 0, 0, 0)
        profile_layout.setSpacing(4)
        
        self.tb_avatar = QLabel("👤")
        self.tb_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tb_avatar.setFixedSize(20, 20)
        self.tb_avatar.setStyleSheet(
            "background-color: rgba(255,255,255,15); border-radius: 10px; "
            "font-size: 8pt; color: #EEF0FF;"
        )
        
        self.tb_avatar_name = QLabel("Admin")
        self.tb_avatar_name.setStyleSheet(
            "font-size: 8.5pt; color: #EEF0FF; font-weight: bold;"
        )
        
        profile_layout.addWidget(self.tb_avatar)
        profile_layout.addWidget(self.tb_avatar_name)
        actions_layout.addWidget(profile_container)

        layout.addLayout(actions_layout)
        return toolbar

    def _build_status_bar(self) -> QWidget:
        status_bar = QWidget()
        status_bar.setObjectName("statusBar")
        layout = QHBoxLayout(status_bar)
        layout.setContentsMargins(10, 2, 10, 2)
        layout.setSpacing(14)

        # Left side: ADB Status & Connected devices
        self.status_metric_devices = QLabel("📱 Devices: 0")
        self.status_metric_devices.setObjectName("statusMetric")

        self.status_metric_adb = QLabel("🔌 ADB: Connected")
        self.status_metric_adb.setObjectName("statusMetric")
        self.status_metric_adb.setProperty("highlight", True)

        layout.addWidget(self.status_metric_devices)
        layout.addWidget(self.status_metric_adb)

        # Center/stretch: Current running workflow
        self.status_metric_workflow = QLabel("⚡ Running Workflow: Idle")
        self.status_metric_workflow.setObjectName("statusMetric")
        layout.addWidget(self.status_metric_workflow)

        layout.addStretch()

        # Right side: CPU, Memory, Current Project
        cpu_label = QLabel("💻 CPU: 1.2%")
        cpu_label.setObjectName("statusMetric")

        mem_label = QLabel("📦 MEM: 48MB")
        mem_label.setObjectName("statusMetric")

        project_label = QLabel("📁 Project: TOKSOBOT")
        project_label.setObjectName("statusMetric")
        project_label.setProperty("highlight", True)

        layout.addWidget(cpu_label)
        layout.addWidget(mem_label)
        layout.addWidget(project_label)

        return status_bar

    def _request_refresh_discovery(self) -> None:
        if hasattr(self, "refresh_button"):
            self.refresh_button.click()



    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(180)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(10, 14, 10, 10)
        layout.setSpacing(4)

        # ── Brand / Logo ──
        self.sidebar_brand_container = QWidget()
        brand_layout = QHBoxLayout(self.sidebar_brand_container)
        brand_layout.setContentsMargins(6, 0, 0, 0)
        brand_layout.setSpacing(10)

        brand_mark = QLabel()
        brand_mark.setObjectName("brandMark")
        brand_mark.setFixedSize(28, 28)
        logo_path = os.path.join(os.path.dirname(__file__), "assets", "logo.png")
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            brand_mark.setPixmap(
                pixmap.scaled(
                    28,
                    28,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            brand_mark.setText("T")
        brand_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)

        brand_text = QVBoxLayout()
        brand_text.setSpacing(1)
        brand_name = QLabel("TOKSO BOT")
        brand_name.setObjectName("brandName")
        brand_name.setStyleSheet("font-size: 11pt; color: #EEF0FF;")
        brand_caption = QLabel("MIRRORING HP")
        brand_caption.setObjectName("brandCaption")
        brand_caption.setStyleSheet("font-size: 6.5pt; letter-spacing: 2px;")
        brand_text.addWidget(brand_name)
        brand_text.addWidget(brand_caption)

        brand_layout.addWidget(brand_mark)
        brand_layout.addLayout(brand_text)
        layout.addWidget(self.sidebar_brand_container)
        layout.addSpacing(10)

        # Initialize buttons tracking list
        self.nav_button_list = []
        self.sidebar_collapsed = False

        # Section MAIN
        layout.addWidget(self._make_sidebar_header("MAIN"))
        
        # Dashboard, Devices, Workflows
        layout.addWidget(self._make_nav_button("dashboard", "Dashboard", "🏠"))
        layout.addWidget(self._make_nav_button("devices", "Devices", "📱"))
        layout.addWidget(self._make_nav_button("workflows", "Workflows", "⚡"))

        # Collapsible Library Menu Button
        self.library_btn = NavButton("Library", "library_menu", "📦")
        self.library_btn.setCheckable(False)  # Acts as toggle expand/collapse only
        self.library_btn.clicked.connect(self._toggle_library_menu)
        layout.addWidget(self.library_btn)
        self.nav_button_list.append(self.library_btn)

        # Library Sub-items (added directly to main sidebar layout to prevent overlapping)
        self.lib_sub_buttons = {}
        self.library_expanded = True  # Tracks if library is expanded
        sub_categories = [
            ("products", "Products"),
            ("videos", "Videos"),
            ("images", "Images"),
            ("captions", "Captions"),
            ("templates", "Templates"),
            ("music", "Music"),
            ("apk_files", "APK Files"),
            ("json_workflows", "JSON Workflows"),
        ]
        for key, name in sub_categories:
            btn = LibSubButton(name, key, "•")
            btn.clicked.connect(lambda checked=False, k=key: self._show_library_page(k))
            layout.addWidget(btn)
            self.lib_sub_buttons[key] = btn
            self.nav_button_list.append(btn)

        # Runs, Logs
        layout.addWidget(self._make_nav_button("runs", "Runs", "🚀"))
        layout.addWidget(self._make_nav_button("logs", "Logs", "📋"))

        # Section TOOLS
        layout.addWidget(self._make_sidebar_header("TOOLS"))
        tools_sections = [
            ("workflow_creator", "Workflow Creator", "🪄"),
            ("csv_guide", "CSV Guide", "📄"),
            ("template_center", "Template Center", "🏪"),
            ("scheduler", "Scheduler", "📅"),
            ("variables", "Variables", "⚗️"),
            ("api_manager", "API Manager", "🔌"),
        ]
        for key, label, icon in tools_sections:
            layout.addWidget(self._make_nav_button(key, label, icon))

        # Section SYSTEM
        layout.addWidget(self._make_sidebar_header("SYSTEM"))
        system_sections = [
            ("settings", "Settings", "⚙️"),
            ("license", "License", "🔑"),
            ("about", "About", "ℹ️"),
        ]
        for key, label, icon in system_sections:
            layout.addWidget(self._make_nav_button(key, label, icon))

        layout.addStretch()

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setObjectName("sidebarDivider")
        divider.setMaximumHeight(1)
        layout.addWidget(divider)
        layout.addSpacing(4)

        self.sidebar_badge = StatusBadge("Desktop ready", "success")
        self.sidebar_badge.setContentsMargins(4, 0, 0, 0)
        layout.addWidget(self.sidebar_badge)

        layout.addSpacing(4)
        self.collapse_btn = QPushButton("◀")
        self.collapse_btn.setObjectName("navButton")
        self.collapse_btn.setStyleSheet("min-height: 28px; max-height: 28px; text-align: center;")
        self.collapse_btn.clicked.connect(self._toggle_sidebar)
        layout.addWidget(self.collapse_btn)

        return sidebar

    def _make_sidebar_header(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("sidebarHeaderLabel")
        lbl.setStyleSheet(
            "font-size: 7.5pt; font-weight: bold; "
            "margin-left: 12px; margin-top: 10px; margin-bottom: 4px;"
        )
        self.sidebar_headers.append(lbl)
        return lbl

    def _toggle_sidebar(self) -> None:
        self.sidebar_collapsed = not self.sidebar_collapsed
        if self.sidebar_collapsed:
            self.sidebar_widget.setFixedWidth(54)
            if hasattr(self, "sidebar_brand_container") and self.sidebar_brand_container:
                self.sidebar_brand_container.hide()
            if hasattr(self, "sidebar_badge") and self.sidebar_badge:
                self.sidebar_badge.hide()
            if hasattr(self, "lib_sub_buttons") and self.lib_sub_buttons:
                for btn in self.lib_sub_buttons.values():
                    btn.hide()
            for header in self.sidebar_headers:
                header.hide()
            for btn in self.nav_button_list:
                btn.set_collapsed(True)
            self.collapse_btn.setText("▶")
        else:
            self.sidebar_widget.setFixedWidth(180)
            if hasattr(self, "sidebar_brand_container") and self.sidebar_brand_container:
                self.sidebar_brand_container.show()
            if hasattr(self, "sidebar_badge") and self.sidebar_badge:
                self.sidebar_badge.show()
            if hasattr(self, "lib_sub_buttons") and self.lib_sub_buttons:
                for btn in self.lib_sub_buttons.values():
                    btn.setVisible(getattr(self, "library_expanded", True))
            for header in self.sidebar_headers:
                header.show()
            for btn in self.nav_button_list:
                btn.set_collapsed(False)
            self.collapse_btn.setText("◀")

    def _make_nav_button(self, key: str, label: str, icon: str) -> NavButton:
        button = NavButton(label, key, icon)
        button.clicked.connect(
            lambda _checked=False, page_key=key: self._show_page(page_key)
        )
        self.nav_buttons[key] = button
        if not hasattr(self, "nav_button_list"):
            self.nav_button_list = []
        self.nav_button_list.append(button)
        return button

    def _toggle_library_menu(self) -> None:
        self.library_expanded = not getattr(self, "library_expanded", True)
        if hasattr(self, "lib_sub_buttons") and self.lib_sub_buttons:
            for btn in self.lib_sub_buttons.values():
                btn.setVisible(self.library_expanded)
        arrow = "▼" if not self.library_expanded else "▲"
        self.library_btn.setText(f"📦   Library     {arrow}")

    def _show_library_page(self, category_key: str) -> None:
        self._show_page("products")
        if hasattr(self, "library_page") and self.library_page:
            self.library_page.set_category(category_key)
        for key, btn in self.lib_sub_buttons.items():
            btn.setChecked(key == category_key)
        self.library_btn.setChecked(True)

    def _build_workspace(self) -> QWidget:
        workspace = QWidget()
        workspace.setObjectName("ambientSurface")
        layout = QVBoxLayout(workspace)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(0)

        self.page_stack = AnimatedStackedWidget()
        self.page_stack.setObjectName("pageStack")
        self.page_stack.set_animations_enabled(False)
        self._add_page("dashboard", self._build_dashboard_page())
        self._add_page("devices", self._build_devices_page())
        self._add_page("workflows", self._build_workflows_page())
        self._add_page("products", LibraryPage())

        placeholders = [
            ("runs", "Multi-device scheduling and platform execution are not implemented yet."),
            ("logs", "The desktop log viewer is not implemented yet."),
            ("workflow_creator", "Visual workflow builder workspace is reserved."),
            ("csv_guide", "Product batch CSV catalog syntax rules are reserved."),
            ("template_center", "Local and cloud workflow marketplace is reserved."),
            ("scheduler", "Recurring fleet trigger plans are reserved."),
            ("variables", "Global workflow parameters and secret stores are reserved."),
            ("api_manager", "Upstream server sync endpoints are reserved."),
            ("license", "Software serial validation and license terms are reserved."),
            ("about", "Application engine build version info is reserved."),
        ]
        for key, description in placeholders:
            self._add_page(
                key,
                self._build_placeholder_page(
                    f"{key.replace('_', ' ').title()} Page",
                    description
                )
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
        layout.setSpacing(0)

        self.dashboard_control_wall = ControlWall()
        self.control_wall = self.dashboard_control_wall
        layout.addWidget(self.dashboard_control_wall, 1)
        return self.dashboard_page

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

    def _on_template_combo_selection_changed(self, index: int) -> None:
        template_id = self.workflow_template_combo.itemData(index)
        if not isinstance(template_id, str) or not hasattr(self, "workflow_template_list"):
            return
        self.workflow_template_list.blockSignals(True)
        for r in range(self.workflow_template_list.count()):
            item = self.workflow_template_list.item(r)
            if item.data(Qt.ItemDataRole.UserRole) == template_id:
                self.workflow_template_list.setCurrentItem(item)
                break
        self.workflow_template_list.blockSignals(False)

    def _on_template_list_selection_changed(
        self, current: QListWidgetItem | None, previous: QListWidgetItem | None
    ) -> None:
        del previous
        if current is None:
            return
        template_id = current.data(Qt.ItemDataRole.UserRole)
        if not isinstance(template_id, str):
            return
        self.workflow_template_combo.blockSignals(True)
        idx = self.workflow_template_combo.findData(template_id)
        if idx >= 0:
            self.workflow_template_combo.setCurrentIndex(idx)
        self.workflow_template_combo.blockSignals(False)

    def _build_workflows_page(self) -> QWidget:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)

        # Main horizontal splitter (VSCode-like panels)
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.setObjectName("mainSplitter")

        # ── 1. LEFT PANEL: TEMPLATES LIST ──
        left_panel = QFrame()
        left_panel.setObjectName("panelCard")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(6, 6, 6, 6)
        left_layout.setSpacing(6)

        left_header = QHBoxLayout()
        left_title = QLabel("WORKFLOW LIST")
        left_title.setObjectName("panelHeaderTitle")
        left_title.setStyleSheet("font-size: 8.5pt; font-weight: bold; color: #7D8AAB;")
        
        left_actions = QHBoxLayout()
        left_actions.setSpacing(4)
        new_btn = QPushButton("+ New")
        new_btn.setStyleSheet(
            "font-size: 8pt; padding: 2px 6px; min-height: 20px; max-height: 20px;"
        )
        imp_btn = QPushButton("📥")
        imp_btn.setStyleSheet(
            "font-size: 8pt; padding: 2px; min-width: 20px; max-width: 20px; "
            "min-height: 20px; max-height: 20px;"
        )
        ref_btn = QPushButton("🔄")
        ref_btn.setStyleSheet(
            "font-size: 8pt; padding: 2px; min-width: 20px; max-width: 20px; "
            "min-height: 20px; max-height: 20px;"
        )
        
        left_actions.addWidget(new_btn)
        left_actions.addWidget(imp_btn)
        left_actions.addWidget(ref_btn)
        
        left_header.addWidget(left_title)
        left_header.addStretch()
        left_header.addLayout(left_actions)
        left_layout.addLayout(left_header)

        # Search workflow list
        search_list = QLineEdit()
        search_list.setPlaceholderText("🔍 Search workflow...")
        search_list.setStyleSheet(
            "min-height: 22px; max-height: 22px; font-size: 8.5pt; padding: 2px 6px;"
        )
        left_layout.addWidget(search_list)

        self.workflow_template_list = QListWidget()
        self.workflow_template_list.setObjectName("templateListWidget")
        self.workflow_template_list.setStyleSheet(
            "QListWidget { border: none; background: transparent; font-size: 9.5pt; }"
            "QListWidget::item { padding: 4px 0px; border-radius: 4px; color: #EEF0FF; }"
            "QListWidget::item:hover { background-color: rgba(255,255,255,8); }"
            "QListWidget::item:selected { background-color: rgba(43, 102, 255, 30); color: white; }"
        )
        self.workflow_template_list.currentItemChanged.connect(
            self._on_template_list_selection_changed
        )
        left_layout.addWidget(self.workflow_template_list)

        # Footer workflow count
        left_footer = QHBoxLayout()
        count_lbl = QLabel("Total 24 workflows")
        count_lbl.setStyleSheet("color: #4A5568; font-size: 7.5pt;")
        opt_lbl = QLabel("⚙️")
        opt_lbl.setStyleSheet("color: #4A5568; font-size: 9pt;")
        left_footer.addWidget(count_lbl)
        left_footer.addStretch()
        left_footer.addWidget(opt_lbl)
        left_layout.addLayout(left_footer)

        main_splitter.addWidget(left_panel)

        # ── 2. CENTER PANEL: EDITOR & CONSOLE ──
        center_splitter = QSplitter(Qt.Orientation.Vertical)
        center_splitter.setObjectName("centerSplitter")

        # Top Center: Editor Panel
        editor_panel = QFrame()
        editor_panel.setObjectName("panelCard")
        editor_layout = QVBoxLayout(editor_panel)
        editor_layout.setContentsMargins(8, 6, 8, 6)
        editor_layout.setSpacing(6)

        # Editor Header
        editor_header = QHBoxLayout()
        editor_title = QLabel("📝  TikTok - Open Gallery")
        editor_title.setObjectName("panelHeaderTitle")
        
        editor_tools = QHBoxLayout()
        editor_tools.setSpacing(8)
        fmt_btn = QPushButton("Format")
        fmt_btn.setStyleSheet("font-size: 8pt; padding: 2px 6px; min-height: 20px;")
        val_btn = QPushButton("Validate")
        val_btn.setStyleSheet("font-size: 8pt; padding: 2px 6px; min-height: 20px;")
        min_btn = QPushButton("Minify")
        min_btn.setStyleSheet("font-size: 8pt; padding: 2px 6px; min-height: 20px;")
        
        editor_tools.addWidget(fmt_btn)
        editor_tools.addWidget(val_btn)
        editor_tools.addWidget(min_btn)
        
        editor_header.addWidget(editor_title)
        editor_header.addStretch()
        editor_header.addLayout(editor_tools)
        editor_layout.addLayout(editor_header)

        inputs_row = QHBoxLayout()
        inputs_row.setSpacing(6)
        self.custom_workflow_id = QLineEdit()
        self.custom_workflow_id.setPlaceholderText("File ID (e.g. my_custom_workflow)")
        self.custom_workflow_name = QLineEdit()
        self.custom_workflow_name.setPlaceholderText("Display Name (e.g. My Custom Workflow)")
        inputs_row.addWidget(self.custom_workflow_id, 1)
        inputs_row.addWidget(self.custom_workflow_name, 2)
        editor_layout.addLayout(inputs_row)

        self.custom_workflow_editor = QPlainTextEdit()
        self.custom_workflow_editor.setMinimumHeight(240)
        self.custom_workflow_editor.setStyleSheet(
            "font-family: 'Consolas', 'Courier New', monospace; font-size: 9.5pt; "
            "background-color: #07090E; border: 1px solid rgba(255,255,255,8);"
        )
        self.custom_workflow_editor.textChanged.connect(self._sync_step_properties)
        editor_layout.addWidget(self.custom_workflow_editor, 1)

        # Editor Footer Status
        editor_status = QHBoxLayout()
        editor_status_lbl = QLabel("Ln 1, Col 1   Spaces: 2   UTF-8   LF   JSON   🟢 Valid JSON")
        editor_status_lbl.setStyleSheet("color: #7D8AAB; font-size: 8pt;")
        editor_status.addWidget(editor_status_lbl)
        editor_status.addStretch()
        
        self.save_workflow_button = QPushButton("💾  Save Template")
        self.save_workflow_button.setObjectName("primaryButton")
        self.save_workflow_button.setStyleSheet(
            "min-height: 24px; font-size: 8.5pt; max-height: 24px;"
        )
        self.save_workflow_button.clicked.connect(self._save_custom_workflow)
        editor_status.addWidget(self.save_workflow_button)
        
        editor_layout.addLayout(editor_status)

        center_splitter.addWidget(editor_panel)

        # Bottom Center: Console Output / Logs (VSCode style)
        console_panel = QFrame()
        console_panel.setObjectName("panelCard")
        console_layout = QVBoxLayout(console_panel)
        console_layout.setContentsMargins(8, 6, 8, 6)
        console_layout.setSpacing(6)

        # Logs Tabs Header
        console_header = QHBoxLayout()
        logs_tab_btn = QPushButton("📋 LOGS")
        logs_tab_btn.setStyleSheet(
            "font-size: 8.5pt; font-weight: bold; color: #2B66FF; "
            "background: transparent; border: none;"
        )
        cons_tab_btn = QPushButton("CONSOLE")
        cons_tab_btn.setStyleSheet(
            "font-size: 8.5pt; color: #7D8AAB; background: transparent; border: none;"
        )
        val_tab_btn = QPushButton("VALIDATION")
        val_tab_btn.setStyleSheet(
            "font-size: 8.5pt; color: #7D8AAB; background: transparent; border: none;"
        )
        
        console_header.addWidget(logs_tab_btn)
        console_header.addWidget(cons_tab_btn)
        console_header.addWidget(val_tab_btn)
        console_header.addStretch()
        
        logs_clear = QPushButton("Clear")
        logs_clear.setStyleSheet("font-size: 8pt; padding: 2px 6px; min-height: 18px;")
        logs_clear.clicked.connect(lambda: self.logs_table.setRowCount(0))
        console_header.addWidget(logs_clear)
        console_layout.addLayout(console_header)

        # Logs QTableWidget
        self.logs_table = QTableWidget(0, 3)
        self.logs_table.setObjectName("logsTableWidget")
        self.logs_table.setStyleSheet(
            "QTableWidget { border: none; background: transparent; font-size: 8.5pt; }\n"
            "QHeaderView::section { background-color: transparent; border: none; "
            "font-weight: bold; color: #7D8AAB; }"
        )
        self.logs_table.verticalHeader().setVisible(False)
        self.logs_table.setHorizontalHeaderLabels(["Time", "Level", "Message"])
        self.logs_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.logs_table.horizontalHeader().setStretchLastSection(True)
        self.logs_table.setColumnWidth(0, 70)
        self.logs_table.setColumnWidth(1, 70)
        console_layout.addWidget(self.logs_table)

        # Prefill mock logs
        self.append_console_log("INFO", "Workflow loaded: TikTok - Open Gallery")
        self.append_console_log("INFO", "Device connected: Infinix X6887 (Android 13)")
        self.append_console_log("SUCCESS", "ADB connection established")
        self.append_console_log("INFO", "Ready to start workflow")

        center_splitter.addWidget(console_panel)

        main_splitter.addWidget(center_splitter)

        # ── 3. RIGHT PANEL: STEP PROPERTIES & DEVICE INFO ──
        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.setObjectName("rightSplitter")

        # Top Right: Step Properties
        prop_panel = QFrame()
        prop_panel.setObjectName("panelCard")
        prop_layout = QVBoxLayout(prop_panel)
        prop_layout.setContentsMargins(8, 6, 8, 6)
        prop_layout.setSpacing(6)

        prop_title = QLabel("STEP PROPERTIES")
        prop_title.setObjectName("panelHeaderTitle")
        prop_layout.addWidget(prop_title)

        # Type Dropdown
        type_lbl = QLabel("Step Type")
        type_lbl.setStyleSheet("font-size: 8pt; color: #7D8AAB; font-weight: bold;")
        self.prop_type_combo = QComboBox()
        self.prop_type_combo.addItems(["start_app", "sleep", "tap", "swipe"])
        self.prop_type_combo.setStyleSheet("min-height: 24px; font-size: 8.5pt;")
        prop_layout.addWidget(type_lbl)
        prop_layout.addWidget(self.prop_type_combo)

        # Package name input
        pkg_lbl = QLabel("Package Name")
        pkg_lbl.setStyleSheet("font-size: 8pt; color: #7D8AAB; font-weight: bold;")
        self.prop_package_input = QLineEdit()
        self.prop_package_input.setStyleSheet("min-height: 24px; font-size: 8.5pt;")
        prop_layout.addWidget(pkg_lbl)
        prop_layout.addWidget(self.prop_package_input)

        # Activity input
        act_lbl = QLabel("Activity")
        act_lbl.setStyleSheet("font-size: 8pt; color: #7D8AAB; font-weight: bold;")
        self.prop_activity_input = QLineEdit()
        self.prop_activity_input.setStyleSheet("min-height: 24px; font-size: 8.5pt;")
        prop_layout.addWidget(act_lbl)
        prop_layout.addWidget(self.prop_activity_input)

        # Timeout
        to_lbl = QLabel("Timeout (s)")
        to_lbl.setStyleSheet("font-size: 8pt; color: #7D8AAB; font-weight: bold;")
        self.prop_timeout_input = QSpinBox()
        self.prop_timeout_input.setValue(10)
        self.prop_timeout_input.setStyleSheet("min-height: 24px; font-size: 8.5pt;")
        prop_layout.addWidget(to_lbl)
        prop_layout.addWidget(self.prop_timeout_input)

        # Checkboxes
        self.prop_chk_error = QLabel("☑ Continue on error")
        self.prop_chk_error.setStyleSheet("font-size: 8.5pt; color: #EEF0FF;")
        self.prop_chk_log = QLabel("☑ Log output")
        self.prop_chk_log.setStyleSheet("font-size: 8.5pt; color: #EEF0FF;")
        prop_layout.addWidget(self.prop_chk_error)
        prop_layout.addWidget(self.prop_chk_log)

        # About step card
        self.prop_info_card = QLabel(
            "About this step:\nThis step starts target TikTok application."
        )
        self.prop_info_card.setWordWrap(True)
        self.prop_info_card.setStyleSheet(
            "padding: 6px; background-color: rgba(43, 102, 255, 0.12); "
            "border: 1px solid rgba(43,102,255,30); "
            "border-radius: 4px; font-size: 8.5pt; color: #EEF0FF;"
        )
        prop_layout.addWidget(self.prop_info_card)
        prop_layout.addStretch()

        right_splitter.addWidget(prop_panel)

        # Bottom Right: Device Info panel
        dev_panel = QFrame()
        dev_panel.setObjectName("panelCard")
        dev_layout = QVBoxLayout(dev_panel)
        dev_layout.setContentsMargins(8, 6, 8, 6)
        dev_layout.setSpacing(6)

        dev_title = QLabel("DEVICE INFO")
        dev_title.setObjectName("panelHeaderTitle")
        dev_layout.addWidget(dev_title)

        dev_header = QHBoxLayout()
        dev_header.setSpacing(8)
        
        # Mock profile/phone avatar
        avatar_lbl = QLabel("📱")
        avatar_lbl.setStyleSheet(
            "font-size: 16pt; background-color: rgba(255,255,255,8); "
            "border-radius: 4px; padding: 4px;"
        )
        
        dev_text = QVBoxLayout()
        dev_text.setSpacing(2)
        self.dev_info_model = QLabel("Infinix X6887")
        self.dev_info_model.setStyleSheet("font-weight: bold; font-size: 9.5pt; color: #EEF0FF;")
        self.dev_info_badge = QLabel("Connected")
        self.dev_info_badge.setStyleSheet("font-size: 7.5pt; color: #3DCCAA; font-weight: bold;")
        dev_text.addWidget(self.dev_info_model)
        dev_text.addWidget(self.dev_info_badge)
        
        dev_header.addWidget(avatar_lbl)
        dev_header.addLayout(dev_text)
        dev_layout.addLayout(dev_header)

        self.dev_info_sub = QLabel("Android 13 (API 33)\nIP: 192.168.1.105:5555")
        self.dev_info_sub.setStyleSheet("font-size: 8.5pt; color: #7D8AAB;")
        dev_layout.addWidget(self.dev_info_sub)

        # Progress bars telemetry
        def add_telemetry_bar(label: str, percent: int, color: str) -> None:
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setStyleSheet("font-size: 8pt; color: #7D8AAB;")
            val = QLabel(f"{percent}%")
            val.setStyleSheet("font-size: 8pt; font-weight: bold; color: #EEF0FF;")
            row.addWidget(lbl)
            row.addStretch()
            row.addWidget(val)
            
            bar = QProgressBar()
            bar.setValue(percent)
            bar.setTextVisible(False)
            bar.setMaximumHeight(4)
            bar.setStyleSheet(
                "QProgressBar { background-color: rgba(255,255,255,10); "
                "border: none; border-radius: 2px; }\n"
                f"QProgressBar::chunk {{ background-color: {color}; border-radius: 2px; }}"
            )
            dev_layout.addLayout(row)
            dev_layout.addWidget(bar)

        add_telemetry_bar("Battery", 78, "#3DCCAA")
        add_telemetry_bar("Storage (64.2GB / 128GB)", 50, "#2B66FF")
        add_telemetry_bar("RAM (3.1GB / 6.0GB)", 51, "#FF5675")

        dev_layout.addStretch()

        right_splitter.addWidget(dev_panel)

        main_splitter.addWidget(right_splitter)

        # Set default ratios
        main_splitter.setSizes([180, 520, 240])
        center_splitter.setSizes([380, 160])
        right_splitter.setSizes([320, 220])

        page_layout.addWidget(main_splitter)
        return page

    def _request_quick_workflow(self) -> None:
        serial = self.workflow_device_combo.currentData()
        template_id = self.workflow_template_combo.currentData()
        if not isinstance(serial, str) or not isinstance(template_id, str):
            return
        self.set_quick_workflow_running(True)
        self.quick_workflow_requested.emit(serial, template_id)

    def _save_custom_workflow(self) -> None:
        import json
        file_id = self.custom_workflow_id.text().strip()
        display_name = self.custom_workflow_name.text().strip()
        json_content = self.custom_workflow_editor.toPlainText().strip()

        if not file_id or not display_name:
            self.toast.show_message("Please fill File ID and Display Name", "warning")
            return

        file_id_clean = "".join(c for c in file_id if c.isalnum() or c in ("_", "-"))
        if not file_id_clean:
            self.toast.show_message("Invalid File ID", "error")
            return

        try:
            parsed = json.loads(json_content)
            if not isinstance(parsed, dict):
                raise ValueError("JSON must be an object/dict")
            parsed["id"] = file_id_clean
            parsed["name"] = display_name
        except Exception as error:
            self.toast.show_message(f"Invalid JSON Format: {error}", "error")
            return

        templates_dir = os.path.join(os.path.dirname(__file__), "..", "workflows", "templates")
        os.makedirs(templates_dir, exist_ok=True)
        filepath = os.path.join(templates_dir, f"{file_id_clean}.json")

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(parsed, f, indent=2)
            self.toast.show_message(f"Saved custom workflow '{display_name}'", "success")
            self.custom_workflow_saved.emit()
        except Exception as error:
            self.toast.show_message(f"Failed to save file: {error}", "error")

    def set_quick_workflow_running(self, running: bool) -> None:
        self.workflow_start_button.setEnabled(
            not running and self.workflow_device_combo.count() > 0
        )
        self.workflow_start_button.setText(
            "Running..." if running else "▶  Start Workflow"
        )
        self.workflow_stop_button.setEnabled(running)

    def show_quick_workflow_progress(self, message: str) -> None:
        self.workflow_status_label.setText(message)
        self.append_console_log("INFO", message)

    def show_quick_workflow_success(self, message: str) -> None:
        self.set_quick_workflow_running(False)
        self.workflow_status_label.setText(message)
        self.toast.show_message(message, "success")
        self.append_console_log("SUCCESS", message)

    def show_quick_workflow_error(self, message: str) -> None:
        self.set_quick_workflow_running(False)
        rendered = f"Workflow stopped: {message}"
        self.workflow_status_label.setText(rendered)
        self.toast.show_message(rendered, "error")
        self.append_console_log("ERROR", message)

    def _build_devices_page(self) -> QWidget:
        self.devices_page = QWidget()
        layout = QVBoxLayout(self.devices_page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # ── Metrics Panel ──
        self.device_metrics_panel = QFrame()
        self.device_metrics_panel.setObjectName("deviceMetricsPanel")
        self.device_metrics_panel.setMaximumHeight(80)
        metrics = QHBoxLayout(self.device_metrics_panel)
        metrics.setContentsMargins(0, 0, 0, 0)
        metrics.setSpacing(12)
        self.connected_metric = MetricCard("Connected", "0", "neutral", compact=True)
        self.ready_metric = MetricCard("Ready", "0", "ready", compact=True)
        self.attention_metric = MetricCard("Attention", "0", "attention", compact=True)
        metrics.addWidget(self.connected_metric)
        metrics.addWidget(self.ready_metric)
        metrics.addWidget(self.attention_metric)
        layout.addWidget(self.device_metrics_panel)

        # ── Connection Card ──
        self.connection_card = QFrame()
        self.connection_card.setObjectName("glassCard")
        connection_layout = QVBoxLayout(self.connection_card)
        connection_layout.setContentsMargins(16, 12, 16, 12)
        connection_layout.setSpacing(7)
        connection_header = QHBoxLayout()
        connection_title = QLabel("Connect device")
        connection_title.setObjectName("sectionTitle")
        connection_hint = QLabel("USB auto-detect  ·  Wi-Fi via endpoint")
        connection_hint.setObjectName("mutedText")
        self.refresh_button = QPushButton("↻  Refresh")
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

        # ── Fleet Table ──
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
            "Switch instantly between Light and Dark TOKSO BOT themes. "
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
            if theme == ThemeName.MIDNIGHT_STEEL:
                theme_card.hide()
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
        self.current_page_key = page_key
        self.page_stack.setCurrentIndex(self._page_indexes[page_key])
        for key, button in self.nav_buttons.items():
            button.setChecked(key == page_key)

        if page_key != "products":
            if hasattr(self, "library_btn") and self.library_btn:
                self.library_btn.setChecked(False)
            if hasattr(self, "lib_sub_buttons") and self.lib_sub_buttons:
                for btn in self.lib_sub_buttons.values():
                    btn.setChecked(False)

    def apply_theme(self, theme: ThemeName, *, persist: bool = True) -> None:
        self.current_theme = theme
        self.setStyleSheet(build_stylesheet(theme))
        if hasattr(self, "theme_cards") and theme in self.theme_cards:
            self.theme_cards[theme].setChecked(True)
        if hasattr(self, "tb_theme_btn"):
            if theme == ThemeName.ADAPTIVE_FROST:
                self.tb_theme_btn.setText("🌙")
            else:
                self.tb_theme_btn.setText("☀️")
        if persist:
            self._theme_store.save(theme)

    def _toggle_theme(self) -> None:
        if self.current_theme == ThemeName.ADAPTIVE_FROST:
            self.apply_theme(ThemeName.OBSIDIAN_AURORA)
        else:
            self.apply_theme(ThemeName.ADAPTIVE_FROST)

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
        self._set_status(f"{connected} device(s) detected · {ready} ready", "success")
        
        # Update status bar device count and info
        if hasattr(self, "status_metric_devices"):
            self.status_metric_devices.setText(f"📱 Devices: {connected}")
            
        if hasattr(self, "status_metric_adb"):
            online_model = "None"
            for d in devices:
                if d.state is DeviceState.ONLINE:
                    online_model = d.model
                    break
            self.status_metric_adb.setText(f"Connected: {online_model}")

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
        self.workflow_device_combo.blockSignals(True)
        self.workflow_device_combo.clear()
        ready = [device for device in devices if device.state is DeviceState.ONLINE]
        for index, device in enumerate(ready, start=1):
            self.workflow_device_combo.addItem(f"{index:02d} - {device.model}", device.serial)
            
        # Properties synced automatically via connected slot
        
        if isinstance(selected, str):
            selected_index = self.workflow_device_combo.findData(selected)
            if selected_index >= 0:
                self.workflow_device_combo.setCurrentIndex(selected_index)
        self.workflow_device_combo.blockSignals(False)
        self._sync_device_info()
        
        self.workflow_start_button.setEnabled(bool(ready))
        if not ready:
            self.workflow_status_label.setText("Connect a ready phone to start")

    def show_discovery_error(self, message: str) -> None:
        self.device_table.setRowCount(0)
        self.connected_metric.set_value("0")
        self.ready_metric.set_value("0")
        self.attention_metric.set_value("0")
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

    def _set_status(self, message: str, tone: str) -> None:
        self.status_label.setText(message)
        self.status_label.setProperty("tone", tone)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def set_workflow_templates(self, templates: list[tuple[str, str]]) -> None:
        selected = self.workflow_template_combo.currentData()
        self.workflow_template_combo.blockSignals(True)
        self.workflow_template_combo.clear()

        if hasattr(self, "workflow_template_list"):
            self.workflow_template_list.blockSignals(True)
            self.workflow_template_list.clear()

        for template_id, display_name in templates:
            self.workflow_template_combo.addItem(display_name, template_id)
            if hasattr(self, "workflow_template_list"):
                item = QListWidgetItem(self.workflow_template_list)
                item.setData(Qt.ItemDataRole.UserRole, template_id)
                item.setSizeHint(QSize(170, 36))
                widget = self._create_template_item_widget(display_name, template_id)
                self.workflow_template_list.setItemWidget(item, widget)

        if hasattr(self, "workflow_template_list"):
            self.workflow_template_list.blockSignals(False)
        self.workflow_template_combo.blockSignals(False)

        if isinstance(selected, str):
            idx = self.workflow_template_combo.findData(selected)
            if idx >= 0:
                self.workflow_template_combo.setCurrentIndex(idx)
                if hasattr(self, "workflow_template_list"):
                    self.workflow_template_list.blockSignals(True)
                    for r in range(self.workflow_template_list.count()):
                        item = self.workflow_template_list.item(r)
                        if item.data(Qt.ItemDataRole.UserRole) == selected:
                            self.workflow_template_list.setCurrentItem(item)
                            break
                    self.workflow_template_list.blockSignals(False)

    def _create_template_item_widget(self, display_name: str, template_id: str) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(6)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(22, 22)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if "tiktok" in template_id.lower() or "gallery" in template_id.lower():
            icon_lbl.setText("🎵")
            icon_lbl.setStyleSheet(
                "background-color: #FF0050; border-radius: 4px; font-size: 8pt; color: white;"
            )
        elif "shopee" in template_id.lower():
            icon_lbl.setText("🛍️")
            icon_lbl.setStyleSheet(
                "background-color: #FE5722; border-radius: 4px; font-size: 8pt; color: white;"
            )
        elif "instagram" in template_id.lower():
            icon_lbl.setText("📸")
            icon_lbl.setStyleSheet(
                "background-color: #E1306C; border-radius: 4px; font-size: 8pt; color: white;"
            )
        else:
            icon_lbl.setText("⚡")
            icon_lbl.setStyleSheet(
                "background-color: #2B66FF; border-radius: 4px; font-size: 8pt; color: white;"
            )

        layout.addWidget(icon_lbl)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(0)
        text_layout.setContentsMargins(0, 0, 0, 0)

        name_lbl = QLabel(display_name)
        name_lbl.setStyleSheet("font-weight: bold; font-size: 8.5pt; color: #EEF0FF;")

        sub_lbl = QLabel("Updated: 21/05/2025 09:15")
        sub_lbl.setStyleSheet("font-size: 7pt; color: #7D8AAB;")

        text_layout.addWidget(name_lbl)
        text_layout.addWidget(sub_lbl)
        layout.addLayout(text_layout, 1)

        dots_lbl = QLabel("⋮")
        dots_lbl.setStyleSheet("color: #7D8AAB; font-size: 10pt; padding-right: 2px;")
        layout.addWidget(dots_lbl)

        return widget

    def _sync_device_info(self) -> None:
        if not hasattr(self, "workflow_device_combo") or not hasattr(self, "dev_info_model"):
            return
        selected = self.workflow_device_combo.currentText()
        if not selected or " - " not in selected:
            self.dev_info_model.setText("Infinix X6887")
            self.dev_info_badge.setText("Connected")
            self.dev_info_sub.setText("Android 13 (API 33)\nIP: 192.168.1.105:5555")
            return

        index_str, model = selected.split(" - ", 1)
        index = int(index_str) if index_str.isdigit() else 1
        self.dev_info_model.setText(model)
        self.dev_info_badge.setText("Connected")
        self.dev_info_sub.setText(f"Android 13 (API 33)\nIP: 192.168.1.{100 + index}:5555")

    def _sync_step_properties(self) -> None:
        if not hasattr(self, "custom_workflow_editor") or not hasattr(self, "prop_type_combo"):
            return
        import json
        try:
            data = json.loads(self.custom_workflow_editor.toPlainText())
            steps = data.get("steps", [])
            if steps:
                first_step = steps[0]
                step_type = first_step.get("type", "start_app")

                self.prop_type_combo.blockSignals(True)
                idx = self.prop_type_combo.findText(step_type)
                if idx >= 0:
                    self.prop_type_combo.setCurrentIndex(idx)
                self.prop_type_combo.blockSignals(False)

                self.prop_package_input.setText(
                    first_step.get("package", "com.ss.android.ugc.trill")
                )
                self.prop_activity_input.setText(
                    first_step.get("activity", "com.ss.android.ugc.aweme.main.MainActivity")
                )
                self.prop_timeout_input.setValue(int(first_step.get("timeout_s", 10)))

                self.prop_info_card.setText(
                    f"About this step:\nThis step of type '{step_type}' will execute target app."
                )
        except Exception:
            pass

    def append_console_log(self, level: str, message: str) -> None:
        if not hasattr(self, "logs_table"):
            return
        from datetime import datetime

        time_str = datetime.now().strftime("%H:%M:%S")
        row = self.logs_table.rowCount()
        self.logs_table.insertRow(row)

        time_item = QTableWidgetItem(time_str)
        level_item = QTableWidgetItem(level)
        msg_item = QTableWidgetItem(message)

        if level.upper() == "SUCCESS":
            level_item.setForeground(QColor("#3DCCAA"))
        elif level.upper() in ("ERROR", "DANGER"):
            level_item.setForeground(QColor("#FF5675"))
        elif level.upper() in ("WARNING", "WARN"):
            level_item.setForeground(QColor("#F0A83C"))
        else:
            level_item.setForeground(QColor("#2B66FF"))

        self.logs_table.setItem(row, 0, time_item)
        self.logs_table.setItem(row, 1, level_item)
        self.logs_table.setItem(row, 2, msg_item)
        self.logs_table.scrollToBottom()
