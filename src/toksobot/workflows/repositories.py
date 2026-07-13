from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from toksobot.workflows.models import (
    FrozenJsonValue,
    JsonValue,
    RunStatus,
    WorkflowDefinition,
    freeze_json,
)


def _text(value: object, name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string")
    if not value.strip():
        raise ValueError(f"{name} must not be empty")
    return value


def _mapping(value: object, name: str) -> Mapping[str, FrozenJsonValue]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{name} must be a mapping")
    frozen = freeze_json(value)
    assert isinstance(frozen, Mapping)
    return frozen


def _utc_datetime(value: object, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise TypeError(f"{name} must be timezone-aware")
    if value.utcoffset() != timedelta(0):
        raise ValueError(f"{name} must use UTC")
    return value


@dataclass(frozen=True, slots=True)
class WorkflowRun:
    run_id: str
    workflow_id: str
    workflow_version: int
    current_node: str
    status: RunStatus
    variables: Mapping[str, JsonValue]
    revision: int
    updated_at: datetime

    def __post_init__(self) -> None:
        _text(self.run_id, "run_id")
        _text(self.workflow_id, "workflow_id")
        if type(self.workflow_version) is not int:
            raise TypeError("workflow_version must be an integer")
        if self.workflow_version < 1:
            raise ValueError("workflow_version must be at least 1")
        _text(self.current_node, "current_node")
        if not isinstance(self.status, RunStatus):
            raise TypeError("status must be a RunStatus")
        object.__setattr__(self, "variables", _mapping(self.variables, "variables"))
        if type(self.revision) is not int:
            raise TypeError("revision must be an integer")
        if self.revision < 0:
            raise ValueError("revision must not be negative")
        _utc_datetime(self.updated_at, "updated_at")


@dataclass(frozen=True, slots=True)
class WorkflowEvent:
    sequence: int
    run_id: str
    event_type: str
    payload: Mapping[str, JsonValue]
    created_at: datetime

    def __post_init__(self) -> None:
        if type(self.sequence) is not int:
            raise TypeError("sequence must be an integer")
        if self.sequence < 1:
            raise ValueError("sequence must be at least 1")
        _text(self.run_id, "run_id")
        _text(self.event_type, "event_type")
        object.__setattr__(self, "payload", _mapping(self.payload, "payload"))
        _utc_datetime(self.created_at, "created_at")


class WorkflowRepository(Protocol):
    def save_definition(self, definition: WorkflowDefinition) -> None: ...
    def get_definition(self, workflow_id: str, version: int) -> WorkflowDefinition: ...
    def create_run(
        self,
        run_id: str,
        workflow_id: str,
        workflow_version: int,
        current_node: str,
        variables: Mapping[str, JsonValue],
    ) -> WorkflowRun: ...
    def get_run(self, run_id: str) -> WorkflowRun: ...
    def checkpoint(
        self,
        run_id: str,
        expected_revision: int,
        current_node: str,
        status: RunStatus,
        variables: Mapping[str, JsonValue],
    ) -> WorkflowRun: ...
    def update_run_status(
        self, run_id: str, expected_revision: int, status: RunStatus
    ) -> WorkflowRun: ...
    def append_event(
        self, run_id: str, event_type: str, payload: Mapping[str, JsonValue]
    ) -> WorkflowEvent: ...
    def list_events(self, run_id: str) -> tuple[WorkflowEvent, ...]: ...
    def transition_with_event(
        self,
        run_id: str,
        expected_revision: int,
        current_node: str,
        status: RunStatus,
        variables: Mapping[str, JsonValue],
        event_type: str,
        payload: Mapping[str, JsonValue],
    ) -> tuple[WorkflowRun, WorkflowEvent]: ...
