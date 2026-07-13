from collections.abc import Hashable, Mapping
from dataclasses import FrozenInstanceError
from functools import partial
from inspect import iscoroutinefunction
from types import MappingProxyType
from unittest.mock import AsyncMock

import pytest

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import FrozenJsonValue

_EMPTY_INPUTS: Mapping[str, FrozenJsonValue] = MappingProxyType({})


class EchoAction:
    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        return ActionResult(outputs={"echo": inputs["value"], "run": context.run_id})


@pytest.mark.asyncio
async def test_registry_resolves_and_executes_typed_action() -> None:
    registry = ActionRegistry()
    registry.register("test.echo", EchoAction())

    action = registry.resolve("test.echo")
    assert iscoroutinefunction(action.execute)
    result = await action.execute(ActionContext("run-1", "wf-1", 1, {}), {"value": "hello"})

    assert result.outputs == {"echo": "hello", "run": "run-1"}


def test_registry_rejects_duplicate_and_unknown_actions_with_stable_messages() -> None:
    registry = ActionRegistry()
    registry.register("test.echo", EchoAction())

    with pytest.raises(ValueError, match=r"^action 'test\.echo' is already registered$"):
        registry.register("test.echo", EchoAction())
    with pytest.raises(KeyError) as error:
        registry.resolve("missing")
    assert error.value.args == ("unknown action 'missing'",)


class ExplodingDuplicateHandler:
    accesses = 0

    @property
    def execute(self) -> object:
        type(self).accesses += 1
        raise AssertionError("duplicate registration inspected the handler")


def test_duplicate_is_rejected_before_handler_descriptor_access() -> None:
    registry = ActionRegistry()
    registry.register("test.echo", EchoAction())
    handler = ExplodingDuplicateHandler()
    ExplodingDuplicateHandler.accesses = 0

    with pytest.raises(ValueError, match=r"^action 'test\.echo' is already registered$"):
        registry.register("test.echo", handler)  # type: ignore[arg-type]

    assert ExplodingDuplicateHandler.accesses == 0


@pytest.mark.parametrize("action_type", ["", " ", "\t"])
def test_registry_rejects_blank_action_types(action_type: str) -> None:
    registry = ActionRegistry()
    with pytest.raises(ValueError, match="action_type must not be empty"):
        registry.register(action_type, EchoAction())
    with pytest.raises(ValueError, match="action_type must not be empty"):
        registry.resolve(action_type)


@pytest.mark.parametrize("action_type", [None, 1])
def test_registry_rejects_non_string_action_types(action_type: object) -> None:
    with pytest.raises(TypeError, match="action_type must be a string"):
        ActionRegistry().register(action_type, EchoAction())  # type: ignore[arg-type]


@pytest.mark.parametrize("handler", [object(), None])
def test_registry_rejects_handlers_without_callable_execute(handler: object) -> None:
    with pytest.raises(TypeError, match="handler.execute must be callable"):
        ActionRegistry().register("test.invalid", handler)  # type: ignore[arg-type]


class NonCallableExecute:
    execute = "not callable"


def test_registry_rejects_non_callable_execute_attribute() -> None:
    with pytest.raises(TypeError, match="handler.execute must be a plain instance method"):
        ActionRegistry().register("test.invalid", NonCallableExecute())  # type: ignore[arg-type]


class SynchronousAction:
    def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        return ActionResult()


def test_registry_rejects_synchronous_execute_with_stable_message() -> None:
    with pytest.raises(TypeError, match=r"^handler\.execute must be an async function$"):
        ActionRegistry().register("test.sync", SynchronousAction())  # type: ignore[arg-type]


