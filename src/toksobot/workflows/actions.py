from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from inspect import iscoroutinefunction
from types import MappingProxyType
from typing import Protocol

from toksobot.workflows.models import FrozenJsonValue, freeze_json

_ENGINE_KEY_PREFIX = "_engine"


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


def _freeze_mapping(
    value: object, field_name: str, *, reject_engine_keys: bool = False
) -> Mapping[str, FrozenJsonValue]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")
    frozen: dict[str, FrozenJsonValue] = {}
    for key, item in value.items():
        _require_nonempty_string(key, f"{field_name} key")
        if reject_engine_keys and key.startswith(_ENGINE_KEY_PREFIX):
            raise ValueError(f"{field_name} keys starting with {_ENGINE_KEY_PREFIX!r} are reserved")
        frozen[key] = freeze_json(item)
    return MappingProxyType(frozen)


@dataclass(frozen=True, slots=True)
class ActionContext:
    run_id: str
    workflow_id: str
    workflow_version: int
    variables: Mapping[str, FrozenJsonValue]

    def __post_init__(self) -> None:
        _require_nonempty_string(self.run_id, "run_id")
        _require_nonempty_string(self.workflow_id, "workflow_id")
        object.__setattr__(
            self,
            "workflow_version",
            _require_positive_int(self.workflow_version, "workflow_version"),
        )
        object.__setattr__(self, "variables", _freeze_mapping(self.variables, "variables"))


@dataclass(frozen=True, slots=True)
class ActionResult:
    outputs: Mapping[str, FrozenJsonValue] = field(default_factory=dict)
    evidence: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "outputs",
            _freeze_mapping(self.outputs, "outputs", reject_engine_keys=True),
        )
        if isinstance(self.evidence, (str, bytes)) or not isinstance(self.evidence, Sequence):
            raise TypeError("evidence must be a sequence of strings")
        evidence: list[str] = []
        for entry in self.evidence:
            if not isinstance(entry, str):
                raise TypeError("evidence entries must be strings")
            if not entry.strip():
                raise ValueError("evidence entries must not be empty")
            evidence.append(entry)
        object.__setattr__(self, "evidence", tuple(evidence))


class ActionHandler(Protocol):
    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult: ...


class ActionRegistry:
    def __init__(self) -> None:
        self._actions: dict[str, ActionHandler] = {}

    def register(self, action_type: str, handler: ActionHandler) -> None:
        _require_nonempty_string(action_type, "action_type")
        execute = getattr(handler, "execute", None)
        if not callable(execute):
            raise TypeError("handler.execute must be callable")
        if not iscoroutinefunction(execute):
            raise TypeError("handler.execute must be an async function")
        if action_type in self._actions:
            raise ValueError(f"action {action_type!r} is already registered")
        self._actions[action_type] = handler

    def resolve(self, action_type: str) -> ActionHandler:
        _require_nonempty_string(action_type, "action_type")
        try:
            return self._actions[action_type]
        except KeyError as error:
            raise KeyError(f"unknown action {action_type!r}") from error
