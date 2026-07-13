import json
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from toksobot.workflows.models import (
    ActionNode,
    Condition,
    ConditionNode,
    EndNode,
    JsonValue,
    LoopNode,
    RetryPolicy,
    RunStatus,
    WorkflowDefinition,
    WorkflowNode,
)
from toksobot.workflows.repositories import (
    WorkflowEvent,
    WorkflowRun,
    _mapping,
    _text,
)
from toksobot.workflows.validation import reachable_node_ids, validate_workflow
from toksobot.workflows.values import validate_path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS workflow_definitions (
 workflow_id TEXT NOT NULL, version INTEGER NOT NULL, definition_json TEXT NOT NULL,
 PRIMARY KEY (workflow_id, version));
CREATE TABLE IF NOT EXISTS workflow_runs (
 run_id TEXT NOT NULL PRIMARY KEY, workflow_id TEXT NOT NULL, workflow_version INTEGER NOT NULL,
 current_node TEXT NOT NULL, status TEXT NOT NULL, variables_json TEXT NOT NULL,
 updated_at TEXT NOT NULL, revision INTEGER NOT NULL,
 FOREIGN KEY (workflow_id, workflow_version) REFERENCES workflow_definitions(workflow_id, version));
CREATE TABLE IF NOT EXISTS workflow_events (
 sequence INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL, event_type TEXT NOT NULL,
 payload_json TEXT NOT NULL, created_at TEXT NOT NULL,
 FOREIGN KEY (run_id) REFERENCES workflow_runs(run_id));
"""
DATABASE_SCHEMA_VERSION = 1


class UnsupportedDatabaseSchema(RuntimeError):
    """Raised when the database cannot be safely opened by this adapter."""


class ConcurrentRunUpdate(RuntimeError):
    """Raised when a run changed after the caller's snapshot."""


class InvalidRunTransition(ValueError):
    """Raised when a status mutation violates the run state machine."""


_ALLOWED_TRANSITIONS = {
    RunStatus.QUEUED: frozenset({RunStatus.RUNNING, RunStatus.CANCELLED}),
    RunStatus.RUNNING: frozenset(
        {
            RunStatus.RUNNING,
            RunStatus.WAITING,
            RunStatus.NEEDS_REVIEW,
            RunStatus.FAILED,
            RunStatus.COMPLETED,
            RunStatus.CANCELLED,
        }
    ),
    RunStatus.WAITING: frozenset(
        {
            RunStatus.RUNNING,
            RunStatus.FAILED,
            RunStatus.COMPLETED,
            RunStatus.CANCELLED,
        }
    ),
    RunStatus.NEEDS_REVIEW: frozenset(
        {
            RunStatus.RUNNING,
            RunStatus.FAILED,
            RunStatus.COMPLETED,
            RunStatus.CANCELLED,
        }
    ),
    RunStatus.FAILED: frozenset(),
    RunStatus.COMPLETED: frozenset(),
    RunStatus.CANCELLED: frozenset(),
}


def _json(value: object) -> str:
    return json.dumps(_thaw(value), sort_keys=True, separators=(",", ":"))


