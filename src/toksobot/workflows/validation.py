"""Deterministic structural validation for workflow definitions.

Task 3 validates node identity, explicit route targets, the entry target, and the
presence of an end node. Reachability and loop body-exit semantics are later scope.
"""

from dataclasses import dataclass

from toksobot.workflows.models import (
    ActionNode,
    ConditionNode,
    EndNode,
    LoopNode,
    WorkflowDefinition,
)


@dataclass(frozen=True, slots=True)
class WorkflowValidationError(ValueError):
    """One or more deterministic workflow validation diagnostics."""

    errors: tuple[str, ...]

    def __str__(self) -> str:
        return "; ".join(self.errors)


def _routes(node: object) -> tuple[str, ...]:
    if isinstance(node, ActionNode):
        return (node.next_node,)
    if isinstance(node, ConditionNode):
        return (node.when_true, node.when_false)
    if isinstance(node, LoopNode):
        return (node.body_node, node.next_node)
    return ()


def validate_workflow(workflow: WorkflowDefinition) -> None:
    """Validate the Task 3 structural graph contract or raise all errors."""
    errors: list[str] = []
    if workflow.entry_node not in workflow.nodes:
        errors.append(f"entry node '{workflow.entry_node}' does not exist")

    for key, node in workflow.nodes.items():
        if key != node.id:
            errors.append(f"node key '{key}' does not match id '{node.id}'")
        for target in _routes(node):
            if target not in workflow.nodes:
                errors.append(f"node '{node.id}' routes to missing node '{target}'")

    if not any(isinstance(node, EndNode) for node in workflow.nodes.values()):
        errors.append("workflow must contain an end node")

    if errors:
        raise WorkflowValidationError(tuple(errors))
