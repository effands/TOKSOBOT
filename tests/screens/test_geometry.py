from toksobot.screens.geometry import content_rect, normalize_point, project_point
from toksobot.screens.models import ScreenSize


def test_letterbox_rejects_points_outside_device_content() -> None:
    rect = content_rect(300, 300, ScreenSize(1080, 1920))

    assert rect.width == 168.75
    assert rect.height == 300
    assert normalize_point(10, 150, rect) is None
    assert normalize_point(rect.center_x, rect.center_y, rect) == (0.5, 0.5)


def test_normalized_point_projects_to_follower_resolution() -> None:
    assert project_point(0.5, 0.25, ScreenSize(720, 1280)) == (360, 320)


def test_projection_clamps_exact_edges_inside_device() -> None:
    size = ScreenSize(100, 200)

    assert project_point(0.0, 0.0, size) == (0, 0)
    assert project_point(1.0, 1.0, size) == (99, 199)
