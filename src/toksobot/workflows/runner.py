"""Durable action and bounded control-flow execution."""

import asyncio
import math
import re
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from contextlib import suppress
from types import MappingProxyType
from uuid import uuid4

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import (
    ActionNode,
    ConditionNode,
    EndNode,
    FrozenJsonValue,
    JsonValue,
    LoopNode,
    RunStatus,
    WorkflowDefinition,
    freeze_json,
)
from toksobot.workflows.repositories import WorkflowRepository, WorkflowRun
from toksobot.workflows.values import (
    MissingValue,
    PathSyntaxError,
    evaluate_condition,
    resolve_value,
)

_TERMINAL = frozenset({RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED})
_MAX_ERROR_TYPE = 64


class _UnknownAction(KeyError):
    pass


class _InvalidActionResult(TypeError):
    pass


class WorkflowRunner:
    def __init__(
        self,
        repository: WorkflowRepository,
        registry: ActionRegistry,
        *,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock: Callable[[], float] = time.time,
        step_limit: int | None = None,
    ) -> None:
        if step_limit is not None:
            if type(step_limit) is not int:
                raise TypeError("step_limit must be an integer")
            if step_limit < 1:
                raise ValueError("step_limit must be at least 1")
        self._repository = repository
        self._registry = registry
        self._sleep = sleep
        self._clock = clock
        self._step_limit = step_limit

    async def resume(self, run_id: str) -> WorkflowRun:
        run = self._repository.get_run(run_id)
        definition = self._repository.get_definition(run.workflow_id, run.workflow_version)
        if run.status in _TERMINAL or run.status is RunStatus.NEEDS_REVIEW:
            raise ValueError(f"cannot resume run in {run.status.value} status")
        if run.status is RunStatus.QUEUED:
            run = self._transition(run, RunStatus.RUNNING, "run.started", {})
        elif run.status is RunStatus.WAITING:
            run = self._transition(run, RunStatus.RUNNING, "run.resumed", {})
        elif run.status is not RunStatus.RUNNING:
            raise ValueError(f"cannot resume run in {run.status.value} status")

        transitions = 0
        try:
            while run.status is RunStatus.RUNNING:
                node = definition.nodes[run.current_node]
                if isinstance(node, EndNode):
                    return self._transition(run, RunStatus.COMPLETED, "run.completed", {})
                if isinstance(node, ConditionNode):
                    result = evaluate_condition(run.variables, node.condition)
                    selected = node.when_true if result else node.when_false
                    run = self._transition(
                        run, RunStatus.RUNNING, "condition.evaluated",
                        {"node": node.id, "operator": node.condition.operator,
                         "result": result, "selected": selected},
                        current_node=selected,
                    )
                elif isinstance(node, LoopNode):
                    run = self._execute_loop(run, node, definition)
                else:
                    previous_node = run.current_node
                    run = await self._execute_action(run, node)
                    if run.status is RunStatus.RUNNING and run.current_node == previous_node:
                        continue
                transitions += 1
                if (
                    run.status is RunStatus.RUNNING
                    and self._step_limit is not None
                    and transitions >= self._step_limit
                ):
                    return self._transition(
                        run, RunStatus.WAITING, "run.waiting", {"node": run.current_node}
                    )
            return run
        except asyncio.CancelledError:
            # Cancellation remains observable even if another worker won the CAS.
            with suppress(Exception):
                self._transition(
                    run, RunStatus.WAITING, "run.interrupted", {"node": run.current_node}
                )
            raise

    async def _execute_action(self, run: WorkflowRun, node: ActionNode) -> WorkflowRun:
        while True:
            execution_identity = _loop_execution_identity(run)
            attempts_used, in_flight, retry_not_before = _action_state(run, node.id)
            if in_flight is not None:
                return self._transition(
                    run,
                    RunStatus.NEEDS_REVIEW,
                    "action.claim_uncertain",
                    {
                        "node": node.id,
                        "attempt": attempts_used,
                        "claim_id": in_flight,
                        **execution_identity,
                    },
                )
            if retry_not_before is not None:
                remaining = max(0.0, retry_not_before - self._clock())
                if remaining > 0:
                    try:
                        await self._sleep(remaining)
                    except asyncio.CancelledError:
                        with suppress(Exception):
                            self._transition(
                                run,
                                RunStatus.WAITING,
                                "run.interrupted",
                                {"node": node.id},
                            )
                        raise
            if attempts_used >= node.retry.max_attempts:
                return self._transition(
                    run,
                    RunStatus.FAILED,
                    "action.failed",
                    {
                        "node": node.id,
                        "attempt": attempts_used,
                        "error_type": "RetryLimit",
                        "message": "action retry budget was exhausted",
                        **execution_identity,
                    },
                )

            attempt = attempts_used + 1
            claim_id = str(uuid4())
            run = self._transition(
                run,
                RunStatus.RUNNING,
                "action.claimed",
                {
                    "node": node.id,
                    "attempt": attempt,
                    "claim_id": claim_id,
                    **execution_identity,
                },
                variables=_action_variables(run, node.id, attempt, claim_id),
            )
            try:
                user_variables = _user_variables(run.variables)
                inputs = _resolve_inputs(node.inputs, user_variables)
                try:
                    handler = self._registry.resolve(node.action_type)
                except KeyError as error:
                    raise _UnknownAction from error
                context = ActionContext(
                    run_id=run.run_id,
                    workflow_id=run.workflow_id,
                    workflow_version=run.workflow_version,
                    variables=user_variables,
                )
                async with asyncio.timeout(node.timeout_seconds):
                    result = await handler.execute(context, inputs)
                if not isinstance(result, ActionResult):
                    raise _InvalidActionResult
            except asyncio.CancelledError:
                with suppress(Exception):
                    self._transition(
                        run,
                        RunStatus.NEEDS_REVIEW,
                        "action.claim_uncertain",
                        {
                            "node": node.id,
                            "attempt": attempt,
                            "claim_id": claim_id,
                            **execution_identity,
                        },
                    )
                raise
            except Exception as error:
                status = (
                    RunStatus.FAILED
                    if attempt >= node.retry.max_attempts
                    else RunStatus.RUNNING
                )
                error_type = _error_type(error)
                error_message = _error_message(error)
                retry_not_before = None
                if status is RunStatus.RUNNING:
                    try:
                        delay = (
                            node.retry.delay_seconds
                            * node.retry.backoff_multiplier ** (attempt - 1)
                        )
                        retry_not_before = self._clock() + delay
                    except OverflowError:
                        retry_not_before = None
                    if retry_not_before is None or not math.isfinite(retry_not_before):
                        status = RunStatus.FAILED
                        retry_not_before = None
                        error_type = "RetrySchedule"
                        error_message = "action retry schedule is invalid"
                run = self._transition(
                    run,
                    status,
                    "action.failed",
                    {
                        "node": node.id,
                        "attempt": attempt,
                        "error_type": error_type,
                        "message": error_message,
                        **execution_identity,
                    },
                    variables=_action_variables(
                        run, node.id, attempt, None, retry_not_before=retry_not_before
                    ),
                )
                if status is RunStatus.FAILED:
                    return run
                continue

            completed_variables: dict[str, JsonValue] = dict(result.outputs)
            completed_variables.update(_completed_action_variables(run, node.id, attempt))
            return self._transition(
                run,
                RunStatus.RUNNING,
                "action.completed",
                {
                    "node": node.id,
                    "attempt": attempt,
                    "evidence": result.evidence,
                    **execution_identity,
                },
                current_node=node.next_node,
                variables=completed_variables,
            )

    def _execute_loop(
        self, run: WorkflowRun, node: LoopNode, definition: WorkflowDefinition
    ) -> WorkflowRun:
        frame = _loop_frame(run, node.id)
        if frame is None:
            try:
                resolved = resolve_value(run.variables, node.items_path)
            except MissingValue:
                return self._transition(
                    run, RunStatus.NEEDS_REVIEW, "loop.invalid_items", {"node": node.id}
                )
            if not isinstance(resolved, Sequence) or isinstance(
                resolved, (str, bytes, bytearray, Mapping)
            ):
                return self._transition(
                    run, RunStatus.NEEDS_REVIEW, "loop.invalid_items", {"node": node.id}
                )
            items = tuple(resolved)
            if len(items) > node.max_iterations:
                variables = _loop_variables(
                    run,
                    node.id,
                    {"items": items, "next_index": 0, "active": False, "completed": False},
                )
                return self._transition(
                    run, RunStatus.NEEDS_REVIEW, "loop.limit_exceeded",
                    {"node": node.id, "count": len(items), "max_iterations": node.max_iterations},
                    variables=variables,
                )
            frame = {"items": items, "next_index": 0, "active": True, "completed": False}

        frame_items = frame["items"]
        next_index = frame["next_index"]
        if not isinstance(frame_items, Sequence) or type(next_index) is not int:
            raise ValueError("invalid durable loop frame")
        if next_index >= len(frame_items):
            completed = dict(frame)
            completed.update({"active": False, "completed": True})
            return self._transition(
                run, RunStatus.RUNNING, "loop.completed",
                {"node": node.id, "count": len(frame_items)}, current_node=node.next_node,
                variables=_loop_variables(run, node.id, completed),
            )
        started = dict(frame)
        started.update({"index": next_index, "next_index": next_index + 1, "active": True})
        transition_variables: dict[str, JsonValue] = dict(
            _loop_variables(run, node.id, started)
        )
        transition_variables[node.item_name] = frame_items[next_index]
        transition_variables["_engine"] = _clear_loop_action_states(
            transition_variables["_engine"], node, definition
        )
        return self._transition(
            run, RunStatus.RUNNING, "loop.iteration.started",
            {"node": node.id, "index": next_index, "count": len(frame_items)},
            current_node=node.body_node, variables=transition_variables,
        )

    def _transition(
        self,
        run: WorkflowRun,
        status: RunStatus,
        event_type: str,
        payload: Mapping[str, JsonValue],
        *,
        current_node: str | None = None,
        variables: Mapping[str, JsonValue] | None = None,
    ) -> WorkflowRun:
        updated, _ = self._repository.transition_with_event(
            run.run_id,
            run.revision,
            current_node or run.current_node,
            status,
            variables or {},
            event_type,
            payload,
        )
        return updated


