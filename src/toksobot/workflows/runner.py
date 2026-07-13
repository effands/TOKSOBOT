"""Durable execution of action and end workflow nodes.

Task 6 deliberately leaves condition and loop evaluation to Task 7. Encountering
either control node moves the run to review instead of guessing a route.
"""

import asyncio
import re
from collections.abc import Awaitable, Callable, Mapping
from contextlib import suppress
from types import MappingProxyType

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import (
    ActionNode,
    ConditionNode,
    EndNode,
    FrozenJsonValue,
    JsonValue,
    LoopNode,
    RunStatus,
    freeze_json,
)
from toksobot.workflows.repositories import WorkflowRepository, WorkflowRun
from toksobot.workflows.values import MissingValue, PathSyntaxError, resolve_value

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
    ) -> None:
        self._repository = repository
        self._registry = registry
        self._sleep = sleep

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

        try:
            while run.status is RunStatus.RUNNING:
                node = definition.nodes[run.current_node]
                if isinstance(node, EndNode):
                    return self._transition(run, RunStatus.COMPLETED, "run.completed", {})
                if isinstance(node, (ConditionNode, LoopNode)):
                    return self._transition(
                        run,
                        RunStatus.NEEDS_REVIEW,
                        "node.unsupported",
                        {"node": node.id, "node_type": type(node).__name__},
                    )
                run = await self._execute_action(run, node)
            return run
        except asyncio.CancelledError:
            # Cancellation remains observable even if another worker won the CAS.
            with suppress(Exception):
                self._transition(
                    run, RunStatus.WAITING, "run.interrupted", {"node": run.current_node}
                )
            raise

    async def _execute_action(self, run: WorkflowRun, node: ActionNode) -> WorkflowRun:
        for attempt in range(1, node.retry.max_attempts + 1):
            try:
                inputs = _resolve_inputs(node.inputs, run.variables)
                try:
                    handler = self._registry.resolve(node.action_type)
                except KeyError as error:
                    raise _UnknownAction from error
                context = ActionContext(
                    run_id=run.run_id,
                    workflow_id=run.workflow_id,
                    workflow_version=run.workflow_version,
                    variables=_freeze_mapping(run.variables),
                )
                async with asyncio.timeout(node.timeout_seconds):
                    result = await handler.execute(context, inputs)
                if not isinstance(result, ActionResult):
                    raise _InvalidActionResult
            except asyncio.CancelledError:
                raise
            except Exception as error:
                status = (
                    RunStatus.FAILED
                    if attempt == node.retry.max_attempts
                    else RunStatus.RUNNING
                )
                run = self._transition(
                    run,
                    status,
                    "action.failed",
                    {
                        "node": node.id,
                        "attempt": attempt,
                        "error_type": _error_type(error),
                        "message": _error_message(error),
                    },
                )
                if status is RunStatus.FAILED:
                    return run
                delay = node.retry.delay_seconds * node.retry.backoff_multiplier ** (attempt - 1)
                await self._sleep(delay)
                continue

            return self._transition(
                run,
                RunStatus.RUNNING,
                "action.completed",
                {"node": node.id, "attempt": attempt, "evidence": result.evidence},
                current_node=node.next_node,
                variables=result.outputs,
            )
        raise AssertionError("bounded attempts must return")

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
