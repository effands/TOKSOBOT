from pathlib import Path

from PySide6.QtCore import QSettings

from toksobot.ui.theme_store import QSettingsThemeStore
from toksobot.ui.themes import DEFAULT_THEME, ThemeName


def make_store(path: Path) -> QSettingsThemeStore:
    return QSettingsThemeStore(QSettings(str(path), QSettings.Format.IniFormat))


def test_store_defaults_and_round_trips_theme(tmp_path: Path) -> None:
    path = tmp_path / "appearance.ini"

    assert make_store(path).load() is DEFAULT_THEME

    make_store(path).save(ThemeName.MIDNIGHT_STEEL)

    assert make_store(path).load() is ThemeName.MIDNIGHT_STEEL


def test_store_falls_back_from_unknown_value(tmp_path: Path) -> None:
    settings = QSettings(str(tmp_path / "appearance.ini"), QSettings.Format.IniFormat)
    settings.setValue("appearance/theme", "unknown")
    settings.sync()

    assert QSettingsThemeStore(settings).load() is DEFAULT_THEME


def test_store_saves_only_appearance_theme_key(tmp_path: Path) -> None:
    settings = QSettings(str(tmp_path / "appearance.ini"), QSettings.Format.IniFormat)
    store = QSettingsThemeStore(settings)

    store.save(ThemeName.ADAPTIVE_FROST)

    assert settings.allKeys() == ["appearance/theme"]
