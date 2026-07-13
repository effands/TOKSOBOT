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
        description="Violet + cyan glass",
        background="#090B14",
        background_alt="#101426",
        panel="rgba(17, 20, 36, 238)",
        panel_elevated="rgba(27, 31, 52, 246)",
        text="#F4F6FF",
        text_muted="#98A2C3",
        border="rgba(154, 140, 255, 72)",
        border_strong="rgba(154, 140, 255, 145)",
        accent="#8B7CFF",
        accent_hover="#A797FF",
        accent_soft="rgba(139, 124, 255, 42)",
        success="#45E0B8",
        success_soft="rgba(69, 224, 184, 38)",
        warning="#F5B94C",
        warning_soft="rgba(245, 185, 76, 38)",
        danger="#FF6B81",
        danger_soft="rgba(255, 107, 129, 38)",
        shadow="rgba(0, 0, 0, 95)",
    ),
    ThemeName.MIDNIGHT_STEEL: ThemePalette(
        display_name="Midnight Steel",
        description="Electric blue focus",
        background="#071018",
        background_alt="#0A1824",
        panel="rgba(11, 25, 37, 242)",
        panel_elevated="rgba(16, 35, 51, 248)",
        text="#F2F8FF",
        text_muted="#8EA6B8",
        border="rgba(55, 174, 255, 68)",
        border_strong="rgba(55, 174, 255, 145)",
        accent="#29A8FF",
        accent_hover="#58BBFF",
        accent_soft="rgba(41, 168, 255, 38)",
        success="#38D8A0",
        success_soft="rgba(56, 216, 160, 36)",
        warning="#F2B84B",
        warning_soft="rgba(242, 184, 75, 36)",
        danger="#FF657A",
        danger_soft="rgba(255, 101, 122, 36)",
        shadow="rgba(0, 0, 0, 105)",
    ),
    ThemeName.ADAPTIVE_FROST: ThemePalette(
        display_name="Adaptive Frost",
        description="Light indigo glass",
        background="#EAF0FA",
        background_alt="#F5F8FD",
        panel="rgba(255, 255, 255, 226)",
        panel_elevated="rgba(255, 255, 255, 248)",
        text="#172039",
        text_muted="#66708A",
        border="rgba(86, 94, 170, 50)",
        border_strong="rgba(86, 94, 170, 110)",
        accent="#5C59E8",
        accent_hover="#706DF0",
        accent_soft="rgba(92, 89, 232, 28)",
        success="#1B9D78",
        success_soft="rgba(27, 157, 120, 25)",
        warning="#B97B18",
        warning_soft="rgba(185, 123, 24, 27)",
        danger="#D94C64",
        danger_soft="rgba(217, 76, 100, 26)",
        shadow="rgba(47, 55, 85, 45)",
    ),
}


