import tomllib
from importlib.metadata import version
from pathlib import Path

import toksobot


def test_package_exposes_version() -> None:
    assert toksobot.__version__ == "0.2.0"
    assert version("toksobot") == "0.2.0"


def test_windows_entry_point_uses_gui_launcher_without_console() -> None:
    project_root = Path(__file__).resolve().parents[1]
    metadata = tomllib.loads((project_root / "pyproject.toml").read_text(encoding="utf-8"))
    project = metadata["project"]

    assert project.get("gui-scripts") == {"toksobot": "toksobot.app:main"}
    assert "scripts" not in project


def test_app_module_supports_direct_script_execution() -> None:
    project_root = Path(__file__).resolve().parents[1]
    app_source = (project_root / "src" / "toksobot" / "app.py").read_text(encoding="utf-8")

    assert 'if __name__ == "__main__":' in app_source
    assert "raise SystemExit(main())" in app_source
