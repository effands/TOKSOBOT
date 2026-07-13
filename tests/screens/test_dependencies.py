from toksobot.screens.dependencies import resolve_screen_backend


def test_missing_scrcpy_selects_named_fallback() -> None:
    result = resolve_screen_backend(which=lambda _name: None)

    assert result.primary_available is False
    assert result.active_backend == "adb_fallback"
    assert result.operator_message == "scrcpy unavailable · using ADB fallback"


def test_available_scrcpy_is_reported_without_claiming_embedded_backend() -> None:
    result = resolve_screen_backend(which=lambda _name: "C:/tools/scrcpy.exe")

    assert result.primary_available is True
    assert result.active_backend == "adb_fallback"
    assert result.operator_message == "scrcpy detected · embedded backend not enabled"