def _thaw(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    return value


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _exact(value: object, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"invalid {label} payload")
    extra = set(value) - keys
    missing = keys - set(value)
    if extra or missing:
        raise ValueError(f"invalid {label} payload fields")
    return value


def _node_to_data(node: WorkflowNode) -> dict[str, object]:
    if isinstance(node, ActionNode):
        return {
            "type": "action",
            "id": node.id,
            "action_type": node.action_type,
            "next_node": node.next_node,
            "inputs": node.inputs,
            "retry": {
                "max_attempts": node.retry.max_attempts,
                "delay_seconds": node.retry.delay_seconds,
                "backoff_multiplier": node.retry.backoff_multiplier,
            },
            "timeout_seconds": node.timeout_seconds,
        }
    if isinstance(node, ConditionNode):
        return {
            "type": "condition",
            "id": node.id,
            "condition": {
                "path": node.condition.path,
                "operator": node.condition.operator,
                "expected": node.condition.expected,
            },
            "when_true": node.when_true,
            "when_false": node.when_false,
        }
    if isinstance(node, LoopNode):
        return {
            "type": "loop",
            "id": node.id,
            "items_path": node.items_path,
            "item_name": node.item_name,
            "body_node": node.body_node,
            "body_exit_node": node.body_exit_node,
            "next_node": node.next_node,
            "max_iterations": node.max_iterations,
        }
    return {"type": "end", "id": node.id}


def _definition_to_data(value: WorkflowDefinition) -> dict[str, object]:
    return {
        "schema_version": value.schema_version,
        "workflow_id": value.workflow_id,
        "name": value.name,
        "version": value.version,
        "entry_node": value.entry_node,
        "nodes": {key: _node_to_data(node) for key, node in value.nodes.items()},
        "metadata": value.metadata,
    }


def _node_from_data(value: object, schema_version: int) -> WorkflowNode:
    if not isinstance(value, dict) or not isinstance(value.get("type"), str):
        raise ValueError("invalid node type")
    tag = value["type"]
    if tag == "action":
        data = _exact(
            value,
            {"type", "id", "action_type", "next_node", "inputs", "retry", "timeout_seconds"},
            "action node",
        )
        retry = _exact(
            data["retry"], {"max_attempts", "delay_seconds", "backoff_multiplier"}, "retry"
        )
        return ActionNode(
            id=data["id"],
            action_type=data["action_type"],
            next_node=data["next_node"],
            inputs=data["inputs"],
            retry=RetryPolicy(**retry),
            timeout_seconds=data["timeout_seconds"],
        )
    if tag == "condition":
        data = _exact(
            value, {"type", "id", "condition", "when_true", "when_false"}, "condition node"
        )
        condition = _exact(data["condition"], {"path", "operator", "expected"}, "condition")
        return ConditionNode(
            id=data["id"],
            condition=Condition(**condition),
            when_true=data["when_true"],
            when_false=data["when_false"],
        )
    if tag == "loop":
        required = {
            "type", "id", "items_path", "item_name", "body_node",
            "body_exit_node", "next_node", "max_iterations",
        }
        if schema_version == 1 and "body_exit_node" not in value:
            required.remove("body_exit_node")
        data = _exact(
            value,
            required,
            "loop node",
        )
        data = dict(data)
        data.pop("type")
        if schema_version == 1 and "body_exit_node" not in data:
            data["body_exit_node"] = data["body_node"]
        return LoopNode(**data)
    if tag == "end":
        data = _exact(value, {"type", "id"}, "end node")
        return EndNode(id=data["id"])
    raise ValueError(f"unknown node type: {tag!r}")


def _definition_from_json(
    raw: str, expected_workflow_id: str, expected_version: int
) -> WorkflowDefinition:
    try:
        data = _exact(
            json.loads(raw),
            {"schema_version", "workflow_id", "name", "version", "entry_node", "nodes", "metadata"},
            "workflow definition",
        )
        if not isinstance(data["nodes"], dict):
            raise ValueError("invalid nodes payload")
        definition = WorkflowDefinition(
            workflow_id=data["workflow_id"],
            name=data["name"],
            version=data["version"],
            entry_node=data["entry_node"],
            nodes={
                key: _node_from_data(node, data["schema_version"])
                for key, node in data["nodes"].items()
            },
            metadata=data["metadata"],
            schema_version=data["schema_version"],
        )
    except (json.JSONDecodeError, TypeError, KeyError) as error:
        raise ValueError("invalid workflow definition payload") from error
    if definition.workflow_id != expected_workflow_id or definition.version != expected_version:
        raise ValueError("workflow definition identity mismatch")
    try:
        _validate_definition(definition)
    except ValueError as error:
        raise ValueError("corrupted workflow definition") from error
    return definition


def _validate_definition(definition: WorkflowDefinition) -> None:
    validate_workflow(definition)
    for node in definition.nodes.values():
        if isinstance(node, ConditionNode):
            validate_path(node.condition.path)
        elif isinstance(node, LoopNode):
            validate_path(node.items_path)


def _revision(value: object, name: str = "expected_revision") -> int:
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if value < 0:
        raise ValueError(f"{name} must not be negative")
    return value


def _validate_transition(current: RunStatus, target: RunStatus) -> None:
    if target not in _ALLOWED_TRANSITIONS[current]:
        raise InvalidRunTransition(
            f"invalid run status transition: {current.value} -> {target.value}"
        )


_RUN_COLUMNS = "workflow_id,workflow_version,current_node,status,variables_json,updated_at,revision"


def _initial_variables(value: object) -> Mapping[str, JsonValue]:
    frozen = _mapping(value, "variables")
    if any(key.startswith("_engine") for key in frozen):
        raise ValueError("variables keys starting with '_engine' are reserved")
    return frozen


def _validate_reachable_current_node(
    definition: WorkflowDefinition, current_node: str
) -> None:
    if current_node not in definition.nodes:
        raise ValueError("current_node does not exist in workflow definition")
    if current_node not in reachable_node_ids(definition):
        raise ValueError("current_node must be reachable from the workflow entry node")


def _run_from_row(run_id: str, row: tuple[Any, ...]) -> WorkflowRun:
    try:
        return WorkflowRun(
            run_id,
            row[0],
            row[1],
            row[2],
            RunStatus(row[3]),
            json.loads(row[4]),
            row[6],
            datetime.fromisoformat(row[5]),
        )
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        raise ValueError("invalid workflow run payload") from error


class SQLiteWorkflowRepository:
    def __init__(self, path: str | Path, *, timeout: float = 10.0) -> None:
        self._path = Path(path)
        self._timeout = timeout
        self._initialize_schema()

    def _initialize_schema(self) -> None:
        with self._connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version == DATABASE_SCHEMA_VERSION:
                self._verify_schema(connection)
                return
            if version != 0:
                raise UnsupportedDatabaseSchema(f"unsupported database schema version: {version}")
            tables = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            if tables:
                raise UnsupportedDatabaseSchema("incompatible unversioned database")
            connection.executescript(
                "BEGIN IMMEDIATE;\n"
                + _SCHEMA
                + f"PRAGMA user_version={DATABASE_SCHEMA_VERSION};\nCOMMIT;"
            )

    @staticmethod
    def _verify_schema(connection: sqlite3.Connection) -> None:
        expected = {
            "workflow_definitions": [
                ("workflow_id", "TEXT", 1, 1),
                ("version", "INTEGER", 1, 2),
                ("definition_json", "TEXT", 1, 0),
            ],
            "workflow_runs": [
                ("run_id", "TEXT", 1, 1),
                ("workflow_id", "TEXT", 1, 0),
                ("workflow_version", "INTEGER", 1, 0),
                ("current_node", "TEXT", 1, 0),
                ("status", "TEXT", 1, 0),
                ("variables_json", "TEXT", 1, 0),
                ("updated_at", "TEXT", 1, 0),
                ("revision", "INTEGER", 1, 0),
            ],
            "workflow_events": [
                ("sequence", "INTEGER", 0, 1),
                ("run_id", "TEXT", 1, 0),
                ("event_type", "TEXT", 1, 0),
                ("payload_json", "TEXT", 1, 0),
                ("created_at", "TEXT", 1, 0),
            ],
        }
        for table, columns in expected.items():
            actual = [
                (row[1], row[2].upper(), row[3], row[5])
                for row in connection.execute(f"PRAGMA table_info({table})")
            ]
            if actual != columns:
                raise UnsupportedDatabaseSchema("unsupported database schema layout")
        run_fks = sorted(
            (row[0], row[1], row[2], row[3], row[4])
            for row in connection.execute("PRAGMA foreign_key_list(workflow_runs)")
        )
        if run_fks != [
            (0, 0, "workflow_definitions", "workflow_id", "workflow_id"),
            (0, 1, "workflow_definitions", "workflow_version", "version"),
        ]:
            raise UnsupportedDatabaseSchema("unsupported database schema foreign keys")
        event_fks = [
            (row[0], row[1], row[2], row[3], row[4])
            for row in connection.execute("PRAGMA foreign_key_list(workflow_events)")
        ]
        if event_fks != [(0, 0, "workflow_runs", "run_id", "run_id")]:
            raise UnsupportedDatabaseSchema("unsupported database schema foreign keys")
        sql_row = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='workflow_events'"
        ).fetchone()
        if sql_row is None or "AUTOINCREMENT" not in sql_row[0].upper():
            raise UnsupportedDatabaseSchema("unsupported database schema autoincrement")

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path, timeout=self._timeout)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=WAL")
        except Exception:
            connection.close()
            raise
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def save_definition(self, definition: WorkflowDefinition) -> None:
        if not isinstance(definition, WorkflowDefinition):
            raise TypeError("definition must be a WorkflowDefinition")
        _validate_definition(definition)
        try:
            with self._connection() as connection:
                connection.execute(
                    "INSERT INTO workflow_definitions VALUES (?,?,?)",
                    (
                        definition.workflow_id,
                        definition.version,
                        _json(_definition_to_data(definition)),
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError("workflow definition already exists") from error

    def get_definition(self, workflow_id: str, version: int) -> WorkflowDefinition:
        _text(workflow_id, "workflow_id")
        if type(version) is not int or version < 1:
            raise ValueError("version must be a positive integer")
        with self._connection() as connection:
            row = connection.execute(
                "SELECT workflow_id,version,definition_json FROM workflow_definitions "
                "WHERE workflow_id=? AND version=?",
                (workflow_id, version),
            ).fetchone()
        if row is None:
            raise KeyError((workflow_id, version))
        return _definition_from_json(row[2], row[0], row[1])

    def create_run(
        self,
        run_id: str,
        workflow_id: str,
        workflow_version: int,
        current_node: str,
        variables: Mapping[str, JsonValue],
    ) -> WorkflowRun:
        _text(run_id, "run_id")
        definition = self.get_definition(workflow_id, workflow_version)
        _text(current_node, "current_node")
        if current_node != definition.entry_node:
            raise ValueError(
                "current_node must be the definition entry node for a new workflow run"
            )
        frozen = _initial_variables(variables)
        try:
            with self._connection() as connection:
                connection.execute("BEGIN IMMEDIATE")
                now = _utc_now()
                connection.execute(
                    "INSERT INTO workflow_runs VALUES (?,?,?,?,?,?,?,?)",
                    (
                        run_id,
                        workflow_id,
                        workflow_version,
                        current_node,
                        RunStatus.QUEUED.value,
                        _json(frozen),
                        _iso(now),
                        0,
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError("workflow run already exists") from error
        return WorkflowRun(
            run_id, workflow_id, workflow_version, current_node, RunStatus.QUEUED, frozen, 0, now
        )

    def get_run(self, run_id: str) -> WorkflowRun:
        _text(run_id, "run_id")
        with self._connection() as connection:
            row = connection.execute(
                f"SELECT {_RUN_COLUMNS} FROM workflow_runs WHERE run_id=?",
                (run_id,),
            ).fetchone()
        if row is None:
            raise KeyError(run_id)
        return _run_from_row(run_id, row)

    def checkpoint(
        self,
        run_id: str,
        expected_revision: int,
        current_node: str,
        status: RunStatus,
        variables: Mapping[str, JsonValue],
    ) -> WorkflowRun:
        expected = _revision(expected_revision)
        _text(current_node, "current_node")
        if not isinstance(status, RunStatus):
            raise TypeError("status must be a RunStatus")
        additions = _mapping(variables, "variables")
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                f"SELECT {_RUN_COLUMNS} FROM workflow_runs WHERE run_id=?",
                (run_id,),
            ).fetchone()
            if row is None:
                raise KeyError(run_id)
            old_run = _run_from_row(run_id, row)
            if old_run.revision != expected:
                raise ConcurrentRunUpdate("concurrent run update")
            _validate_transition(old_run.status, status)
            definition_row = connection.execute(
                "SELECT definition_json FROM workflow_definitions "
                "WHERE workflow_id=? AND version=?",
                (row[0], row[1]),
            ).fetchone()
            if definition_row is None:
                raise KeyError((row[0], row[1]))
            definition = _definition_from_json(definition_row[0], row[0], row[1])
            _validate_reachable_current_node(definition, current_node)
            try:
                merged = dict(_mapping(json.loads(row[4]), "variables"))
            except (ValueError, TypeError, json.JSONDecodeError) as error:
                raise ValueError("invalid workflow run payload") from error
            merged.update(additions)
            now = _utc_now()
            connection.execute(
                "UPDATE workflow_runs SET current_node=?,status=?,variables_json=?,updated_at=?,"
                "revision=revision+1 "
                "WHERE run_id=?",
                (current_node, status.value, _json(merged), _iso(now), run_id),
            )
        return WorkflowRun(run_id, row[0], row[1], current_node, status, merged, expected + 1, now)

    def update_run_status(
        self, run_id: str, expected_revision: int, status: RunStatus
    ) -> WorkflowRun:
        _text(run_id, "run_id")
        expected = _revision(expected_revision)
        if not isinstance(status, RunStatus):
            raise TypeError("status must be a RunStatus")
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                f"SELECT {_RUN_COLUMNS} FROM workflow_runs WHERE run_id=?",
                (run_id,),
            ).fetchone()
            if row is None:
                raise KeyError(run_id)
            old_run = _run_from_row(run_id, row)
            if old_run.revision != expected:
                raise ConcurrentRunUpdate("concurrent run update")
            _validate_transition(old_run.status, status)
            now = _utc_now()
            connection.execute(
                "UPDATE workflow_runs SET status=?,updated_at=?,revision=revision+1 WHERE run_id=?",
                (status.value, _iso(now), run_id),
            )
            updated_row = connection.execute(
                f"SELECT {_RUN_COLUMNS} FROM workflow_runs WHERE run_id=?",
                (run_id,),
            ).fetchone()
            assert updated_row is not None
            updated = _run_from_row(run_id, updated_row)
        return updated

    def append_event(
        self, run_id: str, event_type: str, payload: Mapping[str, JsonValue]
    ) -> WorkflowEvent:
        _text(run_id, "run_id")
        _text(event_type, "event_type")
        frozen = _mapping(payload, "payload")
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if (
                connection.execute(
                    "SELECT 1 FROM workflow_runs WHERE run_id=?", (run_id,)
                ).fetchone()
                is None
            ):
                raise KeyError(run_id)
            now = _utc_now()
            cursor = connection.execute(
                "INSERT INTO workflow_events(run_id,event_type,payload_json,created_at) "
                "VALUES (?,?,?,?)",
                (run_id, event_type, _json(frozen), _iso(now)),
            )
            sequence = cursor.lastrowid
        assert sequence is not None
        return WorkflowEvent(sequence, run_id, event_type, frozen, now)

    def transition_with_event(
        self,
        run_id: str,
        expected_revision: int,
        current_node: str,
        status: RunStatus,
        variables: Mapping[str, JsonValue],
        event_type: str,
        payload: Mapping[str, JsonValue],
    ) -> tuple[WorkflowRun, WorkflowEvent]:
        _text(run_id, "run_id")
        expected = _revision(expected_revision)
        _text(current_node, "current_node")
        if not isinstance(status, RunStatus):
            raise TypeError("status must be a RunStatus")
        additions = _mapping(variables, "variables")
        _text(event_type, "event_type")
        frozen_payload = _mapping(payload, "payload")
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                f"SELECT {_RUN_COLUMNS} FROM workflow_runs WHERE run_id=?",
                (run_id,),
            ).fetchone()
            if row is None:
                raise KeyError(run_id)
            old_run = _run_from_row(run_id, row)
            if old_run.revision != expected:
                raise ConcurrentRunUpdate("concurrent run update")
            _validate_transition(old_run.status, status)
            definition_row = connection.execute(
                "SELECT definition_json FROM workflow_definitions "
                "WHERE workflow_id=? AND version=?",
                (row[0], row[1]),
            ).fetchone()
            if definition_row is None:
                raise KeyError((row[0], row[1]))
            definition = _definition_from_json(definition_row[0], row[0], row[1])
            _validate_reachable_current_node(definition, current_node)
            merged = dict(old_run.variables)
            merged.update(additions)
            now = _utc_now()
            connection.execute(
                "UPDATE workflow_runs SET current_node=?,status=?,variables_json=?,updated_at=?,"
                "revision=revision+1 "
                "WHERE run_id=?",
                (current_node, status.value, _json(merged), _iso(now), run_id),
            )
            cursor = connection.execute(
                "INSERT INTO workflow_events(run_id,event_type,payload_json,created_at) "
                "VALUES (?,?,?,?)",
                (run_id, event_type, _json(frozen_payload), _iso(now)),
            )
            sequence = cursor.lastrowid
        assert sequence is not None
        return (
            WorkflowRun(run_id, row[0], row[1], current_node, status, merged, expected + 1, now),
            WorkflowEvent(sequence, run_id, event_type, frozen_payload, now),
        )

    def list_events(self, run_id: str) -> tuple[WorkflowEvent, ...]:
        self.get_run(run_id)
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT sequence,event_type,payload_json,created_at FROM workflow_events "
                "WHERE run_id=? ORDER BY sequence",
                (run_id,),
            ).fetchall()
        try:
            return tuple(
                WorkflowEvent(
                    row[0], run_id, row[1], json.loads(row[2]), datetime.fromisoformat(row[3])
                )
                for row in rows
            )
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            raise ValueError("invalid workflow event payload") from error
