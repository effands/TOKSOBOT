import asyncio
from collections.abc import Mapping
from pathlib import Path

import pytest

import toksobot.workflows.runner as workflow_runner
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


def test_action_context_defensively_filters_reserved_engine_prefix() -> None:
    visible = workflow_runner._user_variables(  # noqa: SLF001
        {"safe": 1, "_engine": {"actions": {}}, "_engine_secret": "forged"}
    )

    assert dict(visible) == {"safe": 1}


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
async def test_root_input_reference_exposes_only_user_variables(tmp_path: Path) -> None:
    captured: list[Mapping[str, FrozenJsonValue]] = []

    class CaptureAction:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            value = inputs["value"]
            assert isinstance(value, Mapping)
            captured.append(value)
            return ActionResult()

    node = ActionNode(
        id="work", action_type="capture", next_node="end", inputs={"value": "$"}
    )
    repository = make_run(tmp_path, node, variables={"public": "visible"})
    registry = ActionRegistry()
    registry.register("capture", CaptureAction())

    run = await WorkflowRunner(repository, registry).resume("run")

    assert run.status is RunStatus.COMPLETED
    assert [dict(value) for value in captured] == [{"public": "visible"}]


@pytest.mark.parametrize("reference", ["$_engine", "$_engine_secret"])
@pytest.mark.asyncio
async def test_reserved_engine_input_reference_never_reaches_handler(
    tmp_path: Path, reference: str
) -> None:
    calls = 0

    class CaptureAction:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            nonlocal calls
            calls += 1
            return ActionResult()

    node = ActionNode(
        id="work", action_type="capture", next_node="end", inputs={"value": reference}
    )
    repository = make_run(tmp_path, node, variables={"public": "visible"})
    registry = ActionRegistry()
    registry.register("capture", CaptureAction())

    run = await WorkflowRunner(repository, registry).resume("run")

    assert run.status is RunStatus.FAILED
    assert calls == 0
    failure = repository.list_events("run")[-1]
    assert failure.payload["message"] == "required input was not found"
    assert "_engine" not in repr(failure.payload)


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

    await WorkflowRunner(repository, registry, sleep=sleep, clock=lambda: 1000.0).resume("run")

    run = repository.get_run("run")
    assert action.attempts == 2
    assert action.inputs == {"literal": {"items": (1,)}, "selected": 7, "money": "$5"}
    assert run.status is RunStatus.COMPLETED
    assert run.current_node == "end"
    assert run.variables["answer"] == 42
    assert run.revision == 6
    assert delays == [0.5]
    events = repository.list_events("run")
    assert [event.event_type for event in events] == [
        "run.started",
        "action.claimed",
        "action.failed",
        "action.claimed",
        "action.completed",
        "run.completed",
    ]
    assert events[4].payload["node"] == "work"
    assert events[4].payload["attempt"] == 2
    assert events[4].payload["evidence"] == ("memory://proof",)
    assert isinstance(events[1].payload["claim_id"], str)
    assert events[1].payload["claim_id"] != events[3].payload["claim_id"]
    assert run.variables["_engine"]["actions"]["work"] == {  # type: ignore[index]
        "attempts_used": 2,
        "completed": True,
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

    await WorkflowRunner(repository, registry, sleep=sleep, clock=lambda: 1000.0).resume("run")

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

    await WorkflowRunner(repository, registry, sleep=sleep, clock=lambda: 1000.0).resume("run")

    assert delays == [2, 6]
    assert repository.get_run("run").revision == 7
    assert [
        event.payload["attempt"]
        for event in repository.list_events("run")
        if event.event_type == "action.failed"
    ] == [1, 2, 3]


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
async def test_oversized_action_input_index_is_durable_missing_value(tmp_path: Path) -> None:
    action = FlakyAction()
    node = ActionNode(
        id="work",
        action_type="test.flaky",
        next_node="end",
        inputs={"x": "$items." + "9" * 5_000},
    )
    repository = make_run(tmp_path, node, variables={"items": ["first"]})
    registry = ActionRegistry()
    registry.register("test.flaky", action)

    run = await WorkflowRunner(repository, registry).resume("run")

    assert run.status is RunStatus.FAILED
    assert action.attempts == 0
    failure = repository.list_events("run")[-1]
    assert failure.payload["error_type"] == "MissingValue"
    assert failure.payload["message"] == "required input was not found"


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
async def test_cancelled_action_is_checkpointed_for_review_then_propagated(tmp_path: Path) -> None:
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
    assert run.status is RunStatus.NEEDS_REVIEW
    assert run.current_node == "work"
    assert [event.event_type for event in repository.list_events("run")] == [
        "run.started",
        "action.claimed",
        "action.claim_uncertain",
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
async def test_condition_node_executes_without_action_invocation(tmp_path: Path) -> None:
    node = ConditionNode(
        id="choose",
        condition=Condition(path="value", operator="exists"),
        when_true="end",
        when_false="end",
    )
    repository = make_run(tmp_path, node)

    await WorkflowRunner(repository, ActionRegistry()).resume("run")

    run = repository.get_run("run")
    assert run.status is RunStatus.COMPLETED
    assert repository.list_events("run")[-2].event_type == "condition.evaluated"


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


@pytest.mark.asyncio
async def test_concurrent_runners_invoke_handler_once_and_mark_claim_uncertain(
    tmp_path: Path,
) -> None:
    entered = asyncio.Event()
    release = asyncio.Event()

    class BlockingAction:
        def __init__(self) -> None:
            self.invocations = 0

        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            self.invocations += 1
            entered.set()
            await release.wait()
            return ActionResult(outputs={"side_effect": 1})

    node = ActionNode(id="work", action_type="block", next_node="end")
    repository = make_run(tmp_path, node)
    action = BlockingAction()
    registry = ActionRegistry()
    registry.register("block", action)
    first = asyncio.create_task(WorkflowRunner(repository, registry).resume("run"))
    await entered.wait()

    reviewed = await WorkflowRunner(repository, registry).resume("run")
    assert reviewed.status is RunStatus.NEEDS_REVIEW
    assert action.invocations == 1
    assert repository.list_events("run")[-1].event_type == "action.claim_uncertain"

    release.set()
    with pytest.raises(ConcurrentRunUpdate):
        await first
    assert action.invocations == 1
    assert repository.get_run("run").status is RunStatus.NEEDS_REVIEW


@pytest.mark.asyncio
async def test_cancellation_during_handler_marks_claim_uncertain(tmp_path: Path) -> None:
    entered = asyncio.Event()

    class BlockingAction:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            entered.set()
            await asyncio.Event().wait()
            return ActionResult()

    node = ActionNode(id="work", action_type="block", next_node="end")
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    registry.register("block", BlockingAction())
    task = asyncio.create_task(WorkflowRunner(repository, registry).resume("run"))
    await entered.wait()
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    run = repository.get_run("run")
    assert run.status is RunStatus.NEEDS_REVIEW
    assert [event.event_type for event in repository.list_events("run")] == [
        "run.started",
        "action.claimed",
        "action.claim_uncertain",
    ]


@pytest.mark.asyncio
async def test_cancellation_during_backoff_preserves_retry_budget(tmp_path: Path) -> None:
    sleeping = asyncio.Event()

    class FailThenSucceed:
        def __init__(self) -> None:
            self.invocations = 0

        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            self.invocations += 1
            if self.invocations == 1:
                raise RuntimeError("retry")
            return ActionResult()

    async def blocked_sleep(delay: float) -> None:
        sleeping.set()
        await asyncio.Event().wait()

    node = ActionNode(
        id="work",
        action_type="retry",
        next_node="end",
        retry=RetryPolicy(max_attempts=2, delay_seconds=1),
    )
    repository = make_run(tmp_path, node)
    action = FailThenSucceed()
    registry = ActionRegistry()
    registry.register("retry", action)
    task = asyncio.create_task(
        WorkflowRunner(repository, registry, sleep=blocked_sleep).resume("run")
    )
    await sleeping.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert repository.get_run("run").status is RunStatus.WAITING

    await WorkflowRunner(repository, registry).resume("run")

    assert action.invocations == 2
    events = repository.list_events("run")
    assert [
        event.payload["attempt"]
        for event in events
        if event.event_type in {"action.claimed", "action.failed", "action.completed"}
    ] == [1, 1, 2, 2]
    assert repository.get_run("run").status is RunStatus.COMPLETED


@pytest.mark.asyncio
async def test_cancelled_backoff_deadline_survives_resume(tmp_path: Path) -> None:
    clock_value = [1000.0]
    first_sleeping = asyncio.Event()
    delays: list[float] = []

    class FailThenSucceed:
        def __init__(self) -> None:
            self.invocations = 0

        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            self.invocations += 1
            if self.invocations == 1:
                raise RuntimeError("retry")
            return ActionResult()

    async def blocked_sleep(delay: float) -> None:
        delays.append(delay)
        first_sleeping.set()
        await asyncio.Event().wait()

    node = ActionNode(
        id="work",
        action_type="retry",
        next_node="end",
        retry=RetryPolicy(max_attempts=2, delay_seconds=10),
    )
    repository = make_run(tmp_path, node)
    action = FailThenSucceed()
    registry = ActionRegistry()
    registry.register("retry", action)
    task = asyncio.create_task(
        WorkflowRunner(
            repository, registry, sleep=blocked_sleep, clock=lambda: clock_value[0]
        ).resume("run")
    )
    await first_sleeping.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    state = repository.get_run("run").variables["_engine"]["actions"]["work"]  # type: ignore[index]
    assert state["retry_not_before"] == 1010.0  # type: ignore[index]
    assert delays == [10.0]

    resumed_delays: list[float] = []

    async def advancing_sleep(delay: float) -> None:
        resumed_delays.append(delay)
        clock_value[0] += delay

    await WorkflowRunner(
        repository, registry, sleep=advancing_sleep, clock=lambda: clock_value[0]
    ).resume("run")

    assert resumed_delays == [10.0]
    assert action.invocations == 2
    assert repository.get_run("run").status is RunStatus.COMPLETED


@pytest.mark.asyncio
async def test_elapsed_retry_deadline_does_not_sleep(tmp_path: Path) -> None:
    clock_value = [1000.0]
    sleeping = asyncio.Event()

    class AlwaysFails:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            raise RuntimeError("retry")

    async def blocked_sleep(delay: float) -> None:
        sleeping.set()
        await asyncio.Event().wait()

    node = ActionNode(
        id="work",
        action_type="retry",
        next_node="end",
        retry=RetryPolicy(max_attempts=2, delay_seconds=5),
    )
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    registry.register("retry", AlwaysFails())
    task = asyncio.create_task(
        WorkflowRunner(
            repository, registry, sleep=blocked_sleep, clock=lambda: clock_value[0]
        ).resume("run")
    )
    await sleeping.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    clock_value[0] = 2000.0
    sleeps: list[float] = []

    async def sleep(delay: float) -> None:
        sleeps.append(delay)

    await WorkflowRunner(
        repository, registry, sleep=sleep, clock=lambda: clock_value[0]
    ).resume("run")
    assert sleeps == []


@pytest.mark.asyncio
async def test_cancelled_handler_race_preserves_cancelled_error(tmp_path: Path) -> None:
    entered = asyncio.Event()

    class BlockingAction:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            entered.set()
            await asyncio.Event().wait()
            return ActionResult()

    node = ActionNode(id="work", action_type="block", next_node="end")
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    registry.register("block", BlockingAction())
    first = asyncio.create_task(WorkflowRunner(repository, registry).resume("run"))
    await entered.wait()
    reviewed = await WorkflowRunner(repository, registry).resume("run")
    assert reviewed.status is RunStatus.NEEDS_REVIEW
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first


@pytest.mark.asyncio
async def test_backoff_recording_error_does_not_replace_cancellation(tmp_path: Path) -> None:
    sleeping = asyncio.Event()

    class FailingAction:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            raise RuntimeError("retry")

    class InterruptFailingRepository:
        def __getattr__(self, name: str):  # type: ignore[no-untyped-def]
            return getattr(repository, name)

        def transition_with_event(self, *args: object, **kwargs: object):  # type: ignore[no-untyped-def]
            if len(args) > 5 and args[5] == "run.interrupted":
                raise RuntimeError("database unavailable")
            return repository.transition_with_event(*args, **kwargs)  # type: ignore[arg-type]

    async def blocked_sleep(delay: float) -> None:
        sleeping.set()
        await asyncio.Event().wait()

    node = ActionNode(
        id="work",
        action_type="fail",
        next_node="end",
        retry=RetryPolicy(max_attempts=2, delay_seconds=1),
    )
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    registry.register("fail", FailingAction())
    task = asyncio.create_task(
        WorkflowRunner(InterruptFailingRepository(), registry, sleep=blocked_sleep).resume("run")  # type: ignore[arg-type]
    )
    await sleeping.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.asyncio
async def test_retry_schedule_overflow_fails_and_clears_claim(tmp_path: Path) -> None:
    class AlwaysFails:
        async def execute(
            self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
        ) -> ActionResult:
            raise RuntimeError("private failure")

    async def immediate_sleep(delay: float) -> None:
        return None

    node = ActionNode(
        id="work",
        action_type="fail",
        next_node="end",
        retry=RetryPolicy(
            max_attempts=3,
            delay_seconds=1e308,
            backoff_multiplier=1e308,
        ),
    )
    repository = make_run(tmp_path, node)
    registry = ActionRegistry()
    registry.register("fail", AlwaysFails())

    run = await WorkflowRunner(
        repository, registry, sleep=immediate_sleep, clock=lambda: 0.0
    ).resume("run")

    assert run.status is RunStatus.FAILED
    state = run.variables["_engine"]["actions"]["work"]  # type: ignore[index]
    assert state == {"attempts_used": 2}
    final_event = repository.list_events("run")[-1]
    assert final_event.payload["error_type"] == "RetrySchedule"
    assert final_event.payload["message"] == "action retry schedule is invalid"
    assert "private failure" not in repr(final_event.payload)
