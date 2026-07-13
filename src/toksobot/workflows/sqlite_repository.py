import json
import sqlite3
from collections.abc import Mapping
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
from toksobot.workflows.repositories import WorkflowEvent, WorkflowRun, _mapping, _text
from toksobot.workflows.validation import validate_workflow
from toksobot.workflows.values import validate_path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS workflow_definitions (
 workflow_id TEXT NOT NULL, version INTEGER NOT NULL, definition_json TEXT NOT NULL,
 PRIMARY KEY (workflow_id, version));
CREATE TABLE IF NOT EXISTS workflow_runs (
 run_id TEXT PRIMARY KEY, workflow_id TEXT NOT NULL, workflow_version INTEGER NOT NULL,
 current_node TEXT NOT NULL, status TEXT NOT NULL, variables_json TEXT NOT NULL,
 updated_at TEXT NOT NULL,
 FOREIGN KEY (workflow_id, workflow_version) REFERENCES workflow_definitions(workflow_id, version));
CREATE TABLE IF NOT EXISTS workflow_events (
 sequence INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL, event_type TEXT NOT NULL,
 payload_json TEXT NOT NULL, created_at TEXT NOT NULL,
 FOREIGN KEY (run_id) REFERENCES workflow_runs(run_id));
"""


def _json(value: object) -> str:
    return json.dumps(_thaw(value), sort_keys=True, separators=(",", ":"))


def _thaw(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw(item) for item in value]
    return value


def _now() -> datetime:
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


def _node_from_data(value: object) -> WorkflowNode:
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
        data = _exact(
            value,
            {"type", "id", "items_path", "item_name", "body_node", "next_node", "max_iterations"},
            "loop node",
        )
        data = dict(data)
        data.pop("type")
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
            nodes={key: _node_from_data(node) for key, node in data["nodes"].items()},
            metadata=data["metadata"],
            schema_version=data["schema_version"],
        )
    except (json.JSONDecodeError, TypeError, KeyError) as error:
        raise ValueError("invalid workflow definition payload") from error
    if (
        definition.workflow_id != expected_workflow_id
        or definition.version != expected_version
    ):
        raise ValueError("workflow definition identity mismatch")
    return definition


class SQLiteWorkflowRepository:
    def __init__(self, path: str | Path, *, timeout: float = 10.0) -> None:
        self._path = Path(path)
        self._timeout = timeout
        with self._connect() as connection:
            connection.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path, timeout=self._timeout)
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA journal_mode=WAL")
        return connection

    def save_definition(self, definition: WorkflowDefinition) -> None:
        if not isinstance(definition, WorkflowDefinition):
            raise TypeError("definition must be a WorkflowDefinition")
        validate_workflow(definition)
        for node in definition.nodes.values():
            if isinstance(node, ConditionNode):
                validate_path(node.condition.path)
            elif isinstance(node, LoopNode):
                validate_path(node.items_path)
        try:
            with self._connect() as connection:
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
        with self._connect() as connection:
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
        if current_node not in definition.nodes:
            raise ValueError("current_node does not exist in workflow definition")
        frozen = _mapping(variables, "variables")
        now = _now()
        try:
            with self._connect() as connection:
                connection.execute(
                    "INSERT INTO workflow_runs VALUES (?,?,?,?,?,?,?)",
                    (
                        run_id,
                        workflow_id,
                        workflow_version,
                        current_node,
                        RunStatus.QUEUED.value,
                        _json(frozen),
                        _iso(now),
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError("workflow run already exists") from error
        return WorkflowRun(
            run_id, workflow_id, workflow_version, current_node, RunStatus.QUEUED, frozen, now
        )

    def get_run(self, run_id: str) -> WorkflowRun:
        _text(run_id, "run_id")
        with self._connect() as connection:
            row = connection.execute(
                "SELECT workflow_id,workflow_version,current_node,status,variables_json,updated_at "
                "FROM workflow_runs WHERE run_id=?",
                (run_id,),
            ).fetchone()
        if row is None:
            raise KeyError(run_id)
        try:
            return WorkflowRun(
                run_id,
                row[0],
                row[1],
                row[2],
                RunStatus(row[3]),
                json.loads(row[4]),
                datetime.fromisoformat(row[5]),
            )
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            raise ValueError("invalid workflow run payload") from error

    def checkpoint(
        self, run_id: str, current_node: str, status: RunStatus, variables: Mapping[str, JsonValue]
    ) -> WorkflowRun:
        _text(current_node, "current_node")
        if not isinstance(status, RunStatus):
            raise TypeError("status must be a RunStatus")
        additions = _mapping(variables, "variables")
        now = _now()
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT workflow_id,workflow_version,variables_json FROM workflow_runs "
                "WHERE run_id=?",
                (run_id,),
            ).fetchone()
            if row is None:
                raise KeyError(run_id)
            definition_row = connection.execute(
                "SELECT definition_json FROM workflow_definitions "
                "WHERE workflow_id=? AND version=?",
                (row[0], row[1]),
            ).fetchone()
            if definition_row is None:
                raise KeyError((row[0], row[1]))
            definition = _definition_from_json(definition_row[0], row[0], row[1])
            if current_node not in definition.nodes:
                raise ValueError("current_node does not exist in workflow definition")
            try:
                merged = dict(_mapping(json.loads(row[2]), "variables"))
            except (ValueError, TypeError, json.JSONDecodeError) as error:
                raise ValueError("invalid workflow run payload") from error
            merged.update(additions)
            connection.execute(
                "UPDATE workflow_runs SET current_node=?,status=?,variables_json=?,updated_at=? "
                "WHERE run_id=?",
                (current_node, status.value, _json(merged), _iso(now), run_id),
            )
        return WorkflowRun(run_id, row[0], row[1], current_node, status, merged, now)

    def update_run_status(self, run_id: str, status: RunStatus) -> WorkflowRun:
        run = self.get_run(run_id)
        if not isinstance(status, RunStatus):
            raise TypeError("status must be a RunStatus")
        now = _now()
        with self._connect() as connection:
            connection.execute(
                "UPDATE workflow_runs SET status=?,updated_at=? WHERE run_id=?",
                (status.value, _iso(now), run_id),
            )
        return WorkflowRun(
            run.run_id,
            run.workflow_id,
            run.workflow_version,
            run.current_node,
            status,
            run.variables,
            now,
        )

    def append_event(
        self, run_id: str, event_type: str, payload: Mapping[str, JsonValue]
    ) -> WorkflowEvent:
        self.get_run(run_id)
        _text(event_type, "event_type")
        frozen = _mapping(payload, "payload")
        now = _now()
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO workflow_events(run_id,event_type,payload_json,created_at) "
                "VALUES (?,?,?,?)",
                (run_id, event_type, _json(frozen), _iso(now)),
            )
            sequence = cursor.lastrowid
        assert sequence is not None
        return WorkflowEvent(sequence, run_id, event_type, frozen, now)

    def list_events(self, run_id: str) -> tuple[WorkflowEvent, ...]:
        self.get_run(run_id)
        with self._connect() as connection:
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
