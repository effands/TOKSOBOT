from importlib.metadata import version

import toksobot


def test_package_exposes_version() -> None:
    assert toksobot.__version__ == "0.2.0"
    assert version("toksobot") == "0.2.0"
