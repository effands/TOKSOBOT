from collections.abc import Mapping
from pathlib import Path

import pytest

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import (
    ActionNode,
    Condition,
    ConditionNode,
    EndNode,
    FrozenJsonValue,
    LoopNode,
    RetryPolicy,
    RunStatus,
    WorkflowDefinition,
)
from toksobot.workflows.runner import WorkflowRunner
from toksobot.workflows.sqlite_repository import SQLiteWorkflowRepository


class CollectAction:
    def __init__(self) -> None:
        self.calls: list[object] = []
        self._failed_once = False

    async def execute(
        self,
        context: ActionContext,
        inputs: Mapping[str, FrozenJsonValue],
    ) -> ActionResult:
        assert "_engine" not in context.variables
        value = inputs["value"]
        self.calls.append(value)
        if not self._failed_once:
            self._failed_once = True
            raise RuntimeError("private failure detail")
        collected = list(context.variables.get("collected", ()))
        collected.append(value)
        return ActionResult(outputs={"collected": collected})


def _catalog(version: int) -> WorkflowDefinition:
    if version == 2:
        return WorkflowDefinition(
            workflow_id="catalog",
            name="Catalog v2",
            version=2,
            entry_node="v2-end",
            nodes={"v2-end": EndNode(id="v2-end")},
        )
    return WorkflowDefinition(
        workflow_id="catalog",
        name="Catalog v1",
        version=1,
        entry_node="approved",
        nodes={
            "approved": ConditionNode(
                id="approved",
                condition=Condition("approved", "equals", True),
                when_true="products",
                when_false="end",
            ),
            "products": LoopNode(
                id="products",
                items_path="products",
                item_name="product",
                body_node="collect",
                body_exit_node="collect",
                next_node="end",
                max_iterations=3,
            ),
            "collect": ActionNode(
                id="collect",
                action_type="test.collect",
                next_node="products",
                inputs={"value": "$product"},
                retry=RetryPolicy(max_attempts=2),
            ),
            "end": EndNode(id="end"),
        },
    )


@pytest.mark.asyncio
async def test_versioned_workflow_retries_and_resumes_after_repository_reopen(
    tmp_path: Path,
) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    version_one = _catalog(1)
    version_two = _catalog(2)
    repository.save_definition(version_one)
    repository.save_definition(version_two)
    repository.create_run(
        "run",
        "catalog",
        1,
        version_one.entry_node,
        {"approved": True, "products": ["first", "second", "third"], "collected": []},
    )
    action = CollectAction()
    registry = ActionRegistry()
    registry.register("test.collect", action)

    paused = await WorkflowRunner(repository, registry, step_limit=3).resume("run")

    assert paused.status is RunStatus.WAITING
    assert paused.current_node == "products"
    assert paused.workflow_version == 1
    assert paused.variables["collected"] == ("first",)
    del repository

    reopened = SQLiteWorkflowRepository(path)
    completed = await WorkflowRunner(reopened, registry).resume("run")
    events = reopened.list_events("run")

    assert completed.status is RunStatus.COMPLETED
    assert completed.current_node == "end"
    assert completed.workflow_version == 1
    assert completed.variables["collected"] == ("first", "second", "third")
    assert action.calls == ["first", "first", "second", "third"]
    assert reopened.get_definition("catalog", 1) == version_one
    assert reopened.get_definition("catalog", 2) == version_two
    assert [event.sequence for event in events] == list(range(1, len(events) + 1))
    assert completed.revision == len(events)
    assert [event.event_type for event in events].count("run.waiting") == 1
    assert [event.event_type for event in events].count("run.resumed") == 1

    completed_identities = [
        (event.payload["node"], event.payload["loop_id"], event.payload["loop_index"])
        for event in events
        if event.event_type == "action.completed"
    ]
    assert completed_identities == [
        ("collect", "products", 0),
        ("collect", "products", 1),
        ("collect", "products", 2),
    ]
    assert len(completed_identities) == len(set(completed_identities))
    retry_events = [
        event
        for event in events
        if event.event_type in {"action.claimed", "action.failed"}
        and event.payload.get("loop_index") == 0
    ]
    assert {(event.payload["loop_id"], event.payload["loop_index"]) for event in retry_events} == {
        ("products", 0)
    }
    assert all("private failure detail" not in repr(event.payload) for event in events)
