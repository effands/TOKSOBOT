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
    foundation_plan = "docs/superpowers/plans/2026-07-13-foundation-device-fleet.md"
    workflow_plan = "docs/superpowers/plans/2026-07-13-workflow-engine.md"
    required_content = (
        "docs/superpowers/specs/2026-07-13-tokso-bot-design.md",
        foundation_plan,
        workflow_plan,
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
    assert content.index(foundation_plan) < content.index(workflow_plan)
    assert f"`{foundation_plan}` (completed milestone 1 plan)" in content
    completed_workflow = (
        f"`{workflow_plan}` "
        "(completed milestone 2 plan; current reference until the next plan)"
    )
    assert completed_workflow in content


def test_project_status_distinguishes_integrated_baseline_from_active_branch() -> None:
    content = (PROJECT_ROOT / "docs/PROJECT_STATUS.md").read_text(encoding="utf-8")

    assert "Integrated baseline: `main` at `fb4f7e8`" in content
    assert "includes milestone 1 commit `9c0e8be`" in content
    assert "pushed to `origin/main`" in content
    assert "Active branch/worktree: `feature/workflow-engine`" in content
    assert "Branch: `main`" not in content
    assert "merge and push are pending" not in content


def test_project_status_names_completed_workflow_engine_scope() -> None:
    content = (PROJECT_ROOT / "docs/PROJECT_STATUS.md").read_text(encoding="utf-8")
    current_state = content.split("The milestone acceptance gate", maxsplit=1)[0]
    normalized_state = " ".join(current_state.split())

    assert "Milestone 2 Task 8" in normalized_state
    assert "workflow engine milestone is complete" in normalized_state
    assert "durable condition routing" in normalized_state
    assert "per-iteration action claims/retry budgets" in normalized_state
    assert "Nested or overlapping loop bodies remain rejected" in normalized_state
    assert "Task 8 verifies" in normalized_state


def test_project_status_points_next_ai_to_milestone_three() -> None:
    content = (PROJECT_ROOT / "docs/PROJECT_STATUS.md").read_text(encoding="utf-8")
    next_milestone = content.split("## Blockers and next milestone", maxsplit=1)[1]

    assert "Milestone 2 is complete" in next_milestone
    assert "Milestone 3" in next_milestone
    assert "Android inspector/selector/recorder" in next_milestone
    assert "awaits its own approved implementation plan" in next_milestone
    stale_handoff = "The current planned milestone is the framework-independent workflow engine"
    assert stale_handoff not in content


def test_workflow_handoff_documents_schema_and_limitations() -> None:
    documents = "\n".join(
        (PROJECT_ROOT / path).read_text(encoding="utf-8")
        for path in ("README.md", "docs/ARCHITECTURE.md", "docs/PROJECT_STATUS.md")
    )
    required_content = (
        "template schema 2",
        "legacy schema 1",
        "SQLite database schema 1",
        "business version",
        "reserved `_engine`",
        "path escape grammar",
        "no visual builder",
        "no recorder",
        "no Android actions",
        "no Google Flow actions",
        "no TikTok actions",
        "no multi-device scheduler",
    )
    for expected in required_content:
        assert expected in documents, expected


def test_work_log_records_milestone_two_acceptance_handoff() -> None:
    content = (PROJECT_ROOT / "docs/WORK_LOG.md").read_text(encoding="utf-8")

    assert "Milestone 2 acceptance and handoff" in content
    assert "test_milestone_acceptance.py" in content
    assert "version 0.2.0" in content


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
