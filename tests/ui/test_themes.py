from toksobot.ui.themes import DEFAULT_THEME, THEMES, ThemeName, build_stylesheet


def test_registry_contains_three_named_themes_with_aurora_default() -> None:
    assert DEFAULT_THEME is ThemeName.OBSIDIAN_AURORA
    assert set(THEMES) == set(ThemeName)
    assert len(THEMES) == 3


def test_each_theme_builds_semantic_component_styles() -> None:
    for name in ThemeName:
        stylesheet = build_stylesheet(name)
        assert "QMainWindow" in stylesheet
        assert "#sidebar" in stylesheet
        assert "#primaryButton" in stylesheet
        assert "#statusSuccess" in stylesheet
        assert "#themeCard:checked" in stylesheet
        assert "#dashboardFleetToolbar" in stylesheet
        assert "#deviceMetricsPanel" in stylesheet
        assert "#fleetChipLabel" in stylesheet
        assert "#fleetChipValue" in stylesheet
        assert "#fleetStatusChip" in stylesheet
        assert '#fleetStatusChip[tone="connected"]' in stylesheet
        assert '#fleetStatusChip[tone="ready"]' in stylesheet
        assert '#fleetStatusChip[tone="attention"]' in stylesheet
        assert THEMES[name].accent in stylesheet


def test_theme_palettes_have_distinct_backgrounds_and_names() -> None:
    assert len({palette.background for palette in THEMES.values()}) == 3
    assert len({palette.display_name for palette in THEMES.values()}) == 3


def test_theme_preview_taglines_fit_compact_cards() -> None:
    assert all(len(palette.description) <= 24 for palette in THEMES.values())