def build_stylesheet(name: ThemeName) -> str:
    palette = THEMES[name]
    return f"""
    * {{
        font-family: "Segoe UI Variable", "Segoe UI";
        font-size: 10pt;
        color: {palette.text};
        outline: none;
    }}
    QMainWindow, QWidget#appRoot {{
        background-color: {palette.background};
    }}
    QWidget#ambientSurface {{
        background-color: {palette.background_alt};
    }}
    QScrollArea#controlWallScroll {{
        background-color: transparent;
        border: none;
    }}
    QWidget#controlWallViewport, QWidget#controlWallCanvas {{
        background-color: {palette.background_alt};
    }}
    QWidget#sidebar {{
        background-color: {palette.panel};
        border-right: 1px solid {palette.border};
    }}
    QLabel#brandMark {{
        background-color: {palette.accent};
        color: white;
        border-radius: 13px;
        font-size: 13pt;
        font-weight: 800;
    }}
    QLabel#brandName {{ font-size: 14pt; font-weight: 750; }}
    QLabel#brandCaption, QLabel#pageSubtitle, QLabel#mutedText,
    QLabel#metricTitle, QLabel#sectionEyebrow {{ color: {palette.text_muted}; }}
    QLabel#pageTitle {{ font-size: 21pt; font-weight: 750; }}
    QLabel#sectionTitle {{ font-size: 13pt; font-weight: 700; }}
    QLabel#metricValue {{ font-size: 22pt; font-weight: 750; }}
    QLabel#fleetChipLabel {{ color: {palette.text_muted}; font-weight: 650; }}
    QLabel#fleetChipValue {{ font-size: 16pt; font-weight: 750; }}
    QLabel#statusSuccess {{ color: {palette.success}; font-weight: 650; }}
    QLabel#statusWarning {{ color: {palette.warning}; font-weight: 650; }}
    QLabel#statusError {{ color: {palette.danger}; font-weight: 650; }}
    QLabel#deviceStatus {{ color: {palette.text_muted}; }}
    QLabel#deviceStatus[tone="success"] {{ color: {palette.success}; }}
    QLabel#deviceStatus[tone="warning"] {{ color: {palette.warning}; }}
    QLabel#deviceStatus[tone="error"] {{ color: {palette.danger}; }}
    QLabel#emptyState {{ color: {palette.text_muted}; font-size: 12pt; font-weight: 650; }}
    QLabel#emptyState[tone="error"] {{ color: {palette.danger}; }}
    QPushButton {{
        min-height: 38px;
        padding: 0 16px;
        border-radius: 10px;
        border: 1px solid {palette.border};
        background-color: {palette.panel_elevated};
    }}
    QPushButton:hover {{
        border-color: {palette.border_strong};
        background-color: {palette.accent_soft};
    }}
    QPushButton:pressed {{ padding-top: 2px; background-color: {palette.panel}; }}
    QPushButton:focus {{ border: 1px solid {palette.accent}; }}
    QPushButton:disabled {{ color: {palette.text_muted}; border-color: {palette.border}; }}
    QPushButton#primaryButton {{
        background-color: {palette.accent};
        color: white;
        border: 1px solid {palette.accent};
        font-weight: 700;
    }}
    QPushButton#primaryButton:hover {{ background-color: {palette.accent_hover}; }}
    QPushButton#navButton {{
        min-height: 44px;
        padding: 0 14px;
        text-align: left;
        background: transparent;
        border: 1px solid transparent;
        color: {palette.text_muted};
        font-weight: 600;
    }}
    QPushButton#navButton:hover {{
        color: {palette.text};
        background-color: {palette.accent_soft};
    }}
    QPushButton#navButton:checked {{
        color: {palette.text};
        background-color: {palette.accent_soft};
        border-color: {palette.border_strong};
    }}
    QFrame#glassCard, QFrame#metricCard, QFrame#tableCard, QFrame#settingsCard {{
        background-color: {palette.panel};
        border: 1px solid {palette.border};
        border-radius: 16px;
    }}
    QFrame#dashboardFleetToolbar, QFrame#deviceMetricsPanel {{
        background-color: {palette.panel};
        border: 1px solid {palette.border};
        border-radius: 14px;
    }}
    QFrame#deviceMetricsPanel {{ background-color: transparent; border: none; }}
    QFrame#fleetStatusChip {{
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border};
        border-radius: 9px;
    }}
    QFrame#fleetStatusChip[tone="connected"] {{ border-color: {palette.accent}; }}
    QFrame#fleetStatusChip[tone="ready"] {{ border-color: {palette.success}; }}
    QFrame#fleetStatusChip[tone="attention"] {{ border-color: {palette.warning}; }}
    QLabel#fleetStatusLabel {{ color: {palette.text_muted}; font-size: 9pt; }}
    QLabel#fleetStatusValue {{ color: {palette.accent}; font-weight: 750; }}
    QFrame#fleetStatusChip[tone="ready"] QLabel#fleetStatusValue {{
        color: {palette.success};
    }}
    QFrame#fleetStatusChip[tone="attention"] QLabel#fleetStatusValue {{
        color: {palette.warning};
    }}
    QFrame#metricCard[tone="ready"] {{ border-color: {palette.success_soft}; }}
    QFrame#metricCard[tone="attention"] {{ border-color: {palette.warning_soft}; }}
    QFrame#devicePreviewCard, QFrame#focusController {{
        background-color: {palette.panel};
        border: 1px solid {palette.border};
        border-radius: 16px;
    }}
    QFrame#floatingFocusPanel {{
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border_strong};
        border-radius: 14px;
    }}
    QFrame#floatingPanelHeader {{
        background-color: {palette.accent_soft};
        border: none;
        border-bottom: 1px solid {palette.border};
        border-top-left-radius: 13px;
        border-top-right-radius: 13px;
    }}
    QFrame#floatingPanelHeader:focus {{
        border: 1px solid {palette.accent};
    }}
    QFrame#focusTopBar {{
        background-color: {palette.accent};
        border: none;
    }}
    QLabel#focusAlias {{
        color: white;
        font-size: 12pt;
        font-weight: 750;
    }}
    QFrame#focusStatusBar {{
        background-color: {palette.accent_soft};
        border: none;
        border-bottom: 1px solid {palette.border};
    }}
    QFrame#focusSideToolbar {{
        background-color: {palette.panel_elevated};
        border: none;
        border-left: 1px solid {palette.border};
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
        min-width: 54px;
        max-width: 54px;
        min-height: 54px;
        max-height: 54px;
        padding: 0;
        border: none;
        border-radius: 4px;
        background-color: transparent;
        color: {palette.text_muted};
        font-size: 8pt;
    }}
    QPushButton#focusNavigationAction:hover {{
        color: {palette.text};
        background-color: {palette.accent_soft};
    }}
    QLabel#focusStatus {{ color: {palette.text_muted}; font-size: 8pt; }}
    QLabel#focusStatus[error="true"] {{ color: {palette.danger}; }}
    QLabel#focusModeBadge {{
        padding: 3px 6px;
        border-radius: 6px;
        color: {palette.warning};
        background-color: {palette.warning_soft};
        font-size: 8pt;
        font-weight: 750;
    }}
    QLabel#focusModeBadge[mode="primary"] {{
        color: {palette.success};
        background-color: {palette.success_soft};
    }}
    QCheckBox#focusGroupControl {{ color: {palette.text_muted}; font-size: 8pt; }}
    QFrame#devicePreviewCard {{
        border-radius: 8px;
        padding: 0;
    }}
    QFrame#devicePreviewCard:hover {{ border-color: {palette.border_strong}; }}
    QFrame#devicePreviewCard:focus,
    QFrame#devicePreviewCard[selected="true"] {{ border: 2px solid {palette.accent}; }}
    QFrame#devicePreviewCard[degraded="true"] {{
        border: 1px solid {palette.warning};
        background-color: {palette.warning_soft};
    }}
    QLabel#deviceNumberBadge {{
        padding: 2px 5px;
        border: 1px solid {palette.border_strong};
        border-radius: 6px;
        color: {palette.accent};
        background-color: {palette.accent_soft};
        font-size: 8pt;
        font-weight: 750;
    }}
    QWidget#screenSurface {{
        background-color: #020309;
        border: 1px solid {palette.border_strong};
        border-radius: 12px;
    }}
    QLabel#deviceAlias {{ font-size: 11pt; font-weight: 700; }}
    QLabel#screenModeBadge {{
        padding: 4px 7px;
        border-radius: 7px;
        color: {palette.warning};
        background-color: {palette.warning_soft};
        font-size: 8pt;
        font-weight: 750;
    }}
    QLabel#screenModeBadge[mode="primary"] {{
        color: {palette.success};
        background-color: {palette.success_soft};
    }}
    QLabel#previewStatus, QLabel#previewMeta {{ color: {palette.text_muted}; font-size: 8pt; }}
    QLabel#previewStatus[error="true"] {{ color: {palette.danger}; }}
    QLineEdit {{
        min-height: 40px;
        padding: 0 13px;
        border-radius: 10px;
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border};
        selection-background-color: {palette.accent};
    }}
    QLineEdit:hover {{ border-color: {palette.border_strong}; }}
    QLineEdit:focus {{ border-color: {palette.accent}; }}
    QComboBox {{
        min-height: 40px;
        padding: 0 13px;
        color: {palette.text};
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border};
        border-radius: 10px;
        selection-background-color: {palette.accent};
        selection-color: {palette.text};
    }}
    QComboBox:hover {{ border-color: {palette.border_strong}; }}
    QComboBox:focus {{ border-color: {palette.accent}; }}
    QComboBox:disabled {{ color: {palette.text_muted}; }}
    QComboBox::drop-down {{
        width: 34px;
        border: none;
        border-left: 1px solid {palette.border};
    }}
    QComboBox QAbstractItemView {{
        padding: 6px;
        color: {palette.text};
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border_strong};
        selection-color: {palette.text};
        selection-background-color: {palette.accent};
        outline: none;
    }}
    QTableWidget {{
        background-color: transparent;
        alternate-background-color: {palette.accent_soft};
        border: none;
        gridline-color: {palette.border};
        selection-background-color: {palette.accent_soft};
        selection-color: {palette.text};
    }}
    QTableWidget::item {{ padding: 10px; border-bottom: 1px solid {palette.border}; }}
    QTableWidget::item:hover {{ background-color: {palette.accent_soft}; }}
    QHeaderView::section {{
        min-height: 38px;
        padding: 0 10px;
        background-color: {palette.panel_elevated};
        color: {palette.text_muted};
        border: none;
        border-bottom: 1px solid {palette.border};
        font-weight: 650;
    }}
    QScrollBar:vertical {{ width: 9px; background: transparent; margin: 4px 1px; }}
    QScrollBar::handle:vertical {{
        min-height: 28px;
        border-radius: 4px;
        background: {palette.border_strong};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QPushButton#themeCard {{
        min-height: 126px;
        padding: 18px;
        text-align: left;
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border};
        font-size: 11pt;
        font-weight: 650;
    }}
    QPushButton#themeCard:hover {{ border-color: {palette.border_strong}; }}
    QPushButton#themeCard:checked {{
        border: 2px solid {palette.accent};
        background-color: {palette.accent_soft};
    }}
    QLabel#toast {{
        padding: 11px 16px;
        border-radius: 10px;
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border_strong};
        font-weight: 650;
    }}
    QLabel#toast[tone="success"] {{ color: {palette.success}; border-color: {palette.success}; }}
    QLabel#toast[tone="warning"] {{ color: {palette.warning}; border-color: {palette.warning}; }}
    QLabel#toast[tone="error"] {{ color: {palette.danger}; border-color: {palette.danger}; }}
    QToolTip {{
        color: {palette.text};
        background-color: {palette.panel_elevated};
        border: 1px solid {palette.border_strong};
        padding: 6px;
    }}
    """
