from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from inspect import Parameter, getattr_static, iscoroutinefunction, isfunction, signature
from types import MappingProxyType
from typing import Protocol

from toksobot.workflows.models import FrozenJsonValue, freeze_json
from toksobot.workflows.values import json_equal

_ENGINE_KEY_PREFIX = "_engine"
_MISSING = object()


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


@_unhashable
@dataclass(frozen=True, slots=True, eq=False)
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

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, ActionContext)
            and self.run_id == other.run_id
            and self.workflow_id == other.workflow_id
            and self.workflow_version == other.workflow_version
            and json_equal(self.variables, other.variables)
        )


@_unhashable
@dataclass(frozen=True, slots=True, eq=False)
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

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, ActionResult)
            and json_equal(self.outputs, other.outputs)
            and self.evidence == other.evidence
        )


class ActionHandler(Protocol):
    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult: ...


@dataclass(frozen=True, slots=True)
class _RegisteredAction:
    _execute: Callable[
        [ActionContext, Mapping[str, FrozenJsonValue]], Awaitable[ActionResult]
    ]

    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        return await self._execute(context, inputs)


class ActionRegistry:
    def __init__(self) -> None:
        self._actions: dict[str, ActionHandler] = {}

    def register(self, action_type: str, handler: ActionHandler) -> None:
        _require_nonempty_string(action_type, "action_type")
        if action_type in self._actions:
            raise ValueError(f"action {action_type!r} is already registered")
        if isinstance(handler, type):
            raise TypeError("handler must provide a bound async execute method")
        raw = getattr_static(handler, "execute", _MISSING)
        if raw is _MISSING or (not callable(raw) and not hasattr(raw, "__get__")):
            raise TypeError("handler.execute must be callable")
        class_raw = getattr_static(type(handler), "execute", _MISSING)
        if raw is not class_raw:
            raise TypeError("handler must provide a bound async execute method")
        if not isfunction(raw):
            raise TypeError("handler.execute must be a plain instance method")
        execute = raw.__get__(handler, type(handler))
        if not iscoroutinefunction(execute):
            raise TypeError("handler.execute must be an async function")
        execute_signature = signature(execute)
        parameters = tuple(execute_signature.parameters.values())
        valid_kinds = {Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD}
        if (
            len(parameters) != 2
            or tuple(parameter.name for parameter in parameters) != ("context", "inputs")
            or any(parameter.kind not in valid_kinds for parameter in parameters)
        ):
            raise TypeError("handler.execute must accept exactly context and inputs")
        try:
            execute_signature.bind(object(), object())
        except TypeError as error:
            raise TypeError("handler.execute must accept exactly context and inputs") from error
        self._actions[action_type] = _RegisteredAction(execute)

    def resolve(self, action_type: str) -> ActionHandler:
        _require_nonempty_string(action_type, "action_type")
        try:
            return self._actions[action_type]
        except KeyError as error:
            raise KeyError(f"unknown action {action_type!r}") from error
