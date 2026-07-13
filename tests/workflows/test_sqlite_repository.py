import json
import sqlite3
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from types import MappingProxyType

import pytest

import toksobot.workflows.sqlite_repository as sqlite_repository
from toksobot.workflows.models import (
    ActionNode,
    Condition,
    ConditionNode,
    EndNode,
    LoopNode,
    RetryPolicy,
    RunStatus,
    WorkflowDefinition,
)
from toksobot.workflows.repositories import WorkflowEvent, WorkflowRun
from toksobot.workflows.sqlite_repository import (
    DATABASE_SCHEMA_VERSION,
    ConcurrentRunUpdate,
    InvalidRunTransition,
    SQLiteWorkflowRepository,
    UnsupportedDatabaseSchema,
)
from toksobot.workflows.values import PathSyntaxError


def example_workflow(version: int = 1) -> WorkflowDefinition:
    return WorkflowDefinition(
        workflow_id="wf-1",
        name="Example",
        version=version,
        entry_node="start",
        nodes={
            "start": ActionNode(
                id="start",
                action_type="test.echo",
                next_node="check",
                inputs={"nested": {"values": [True, 2]}},
                retry=RetryPolicy(max_attempts=3, delay_seconds=0.5, backoff_multiplier=2),
                timeout_seconds=12,
            ),
            "check": ConditionNode(
                id="check",
                condition=Condition(path=r"result\.value", operator="equals", expected={"ok": [1]}),
                when_true="loop",
                when_false="end",
            ),
            "loop": LoopNode(
                id="loop",
                items_path="products.0",
                item_name="product",
                body_node="body",
                body_exit_node="body",
                next_node="end",
                max_iterations=8,
            ),
            "body": ActionNode(id="body", action_type="test.body", next_node="loop"),
            "end": EndNode(id="end"),
        },
        metadata={"deep": {"items": [None, 1.5]}},
    )


def test_definition_round_trip_preserves_every_field_and_versions(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    original = example_workflow()
    repository.save_definition(original)
    with pytest.raises(ValueError, match="already exists"):
        repository.save_definition(original)
    repository.save_definition(example_workflow(version=2))

    loaded = repository.get_definition("wf-1", 1)
    assert loaded == original
    assert loaded.schema_version == 2
    assert isinstance(loaded.nodes["start"], ActionNode)
    assert isinstance(loaded.nodes["check"], ConditionNode)
    assert isinstance(loaded.nodes["loop"], LoopNode)
    assert isinstance(loaded.nodes["end"], EndNode)
    assert loaded.nodes["start"].retry == RetryPolicy(3, 0.5, 2)
    assert isinstance(loaded.metadata, MappingProxyType)
    assert repository.get_definition("wf-1", 2).version == 2


@pytest.mark.parametrize("reserved_key", ["_engine", "_engine_secret", "_engine2"])
def test_create_run_rejects_reserved_engine_variable_prefix(
    tmp_path: Path, reserved_key: str
) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())

    with pytest.raises(ValueError, match="reserved"):
        repository.create_run("run", "wf-1", 1, "start", {reserved_key: "forged"})