def _resolve_inputs(
    inputs: Mapping[str, JsonValue], variables: Mapping[str, JsonValue]
) -> Mapping[str, FrozenJsonValue]:
    resolved: dict[str, FrozenJsonValue] = {}
    for key, value in inputs.items():
        if isinstance(value, str) and value.startswith("$$"):
            resolved[key] = value[1:]
        elif isinstance(value, str) and value.startswith("$"):
            resolved[key] = freeze_json(resolve_value(variables, value[1:]))
        else:
            resolved[key] = freeze_json(value)
    return MappingProxyType(resolved)


def _freeze_mapping(values: Mapping[str, JsonValue]) -> Mapping[str, FrozenJsonValue]:
    return MappingProxyType({key: freeze_json(value) for key, value in values.items()})


def _user_variables(values: Mapping[str, JsonValue]) -> Mapping[str, FrozenJsonValue]:
    return _freeze_mapping(
        {key: value for key, value in values.items() if not key.startswith("_engine")}
    )


def _loop_execution_identity(run: WorkflowRun) -> dict[str, JsonValue]:
    engine = run.variables.get("_engine", {})
    if not isinstance(engine, Mapping):
        raise ValueError("invalid durable engine state")
    loops = engine.get("loops", {})
    if not isinstance(loops, Mapping):
        raise ValueError("invalid durable loop state")
    active: list[tuple[str, int]] = []
    for loop_id, value in loops.items():
        if not isinstance(loop_id, str) or not isinstance(value, Mapping):
            raise ValueError("invalid durable loop frame")
        if value.get("active") is True:
            index = value.get("index")
            if type(index) is not int or index < 0:
                raise ValueError("invalid durable loop index")
            active.append((loop_id, index))
    if not active:
        return {}
    if len(active) != 1:
        raise ValueError("ambiguous durable loop state")
    loop_id, loop_index = active[0]
    return {"loop_id": loop_id, "loop_index": loop_index}


