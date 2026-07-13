from dataclasses import dataclass
from enum import StrEnum


class ThemeName(StrEnum):
    OBSIDIAN_AURORA = "obsidian_aurora"
    MIDNIGHT_STEEL = "midnight_steel"
    ADAPTIVE_FROST = "adaptive_frost"


DEFAULT_THEME = ThemeName.OBSIDIAN_AURORA


@dataclass(frozen=True, slots=True)
class ThemePalette:
    display_name: str
    description: str
    background: str
    background_alt: str
    panel: str
    panel_elevated: str
    text: str
    text_muted: str
    border: str
    border_strong: str
    accent: str
    accent_hover: str
    accent_soft: str
    success: str
    success_soft: str
    warning: str
    warning_soft: str
    danger: str
    danger_soft: str
    shadow: str


THEMES: dict[ThemeName, ThemePalette] = {
    ThemeName.OBSIDIAN_AURORA: ThemePalette(
        display_name="Obsidian Aurora",
        description="Dark neon blue style",
        background="#0B0E17",
        background_alt="#080A10",
        panel="#0F1322",
        panel_elevated="#141A2E",
        text="#EEF0FF",
        text_muted="#7D8AAB",
        border="rgba(255, 255, 255, 0.05)",
        border_strong="rgba(255, 255, 255, 0.12)",
        accent="#2B66FF",
        accent_hover="#4780FF",
        accent_soft="rgba(43, 102, 255, 0.15)",
        success="#3DCCAA",
        success_soft="rgba(61, 204, 170, 0.12)",
        warning="#F0A83C",
        warning_soft="rgba(240, 168, 60, 0.12)",
        danger="#FF5675",
        danger_soft="rgba(255, 86, 117, 0.12)",
        shadow="rgba(0, 0, 0, 0.5)",
    ),
    ThemeName.MIDNIGHT_STEEL: ThemePalette(
        display_name="Midnight Steel",
        description="Electric blue focus",
        background="#050C14",
        background_alt="#081422",
        panel="rgba(8, 20, 34, 245)",
        panel_elevated="rgba(12, 28, 48, 252)",
        text="#E8F4FF",
        text_muted="#6B8AA0",
        border="rgba(40, 140, 255, 55)",
        border_strong="rgba(60, 160, 255, 130)",
        accent="#1E90FF",
        accent_hover="#4AABFF",
        accent_soft="rgba(30, 144, 255, 35)",
        success="#2EC49A",
        success_soft="rgba(46, 196, 154, 30)",
        warning="#E8A830",
        warning_soft="rgba(232, 168, 48, 30)",
        danger="#FF4D6D",
        danger_soft="rgba(255, 77, 109, 30)",
        shadow="rgba(0, 0, 0, 190)",
    ),
    ThemeName.ADAPTIVE_FROST: ThemePalette(
        display_name="Adaptive Frost",
        description="Light neon blue style",
        background="#FFFFFF",
        background_alt="#F8F9FA",
        panel="#FFFFFF",
        panel_elevated="#FFFFFF",
        text="#111827",
        text_muted="#6B7280",
        border="#E5E7EB",
        border_strong="#D1D5DB",
        accent="#2B66FF",
        accent_hover="#1D4ED8",
        accent_soft="#EFF6FF",
        success="#0E8F6A",
        success_soft="rgba(14, 143, 106, 0.12)",
        warning="#A86E10",
        warning_soft="rgba(168, 110, 16, 0.12)",
        danger="#C63353",
        danger_soft="rgba(198, 51, 83, 0.12)",
        shadow="rgba(0, 0, 0, 0.05)",
    ),
}


