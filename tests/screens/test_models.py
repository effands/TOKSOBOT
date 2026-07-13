import pytest

from toksobot.screens.models import PointerAction, PointerCommand, ScreenSize


def test_pointer_command_requires_normalized_coordinates() -> None:
    command = PointerCommand(PointerAction.DOWN, 0.25, 0.75)

    assert command.x == 0.25
    assert command.y == 0.75


@pytest.mark.parametrize("x,y", [(-0.01, 0.5), (1.01, 0.5), (0.5, -0.01), (0.5, 1.01)])
def test_pointer_command_rejects_out_of_range_coordinates(x: float, y: float) -> None:
    with pytest.raises(ValueError, match="normalized"):
        PointerCommand(PointerAction.DOWN, x, y)


def test_screen_size_requires_positive_integer_dimensions() -> None:
    assert ScreenSize(1080, 1920).is_portrait
    with pytest.raises(ValueError, match="positive"):
        ScreenSize(0, 1920)
    with pytest.raises(TypeError, match="integers"):
        ScreenSize(True, 1920)