def _loop_frame(run: WorkflowRun, loop_id: str) -> Mapping[str, JsonValue] | None:
    engine = run.variables.get("_engine", {})
    if not isinstance(engine, Mapping):
        raise ValueError("invalid durable engine state")
    loops = engine.get("loops", {})
    if not isinstance(loops, Mapping):
        raise ValueError("invalid durable loop state")
    frame = loops.get(loop_id)
    if frame is None:
        return None
    if not isinstance(frame, Mapping):
        raise ValueError("invalid durable loop frame")
    return frame


def _loop_variables(
    run: WorkflowRun, loop_id: str, frame: Mapping[str, JsonValue]
) -> Mapping[str, JsonValue]:
    engine_value = run.variables.get("_engine", {})
    engine = dict(engine_value) if isinstance(engine_value, Mapping) else {}
    loops_value = engine.get("loops", {})
    loops = dict(loops_value) if isinstance(loops_value, Mapping) else {}
    loops[loop_id] = dict(frame)
    engine["loops"] = loops
    return {"_engine": engine}


def _clear_loop_action_states(
    engine_value: JsonValue, loop: LoopNode, definition: WorkflowDefinition
) -> JsonValue:
    engine = dict(engine_value) if isinstance(engine_value, Mapping) else {}
    actions_value = engine.get("actions", {})
    actions = dict(actions_value) if isinstance(actions_value, Mapping) else {}
    current = loop.body_node
    while True:
        actions.pop(current, None)
        if current == loop.body_exit_node:
            break
        body_node = definition.nodes[current]
        if not isinstance(body_node, ActionNode):
            raise ValueError("invalid loop body")
        current = body_node.next_node
    engine["actions"] = actions
    return engine


