from toksobot.screens.models import ScreenFrame, ScreenSize, StreamMode
from toksobot.screens.session import AdaptiveRatePolicy, LatestFrameBuffer


def frame(sequence: int) -> ScreenFrame:
    return ScreenFrame(b"png", ScreenSize(108, 192), sequence, float(sequence))


def test_latest_frame_replaces_stale_frame() -> None:
    buffer = LatestFrameBuffer()
    buffer.put(frame(1))
    buffer.put(frame(2))

    assert buffer.take() == frame(2)
    assert buffer.take() is None


def test_adaptive_rate_uses_primary_visibility_targets() -> None:
    policy = AdaptiveRatePolicy()

    assert policy.frames_per_second(StreamMode.PRIMARY, visible=True) == 8
    assert policy.frames_per_second(StreamMode.PRIMARY, visible=False) == 2


def test_adb_fallback_is_capped_by_capture_cost() -> None:
    policy = AdaptiveRatePolicy()

    assert policy.frames_per_second(
        StreamMode.ADB_FALLBACK, visible=True, capture_seconds=0.8
    ) == 1
    assert policy.interval_ms(
        StreamMode.ADB_FALLBACK, visible=True, capture_seconds=0.8
    ) == 1000
