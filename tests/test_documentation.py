import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCUMENTATION_PATHS = (
    "README.md",
    "AGENTS.md",
    "docs/ARCHITECTURE.md",
    "docs/PROJECT_STATUS.md",
    "docs/WORK_LOG.md",
    "CHANGELOG.md",
)


def test_required_handoff_documents_are_substantial() -> None:
    for relative_path in DOCUMENTATION_PATHS:
        content = (PROJECT_ROOT / relative_path).read_text(encoding="utf-8")

        assert len(content.strip()) >= 100, relative_path


def test_readme_contains_operator_and_developer_quick_start() -> None:
    content = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    required_content = (
        "## Operator quick start",
        "## Developer checks",
        "## Current limitations",
        "python -m pip install -e \".[dev]\"",
        "adb devices -l",
        "$env:QT_QPA_PLATFORM='offscreen'",
        "python -m pytest -v",
        "python -m ruff check .",
        "python -m mypy src",
        "python -m toksobot",
    )

    for expected in required_content:
        assert expected in content, expected


def test_readme_relative_markdown_links_exist() -> None:
    content = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    targets = re.findall(r"\[[^]]+\]\(([^)]+)\)", content)
    relative_targets = [target for target in targets if "://" not in target]

    assert relative_targets
    for target in relative_targets:
        path = target.split("#", maxsplit=1)[0]
        assert (PROJECT_ROOT / path).exists(), target


def test_agents_contains_required_handoff_and_safety_rules() -> None:
    content = (PROJECT_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    required_content = (
        "docs/superpowers/specs/2026-07-13-tokso-bot-design.md",
        "docs/superpowers/plans/2026-07-13-foundation-device-fleet.md",
        "docs/PROJECT_STATUS.md",
        "docs/WORK_LOG.md",
        "test-driven development",
        "python -m pytest",
        "python -m ruff check .",
        "python -m mypy src",
        "git diff --check",
        "credentials",
        "CAPTCHA",
        "OTP",
        "device serial",
        "device model",
        "device fingerprint",
    )

    for expected in required_content:
        assert expected in content, expected


def test_project_status_describes_integrated_main_branch() -> None:
    content = (PROJECT_ROOT / "docs/PROJECT_STATUS.md").read_text(encoding="utf-8")

    assert "Branch: `main`" in content
    assert "pushed to `origin/main`" in content
    assert "merge and push are pending" not in content


def test_public_handoff_redacts_observed_device_identity() -> None:
    public_handoff = "\n".join(
        (PROJECT_ROOT / path).read_text(encoding="utf-8")
        for path in ("docs/PROJECT_STATUS.md", "docs/WORK_LOG.md")
    )
    raw_identity_fields = ("product:", "model:", "transport_id:")

    for field in raw_identity_fields:
        assert field not in public_handoff, field
    assert re.search(
        r"(?m)^[A-Za-z0-9._:-]{12,}\s+(?:device|offline|unauthorized)\b",
        public_handoff,
    ) is None