def test_create_run_must_start_at_definition_entry_node(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    workflow = WorkflowDefinition(
        workflow_id="entry-only",
        name="Entry only",
        version=1,
        entry_node="end",
        nodes={
            "end": EndNode(id="end"),
            "spin": ConditionNode(
                id="spin",
                condition=Condition("approved", "equals", True),
                when_true="spin",
                when_false="spin",
            ),
        },
    )
    repository.save_definition(workflow)

    with pytest.raises(ValueError, match="entry node"):
        repository.create_run("run", "entry-only", 1, "spin", {"approved": True})


@pytest.mark.parametrize("api", ["checkpoint", "transition"])
def test_run_mutations_reject_unreachable_current_node(tmp_path: Path, api: str) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    workflow = WorkflowDefinition(
        workflow_id="reachable-only",
        name="Reachable only",
        version=1,
        entry_node="end",
        nodes={
            "end": EndNode(id="end"),
            "spin": ConditionNode(
                id="spin",
                condition=Condition("approved", "equals", True),
                when_true="spin",
                when_false="spin",
            ),
        },
    )
    repository.save_definition(workflow)
    queued = repository.create_run("run", "reachable-only", 1, "end", {})

    with pytest.raises(ValueError, match="reachable"):
        if api == "checkpoint":
            repository.checkpoint("run", queued.revision, "spin", RunStatus.RUNNING, {})
        else:
            repository.transition_with_event(
                "run",
                queued.revision,
                "spin",
                RunStatus.RUNNING,
                {},
                "unsafe",
                {},
            )

    assert repository.get_run("run") == queued


@pytest.mark.parametrize("bad_path", ["bad..path", "bad\\q", "bad\\"])
def test_save_preflights_paths_before_inserting(tmp_path: Path, bad_path: str) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    workflow = WorkflowDefinition(
        workflow_id="bad",
        name="Bad path",
        version=1,
        entry_node="check",
        nodes={
            "check": ConditionNode(
                id="check",
                condition=Condition(path=bad_path, operator="exists"),
                when_true="end",
                when_false="end",
            ),
            "end": EndNode(id="end"),
        },
    )
    with pytest.raises(PathSyntaxError):
        repository.save_definition(workflow)
    with pytest.raises(KeyError):
        repository.get_definition("bad", 1)


def test_run_checkpoint_events_are_immutable_and_survive_reopen(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(example_workflow())
    variables = {"product": {"id": "p-1"}}
    run = repository.create_run("run-1", "wf-1", 1, "start", variables)
    variables["product"]["id"] = "changed"
    assert run.status is RunStatus.QUEUED
    assert run.variables["product"]["id"] == "p-1"
    with pytest.raises(TypeError):
        run.variables["new"] = True  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        run.status = RunStatus.RUNNING  # type: ignore[misc]

    repository.checkpoint("run-1", run.revision, "end", RunStatus.RUNNING, {"done": {"ok": True}})
    payload = {"node": {"id": "start"}}
    first = repository.append_event("run-1", "action.completed", payload)
    payload["node"]["id"] = "changed"
    second = repository.append_event("run-1", "run.progress", {})
    with pytest.raises(TypeError):
        first.payload["new"] = True  # type: ignore[index]

    reopened = SQLiteWorkflowRepository(path)
    loaded = reopened.get_run("run-1")
    assert loaded.current_node == "end"
    assert loaded.variables["product"]["id"] == "p-1"
    assert loaded.variables["done"]["ok"] is True
    events = reopened.list_events("run-1")
    assert [event.sequence for event in events] == [first.sequence, second.sequence]
    assert events[0].payload["node"]["id"] == "start"
    assert events[0].created_at == first.created_at


def test_create_run_and_checkpoint_validate_and_rollback(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())
    with pytest.raises(KeyError):
        repository.create_run("missing", "none", 1, "start", {})
    with pytest.raises(ValueError, match="current_node"):
        repository.create_run("bad-node", "wf-1", 1, "absent", {})
    repository.create_run("run", "wf-1", 1, "start", {"kept": True})
    with pytest.raises(ValueError, match="current_node"):
        repository.checkpoint("run", 0, "absent", RunStatus.RUNNING, {"lost": True})
    loaded = repository.get_run("run")
    assert loaded.current_node == "start"
    assert dict(loaded.variables) == {"kept": True}


def test_missing_records_and_invalid_public_values_are_rejected(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    with pytest.raises(KeyError):
        repository.get_definition("missing", 1)
    with pytest.raises(KeyError):
        repository.get_run("missing")
    with pytest.raises(KeyError):
        repository.list_events("missing")
    with pytest.raises((TypeError, ValueError)):
        repository.update_run_status("", 0, RunStatus.RUNNING)


def test_corrupt_or_unknown_serialized_definition_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(example_workflow())
    with sqlite3.connect(path) as connection:
        raw = connection.execute(
            "SELECT definition_json FROM workflow_definitions "
            "WHERE workflow_id='wf-1' AND version=1"
        ).fetchone()[0]
        payload = json.loads(raw)
        payload["nodes"]["end"]["type"] = "mystery"
        connection.execute(
            "UPDATE workflow_definitions SET definition_json=? "
            "WHERE workflow_id='wf-1' AND version=1",
            (json.dumps(payload),),
        )
    with pytest.raises(ValueError, match="node type"):
        repository.get_definition("wf-1", 1)


def test_legacy_schema_one_loop_without_exit_migrates_on_read(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(example_workflow())
    with sqlite3.connect(path) as connection:
        raw = connection.execute(
            "SELECT definition_json FROM workflow_definitions "
            "WHERE workflow_id='wf-1' AND version=1"
        ).fetchone()[0]
        payload = json.loads(raw)
        payload["schema_version"] = 1
        payload["nodes"]["loop"].pop("body_exit_node")
        connection.execute(
            "UPDATE workflow_definitions SET definition_json=? "
            "WHERE workflow_id='wf-1' AND version=1",
            (json.dumps(payload),),
        )

    loaded = repository.get_definition("wf-1", 1)
    assert loaded.schema_version == 1
    assert loaded.nodes["loop"].body_exit_node == loaded.nodes["loop"].body_node
    assert DATABASE_SCHEMA_VERSION == 1


def test_schema_two_loop_missing_exit_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(example_workflow())
    with sqlite3.connect(path) as connection:
        raw = connection.execute(
            "SELECT definition_json FROM workflow_definitions "
            "WHERE workflow_id='wf-1' AND version=1"
        ).fetchone()[0]
        payload = json.loads(raw)
        payload["schema_version"] = 2
        payload["nodes"]["loop"].pop("body_exit_node")
        connection.execute(
            "UPDATE workflow_definitions SET definition_json=? "
            "WHERE workflow_id='wf-1' AND version=1",
            (json.dumps(payload),),
        )
    with pytest.raises(ValueError, match="loop node payload fields"):
        repository.get_definition("wf-1", 1)


def test_corrupt_reserved_loop_item_name_is_rejected_on_read(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(example_workflow())
    with sqlite3.connect(path) as connection:
        raw = connection.execute(
            "SELECT definition_json FROM workflow_definitions "
            "WHERE workflow_id='wf-1' AND version=1"
        ).fetchone()[0]
        payload = json.loads(raw)
        payload["nodes"]["loop"]["item_name"] = "_engine.item"
        connection.execute(
            "UPDATE workflow_definitions SET definition_json=? "
            "WHERE workflow_id='wf-1' AND version=1",
            (json.dumps(payload),),
        )
    with pytest.raises(ValueError, match="item_name.*reserved"):
        repository.get_definition("wf-1", 1)


@pytest.mark.parametrize(
    ("field", "corrupt_value"),
    [("workflow_id", "redirected"), ("version", 2)],
)
def test_definition_json_identity_must_match_its_row_key(
    tmp_path: Path, field: str, corrupt_value: object
) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(example_workflow())
    with sqlite3.connect(path) as connection:
        raw = connection.execute(
            "SELECT definition_json FROM workflow_definitions "
            "WHERE workflow_id='wf-1' AND version=1"
        ).fetchone()[0]
        payload = json.loads(raw)
        payload[field] = corrupt_value
        connection.execute(
            "UPDATE workflow_definitions SET definition_json=? "
            "WHERE workflow_id='wf-1' AND version=1",
            (json.dumps(payload),),
        )

    with pytest.raises(ValueError, match="workflow definition identity mismatch"):
        repository.get_definition("wf-1", 1)


def test_two_instances_append_without_event_loss(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    first = SQLiteWorkflowRepository(path)
    first.save_definition(example_workflow())
    first.create_run("run", "wf-1", 1, "start", {})
    second = SQLiteWorkflowRepository(path)
    for index in range(10):
        (first if index % 2 == 0 else second).append_event("run", "tick", {"index": index})
    assert [event.payload["index"] for event in first.list_events("run")] == list(range(10))


def test_database_schema_version_is_created_and_survives_reopen(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    SQLiteWorkflowRepository(path)
    with sqlite3.connect(path) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == DATABASE_SCHEMA_VERSION
    SQLiteWorkflowRepository(path)


def test_unsupported_and_unversioned_databases_are_rejected(tmp_path: Path) -> None:
    future = tmp_path / "future.db"
    with sqlite3.connect(future) as connection:
        connection.execute("PRAGMA user_version=999")
    with pytest.raises(UnsupportedDatabaseSchema, match="unsupported database schema"):
        SQLiteWorkflowRepository(future)
    legacy = tmp_path / "legacy.db"
    with sqlite3.connect(legacy) as connection:
        connection.execute("CREATE TABLE legacy (value TEXT)")
    with pytest.raises(UnsupportedDatabaseSchema, match="unversioned database"):
        SQLiteWorkflowRepository(legacy)


@pytest.mark.parametrize("corruption", ["missing_route", "malformed_path"])
def test_decoded_definitions_are_revalidated(tmp_path: Path, corruption: str) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(example_workflow())
    with sqlite3.connect(path) as connection:
        raw = connection.execute(
            "SELECT definition_json FROM workflow_definitions "
            "WHERE workflow_id='wf-1' AND version=1"
        ).fetchone()[0]
        payload = json.loads(raw)
        if corruption == "missing_route":
            payload["nodes"]["start"]["next_node"] = "absent"
        else:
            payload["nodes"]["check"]["condition"]["path"] = "bad\\q"
        connection.execute(
            "UPDATE workflow_definitions SET definition_json=? "
            "WHERE workflow_id='wf-1' AND version=1",
            (json.dumps(payload),),
        )
    with pytest.raises(ValueError, match="corrupted workflow definition"):
        repository.get_definition("wf-1", 1)


def test_atomic_transition_merges_state_and_appends_event(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())
    before = repository.create_run("run", "wf-1", 1, "start", {"kept": True})
    run, event = repository.transition_with_event(
        "run",
        before.revision,
        "check",
        RunStatus.RUNNING,
        {"added": 1},
        "action.completed",
        {"node": "start"},
    )
    assert run.variables == {"kept": True, "added": 1}
    assert event.created_at == run.updated_at
    assert repository.list_events("run") == (event,)


def test_stale_atomic_transition_has_no_partial_write(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    first = SQLiteWorkflowRepository(path)
    first.save_definition(example_workflow())
    stale = first.create_run("run", "wf-1", 1, "start", {})
    second = SQLiteWorkflowRepository(path)
    fresh, _ = second.transition_with_event(
        "run", stale.revision, "check", RunStatus.RUNNING, {"winner": True}, "won", {}
    )
    with pytest.raises(ConcurrentRunUpdate, match="concurrent run update"):
        first.transition_with_event(
            "run", stale.revision, "end", RunStatus.COMPLETED, {"loser": True}, "lost", {}
        )
    assert first.get_run("run") == fresh
    assert [event.event_type for event in first.list_events("run")] == ["won"]


def test_invalid_atomic_transition_rolls_back_state_and_event(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())
    before = repository.create_run("run", "wf-1", 1, "start", {})
    with pytest.raises(ValueError, match="event_type"):
        repository.transition_with_event(
            "run", before.revision, "check", RunStatus.RUNNING, {"changed": True}, " ", {}
        )
    assert repository.get_run("run") == before
    assert repository.list_events("run") == ()
    with pytest.raises(TypeError, match="unsupported JSON"):
        repository.transition_with_event(
            "run",
            before.revision,
            "check",
            RunStatus.RUNNING,
            {"changed": True},
            "event",
            {"invalid": object()},
        )
    assert repository.get_run("run") == before
    assert repository.list_events("run") == ()


def test_repository_values_and_decoders_require_utc_timestamps(tmp_path: Path) -> None:
    plus_seven = timezone(timedelta(hours=7))
    with pytest.raises(ValueError, match="UTC"):
        WorkflowRun("run", "wf", 1, "node", RunStatus.QUEUED, {}, 0, datetime.now(plus_seven))
    with pytest.raises(ValueError, match="UTC"):
        WorkflowEvent(1, "run", "event", {}, datetime.now(plus_seven))
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(example_workflow())
    repository.create_run("run", "wf-1", 1, "start", {})
    with sqlite3.connect(path) as connection:
        connection.execute(
            "UPDATE workflow_runs SET updated_at=? WHERE run_id='run'",
            (datetime.now(plus_seven).isoformat(),),
        )
    with pytest.raises(ValueError, match="invalid workflow run payload"):
        repository.get_run("run")


@pytest.mark.parametrize(
    "defect",
    ["definition_pk", "run_nullability", "event_autoincrement", "run_fk", "event_fk"],
)
def test_version_one_lookalike_schema_with_constraint_defect_is_rejected(
    tmp_path: Path, defect: str
) -> None:
    path = tmp_path / f"{defect}.db"
    definitions = (
        "CREATE TABLE workflow_definitions (workflow_id TEXT NOT NULL, version INTEGER NOT NULL, "
        "definition_json TEXT NOT NULL, PRIMARY KEY(workflow_id, version))"
    )
    runs = (
        "CREATE TABLE workflow_runs (run_id TEXT PRIMARY KEY, workflow_id TEXT NOT NULL, "
        "workflow_version INTEGER NOT NULL, current_node TEXT NOT NULL, status TEXT NOT NULL, "
        "variables_json TEXT NOT NULL, updated_at TEXT NOT NULL, revision INTEGER NOT NULL, "
        "FOREIGN KEY(workflow_id,workflow_version) "
        "REFERENCES workflow_definitions(workflow_id,version))"
    )
    events = (
        "CREATE TABLE workflow_events (sequence INTEGER PRIMARY KEY AUTOINCREMENT, "
        "run_id TEXT NOT NULL, event_type TEXT NOT NULL, payload_json TEXT NOT NULL, "
        "created_at TEXT NOT NULL, FOREIGN KEY(run_id) REFERENCES workflow_runs(run_id))"
    )
    if defect == "definition_pk":
        definitions = definitions.replace(", PRIMARY KEY(workflow_id, version)", "")
    elif defect == "run_nullability":
        runs = runs.replace("status TEXT NOT NULL", "status TEXT")
    elif defect == "event_autoincrement":
        events = events.replace(" PRIMARY KEY AUTOINCREMENT", " PRIMARY KEY")
    elif defect == "run_fk":
        runs = runs.replace(
            ", FOREIGN KEY(workflow_id,workflow_version) "
            "REFERENCES workflow_definitions(workflow_id,version)",
            "",
        )
    else:
        events = events.replace(", FOREIGN KEY(run_id) REFERENCES workflow_runs(run_id)", "")
    with sqlite3.connect(path) as connection:
        connection.executescript(f"{definitions};{runs};{events};PRAGMA user_version=1;")
    with pytest.raises(UnsupportedDatabaseSchema, match="unsupported database schema"):
        SQLiteWorkflowRepository(path)


def test_revision_is_monotonic_cas_token_and_timestamp_is_audit_only(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())
    queued = repository.create_run("run", "wf-1", 1, "start", {})
    assert queued.revision == 0
    running = repository.update_run_status("run", queued.revision, RunStatus.RUNNING)
    assert running.revision == 1
    checkpointed = repository.checkpoint(
        "run", running.revision, "check", RunStatus.RUNNING, {"step": 1}
    )
    assert checkpointed.revision == 2
    with pytest.raises(ConcurrentRunUpdate, match="concurrent run update"):
        repository.update_run_status("run", running.revision, RunStatus.WAITING)


@pytest.mark.parametrize("revision", [-1, True, 1.5])
def test_workflow_run_requires_exact_nonnegative_revision(revision: object) -> None:
    with pytest.raises((TypeError, ValueError), match="revision"):
        WorkflowRun("run", "wf", 1, "node", RunStatus.QUEUED, {}, revision, datetime.now(UTC))


@pytest.mark.parametrize("api", ["status", "checkpoint", "transition"])
def test_terminal_runs_cannot_be_mutated_by_any_state_api(tmp_path: Path, api: str) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())
    queued = repository.create_run("run", "wf-1", 1, "start", {})
    running = repository.update_run_status("run", queued.revision, RunStatus.RUNNING)
    completed = repository.update_run_status("run", running.revision, RunStatus.COMPLETED)
    with pytest.raises(InvalidRunTransition, match="invalid run status transition"):
        if api == "status":
            repository.update_run_status("run", completed.revision, RunStatus.RUNNING)
        elif api == "checkpoint":
            repository.checkpoint(
                "run", completed.revision, "end", RunStatus.COMPLETED, {"changed": True}
            )
        else:
            repository.transition_with_event(
                "run", completed.revision, "end", RunStatus.COMPLETED, {}, "invalid", {}
            )
    assert repository.get_run("run") == completed


def test_queued_run_cannot_skip_directly_to_completed(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())
    queued = repository.create_run("run", "wf-1", 1, "start", {})
    with pytest.raises(InvalidRunTransition, match="invalid run status transition"):
        repository.update_run_status("run", queued.revision, RunStatus.COMPLETED)


def test_connection_is_closed_when_pragma_setup_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class FailingConnection:
        def __init__(self) -> None:
            self.close_calls = 0

        def execute(self, statement: str) -> None:
            raise sqlite3.OperationalError(f"setup failed: {statement}")

        def close(self) -> None:
            self.close_calls += 1

    connection = FailingConnection()
    monkeypatch.setattr(sqlite_repository.sqlite3, "connect", lambda *args, **kwargs: connection)

    with pytest.raises(sqlite3.OperationalError, match="setup failed"):
        SQLiteWorkflowRepository(tmp_path / "workflow.db")
    assert connection.close_calls == 1


def test_successful_repository_operation_closes_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())
    real_connection = sqlite3.connect(tmp_path / "workflow.db")

    class TrackingConnection:
        def __init__(self) -> None:
            self.close_calls = 0

        def __getattr__(self, name: str):  # type: ignore[no-untyped-def]
            return getattr(real_connection, name)

        def __enter__(self) -> "TrackingConnection":
            real_connection.__enter__()
            return self

        def __exit__(self, *args: object) -> object:
            return real_connection.__exit__(*args)

        def close(self) -> None:
            self.close_calls += 1
            real_connection.close()

    tracked = TrackingConnection()
    monkeypatch.setattr(repository, "_connect", lambda: tracked)

    assert repository.get_definition("wf-1", 1) == example_workflow()
    assert tracked.close_calls == 1
