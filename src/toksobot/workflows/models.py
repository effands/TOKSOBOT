import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from numbers import Real
from types import MappingProxyType
from typing import Literal

type JsonScalar = None | bool | int | float | str
type JsonValue = JsonScalar | list[JsonValue] | tuple[JsonValue, ...] | Mapping[str, JsonValue]
type FrozenJsonValue = JsonScalar | tuple[FrozenJsonValue, ...] | Mapping[str, FrozenJsonValue]

_CONDITION_OPERATORS = frozenset({"equals", "not_equals", "exists", "not_exists"})
_ENGINE_KEY_PREFIX = "_engine"


def _unhashable[T](cls: type[T]) -> type[T]:
    type.__setattr__(cls, "__hash__", None)
    return cls


def _require_nonempty_string(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")
    if not value.strip():
        raise ValueError(f"{field_name} must not be empty")
    return value


def _require_positive_int(value: object, field_name: str) -> int:
    if type(value) is not int:
        raise TypeError(f"{field_name} must be an integer")
    if value < 1:
        raise ValueError(f"{field_name} must be at least 1")
    return value


def _require_finite_real(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{field_name} must be a real number")
    normalized = float(value)
    if not math.isfinite(normalized):
        raise ValueError(f"{field_name} must be finite")
    return normalized


def freeze_json(value: object) -> FrozenJsonValue:
    """Return a recursively copied, immutable JSON-compatible value."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if type(value) is int:
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("JSON numbers must be finite")
        return value
    if isinstance(value, (list, tuple)):
        return tuple(freeze_json(item) for item in value)
    if isinstance(value, Mapping):
        frozen: dict[str, FrozenJsonValue] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("JSON object keys must be strings")
            frozen[key] = freeze_json(item)
        return MappingProxyType(frozen)
    raise TypeError(f"unsupported JSON value type: {type(value).__name__}")


def _freeze_user_mapping(
    value: object, field_name: str
) -> Mapping[str, FrozenJsonValue]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")
    frozen: dict[str, FrozenJsonValue] = {}
    for key, item in value.items():
        _require_nonempty_string(key, f"{field_name} key")
        if key.startswith(_ENGINE_KEY_PREFIX):
            raise ValueError(f"{field_name} keys starting with {_ENGINE_KEY_PREFIX!r} are reserved")
        frozen[key] = freeze_json(item)
    return MappingProxyType(frozen)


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
        object.__setattr__(
            self,
            "max_attempts",
            _require_positive_int(self.max_attempts, "max_attempts"),
        )
        delay = _require_finite_real(self.delay_seconds, "delay_seconds")
        backoff = _require_finite_real(self.backoff_multiplier, "backoff_multiplier")
        if delay < 0:
            raise ValueError("delay_seconds must not be negative")
        if backoff < 1:
            raise ValueError("backoff_multiplier must be at least 1")
        object.__setattr__(self, "delay_seconds", delay)
        object.__setattr__(self, "backoff_multiplier", backoff)


@dataclass(frozen=True, slots=True)
class Condition:
    path: str
    operator: Literal["equals", "not_equals", "exists", "not_exists"]
    expected: JsonValue = None

    def __post_init__(self) -> None:
        _require_nonempty_string(self.path, "path")
        if self.operator not in _CONDITION_OPERATORS:
            raise ValueError(f"unsupported condition operator: {self.operator!r}")
        object.__setattr__(self, "expected", freeze_json(self.expected))


@_unhashable
@dataclass(frozen=True, slots=True)
class ActionNode:
    id: str
    action_type: str
    next_node: str
    inputs: Mapping[str, JsonValue] = field(default_factory=dict)
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    timeout_seconds: float = 30.0
    def __post_init__(self) -> None:
        _require_nonempty_string(self.id, "id")
        _require_nonempty_string(self.action_type, "action_type")
        _require_nonempty_string(self.next_node, "next_node")
        if not isinstance(self.retry, RetryPolicy):
            raise TypeError("retry must be a RetryPolicy")
        timeout = _require_finite_real(self.timeout_seconds, "timeout_seconds")
        if timeout <= 0:
            raise ValueError("timeout_seconds must be positive")
        object.__setattr__(self, "timeout_seconds", timeout)
        object.__setattr__(self, "inputs", _freeze_user_mapping(self.inputs, "inputs"))

@dataclass(frozen=True, slots=True)
class ConditionNode:
    id: str
    condition: Condition
    when_true: str
    when_false: str

    def __post_init__(self) -> None:
        _require_nonempty_string(self.id, "id")
        if not isinstance(self.condition, Condition):
            raise TypeError("condition must be a Condition")
        _require_nonempty_string(self.when_true, "when_true")
        _require_nonempty_string(self.when_false, "when_false")


@dataclass(frozen=True, slots=True)
class LoopNode:
    id: str
    items_path: str
    item_name: str
    body_node: str
    body_exit_node: str
    next_node: str
    max_iterations: int = 1000

    def __post_init__(self) -> None:
        _require_nonempty_string(self.id, "id")
        _require_nonempty_string(self.items_path, "items_path")
        _require_nonempty_string(self.item_name, "item_name")
        if self.item_name.startswith(_ENGINE_KEY_PREFIX):
            raise ValueError("item_name starting with '_engine' is reserved")
        _require_nonempty_string(self.body_node, "body_node")
        _require_nonempty_string(self.body_exit_node, "body_exit_node")
        _require_nonempty_string(self.next_node, "next_node")
        object.__setattr__(
            self,
            "max_iterations",
            _require_positive_int(self.max_iterations, "max_iterations"),
        )


@dataclass(frozen=True, slots=True)
class EndNode:
    id: str

    def __post_init__(self) -> None:
        _require_nonempty_string(self.id, "id")


type WorkflowNode = ActionNode | ConditionNode | LoopNode | EndNode


@_unhashable
@dataclass(frozen=True, slots=True)
class WorkflowDefinition:
    workflow_id: str
    name: str
    version: int
    entry_node: str
    nodes: Mapping[str, WorkflowNode]
    metadata: Mapping[str, JsonValue] = field(default_factory=dict)
    schema_version: int = 2
    def __post_init__(self) -> None:
        _require_nonempty_string(self.workflow_id, "workflow_id")
        _require_nonempty_string(self.name, "name")
        _require_nonempty_string(self.entry_node, "entry_node")
        object.__setattr__(self, "version", _require_positive_int(self.version, "version"))
        schema_version = _require_positive_int(self.schema_version, "schema_version")
        if schema_version not in {1, 2}:
            raise ValueError("schema_version must be 1 or 2")
        object.__setattr__(self, "schema_version", schema_version)
        if not isinstance(self.nodes, Mapping):
            raise TypeError("nodes must be a mapping")
        nodes: dict[str, WorkflowNode] = {}
        for key, node in self.nodes.items():
            if not isinstance(node, (ActionNode, ConditionNode, LoopNode, EndNode)):
                raise TypeError("nodes values must be workflow nodes")
            nodes[_require_nonempty_string(key, "nodes key")] = node
        object.__setattr__(self, "nodes", MappingProxyType(nodes))
        object.__setattr__(self, "metadata", _freeze_user_mapping(self.metadata, "metadata"))
