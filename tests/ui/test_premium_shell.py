from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot

from toksobot.ui.components import MetricCard, NavButton, StatusBadge, ThemeCard, Toast
from toksobot.ui.themes import ThemeName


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
