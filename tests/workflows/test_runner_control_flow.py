from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import pytest

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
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
from toksobot.workflows.runner import WorkflowRunner
from toksobot.workflows.sqlite_repository import SQLiteWorkflowRepository
from toksobot.workflows.validation import WorkflowValidationError, validate_workflow


class RecordingAction:
    def __init__(self, *, fail_first_per_item: bool = False, always_fail: bool = False) -> None:
        self.calls: list[object] = []
        self._attempts: dict[object, int] = {}
        self._fail_first = fail_first_per_item
        self._always_fail = always_fail

    async def execute(
        self, context: ActionContext, inputs: Mapping[str, object]
    ) -> ActionResult:
        value = inputs["value"]
        self.calls.append(value)
        self._attempts[value] = self._attempts.get(value, 0) + 1
        if self._always_fail or (self._fail_first and self._attempts[value] == 1):
            raise RuntimeError("private item must never enter durable events")
        seen = list(context.variables.get("seen", ()))
        seen.append(value)
        return ActionResult(outputs={"seen": seen})


def _loop_workflow(
    *, items_path: str = "items", max_iterations: int = 3, retry: RetryPolicy | None = None
) -> WorkflowDefinition:
    return WorkflowDefinition(
        workflow_id="loop",
        name="Loop",
        version=1,
        entry_node="loop",
        nodes={
            "loop": LoopNode(
                id="loop",
                items_path=items_path,
                item_name="item",
                body_node="record",
                body_exit_node="record",
                next_node="end",
                max_iterations=max_iterations,
            ),
            "record": ActionNode(
                id="record",
                action_type="test.record",
                next_node="loop",
                inputs={"value": "$item"},
                retry=retry or RetryPolicy(),
            ),
            "end": EndNode(id="end"),
        },
    )


def _repository(path: Path, workflow: WorkflowDefinition, variables: Mapping[str, object]):
    repository = SQLiteWorkflowRepository(path)
    repository.save_definition(workflow)
    repository.create_run("run", workflow.workflow_id, 1, workflow.entry_node, variables)
    return repository


@pytest.mark.asyncio
async def test_condition_routes_from_durable_variables_without_expected_value_in_event(
    tmp_path: Path,
) -> None:
    workflow = WorkflowDefinition(
        workflow_id="condition",
        name="Condition",
        version=1,
        entry_node="check",
        nodes={
            "check": ConditionNode(
                id="check",
                condition=Condition("approval.secret", "equals", "private"),
                when_true="yes",
                when_false="no",
            ),
            "yes": EndNode(id="yes"),
            "no": EndNode(id="no"),
        },
    )
    repository = _repository(
        tmp_path / "workflow.db", workflow, {"approval": {"secret": "private"}}
    )

    run = await WorkflowRunner(repository, ActionRegistry()).resume("run")

    assert run.status is RunStatus.COMPLETED
    event = next(e for e in repository.list_events("run") if e.event_type == "condition.evaluated")
    assert dict(event.payload) == {
        "node": "check",
        "operator": "equals",
        "result": True,
        "selected": "yes",
    }


@pytest.mark.asyncio
async def test_oversized_condition_sequence_index_routes_as_missing(tmp_path: Path) -> None:
    workflow = WorkflowDefinition(
        workflow_id="large-index",
        name="Large index",
        version=1,
        entry_node="check",
        nodes={
            "check": ConditionNode(
                id="check",
                condition=Condition("items." + "9" * 5_000, "exists"),
                when_true="found",
                when_false="missing",
            ),
            "found": EndNode(id="found"),
            "missing": EndNode(id="missing"),
        },
    )
    repository = _repository(tmp_path / "workflow.db", workflow, {"items": ["first"]})

    run = await WorkflowRunner(repository, ActionRegistry()).resume("run")

    assert run.status is RunStatus.COMPLETED
    assert run.current_node == "missing"


