from collections.abc import Mapping
from dataclasses import FrozenInstanceError
from inspect import iscoroutinefunction

import pytest

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import FrozenJsonValue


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
    with pytest.raises(TypeError, match="handler.execute must be callable"):
        ActionRegistry().register("test.invalid", NonCallableExecute())  # type: ignore[arg-type]


class SynchronousAction:
    def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        return ActionResult()


def test_registry_rejects_synchronous_execute_with_stable_message() -> None:
    with pytest.raises(TypeError, match=r"^handler\.execute must be an async function$"):
        ActionRegistry().register("test.sync", SynchronousAction())  # type: ignore[arg-type]


def test_action_context_is_immutable_and_deep_freezes_variables() -> None:
    source = {"nested": {"items": [1, {"ok": True}]}}
    context = ActionContext("run-1", "wf-1", 2, source)
    source["nested"] = "changed"

    assert context.variables == {"nested": {"items": (1, {"ok": True})}}
    with pytest.raises(TypeError):
        context.variables["new"] = 1  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        context.run_id = "changed"  # type: ignore[misc]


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
