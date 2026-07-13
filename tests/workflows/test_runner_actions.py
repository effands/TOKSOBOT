import asyncio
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
    RetryPolicy,
    RunStatus,
    WorkflowDefinition,
)
from toksobot.workflows.runner import WorkflowRunner
from toksobot.workflows.sqlite_repository import ConcurrentRunUpdate, SQLiteWorkflowRepository


class FlakyAction:
    def __init__(self) -> None:
        self.attempts = 0
        self.inputs: Mapping[str, FrozenJsonValue] | None = None

    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        self.attempts += 1
        self.inputs = inputs
        if self.attempts < 2:
            raise RuntimeError("temporary")
        return ActionResult(outputs={"answer": 42}, evidence=("memory://proof",))


class SlowAction:
    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        await asyncio.sleep(1)
        return ActionResult()


class WrongReturnAction:
    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        return "wrong"  # type: ignore[return-value]


def make_run(
    tmp_path: Path,
    node: ActionNode | ConditionNode,
    *,
    variables: Mapping[str, object] | None = None,
) -> SQLiteWorkflowRepository:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    definition = WorkflowDefinition(
        workflow_id="wf",
        name="Runner",
        version=1,
        entry_node=node.id,
        nodes={node.id: node, "end": EndNode(id="end")},
    )
    repository.save_definition(definition)
    repository.create_run("run", "wf", 1, node.id, variables or {})
    return repository


@pytest.mark.asyncio
async def test_runner_retries_checkpoints_and_completes(tmp_path: Path) -> None:
    node = ActionNode(
        id="work",
        action_type="test.flaky",
        next_node="end",
        inputs={"literal": {"items": [1]}, "selected": "$source.value", "money": "$$5"},
        retry=RetryPolicy(max_attempts=2, delay_seconds=0.5, backoff_multiplier=3),
        timeout_seconds=1,
    )
    repository = make_run(tmp_path, node, variables={"source": {"value": 7}})
    action = FlakyAction()
    registry = ActionRegistry()
    registry.register("test.flaky", action)
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    await WorkflowRunner(repository, registry, sleep=sleep).resume("run")

    run = repository.get_run("run")
    assert action.attempts == 2
    assert action.inputs == {"literal": {"items": (1,)}, "selected": 7, "money": "$5"}
    assert run.status is RunStatus.COMPLETED
    assert run.current_node == "end"
    assert run.variables["answer"] == 42
    assert run.revision == 4
    assert delays == [0.5]
    events = repository.list_events("run")
    assert [event.event_type for event in events] == [
        "run.started",
        "action.failed",
        "action.completed",
        "run.completed",
    ]
    assert events[2].payload == {
        "node": "work",
        "attempt": 2,
        "evidence": ("memory://proof",),
    }


@pytest.mark.asyncio
async def test_timeout_exhaustion_fails_run_without_final_sleep(tmp_path: Path) -> None:
    node = ActionNode(
        id="work",
        action_type="test.slow",
        next_node="end",
        retry=RetryPolicy(max_attempts=1, delay_seconds=3),
        timeout_seconds=0.01,
    )
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    registry.register("test.slow", SlowAction())
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    await WorkflowRunner(repository, registry, sleep=sleep).resume("run")

    assert repository.get_run("run").status is RunStatus.FAILED
    failed = repository.list_events("run")[-1]
    assert failed.event_type == "action.failed"
    assert failed.payload["error_type"] == "TimeoutError"
    assert failed.payload["message"] == "action timed out"
    assert delays == []


@pytest.mark.asyncio
async def test_retry_backoff_uses_each_nonfinal_attempt_number(tmp_path: Path) -> None:
    class AlwaysFails:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            raise RuntimeError("again")

    node = ActionNode(
        id="work",
        action_type="fail",
        next_node="end",
        retry=RetryPolicy(max_attempts=3, delay_seconds=2, backoff_multiplier=3),
    )
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    registry.register("fail", AlwaysFails())
    delays: list[float] = []

    async def sleep(delay: float) -> None:
        delays.append(delay)

    await WorkflowRunner(repository, registry, sleep=sleep).resume("run")

    assert delays == [2, 6]
    assert repository.get_run("run").revision == 4
    assert [event.payload["attempt"] for event in repository.list_events("run")[1:]] == [1, 2, 3]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("action_type", "inputs", "handler", "error_type", "message"),
    [
        ("missing", {}, None, "KeyError", "action type is not registered"),
        (
            "test.wrong",
            {},
            WrongReturnAction(),
            "TypeError",
            "action returned an invalid result",
        ),
        (
            "test.flaky",
            {"x": "$absent"},
            FlakyAction(),
            "MissingValue",
            "required input was not found",
        ),
        (
            "test.flaky",
            {"x": "$bad\\q"},
            FlakyAction(),
            "PathSyntaxError",
            "input path is invalid",
        ),
    ],
)
async def test_invocation_boundary_failures_are_durable(
    tmp_path: Path,
    action_type: str,
    inputs: Mapping[str, object],
    handler: object | None,
    error_type: str,
    message: str,
) -> None:
    node = ActionNode(id="work", action_type=action_type, next_node="end", inputs=inputs)
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    if handler is not None:
        registry.register(action_type, handler)  # type: ignore[arg-type]

    await WorkflowRunner(repository, registry).resume("run")

    assert repository.get_run("run").status is RunStatus.FAILED
    failed = repository.list_events("run")[-1]
    assert failed.payload["error_type"] == error_type
    assert failed.payload["message"] == message
    if isinstance(handler, FlakyAction) and inputs:
        assert handler.attempts == 0