def _action_state(run: WorkflowRun, node_id: str) -> tuple[int, str | None, float | None]:
    engine = run.variables.get("_engine", {})
    if not isinstance(engine, Mapping):
        raise ValueError("invalid durable engine state")
    actions = engine.get("actions", {})
    if not isinstance(actions, Mapping):
        raise ValueError("invalid durable action state")
    state = actions.get(node_id, {})
    if not isinstance(state, Mapping):
        raise ValueError("invalid durable node action state")
    attempts = state.get("attempts_used", 0)
    if type(attempts) is not int or attempts < 0:
        raise ValueError("invalid durable attempt count")
    claim = state.get("in_flight")
    if claim is not None and (not isinstance(claim, str) or not claim):
        raise ValueError("invalid durable action claim")
    deadline_value = state.get("retry_not_before")
    if deadline_value is None:
        deadline = None
    elif isinstance(deadline_value, bool) or not isinstance(deadline_value, (int, float)):
        raise ValueError("invalid durable retry deadline")
    else:
        deadline = float(deadline_value)
        if not math.isfinite(deadline):
            raise ValueError("invalid durable retry deadline")
    return attempts, claim, deadline


def _action_variables(
    run: WorkflowRun,
    node_id: str,
    attempts: int,
    claim_id: str | None,
    *,
    retry_not_before: float | None = None,
) -> Mapping[str, JsonValue]:
    engine_value = run.variables.get("_engine", {})
    engine = dict(engine_value) if isinstance(engine_value, Mapping) else {}
    actions_value = engine.get("actions", {})
    actions = dict(actions_value) if isinstance(actions_value, Mapping) else {}
    state: dict[str, JsonValue] = {"attempts_used": attempts}
    if claim_id is not None:
        state["in_flight"] = claim_id
    if retry_not_before is not None:
        state["retry_not_before"] = retry_not_before
    actions[node_id] = state
    engine["actions"] = actions
    return {"_engine": engine}


def _completed_action_variables(
    run: WorkflowRun, node_id: str, attempts: int
) -> Mapping[str, JsonValue]:
    variables = dict(_action_variables(run, node_id, attempts, None))
    engine = dict(variables["_engine"])  # type: ignore[arg-type]
    actions = dict(engine["actions"])  # type: ignore[arg-type]
    actions[node_id] = {"attempts_used": attempts, "completed": True}
    engine["actions"] = actions
    return {"_engine": engine}


def _error_type(error: Exception) -> str:
    if isinstance(error, TimeoutError):
        return "TimeoutError"
    if isinstance(error, _UnknownAction):
        return "KeyError"
    if isinstance(error, _InvalidActionResult):
        return "TypeError"
    sanitized = re.sub(r"[^A-Za-z0-9_]", "_", type(error).__name__)
    return (sanitized or "Exception")[:_MAX_ERROR_TYPE]


def _error_message(error: Exception) -> str:
    if isinstance(error, TimeoutError):
        return "action timed out"
    if isinstance(error, MissingValue):
        return "required input was not found"
    if isinstance(error, PathSyntaxError):
        return "input path is invalid"
    if isinstance(error, _UnknownAction):
        return "action type is not registered"
    if isinstance(error, _InvalidActionResult):
        return "action returned an invalid result"
    return "action execution failed"
