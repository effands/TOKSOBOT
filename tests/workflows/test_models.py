from collections.abc import Mapping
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
            next_node="finish",
            max_iterations=max_iterations,
        )
