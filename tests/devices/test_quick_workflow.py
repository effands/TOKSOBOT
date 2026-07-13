from toksobot.devices.quick_workflow import QuickWorkflowExecutor


class RecordingAdb:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def run_device_text(
        self, serial: str, arguments: list[str], *, timeout: float
    ) -> str:
        assert serial == "SAFE-DEVICE"
        self.calls.append(arguments)
        if arguments == ["shell", "wm", "size"]:
            return "Physical size: 1200x2400"
        return ""


def test_tiktok_gallery_template_launches_and_taps_accessible_targets() -> None:
    adb = RecordingAdb()
    progress: list[str] = []
    executor = QuickWorkflowExecutor(adb, sleep=lambda _seconds: None)

    result = executor.run(
        "SAFE-DEVICE", "tiktok.gallery", progress.append
    )

    assert result == "TikTok gallery is open"
    assert progress == [
        "Opening TikTok",
        "Opening creator",
        "Opening gallery",
        "TikTok gallery is open",
    ]
    assert ["shell", "am", "force-stop", "com.ss.android.ugc.trill"] in adb.calls
    assert [
        "shell",
        "monkey",
        "-p",
        "com.ss.android.ugc.trill",
        "-c",
        "android.intent.category.LAUNCHER",
        "1",
    ] in adb.calls
    assert ["shell", "input", "tap", "600", "2268"] in adb.calls
    assert ["shell", "input", "tap", "96", "2268"] in adb.calls
    assert not any("uiautomator" in call for call in adb.calls)
