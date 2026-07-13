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


def test_each_theme_styles_compact_and_floating_focus_states_semantically() -> None:
    for name in ThemeName:
        stylesheet = build_stylesheet(name)
        palette = THEMES[name]
        selected_rule = stylesheet.split(
            'QFrame#devicePreviewCard[selected="true"] {', 1
        )[1].split("}", 1)[0]
        degraded_rule = stylesheet.split(
            'QFrame#devicePreviewCard[degraded="true"] {', 1
        )[1].split("}", 1)[0]

        assert "QLabel#deviceNumberBadge {" in stylesheet
        assert "QFrame#floatingFocusPanel {" in stylesheet
        assert "QFrame#floatingPanelHeader {" in stylesheet
        assert "QFrame#floatingPanelHeader:focus {" in stylesheet
        assert "QLabel#focusStatus {" in stylesheet
        assert 'QLabel#focusStatus[error="true"] {' in stylesheet
        assert "QLabel#focusModeBadge {" in stylesheet
        assert "QCheckBox#focusGroupControl {" in stylesheet
        assert "QFrame#devicePreviewCard:focus," in stylesheet
        assert 'QFrame#devicePreviewCard[selected="true"] {' in stylesheet
        assert 'QFrame#devicePreviewCard[degraded="true"] {' in stylesheet
        assert palette.accent in selected_rule
        assert palette.warning in degraded_rule
        assert palette.warning_soft in degraded_rule


def test_theme_palettes_have_distinct_backgrounds_and_names() -> None:
    assert len({palette.background for palette in THEMES.values()}) == 3
    assert len({palette.display_name for palette in THEMES.values()}) == 3


def test_theme_preview_taglines_fit_compact_cards() -> None:
    assert all(len(palette.description) <= 24 for palette in THEMES.values())


def test_combo_boxes_keep_readable_text_and_popup_in_every_theme() -> None:
    for name in ThemeName:
        stylesheet = build_stylesheet(name)
        palette = THEMES[name]
        combo_rule = stylesheet.split("QComboBox {", 1)[1].split("}", 1)[0]
        popup_rule = stylesheet.split("QComboBox QAbstractItemView {", 1)[1].split(
            "}", 1
        )[0]

        assert f"color: {palette.text};" in combo_rule
        assert f"background-color: {palette.panel_elevated};" in combo_rule
        assert f"color: {palette.text};" in popup_rule
        assert f"background-color: {palette.panel_elevated};" in popup_rule
