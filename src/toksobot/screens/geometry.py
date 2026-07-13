from dataclasses import dataclass

from toksobot.screens.models import ScreenSize


@dataclass(frozen=True, slots=True)
class ContentRect:
    x: float
    y: float
    width: float
    height: float

    @property
    def center_x(self) -> float:
        return self.x + self.width / 2

    @property
    def center_y(self) -> float:
        return self.y + self.height / 2


def content_rect(view_width: int, view_height: int, screen_size: ScreenSize) -> ContentRect:
    if view_width <= 0 or view_height <= 0:
        raise ValueError("view dimensions must be positive")
    scale = min(view_width / screen_size.width, view_height / screen_size.height)
    width = screen_size.width * scale
    height = screen_size.height * scale
    return ContentRect((view_width - width) / 2, (view_height - height) / 2, width, height)


def normalize_point(x: float, y: float, rect: ContentRect) -> tuple[float, float] | None:
    if not rect.x <= x <= rect.x + rect.width or not rect.y <= y <= rect.y + rect.height:
        return None
    normalized_x = min(1.0, max(0.0, (x - rect.x) / rect.width))
    normalized_y = min(1.0, max(0.0, (y - rect.y) / rect.height))
    return normalized_x, normalized_y


def project_point(x: float, y: float, size: ScreenSize) -> tuple[int, int]:
    if not 0.0 <= x <= 1.0 or not 0.0 <= y <= 1.0:
        raise ValueError("projected coordinates must be normalized")
    projected_x = min(size.width - 1, round(x * size.width))
    projected_y = min(size.height - 1, round(y * size.height))
    return projected_x, projected_y