@pytest.mark.asyncio
async def test_plugin_failure_message_redacts_all_exception_content(
    tmp_path: Path,
) -> None:
    class UnsafeAction:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            raise ValueError(
                {
                    "inputs": inputs,
                    "variables": context.variables,
                    "secret": "durable-secret",
                    "multiline": "first\nsecond",
                }
            )

    node = ActionNode(
        id="work", action_type="unsafe", next_node="end", inputs={"secret": "do-not-log"}
    )
    repository = make_run(tmp_path, node, variables={"private": "never-log"})
    registry = ActionRegistry()
    registry.register("unsafe", UnsafeAction())

    await WorkflowRunner(repository, registry).resume("run")

    payload = repository.list_events("run")[-1].payload
    assert payload["message"] == "action execution failed"
    serialized = str(dict(payload))
    for forbidden in (
        "inputs",
        "variables",
        "secret",
        "durable-secret",
        "multiline",
        "first",
        "second",
        "do-not-log",
        "never-log",
        "\n",
    ):
        assert forbidden not in serialized


@pytest.mark.asyncio
async def test_cancelled_action_is_checkpointed_waiting_then_propagated(tmp_path: Path) -> None:
    class CancelAction:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            raise asyncio.CancelledError

    node = ActionNode(id="work", action_type="cancel", next_node="end")
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    registry.register("cancel", CancelAction())

    with pytest.raises(asyncio.CancelledError):
        await WorkflowRunner(repository, registry).resume("run")

    run = repository.get_run("run")
    assert run.status is RunStatus.WAITING
    assert run.current_node == "work"
    assert [event.event_type for event in repository.list_events("run")] == [
        "run.started",
        "run.interrupted",
    ]


@pytest.mark.asyncio
async def test_resume_waiting_emits_resumed_and_does_not_replay_completed_node(
    tmp_path: Path,
) -> None:
    node = ActionNode(id="work", action_type="test.flaky", next_node="end")
    repository = make_run(tmp_path, node)
    queued = repository.get_run("run")
    running, _ = repository.transition_with_event(
        "run", queued.revision, "work", RunStatus.RUNNING, {}, "run.started", {}
    )
    waiting, _ = repository.transition_with_event(
        "run", running.revision, "end", RunStatus.WAITING, {"answer": 42}, "test.pause", {}
    )
    assert waiting.current_node == "end"

    await WorkflowRunner(repository, ActionRegistry()).resume("run")

    assert repository.get_run("run").status is RunStatus.COMPLETED
    assert [event.event_type for event in repository.list_events("run")][-2:] == [
        "run.resumed",
        "run.completed",
    ]


@pytest.mark.asyncio
async def test_terminal_and_needs_review_runs_are_rejected(tmp_path: Path) -> None:
    node = ActionNode(id="work", action_type="unused", next_node="end")
    repository = make_run(tmp_path, node)
    run = repository.get_run("run")
    running, _ = repository.transition_with_event(
        "run", run.revision, "work", RunStatus.RUNNING, {}, "run.started", {}
    )
    reviewed, _ = repository.transition_with_event(
        "run", running.revision, "work", RunStatus.NEEDS_REVIEW, {}, "review", {}
    )

    with pytest.raises(ValueError, match="cannot resume"):
        await WorkflowRunner(repository, ActionRegistry()).resume("run")

    assert repository.get_run("run") == reviewed


@pytest.mark.asyncio
async def test_control_node_enters_needs_review_without_execution(tmp_path: Path) -> None:
    node = ConditionNode(
        id="choose",
        condition=Condition(path="value", operator="exists"),
        when_true="end",
        when_false="end",
    )
    repository = make_run(tmp_path, node)

    await WorkflowRunner(repository, ActionRegistry()).resume("run")

    run = repository.get_run("run")
    assert run.status is RunStatus.NEEDS_REVIEW
    assert repository.list_events("run")[-1].event_type == "node.unsupported"


@pytest.mark.asyncio
async def test_concurrent_update_propagates(tmp_path: Path) -> None:
    node = ActionNode(id="work", action_type="unused", next_node="end")
    repository = make_run(tmp_path, node)

    class ConflictingRepository:
        def get_run(self, run_id: str):  # type: ignore[no-untyped-def]
            return repository.get_run(run_id)

        def get_definition(self, workflow_id: str, version: int):  # type: ignore[no-untyped-def]
            return repository.get_definition(workflow_id, version)

        def transition_with_event(self, *args: object, **kwargs: object):  # type: ignore[no-untyped-def]
            raise ConcurrentRunUpdate("concurrent run update")

    with pytest.raises(ConcurrentRunUpdate):
        await WorkflowRunner(ConflictingRepository(), ActionRegistry()).resume("run")  # type: ignore[arg-type]

    assert repository.get_run("run").revision == 0
