from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Literal

type JsonValue = None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    WAITING = "waiting"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int = 1
    delay_seconds: float = 0.0
    backoff_multiplier: float = 1.0

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if self.delay_seconds < 0:
            raise ValueError("delay_seconds must not be negative")
        if self.backoff_multiplier < 1:
            raise ValueError("backoff_multiplier must be at least 1")


@dataclass(frozen=True, slots=True)
class Condition:
    path: str
    operator: Literal["equals", "not_equals", "exists", "not_exists"]
    expected: JsonValue = None


@dataclass(frozen=True, slots=True)
class ActionNode:
    id: str
    action_type: str
    next_node: str
    inputs: Mapping[str, JsonValue] = field(default_factory=dict)
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    timeout_seconds: float = 30.0

    def __post_init__(self) -> None:
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        object.__setattr__(self, "inputs", MappingProxyType(dict(self.inputs)))


@dataclass(frozen=True, slots=True)
class ConditionNode:
    id: str
    condition: Condition
    when_true: str
    when_false: str


@dataclass(frozen=True, slots=True)
class LoopNode:
    id: str
    items_path: str
    item_name: str
    body_node: str
    next_node: str
    max_iterations: int = 1000

    def __post_init__(self) -> None:
        if self.max_iterations < 1:
            raise ValueError("max_iterations must be at least 1")


@dataclass(frozen=True, slots=True)
class EndNode:
    id: str


type WorkflowNode = ActionNode | ConditionNode | LoopNode | EndNode


@dataclass(frozen=True, slots=True)
class WorkflowDefinition:
    workflow_id: str
    name: str
    version: int
    entry_node: str
    nodes: Mapping[str, WorkflowNode]
    metadata: Mapping[str, JsonValue] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.version < 1:
            raise ValueError("version must be at least 1")
        object.__setattr__(self, "nodes", MappingProxyType(dict(self.nodes)))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))
