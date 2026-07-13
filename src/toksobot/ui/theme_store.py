from typing import Protocol

from PySide6.QtCore import QSettings

from toksobot.ui.themes import DEFAULT_THEME, ThemeName


class ThemeStore(Protocol):
    def load(self) -> ThemeName: ...

    def save(self, theme: ThemeName) -> None: ...


class QSettingsThemeStore:
    KEY = "appearance/theme"

    def __init__(self, settings: QSettings) -> None:
        self._settings = settings

    def load(self) -> ThemeName:
        value = self._settings.value(self.KEY, DEFAULT_THEME.value)
        if not isinstance(value, str):
            return DEFAULT_THEME
        try:
            return ThemeName(value)
        except ValueError:
            return DEFAULT_THEME

    def save(self, theme: ThemeName) -> None:
        self._settings.setValue(self.KEY, theme.value)
        self._settings.sync()
