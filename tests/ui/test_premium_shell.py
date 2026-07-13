from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from toksobot.devices.models import AndroidDevice, ConnectionKind, DeviceState
from toksobot.ui.components import (
    AnimatedStackedWidget,
    MetricCard,
    NavButton,
    StatusBadge,
    ThemeCard,
    Toast,
)
from toksobot.ui.main_window import MainWindow
from toksobot.ui.themes import THEMES, ThemeName


class MemoryThemeStore:
    def __init__(self, theme: ThemeName = ThemeName.OBSIDIAN_AURORA) -> None:
        self.theme = theme

    def load(self) -> ThemeName:
        return self.theme

    def save(self, theme: ThemeName) -> None:
        self.theme = theme


def test_nav_button_exposes_page_and_checked_state(qtbot: QtBot) -> None:
    button = NavButton("Devices", "devices", "D")
    qtbot.addWidget(button)

    button.setChecked(True)

    assert button.page_key == "devices"
    assert button.text() == "D   Devices"
    assert button.isChecked()


def test_metric_and_theme_card_have_accessible_text(qtbot: QtBot) -> None:
    metric = MetricCard("Ready", "0", "ready")
    card = ThemeCard(ThemeName.OBSIDIAN_AURORA)
    qtbot.addWidget(metric)
    qtbot.addWidget(card)

    metric.set_value("3")

    assert metric.value_label.text() == "3"
    assert card.accessibleName() == "Select Obsidian Aurora theme"


def test_theme_card_emits_its_theme(qtbot: QtBot) -> None:
    card = ThemeCard(ThemeName.MIDNIGHT_STEEL)
    qtbot.addWidget(card)

    with qtbot.waitSignal(card.selected, timeout=1000) as signal:
        qtbot.mouseClick(card, Qt.MouseButton.LeftButton)

    assert signal.args == [ThemeName.MIDNIGHT_STEEL]


def test_status_badge_uses_text_in_addition_to_color(qtbot: QtBot) -> None:
    badge = StatusBadge("Ready", "success")
    qtbot.addWidget(badge)

    assert badge.text() == "●  Ready"
    assert badge.property("tone") == "success"


def test_toast_can_show_and_clear_message(qtbot: QtBot) -> None:
    toast = Toast()
    qtbot.addWidget(toast)

    toast.show_message("Devices refreshed", "success", timeout_ms=0)

    assert toast.text() == "Devices refreshed"
    assert toast.property("tone") == "success"
    toast.clear_message()
    assert toast.isHidden()


def test_page_stack_uses_short_optional_fade(qtbot: QtBot) -> None:
    stack = AnimatedStackedWidget()
    qtbot.addWidget(stack)

    assert stack.animation_duration == 180
    assert stack.animations_enabled

    stack.set_animations_enabled(False)

    assert not stack.animations_enabled


def test_shell_starts_on_dashboard_with_live_wall(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)

    assert window.current_page_key == "dashboard"
    assert window.nav_buttons["dashboard"].isChecked()
    assert window.dashboard_control_wall is window.control_wall
    assert window.dashboard_page.isAncestorOf(window.control_wall)
    assert window.page_stack.currentWidget() is window.dashboard_page


def test_shell_navigation_avoids_live_page_fade_artifacts(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)
    window.show()

    window.nav_buttons["devices"].click()
    window.nav_buttons["workflows"].click()
    window.nav_buttons["dashboard"].click()

    assert not window.page_stack.animations_enabled
    assert all(
        window.page_stack.widget(index).graphicsEffect() is None
        for index in range(window.page_stack.count())
    )


def test_rapid_sidebar_navigation_is_artifact_free_with_panel_open_or_closed(
    qtbot: QtBot,
) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)
    window.resize(1280, 760)
    window.set_devices(
        [
            AndroidDevice(
                "SAFE-1",
                DeviceState.ONLINE,
                ConnectionKind.USB,
                model="Test Phone",
            )
        ]
    )
    window.show()
    window.dashboard_control_wall.open_focus("SAFE-1")
    QApplication.processEvents()

    sequence = ("devices", "workflows", "settings", "dashboard") * 3
    for panel_open in (True, False):
        for key in sequence:
            window.nav_buttons[key].click()
            QApplication.processEvents()
            current_page = window.page_stack.widget(window._page_indexes[key])

            assert window.page_stack.currentWidget() is current_page
            assert not current_page.grab().toImage().isNull()
            assert window.dashboard_control_wall.floating_panel.isVisibleTo(
                window
            ) is (panel_open and key == "dashboard")

        if panel_open:
            window.dashboard_control_wall.close_focus()
            QApplication.processEvents()

        assert window.dashboard_control_wall.floating_panel.isHidden()
        assert not window.page_stack.animations_enabled
        assert all(
            window.page_stack.widget(index).graphicsEffect() is None
            for index in range(window.page_stack.count())
        )


def test_shell_navigates_from_dashboard_to_settings(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)

    window.nav_buttons["settings"].click()

    assert window.current_page_key == "settings"
    assert window.nav_buttons["settings"].isChecked()
    assert window.page_stack.currentWidget() is window.page_stack.widget(
        window._page_indexes["settings"]
    )


def test_shell_workflows_opens_content_without_redundant_status_header(
    qtbot: QtBot,
) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)

    window.nav_buttons["workflows"].click()

    assert window.current_page_key == "workflows"
    assert window.workflow_template_combo.currentData() == "tiktok.gallery"
    assert not hasattr(window, "page_status")


def test_shell_starts_with_restored_theme(qtbot: QtBot) -> None:
    store = MemoryThemeStore(ThemeName.MIDNIGHT_STEEL)

    window = MainWindow(store)
    qtbot.addWidget(window)

    assert window.current_theme is ThemeName.MIDNIGHT_STEEL
    assert THEMES[ThemeName.MIDNIGHT_STEEL].accent in window.styleSheet()


def test_window_switches_and_persists_theme_without_restart(qtbot: QtBot) -> None:
    store = MemoryThemeStore()
    window = MainWindow(store)
    qtbot.addWidget(window)

    window.theme_cards[ThemeName.ADAPTIVE_FROST].click()

    assert window.current_theme is ThemeName.ADAPTIVE_FROST
    assert store.theme is ThemeName.ADAPTIVE_FROST
    assert window.theme_cards[ThemeName.ADAPTIVE_FROST].isChecked()
    assert THEMES[ThemeName.ADAPTIVE_FROST].accent in window.styleSheet()
    assert window.toast.text() == "Theme changed to Adaptive Frost"


def test_exactly_one_theme_card_is_checked(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore())
    qtbot.addWidget(window)

    window.theme_cards[ThemeName.MIDNIGHT_STEEL].click()

    checked = [window.theme_cards[theme].isChecked() for theme in ThemeName]
    assert checked == [False, True, False]


def test_restored_theme_card_is_checked_on_first_render(qtbot: QtBot) -> None:
    window = MainWindow(MemoryThemeStore(ThemeName.MIDNIGHT_STEEL))
    qtbot.addWidget(window)

    assert window.theme_cards[ThemeName.MIDNIGHT_STEEL].isChecked()
