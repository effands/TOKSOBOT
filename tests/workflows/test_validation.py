import pytest

from toksobot.workflows.models import (
    ActionNode,
    Condition,
    ConditionNode,
    EndNode,
    LoopNode,
    WorkflowDefinition,
)
from toksobot.workflows.validation import WorkflowValidationError, validate_workflow


def test_validation_reports_missing_entry_and_route_exactly() -> None:
    workflow = WorkflowDefinition(
        workflow_id="bad",
        name="Bad",
        version=1,
        entry_node="missing",
        nodes={
            "start": ActionNode(id="start", action_type="test.echo", next_node="gone"),
            "end": EndNode(id="end"),
        },
    )

    with pytest.raises(WorkflowValidationError) as caught:
        validate_workflow(workflow)

    assert caught.value.errors == (
        "entry node 'missing' does not exist",
        "node 'start' routes to missing node 'gone'",
    )
    assert str(caught.value) == "; ".join(caught.value.errors)


def test_validation_accepts_a_valid_graph_with_an_end_node() -> None:
    workflow = WorkflowDefinition(
        workflow_id="ok",
        name="OK",
        version=1,
        entry_node="start",
        nodes={
            "start": ActionNode(id="start", action_type="test.echo", next_node="end"),
            "end": EndNode(id="end"),
        },
    )

    validate_workflow(workflow)


def test_condition_duplicate_targets_are_allowed() -> None:
    workflow = WorkflowDefinition(
        workflow_id="condition",
        name="Condition",
        version=1,
        entry_node="choice",
        nodes={
            "choice": ConditionNode(
                id="choice",
                condition=Condition("approved", "equals", True),
                when_true="end",
                when_false="end",
            ),
            "end": EndNode(id="end"),
        },
    )

    validate_workflow(workflow)


def test_loop_body_and_next_routes_are_checked() -> None:
    workflow = WorkflowDefinition(
        workflow_id="loop",
        name="Loop",
        version=1,
        entry_node="loop",
        nodes={
            "loop": LoopNode(
                id="loop",
                items_path="items",
                item_name="item",
                body_node="missing-body",
                body_exit_node="missing-exit",
                next_node="missing-next",
            ),
            "end": EndNode(id="end"),
        },
    )

    with pytest.raises(WorkflowValidationError) as caught:
        validate_workflow(workflow)

    assert caught.value.errors == (
        "node 'loop' routes to missing node 'missing-body'",
        "node 'loop' routes to missing node 'missing-exit'",
        "node 'loop' routes to missing node 'missing-next'",
    )


def test_validation_reports_key_id_mismatch_and_missing_end() -> None:
    workflow = WorkflowDefinition(
        workflow_id="bad",
        name="Bad",
        version=1,
        entry_node="alias",
        nodes={"alias": ActionNode(id="actual", action_type="test.echo", next_node="alias")},
    )

    with pytest.raises(WorkflowValidationError) as caught:
        validate_workflow(workflow)

    assert caught.value.errors == (
        "node key 'alias' does not match id 'actual'",
        "workflow must contain an end node",
    )


def test_unreachable_nodes_are_not_rejected_in_task_three() -> None:
    workflow = WorkflowDefinition(
        workflow_id="scope",
        name="Scope",
        version=1,
        entry_node="end",
        nodes={
            "end": EndNode(id="end"),
            "unreachable": EndNode(id="unreachable"),
        },
    )

    validate_workflow(workflow)


def test_reachable_condition_self_cycle_is_rejected() -> None:
    workflow = WorkflowDefinition(
        workflow_id="cycle",
        name="Cycle",
        version=1,
        entry_node="check",
        nodes={
            "check": ConditionNode(
                id="check",
                condition=Condition("approved", "equals", True),
                when_true="check",
                when_false="end",
            ),
            "end": EndNode(id="end"),
        },
    )

    with pytest.raises(WorkflowValidationError) as caught:
        validate_workflow(workflow)

    expected = "workflow entry path contains a control-flow cycle at node 'check'"
    assert expected in caught.value.errors


def test_deep_acyclic_workflow_validates_without_recursion_error() -> None:
    length = 1_100
    nodes = {
        f"step-{index}": ActionNode(
            id=f"step-{index}",
            action_type="test.noop",
            next_node=f"step-{index + 1}" if index + 1 < length else "end",
        )
        for index in range(length)
    }
    nodes["end"] = EndNode(id="end")
    workflow = WorkflowDefinition(
        workflow_id="deep",
        name="Deep",
        version=1,
        entry_node="step-0",
        nodes=nodes,
    )

    validate_workflow(workflow)