@pytest.mark.asyncio
async def test_loop_processes_three_items_once_and_reopens_after_step_pause(
    tmp_path: Path,
) -> None:
    path = tmp_path / "workflow.db"
    workflow = _loop_workflow()
    repository = _repository(path, workflow, {"items": ["p1", "p2", "p3"], "seen": []})
    action = RecordingAction()
    registry = ActionRegistry()
    registry.register("test.record", action)

    paused = await WorkflowRunner(repository, registry, step_limit=2).resume("run")
    assert paused.status is RunStatus.WAITING
    assert paused.current_node == "loop"
    del repository

    reopened = SQLiteWorkflowRepository(path)
    completed = await WorkflowRunner(reopened, registry).resume("run")
    assert completed.status is RunStatus.COMPLETED
    assert completed.variables["seen"] == ("p1", "p2", "p3")
    assert action.calls == ["p1", "p2", "p3"]
    assert all("p1" not in repr(e.payload) for e in reopened.list_events("run"))
    events = reopened.list_events("run")
    for event_type in ("action.claimed", "action.completed"):
        identities = [
            (event.payload["node"], event.payload["loop_id"], event.payload["loop_index"])
            for event in events
            if event.event_type == event_type
        ]
        assert identities == [
            ("record", "loop", 0),
            ("record", "loop", 1),
            ("record", "loop", 2),
        ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("items", "status", "event_type"),
    [
        ([], RunStatus.COMPLETED, "loop.completed"),
        ([1, 2], RunStatus.NEEDS_REVIEW, "loop.limit_exceeded"),
    ],
)
async def test_loop_empty_and_limit_paths(
    tmp_path: Path, items: list[object], status: RunStatus, event_type: str
) -> None:
    workflow = _loop_workflow(max_iterations=1)
    repository = _repository(tmp_path / "workflow.db", workflow, {"items": items})
    run = await WorkflowRunner(repository, ActionRegistry()).resume("run")
    assert run.status is status
    assert event_type in [event.event_type for event in repository.list_events("run")]


@pytest.mark.asyncio
async def test_loop_rejects_nonsequence_items_privately(tmp_path: Path) -> None:
    workflow = _loop_workflow()
    repository = _repository(tmp_path / "workflow.db", workflow, {"items": {"secret": 1}})
    run = await WorkflowRunner(repository, ActionRegistry()).resume("run")
    assert run.status is RunStatus.NEEDS_REVIEW
    event = repository.list_events("run")[-1]
    assert event.event_type == "loop.invalid_items"
    assert dict(event.payload) == {"node": "loop"}


@pytest.mark.asyncio
async def test_loop_retry_budget_resets_per_item(tmp_path: Path) -> None:
    workflow = _loop_workflow(retry=RetryPolicy(max_attempts=2))
    repository = _repository(tmp_path / "workflow.db", workflow, {"items": [1, 2, 3]})
    action = RecordingAction(fail_first_per_item=True)
    registry = ActionRegistry()
    registry.register("test.record", action)
    run = await WorkflowRunner(repository, registry).resume("run")
    assert run.status is RunStatus.COMPLETED
    assert action.calls == [1, 1, 2, 2, 3, 3]
    failures = [
        (event.payload["loop_id"], event.payload["loop_index"])
        for event in repository.list_events("run")
        if event.event_type == "action.failed"
    ]
    assert failures == [("loop", 0), ("loop", 1), ("loop", 2)]


@pytest.mark.asyncio
async def test_final_action_failure_inside_loop_fails_run(tmp_path: Path) -> None:
    workflow = _loop_workflow(retry=RetryPolicy(max_attempts=2))
    repository = _repository(tmp_path / "workflow.db", workflow, {"items": [1]})
    action = RecordingAction(always_fail=True)
    registry = ActionRegistry()
    registry.register("test.record", action)
    run = await WorkflowRunner(repository, registry).resume("run")
    assert run.status is RunStatus.FAILED
    assert action.calls == [1, 1]


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "1"])
def test_step_limit_requires_exact_positive_integer(value: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        WorkflowRunner(object(), ActionRegistry(), step_limit=value)  # type: ignore[arg-type]


def test_loop_validation_requires_action_exit_and_rejects_nested_loops() -> None:
    workflow = _loop_workflow()
    validate_workflow(workflow)
    invalid_exit = WorkflowDefinition(
        workflow_id="bad",
        name="Bad",
        version=1,
        entry_node="outer",
        nodes={
            "outer": LoopNode("outer", "items", "item", "inner", "inner", "end"),
            "inner": LoopNode("inner", "nested", "nested_item", "action", "action", "outer"),
            "action": ActionNode("action", "x", "inner"),
            "end": EndNode("end"),
        },
    )
    with pytest.raises(WorkflowValidationError, match="nested loops are not supported"):
        validate_workflow(invalid_exit)