class StaticAction:
    @staticmethod
    async def execute(
        context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        return ActionResult()


class CallableExecute:
    async def __call__(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        return ActionResult()


class CallableObjectAction:
    def __init__(self) -> None:
        self.execute = CallableExecute()


class PartialAction:
    def __init__(self) -> None:
        self.execute = partial(EchoAction().execute)


class MockAction:
    def __init__(self) -> None:
        self.execute = AsyncMock()


class CountingPropertyAction:
    accesses = 0

    @property
    def execute(self) -> object:
        type(self).accesses += 1
        return EchoAction().execute


class CountingDescriptor:
    def __init__(self) -> None:
        self.accesses = 0

    def __get__(self, instance: object, owner: type[object]) -> object:
        self.accesses += 1
        return EchoAction().execute


class DescriptorAction:
    execute = CountingDescriptor()


class HostileDescriptor:
    def __init__(self) -> None:
        self.probes = 0

    def __getattribute__(self, name: str) -> object:
        if name == "__get__":
            probes = object.__getattribute__(self, "probes")
            object.__setattr__(self, "probes", probes + 1)
        return object.__getattribute__(self, name)

    def __get__(self, instance: object, owner: type[object]) -> object:
        return EchoAction().execute


class HostileDescriptorAction:
    execute = HostileDescriptor()


@pytest.mark.parametrize(
    "handler", [CountingPropertyAction(), DescriptorAction(), StaticAction()]
)
def test_registry_rejects_descriptors_without_invoking_them(handler: object) -> None:
    CountingPropertyAction.accesses = 0
    descriptor = DescriptorAction.__dict__["execute"]
    descriptor.accesses = 0

    with pytest.raises(TypeError, match="handler.execute must be a plain instance method"):
        ActionRegistry().register("test.descriptor", handler)  # type: ignore[arg-type]

    assert CountingPropertyAction.accesses == 0
    assert descriptor.accesses == 0


def test_registry_does_not_probe_plugin_descriptor_protocol() -> None:
    descriptor = HostileDescriptorAction.__dict__["execute"]
    descriptor.probes = 0

    with pytest.raises(TypeError, match="handler.execute must be a plain instance method"):
        ActionRegistry().register("test.hostile-descriptor", HostileDescriptorAction())  # type: ignore[arg-type]

    assert descriptor.probes == 0


@pytest.mark.parametrize(
    "handler",
    [EchoAction, CallableObjectAction(), PartialAction(), MockAction()],
)
def test_registry_requires_bound_instance_coroutine_method(handler: object) -> None:
    with pytest.raises(TypeError, match="handler must provide a bound async execute method"):
        ActionRegistry().register("test.invalid-shape", handler)  # type: ignore[arg-type]


class MissingInputsAction:
    async def execute(self, context: ActionContext) -> ActionResult:
        return ActionResult()


class ExtraRequiredAction:
    async def execute(
        self,
        context: ActionContext,
        inputs: Mapping[str, FrozenJsonValue],
        required: str,
    ) -> ActionResult:
        return ActionResult()


@pytest.mark.parametrize("handler", [MissingInputsAction(), ExtraRequiredAction()])
def test_registry_rejects_wrong_execute_arity(handler: object) -> None:
    with pytest.raises(
        TypeError, match="handler.execute must accept exactly context and inputs"
    ):
        ActionRegistry().register("test.wrong-arity", handler)  # type: ignore[arg-type]


class DefaultInputsAction:
    async def execute(
        self,
        context: ActionContext,
        inputs: Mapping[str, FrozenJsonValue] = _EMPTY_INPUTS,
    ) -> ActionResult:
        return ActionResult(outputs={"run": context.run_id, "count": len(inputs)})


@pytest.mark.asyncio
async def test_registry_allows_defaults_on_the_exact_two_execute_parameters() -> None:
    handler = DefaultInputsAction()
    registry = ActionRegistry()
    registry.register("test.defaults", handler)
    result = await registry.resolve("test.defaults").execute(ActionContext("run", "wf", 1, {}), {})
    assert result.outputs == {"run": "run", "count": 0}


class MutableAction:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        self.calls.append("captured")
        return ActionResult(outputs={"source": "captured"})


@pytest.mark.asyncio
async def test_registry_captures_validated_method_against_later_handler_mutation() -> None:
    handler = MutableAction()
    registry = ActionRegistry()
    registry.register("test.mutable", handler)

    async def replacement(
        context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        handler.calls.append("replacement")
        return ActionResult(outputs={"source": "replacement"})

    handler.execute = replacement  # type: ignore[method-assign]
    result = await registry.resolve("test.mutable").execute(
        ActionContext("run", "wf", 1, {}), {}
    )

    assert result.outputs == {"source": "captured"}
    assert handler.calls == ["captured"]


def test_action_context_is_immutable_and_deep_freezes_variables() -> None:
    source = {"nested": {"items": [1, {"ok": True}]}}
    context = ActionContext("run-1", "wf-1", 2, source)
    source["nested"] = "changed"

    assert context.variables == {"nested": {"items": (1, {"ok": True})}}
    with pytest.raises(TypeError):
        context.variables["new"] = 1  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        context.run_id = "changed"  # type: ignore[misc]


def test_action_context_is_truly_unhashable() -> None:
    context = ActionContext("run", "wf", 1, {})
    assert ActionContext.__hash__ is None
    assert not isinstance(context, Hashable)
    with pytest.raises(TypeError):
        hash(context)


def test_action_context_equality_is_recursive_and_json_type_aware() -> None:
    left = ActionContext("run", "wf", 1, {"nested": [{"value": True}]})
    same = ActionContext("run", "wf", 1, {"nested": [{"value": True}]})
    numeric = ActionContext("run", "wf", 1, {"nested": [{"value": 1}]})
    other_run = ActionContext("other", "wf", 1, {"nested": [{"value": True}]})

    assert left == same
    assert left != numeric
    assert left != other_run
    assert left != object()


@pytest.mark.parametrize("field,value", [("run_id", " "), ("workflow_id", "")])
def test_action_context_rejects_blank_ids(field: str, value: str) -> None:
    kwargs = {"run_id": "run", "workflow_id": "wf", "workflow_version": 1, "variables": {}}
    kwargs[field] = value
    with pytest.raises(ValueError, match=f"{field} must not be empty"):
        ActionContext(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize("version", [True, 1.0, "1"])
def test_action_context_requires_exact_integer_workflow_version(version: object) -> None:
    with pytest.raises(TypeError, match="workflow_version must be an integer"):
        ActionContext("run", "wf", version, {})  # type: ignore[arg-type]


@pytest.mark.parametrize("version", [0, -1])
def test_action_context_requires_positive_workflow_version(version: int) -> None:
    with pytest.raises(ValueError, match="workflow_version must be at least 1"):
        ActionContext("run", "wf", version, {})


def test_action_context_rejects_non_mapping_variables_stably() -> None:
    with pytest.raises(TypeError, match="variables must be a mapping"):
        ActionContext("run", "wf", 1, [])  # type: ignore[arg-type]


def test_action_result_is_immutable_and_deep_freezes_outputs_and_evidence() -> None:
    outputs = {"nested": [1, {"ok": True}]}
    evidence = ["memory://one", "memory://two"]
    result = ActionResult(outputs=outputs, evidence=evidence)
    outputs["nested"] = "changed"
    evidence.append("memory://three")

    assert result.outputs == {"nested": (1, {"ok": True})}
    assert result.evidence == ("memory://one", "memory://two")
    with pytest.raises(TypeError):
        result.outputs["new"] = 1  # type: ignore[index]


def test_action_result_is_truly_unhashable() -> None:
    result = ActionResult()
    assert ActionResult.__hash__ is None
    assert not isinstance(result, Hashable)
    with pytest.raises(TypeError):
        hash(result)


def test_action_result_equality_is_recursive_and_json_type_aware() -> None:
    left = ActionResult({"nested": [{"value": True}]}, ("proof",))
    same = ActionResult({"nested": [{"value": True}]}, ("proof",))
    numeric = ActionResult({"nested": [{"value": 1}]}, ("proof",))
    other_evidence = ActionResult({"nested": [{"value": True}]}, ("other",))

    assert left == same
    assert left != numeric
    assert left != other_evidence
    assert left != object()


def test_action_result_rejects_non_mapping_outputs() -> None:
    with pytest.raises(TypeError, match="outputs must be a mapping"):
        ActionResult(outputs=[])  # type: ignore[arg-type]


@pytest.mark.parametrize("key", ["_engine", "_engine.internal"])
def test_action_result_rejects_reserved_engine_output_keys(key: str) -> None:
    with pytest.raises(ValueError, match="outputs keys starting with '_engine' are reserved"):
        ActionResult(outputs={key: 1})


@pytest.mark.parametrize("evidence", ["memory://one", 1, None])
def test_action_result_rejects_non_sequence_or_bare_string_evidence(evidence: object) -> None:
    with pytest.raises(TypeError, match="evidence must be a sequence of strings"):
        ActionResult(evidence=evidence)  # type: ignore[arg-type]


@pytest.mark.parametrize("evidence", [("",), (" ",), ("ok", 1)])
def test_action_result_validates_each_evidence_string(evidence: tuple[object, ...]) -> None:
    expected = "evidence entries must not be empty" if isinstance(evidence[0], str) else ""
    if evidence == ("ok", 1):
        expected = "evidence entries must be strings"
    with pytest.raises((TypeError, ValueError), match=expected):
        ActionResult(evidence=evidence)  # type: ignore[arg-type]
