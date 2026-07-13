from collections.abc import Hashable, Mapping
from dataclasses import FrozenInstanceError

import pytest

from toksobot.workflows.models import (
    ActionNode,
    Condition,
    ConditionNode,
    EndNode,
    LoopNode,
    RetryPolicy,
    RunStatus,
    WorkflowDefinition,
    freeze_json,
)


def test_workflow_definition_defensively_freezes_nodes_and_metadata() -> None:
    nodes = {"finish": EndNode(id="finish")}
    metadata = {"source": "test"}
    workflow = WorkflowDefinition(
        workflow_id="wf-1",
        name="Example",
        version=1,
        entry_node="finish",
        nodes=nodes,
        metadata=metadata,
    )

    nodes.clear()
    metadata.clear()

    assert list(workflow.nodes) == ["finish"]
    assert workflow.metadata["source"] == "test"
    assert isinstance(workflow.nodes, Mapping)
    with pytest.raises(TypeError):
        workflow.nodes["other"] = EndNode(id="other")  # type: ignore[index]
    with pytest.raises(TypeError):
        workflow.metadata["source"] = "changed"  # type: ignore[index]


def test_action_node_defensively_freezes_inputs() -> None:
    inputs = {"message": "hello"}
    action = ActionNode(id="make", action_type="test.echo", next_node="finish", inputs=inputs)

    inputs["message"] = "changed"

    assert action.inputs["message"] == "hello"
    with pytest.raises(TypeError):
        action.inputs["message"] = "changed"  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        action.next_node = "other"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"max_attempts": 0}, "max_attempts"),
        ({"delay_seconds": -1}, "delay_seconds"),
        ({"backoff_multiplier": 0.5}, "backoff_multiplier"),
    ],
)
def test_retry_policy_rejects_invalid_values(
    arguments: dict[str, int | float], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        RetryPolicy(**arguments)  # type: ignore[arg-type]


def test_retry_policy_defaults_are_bounded() -> None:
    assert RetryPolicy() == RetryPolicy(
        max_attempts=1, delay_seconds=0.0, backoff_multiplier=1.0
    )


def test_control_nodes_expose_explicit_routes() -> None:
    action = ActionNode(id="make", action_type="test.echo", next_node="check")
    condition = ConditionNode(
        id="check",
        condition=Condition(path="result.ok", operator="equals", expected=True),
        when_true="loop",
        when_false="finish",
    )
    loop = LoopNode(
        id="loop",
        items_path="products",
        item_name="product",
        body_node="make",
        body_exit_node="make",
        next_node="finish",
        max_iterations=100,
    )

    assert action.next_node == "check"
    assert condition.when_true == "loop"
    assert condition.when_false == "finish"
    assert loop.body_node == "make"
    assert loop.next_node == "finish"
    assert loop.max_iterations == 100


@pytest.mark.parametrize("operator", ["equals", "not_equals", "exists", "not_exists"])
def test_condition_supports_declared_operators(operator: str) -> None:
    condition = Condition(path="result.value", operator=operator)  # type: ignore[arg-type]
    assert condition.operator == operator


def test_run_status_contains_exact_job_states() -> None:
    assert {status.value for status in RunStatus} == {
        "queued",
        "running",
        "waiting",
        "needs_review",
        "failed",
        "completed",
        "cancelled",
    }


@pytest.mark.parametrize("timeout_seconds", [0, -0.1])
def test_action_node_rejects_non_positive_timeout(timeout_seconds: float) -> None:
    with pytest.raises(ValueError, match="timeout_seconds"):
        ActionNode(
            id="make",
            action_type="test.echo",
            next_node="finish",
            timeout_seconds=timeout_seconds,
        )


@pytest.mark.parametrize("version", [0, -1])
def test_workflow_definition_rejects_non_positive_version(version: int) -> None:
    with pytest.raises(ValueError, match="version"):
        WorkflowDefinition(
            workflow_id="wf-1",
            name="Example",
            version=version,
            entry_node="finish",
            nodes={"finish": EndNode(id="finish")},
        )


@pytest.mark.parametrize("max_iterations", [0, -1])
def test_loop_node_rejects_non_positive_iteration_limit(max_iterations: int) -> None:
    with pytest.raises(ValueError, match="max_iterations"):
        LoopNode(
            id="loop",
            items_path="products",
            item_name="product",
            body_node="make",
            body_exit_node="make",
            next_node="finish",
            max_iterations=max_iterations,
        )


def test_json_values_are_recursively_copied_and_frozen() -> None:
    nested_list = [{"enabled": True}]
    inputs = {"payload": nested_list}
    metadata = {"labels": ["first"]}
    expected = {"items": [1, 2]}

    action = ActionNode(id="make", action_type="test.echo", next_node="finish", inputs=inputs)
    condition = Condition(path="result", operator="equals", expected=expected)
    workflow = WorkflowDefinition(
        workflow_id="wf-1",
        name="Example",
        version=1,
        entry_node="finish",
        nodes={"finish": EndNode(id="finish")},
        metadata=metadata,
    )
    nested_list[0]["enabled"] = False
    metadata["labels"].append("changed")
    expected["items"].append(3)

    payload = action.inputs["payload"]
    assert isinstance(payload, tuple)
    assert payload[0]["enabled"] is True  # type: ignore[index]
    assert workflow.metadata["labels"] == ("first",)
    assert condition.expected["items"] == (1, 2)  # type: ignore[index]
    with pytest.raises(TypeError):
        payload[0]["enabled"] = False  # type: ignore[index]
    with pytest.raises(TypeError):
        condition.expected["items"][0] = 9  # type: ignore[index]


@pytest.mark.parametrize("value", [{1: "bad"}, {"value": object()}, object()])
def test_freeze_json_rejects_non_json_values(value: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        freeze_json(value)


@pytest.mark.parametrize("value", [True, 1.0, 2.5])
def test_integer_fields_require_exact_integers(value: object) -> None:
    with pytest.raises(TypeError):
        RetryPolicy(max_attempts=value)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        LoopNode(
            id="loop",
            items_path="items",
            item_name="item",
            body_node="body",
            body_exit_node="body",
            next_node="finish",
            max_iterations=value,  # type: ignore[arg-type]
        )
    with pytest.raises(TypeError):
        WorkflowDefinition(
            workflow_id="wf",
            name="Example",
            version=value,  # type: ignore[arg-type]
            entry_node="finish",
            nodes={"finish": EndNode(id="finish")},
        )


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), float("-inf"), "1"])
def test_real_fields_require_finite_non_boolean_numbers(value: object) -> None:
    for field_name in ("delay_seconds", "backoff_multiplier"):
        with pytest.raises((TypeError, ValueError), match=field_name):
            RetryPolicy(**{field_name: value})  # type: ignore[arg-type]
    with pytest.raises((TypeError, ValueError), match="timeout_seconds"):
        ActionNode(
            id="make",
            action_type="test.echo",
            next_node="finish",
            timeout_seconds=value,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize("schema_version", [True, 0, 3, 999, 1.0])
def test_schema_version_supports_exact_integer_one_and_two(schema_version: object) -> None:
    with pytest.raises((TypeError, ValueError), match="schema_version"):
        WorkflowDefinition(
            workflow_id="wf",
            name="Example",
            version=1,
            schema_version=schema_version,  # type: ignore[arg-type]
            entry_node="finish",
            nodes={"finish": EndNode(id="finish")},
        )


def test_schema_version_is_distinct_from_template_version() -> None:
    workflow = WorkflowDefinition(
        workflow_id="wf",
        name="Example",
        version=7,
        schema_version=1,
        entry_node="finish",
        nodes={"finish": EndNode(id="finish")},
    )
    assert workflow.version == 7
    assert workflow.schema_version == 1


def test_current_template_schema_defaults_to_two() -> None:
    workflow = WorkflowDefinition(
        workflow_id="wf", name="Example", version=1, entry_node="end",
        nodes={"end": EndNode("end")},
    )
    assert workflow.schema_version == 2


@pytest.mark.parametrize("item_name", ["_engine", "_engine_state", "_engine.foo"])
def test_loop_item_name_cannot_target_reserved_engine_state(item_name: str) -> None:
    with pytest.raises(ValueError, match="item_name.*reserved"):
        LoopNode("loop", "items", item_name, "body", "body", "end")


@pytest.mark.parametrize(
    "factory",
    [
        lambda: EndNode(id=" "),
        lambda: ActionNode(id="a", action_type=" ", next_node="finish"),
        lambda: ActionNode(id="a", action_type="test.echo", next_node=" "),
        lambda: Condition(path=" ", operator="equals"),
        lambda: ConditionNode(
            id="c", condition=Condition(path="x", operator="exists"), when_true=" ", when_false="f"
        ),
        lambda: ConditionNode(
            id="c", condition=Condition(path="x", operator="exists"), when_true="t", when_false=" "
        ),
        lambda: LoopNode(
            id="l", items_path=" ", item_name="item", body_node="body",
            body_exit_node="body", next_node="finish"
        ),
        lambda: LoopNode(
            id="l", items_path="items", item_name=" ", body_node="body",
            body_exit_node="body", next_node="finish"
        ),
        lambda: LoopNode(
            id="l", items_path="items", item_name="item", body_node=" ",
            body_exit_node="body", next_node="finish"
        ),
        lambda: WorkflowDefinition(
            workflow_id=" ",
            name="Example",
            version=1,
            entry_node="finish",
            nodes={"finish": EndNode("finish")},
        ),
        lambda: WorkflowDefinition(
            workflow_id="wf",
            name=" ",
            version=1,
            entry_node="finish",
            nodes={"finish": EndNode("finish")},
        ),
        lambda: WorkflowDefinition(
            workflow_id="wf",
            name="Example",
            version=1,
            entry_node=" ",
            nodes={"finish": EndNode("finish")},
        ),
    ],
)
def test_lexical_fields_reject_blank_values(factory: object) -> None:
    with pytest.raises(ValueError):
        factory()  # type: ignore[operator]


def test_condition_rejects_unknown_operator_at_runtime() -> None:
    with pytest.raises(ValueError, match="operator"):
        Condition(path="result", operator="contains")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "factory",
    [
        lambda: ActionNode(
            id="a", action_type="test.echo", next_node="finish", inputs={"": 1}
        ),
        lambda: WorkflowDefinition(
            workflow_id="wf",
            name="Example",
            version=1,
            entry_node="finish",
            nodes={"finish": EndNode("finish")},
            metadata={" ": 1},
        ),
        lambda: WorkflowDefinition(
            workflow_id="wf",
            name="Example",
            version=1,
            entry_node="finish",
            nodes={"": EndNode("finish")},
        ),
    ],
)
def test_mapping_keys_must_be_nonempty_strings(factory: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        factory()  # type: ignore[operator]


def test_nodes_mapping_rejects_non_node_values() -> None:
    with pytest.raises(TypeError, match="nodes values"):
        WorkflowDefinition(
            workflow_id="wf",
            name="Example",
            version=1,
            entry_node="finish",
            nodes={"finish": object()},  # type: ignore[dict-item]
        )


@pytest.mark.parametrize("key", ["_engine", "_engine_state", "_engine.value"])
def test_user_mappings_reject_reserved_engine_keys(key: str) -> None:
    with pytest.raises(ValueError, match="_engine"):
        ActionNode(id="a", action_type="test.echo", next_node="finish", inputs={key: 1})
    with pytest.raises(ValueError, match="_engine"):
        WorkflowDefinition(
            workflow_id="wf",
            name="Example",
            version=1,
            entry_node="finish",
            nodes={"finish": EndNode("finish")},
            metadata={key: 1},
        )


def test_mapping_backed_domain_objects_are_explicitly_unhashable() -> None:
    action = ActionNode(id="a", action_type="test.echo", next_node="finish")
    workflow = WorkflowDefinition(
        workflow_id="wf",
        name="Example",
        version=1,
        entry_node="finish",
        nodes={"finish": EndNode("finish")},
    )
    with pytest.raises(TypeError):
        hash(action)
    with pytest.raises(TypeError):
        hash(workflow)
    assert not isinstance(action, Hashable)
    assert not isinstance(workflow, Hashable)
    assert ActionNode.__hash__ is None
    assert WorkflowDefinition.__hash__ is None


@pytest.mark.parametrize("retry", [object(), {}, None])
def test_action_node_requires_retry_policy(retry: object) -> None:
    with pytest.raises(TypeError, match="retry"):
        ActionNode(
            id="a",
            action_type="test.echo",
            next_node="finish",
            retry=retry,  # type: ignore[arg-type]
        )


@pytest.mark.parametrize("condition", [object(), {}, None])
def test_condition_node_requires_condition(condition: object) -> None:
    with pytest.raises(TypeError, match="condition"):
        ConditionNode(
            id="check",
            condition=condition,  # type: ignore[arg-type]
            when_true="yes",
            when_false="no",
        )


@pytest.mark.parametrize("value", [object(), [], None])
@pytest.mark.parametrize("field_name", ["inputs", "nodes", "metadata"])
def test_outer_containers_require_mappings(field_name: str, value: object) -> None:
    if field_name == "inputs":
        factory = lambda: ActionNode(  # noqa: E731
            id="a",
            action_type="test.echo",
            next_node="finish",
            inputs=value,  # type: ignore[arg-type]
        )
    else:
        arguments: dict[str, object] = {
            "workflow_id": "wf",
            "name": "Example",
            "version": 1,
            "entry_node": "finish",
            "nodes": {"finish": EndNode("finish")},
            "metadata": {},
        }
        arguments[field_name] = value
        factory = lambda: WorkflowDefinition(**arguments)  # type: ignore[arg-type]  # noqa: E731

    with pytest.raises(TypeError, match=field_name):
        factory()