def build_stylesheet(name: ThemeName) -> str:
    palette = THEMES[name]
    is_light = name == ThemeName.ADAPTIVE_FROST

    if name == ThemeName.OBSIDIAN_AURORA:
        sidebar_bg = "#0B0E17"
        sidebar_border = "rgba(255, 255, 255, 0.05)"
        nav_text_muted = "#7D8AAB"
        nav_hover_bg = "rgba(255, 255, 255, 0.06)"
        nav_hover_text = "#EEF0FF"
        nav_checked_bg = "rgba(43, 102, 255, 0.15)"
        nav_checked_text = "#EEF0FF"
        nav_active_border = "#2B66FF"
        brand_accent_color = "#2B66FF"
        sidebar_header_text = "#4A5568"
        divider_color = "rgba(255, 255, 255, 0.08)"
    elif name == ThemeName.MIDNIGHT_STEEL:
        sidebar_bg = "#050C14"
        sidebar_border = "rgba(40, 140, 255, 0.15)"
        nav_text_muted = "#6B8AA0"
        nav_hover_bg = "rgba(255, 255, 255, 0.06)"
        nav_hover_text = "#E8F4FF"
        nav_checked_bg = "rgba(30, 144, 255, 0.15)"
        nav_checked_text = "#E8F4FF"
        nav_active_border = "#1E90FF"
        brand_accent_color = "#1E90FF"
        sidebar_header_text = "#4A5568"
        divider_color = "rgba(255, 255, 255, 0.08)"
    else:
        # Adaptive Frost (Light theme)
        sidebar_bg = "#FFFFFF"
        sidebar_border = "#E5E7EB"
        nav_text_muted = "#374151"
        nav_hover_bg = "#F3F4F6"
        nav_hover_text = "#12173A"
        nav_checked_bg = "#EFF6FF"
        nav_checked_text = "#2B66FF"
        nav_active_border = "#2B66FF"
        brand_accent_color = "#2B66FF"
        sidebar_header_text = "#9CA3AF"
        divider_color = "#E5E7EB"

    workspace_bg = "#F3F4F6" if is_light else palette.background_alt

    return f"""
    * {{
        font-family: "Segoe UI Variable", "Segoe UI", "Inter", sans-serif;
        font-size: 10pt;
        color: {palette.text};
        outline: none;
    }}
    QMainWindow, QWidget#appRoot {{
        background-color: {palette.background};
    }}
    QWidget#ambientSurface {{
        background: {workspace_bg};
    }}
    QScrollArea#controlWallScroll {{
        background-color: transparent;
        border: none;
    }}
    QWidget#controlWallViewport, QWidget#controlWallCanvas {{
        background-color: {palette.background_alt};
    }}

    /* ═══ PREMIUM SIDEBAR ═══ */
    QWidget#sidebar {{
        background: {sidebar_bg};
        border-right: 1px solid {sidebar_border};
    }}
    QLabel#brandMark {{
        background-color: transparent;
    }}
    QLabel#brandName {{
        font-size: 14pt;
        font-weight: 800;
        letter-spacing: 0.8px;
        color: {palette.text};
    }}
    QLabel#brandCaption {{
        color: {brand_accent_color};
        font-size: 7pt;
        font-weight: 700;
        letter-spacing: 3.5px;
    }}
    QFrame#sidebarDivider {{
        max-height: 1px;
        border: none;
        background-color: {divider_color};
    }}
    QLabel#sidebarHeaderLabel {{
        color: {sidebar_header_text};
    }}
    QLabel#toolbarLabel {{
        color: {palette.text_muted};
    }}
    QPushButton#toolbarButton {{
        background: transparent;
        border: 1px solid {palette.border};
        border-radius: 4px;
        color: {palette.text};
        font-size: 8pt;
        min-height: 0px;
        min-width: 0px;
        padding: 2px 6px;
    }}
    QPushButton#toolbarButton:hover {{
        background-color: {palette.border};
    }}
    QPushButton#toolbarIconButton {{
        border: none;
        background: transparent;
        font-size: 11pt;
        color: {palette.text};
        min-height: 0px;
        min-width: 0px;
        padding: 0px;
    }}
    QPushButton#toolbarIconButton:hover {{
        color: {palette.accent};
    }}
    QLabel#toolbarAvatar {{
        background-color: {palette.border};
        border-radius: 10px;
        font-size: 8pt;
        color: {palette.text};
    }}
    QLabel#toolbarAvatarName {{
        font-size: 8.5pt;
        color: {palette.text};
        font-weight: bold;
    }}
    QLabel#statusBadge {{
        background-color: {nav_hover_bg};
        border: 1px solid {sidebar_border};
        border-radius: 12px;
        padding: 5px 10px;
        font-size: 8pt;
        font-weight: 600;
        color: {palette.text_muted};
    }}
    QLabel#statusBadge[tone="success"] {{
        color: {palette.success};
        border-color: {palette.success_soft};
        background-color: {palette.success_soft};
    }}
    QLabel#statusBadge[tone="warning"] {{
        color: {palette.warning};
        border-color: {palette.warning_soft};
        background-color: {palette.warning_soft};
    }}
    QLabel#statusBadge[tone="error"] {{
        color: {palette.danger};
        border-color: {palette.danger_soft};
        background-color: {palette.danger_soft};
    }}

    /* ═══ NAV BUTTONS — modern indicator style ═══ */
    QPushButton#navButton {{
        min-height: 38px;
        max-height: 38px;
        padding: 0 12px 0 14px;
        margin: 2px 0px;
        text-align: left;
        background: transparent;
        border: none;
        border-radius: 8px;
        color: {nav_text_muted};
        font-size: 9.5pt;
        font-weight: 500;
        letter-spacing: 0.1px;
    }}
    QPushButton#navButton:hover {{
        color: {nav_hover_text};
        background-color: {nav_hover_bg};
    }}
    QPushButton#navButton:checked {{
        color: {nav_checked_text};
        background: {nav_checked_bg};
        font-weight: 600;
        border-left: 3px solid {nav_active_border};
        padding-left: 11px;
        border-radius: 8px;
    }}
    QPushButton#navButton[collapsed="true"] {{
        text-align: center;
        padding: 0px;
    }}
    QPushButton#navButton:checked[collapsed="true"] {{
        text-align: center;
        padding: 0px;
        border-left: none;
    }}

    QPushButton#libSubButton {{
        min-height: 28px;
        max-height: 28px;
        padding: 0 12px 0 28px;
        margin: 1px 0px;
        text-align: left;
        background: transparent;
        border: none;
        border-radius: 6px;
        color: {nav_text_muted};
        font-size: 8.5pt;
        font-weight: 500;
    }}
    QPushButton#libSubButton:hover {{
        color: {nav_hover_text};
        background-color: {nav_hover_bg};
    }}
    QPushButton#libSubButton:checked {{
        color: {nav_checked_text};
        background: {nav_checked_bg};
        font-weight: 600;
        border-left: 2px solid {nav_active_border};
        padding-left: 26px;
        border-radius: 6px;
    }}
    QPushButton#libSubButton[collapsed="true"] {{
        text-align: center;
        padding: 0px;
    }}
    QPushButton#libSubButton:checked[collapsed="true"] {{
        text-align: center;
        padding: 0px;
        border-left: none;
    }}

    /* ═══ PAGE CONTENT AREA ═══ */
    QWidget#dashboardContent {{
        background-color: {palette.background};
    }}
    QScrollArea#dashboardScroll {{
        background-color: {palette.background};
        border: none;
    }}
    QLabel#pageSubtitle, QLabel#mutedText,
    QLabel#metricTitle, QLabel#sectionEyebrow {{ color: {palette.text_muted}; }}
    QLabel#pageTitle {{ font-size: 20pt; font-weight: 800; letter-spacing: -0.5px; color: {palette.text}; }}
    QLabel#sectionTitle {{ font-size: 13pt; font-weight: 700; }}
    QLabel#metricValue {{ font-size: 24pt; font-weight: 800; }}
    QLabel#infoKeyLabel {{ color: {palette.text_muted}; }}
    QLabel#infoValueLabel {{ color: {palette.text}; }}
    QLabel#fleetChipLabel {{
        color: {palette.text_muted};
        font-size: 8pt;
        font-weight: 700;
        letter-spacing: 1px;
    }}
    QLabel#fleetChipValue {{ font-size: 18pt; font-weight: 800; }}
    QLabel#statusSuccess {{ color: {palette.success}; font-weight: 700; }}
    QLabel#statusWarning {{ color: {palette.warning}; font-weight: 700; }}
    QLabel#statusError {{ color: {palette.danger}; font-weight: 700; }}
    QLabel#deviceStatus {{ color: {palette.text_muted}; }}
    QLabel#deviceStatus[tone="success"] {{ color: {palette.success}; }}
    QLabel#deviceStatus[tone="warning"] {{ color: {palette.warning}; }}
    QLabel#deviceStatus[tone="error"] {{ color: {palette.danger}; }}
    QLabel#emptyState {{ color: {palette.text_muted}; font-size: 12pt; font-weight: 600; }}
    QLabel#emptyState[tone="error"] {{ color: {palette.danger}; }}

    /* ═══ GLASS CARDS ═══ */
    QFrame#glassCard, QFrame#metricCard, QFrame#tableCard, QFrame#settingsCard {{
        background-color: {palette.panel};
        border: 1px solid {palette.border};
        border-radius: 16px;
    }}
    QFrame#dashboardFleetToolbar {{
        background-color: {palette.panel};
        border: 1px solid {palette.border};
        border-radius: 14px;
    }}
    QFrame#deviceMetricsPanel {{ background-color: transparent; border: none; }}

    /* ═══ FLEET STATUS CHIPS ═══ */
    QFrame#fleetStatusChip {{
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border};
        border-radius: 10px;
        min-height: 44px;
    }}
    QFrame#fleetStatusChip[tone="connected"] {{
        border-color: {palette.accent};
        background-color: {palette.accent_soft};
    }}
    QFrame#fleetStatusChip[tone="ready"] {{
        border-color: {palette.success};
        background-color: {palette.success_soft};
    }}
    QFrame#fleetStatusChip[tone="attention"] {{
        border-color: {palette.warning};
        background-color: {palette.warning_soft};
    }}
    QLabel#fleetStatusLabel {{
        color: {palette.text_muted};
        font-size: 8pt;
        font-weight: 700;
        letter-spacing: 1px;
    }}
    QLabel#fleetStatusValue {{ color: {palette.accent}; font-weight: 800; font-size: 18pt; }}
    QFrame#fleetStatusChip[tone="ready"] QLabel#fleetStatusValue {{
        color: {palette.success};
    }}
    QFrame#fleetStatusChip[tone="attention"] QLabel#fleetStatusValue {{
        color: {palette.warning};
    }}
    QFrame#metricCard[tone="ready"] {{ border-color: {palette.success_soft}; }}
    QFrame#metricCard[tone="attention"] {{ border-color: {palette.warning_soft}; }}

    /* ═══ DEVICE PREVIEW CARDS ═══ */
    QFrame#devicePreviewCard, QFrame#focusController {{
        background-color: {palette.panel};
        border: 1px solid {palette.border};
        border-radius: 12px;
    }}
    QFrame#focusController {{
        border: none;
        border-radius: 0;
        background-color: transparent;
    }}
    QFrame#devicePreviewCard {{
        border-radius: 10px;
        padding: 0;
    }}
    QFrame#devicePreviewCard:hover {{ border-color: {palette.border_strong}; }}
    QFrame#devicePreviewCard:focus,
    QFrame#devicePreviewCard[selected="true"] {{ border: 2px solid {palette.accent}; }}
    QFrame#devicePreviewCard[degraded="true"] {{
        border: 1px solid {palette.warning};
        background-color: {palette.warning_soft};
    }}

    /* ═══ FLOATING PANEL ═══ */
    QFrame#floatingFocusPanel {{
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border_strong};
        border-radius: 16px;
    }}
    QFrame#floatingPanelHeader {{
        background-color: {palette.accent_soft};
        border: none;
        border-bottom: 1px solid {palette.border};
        border-top-left-radius: 15px;
        border-top-right-radius: 15px;
    }}
    QFrame#floatingPanelHeader:focus {{
        border-bottom: 1px solid {palette.accent};
    }}

    /* ═══ FOCUS CONTROLLER TOP BAR ═══ */
    QFrame#focusTopBar {{
        background-color: #2EC49A;
        border: none;
        border-top-left-radius: 12px;
        border-top-right-radius: 12px;
    }}
    QLabel#focusNumberBadge {{
        background-color: rgba(0, 0, 0, 0.25);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 6px;
        padding: 2px 7px;
        color: white;
        font-size: 9pt;
        font-weight: 800;
    }}
    QLabel#focusAlias {{
        color: {palette.success};
        font-size: 8.5pt;
        font-weight: 700;
        letter-spacing: 0.2px;
    }}

    /* ═══ FOCUS STATUS BAR ═══ */
    QFrame#focusStatusBar {{
        background-color: {palette.success_soft};
        border: none;
        border-bottom: 1px solid {palette.border};
    }}

    /* ═══ FOCUS SIDE TOOLBAR ═══ */
    QFrame#focusSideToolbar {{
        background-color: {palette.panel};
        border: none;
        border-left: 1px solid {palette.border};
    }}

    /* ═══ FOCUS HEADER BUTTONS (reconnect / screenshot / close) ═══ */
    QPushButton#focusHeaderAction {{
        min-width: 28px;
        max-width: 28px;
        min-height: 28px;
        max-height: 28px;
        padding: 0;
        border: none;
        border-radius: 8px;
        background-color: rgba(255, 255, 255, 12);
        color: rgba(255, 255, 255, 200);
        font-size: 13pt;
    }}
    QPushButton#focusHeaderAction:hover {{
        background-color: rgba(255, 255, 255, 28);
        color: white;
    }}
    QPushButton#focusHeaderAction:pressed {{
        background-color: rgba(255, 255, 255, 8);
    }}

    /* ═══ FOCUS NAV BUTTONS (Home / Task / Back / Up / Down) ═══ */
    QPushButton#focusNavigationAction {{
        min-width: 28px;
        max-width: 28px;
        min-height: 28px;
        max-height: 28px;
        padding: 0;
        border: none;
        border-radius: 8px;
        background-color: rgba(255, 255, 255, 12);
        color: rgba(255, 255, 255, 200);
        font-size: 13pt;
    }}
    QPushButton#focusNavigationAction:hover {{
        background-color: rgba(0, 0, 0, 20);
        color: white;
    }}
    QPushButton#focusNavigationAction:pressed {{
        background-color: rgba(0, 0, 0, 35);
        color: white;
    }}

    /* ═══ BUTTONS (general) ═══ */
    QPushButton {{
        min-height: 32px;
        padding: 0 14px;
        border-radius: 8px;
        border: 1px solid {palette.border};
        background-color: {palette.panel_elevated};
        font-weight: 600;
        font-size: 9.5pt;
    }}
    QPushButton:hover {{
        border-color: {palette.border_strong};
        background-color: {palette.accent_soft};
        color: {palette.text};
    }}
    QPushButton:pressed {{ padding-top: 2px; background-color: {palette.panel}; }}
    QPushButton:focus {{ border: 1px solid {palette.accent}; }}
    QPushButton:disabled {{ color: {palette.text_muted}; border-color: {palette.border}; }}
    QPushButton#primaryButton {{
        background-color: {palette.accent};
        color: white;
        border: none;
        font-size: 8.5pt;
        min-height: 24px;
        max-height: 24px;
        padding: 0 10px;
        border-radius: 4px;
        font-weight: bold;
    }}
    QPushButton#primaryButton:hover {{
        background-color: {palette.accent_hover};
    }}
    QPushButton#primaryButton:disabled {{
        background-color: {palette.accent_soft};
        color: {palette.text_muted};
    }}
    QPushButton#stopButton {{
        background-color: transparent;
        color: {palette.text};
        border: 1px solid {palette.border_strong};
        font-size: 8.5pt;
        min-height: 24px;
        max-height: 24px;
        padding: 0 10px;
        border-radius: 4px;
        font-weight: bold;
    }}
    QPushButton#stopButton:hover {{
        background-color: {palette.accent_soft};
        border-color: {palette.accent};
    }}
    QPushButton#stopButton:disabled {{
        background-color: transparent;
        color: {palette.text_muted};
        border: 1px solid {palette.border};
    }}
    QPushButton#focusHeaderAction {{
        min-width: 28px;
        max-width: 28px;
        min-height: 28px;
        max-height: 28px;
        padding: 0;
        border: none;
    }}
    QPushButton#focusNavigationAction {{
        min-width: 28px;
        max-width: 28px;
        min-height: 28px;
        max-height: 28px;
        padding: 0;
        border: none;
        border-radius: 8px;
        background-color: rgba(255, 255, 255, 12);
        color: rgba(255, 255, 255, 200);
        font-size: 13pt;
    }}
    QPushButton#focusNavigationAction:hover {{
        color: white;
        background-color: rgba(0, 0, 0, 20);
    }}

    /* ═══ FOCUS LABELS ═══ */
    QLabel#focusStatus {{
        color: {palette.success};
        font-size: 8.5pt;
        font-weight: 600;
        letter-spacing: 0.2px;
    }}
    QLabel#focusStatus[error="true"] {{ color: {palette.danger}; }}
    QLabel#focusModeBadge {{
        padding: 3px 8px;
        border-radius: 6px;
        color: {palette.warning};
        background-color: {palette.warning_soft};
        font-size: 8pt;
        font-weight: 700;
    }}
    QLabel#focusModeBadge[mode="primary"] {{
        color: {palette.success};
        background-color: {palette.success_soft};
    }}
    QCheckBox#focusGroupControl {{ color: {palette.text_muted}; font-size: 8pt; }}

    /* ═══ BADGE & SCREEN ═══ */
    QLabel#deviceNumberBadge {{
        padding: 2px 6px;
        border: 1px solid {palette.border_strong};
        border-radius: 6px;
        color: {palette.accent};
        background-color: {palette.accent_soft};
        font-size: 8pt;
        font-weight: 700;
    }}
    QWidget#screenSurface {{
        background-color: #010108;
        border: 1px solid {palette.border_strong};
        border-radius: 10px;
    }}
    QLabel#deviceAlias {{ font-size: 10pt; font-weight: 700; }}
    QLabel#screenModeBadge {{
        padding: 4px 8px;
        border-radius: 7px;
        color: {palette.warning};
        background-color: {palette.warning_soft};
        font-size: 8pt;
        font-weight: 700;
    }}
    QLabel#screenModeBadge[mode="primary"] {{
        color: {palette.success};
        background-color: {palette.success_soft};
    }}
    QLabel#previewStatus, QLabel#previewMeta {{ color: {palette.text_muted}; font-size: 8pt; }}
    QLabel#previewStatus[error="true"] {{ color: {palette.danger}; }}

    /* ═══ INPUTS ═══ */
    QLineEdit, QPlainTextEdit {{
        padding: 4px 10px;
        border-radius: 8px;
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border};
        color: {palette.text};
        selection-background-color: {palette.accent};
    }}
    QLineEdit {{
        min-height: 32px;
    }}
    QPlainTextEdit {{
        font-family: 'Consolas', 'Courier New', monospace;
        font-size: 9.5pt;
        padding: 6px 10px;
    }}
    QLineEdit:hover, QPlainTextEdit:hover {{ border-color: {palette.border_strong}; }}
    QLineEdit:focus, QPlainTextEdit:focus {{
        border-color: {palette.accent};
        background-color: {palette.panel};
    }}
    QLineEdit::placeholder, QPlainTextEdit::placeholder {{
        color: {palette.text_muted};
    }}

    /* ═══ COMBOBOX ═══ */
    QComboBox {{
        min-height: 32px;
        padding: 0 10px;
        color: {palette.text};
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border};
        border-radius: 8px;
        selection-background-color: {palette.accent};
        selection-color: white;
    }}
    QComboBox:hover {{ border-color: {palette.border_strong}; }}
    QComboBox:focus {{ border-color: {palette.accent}; }}
    QComboBox:disabled {{ color: {palette.text_muted}; opacity: 0.6; }}
    QComboBox::drop-down {{
        width: 34px;
        border: none;
        border-left: 1px solid {palette.border};
    }}
    QComboBox QAbstractItemView {{
        padding: 4px;
        color: {palette.text};
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border_strong};
        border-radius: 8px;
        selection-color: white;
        selection-background-color: {palette.accent};
        outline: none;
        max-height: 220px;
    }}
    QComboBox QAbstractItemView::item {{
        min-height: 28px;
        padding: 2px 8px;
        border-radius: 4px;
    }}
    QComboBox QAbstractItemView::item:hover {{
        background-color: {palette.accent_soft};
    }}

    /* ═══ TABLE ═══ */
    QTableWidget {{
        background-color: transparent;
        alternate-background-color: {palette.accent_soft};
        border: none;
        gridline-color: {palette.border};
        selection-background-color: {palette.accent_soft};
        selection-color: {palette.text};
    }}
    QTableWidget::item {{
        padding: 12px 10px;
        border-bottom: 1px solid {palette.border};
        color: {palette.text};
    }}
    QTableWidget::item:hover {{ background-color: {palette.accent_soft}; }}
    QHeaderView::section {{
        min-height: 40px;
        padding: 0 10px;
        background-color: {palette.panel_elevated};
        color: {palette.text_muted};
        border: none;
        border-bottom: 1px solid {palette.border};
        font-weight: 700;
        font-size: 8pt;
        letter-spacing: 1px;
        text-transform: uppercase;
    }}

    /* ═══ SCROLLBAR ═══ */
    QScrollBar:vertical {{
        width: 6px;
        background: transparent;
        margin: 4px 1px;
    }}
    QScrollBar::handle:vertical {{
        min-height: 28px;
        border-radius: 3px;
        background: {palette.border_strong};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

    /* ═══ THEME CARDS ═══ */
    QPushButton#themeCard {{
        min-height: 126px;
        padding: 18px;
        text-align: left;
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border};
        border-radius: 14px;
        font-size: 11pt;
        font-weight: 600;
    }}
    QPushButton#themeCard:hover {{ border-color: {palette.border_strong}; }}
    QPushButton#themeCard:checked {{
        border: 2px solid {palette.accent};
        background-color: {palette.accent_soft};
    }}

    /* ═══ TOAST ═══ */
    QLabel#toast {{
        padding: 12px 20px;
        border-radius: 12px;
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border_strong};
        font-weight: 600;
    }}
    QLabel#toast[tone="success"] {{ color: {palette.success}; border-color: {palette.success}; }}
    QLabel#toast[tone="warning"] {{ color: {palette.warning}; border-color: {palette.warning}; }}
    QLabel#toast[tone="error"] {{ color: {palette.danger}; border-color: {palette.danger}; }}

    /* ═══ TOOLTIP ═══ */
    QToolTip {{
        color: {palette.text};
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border_strong};
        padding: 6px 10px;
        border-radius: 8px;
    }}

    /* ═══ STATUS BADGE ═══ */
    QLabel#statusBadge {{
        color: {palette.text_muted};
        font-size: 9pt;
    }}
    QLabel#statusBadge[tone="success"] {{ color: {palette.success}; }}
    QLabel#statusBadge[tone="warning"] {{ color: {palette.warning}; }}
    QLabel#statusBadge[tone="error"] {{ color: {palette.danger}; }}

    /* ═══ IDE EXTENSIONS (TOP TOOLBAR, STATUS BAR, SPLITTERS) ═══ */
    QWidget#topToolbar {{
        background-color: {palette.panel};
        border-bottom: 1px solid {palette.border};
        min-height: 42px;
        max-height: 42px;
    }}
    QWidget#statusBar {{
        background-color: {palette.panel_elevated};
        border-top: 1px solid {palette.border};
        min-height: 24px;
        max-height: 24px;
        color: {palette.text_muted};
    }}
    QLabel#statusLabel, QLabel#statusMetric {{
        font-size: 8.5pt;
        color: {palette.text_muted};
    }}
    QLabel#statusMetric[highlight="true"] {{
        color: {palette.accent};
        font-weight: bold;
    }}
    QSplitter::handle {{
        background-color: {palette.border};
    }}
    QSplitter::handle:horizontal {{
        width: 3px;
    }}
    QSplitter::handle:vertical {{
        height: 3px;
    }}
    QSplitter::handle:hover {{
        background-color: {palette.accent};
    }}
    
    /* ═══ COMPACT PANEL CONTAINER ═══ */
    QFrame#panelCard {{
        background-color: {palette.panel};
        border: 1px solid {palette.border};
        border-radius: 4px;
    }}
    QLabel#panelHeaderTitle {{
        font-size: 9pt;
        font-weight: 700;
        color: {palette.text};
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }}
    """
