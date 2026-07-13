"""Deterministic structural validation for workflow definitions.

Validation includes the deliberately bounded Task 7 loop-body shape. Loop bodies
are action-only deterministic chains; nested or overlapping loop bodies are rejected.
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
        return (node.body_node, node.body_exit_node, node.next_node)
    return ()


def reachable_node_ids(workflow: WorkflowDefinition) -> frozenset[str]:
    """Return every node reachable from the definition entry through declared routes."""
    reachable: set[str] = set()
    pending = [workflow.entry_node]
    while pending:
        node_id = pending.pop()
        if node_id in reachable or node_id not in workflow.nodes:
            continue
        reachable.add(node_id)
        pending.extend(_routes(workflow.nodes[node_id]))
    return frozenset(reachable)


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

    claimed_body_nodes: set[str] = set()
    for loop in (node for node in workflow.nodes.values() if isinstance(node, LoopNode)):
        if any(target not in workflow.nodes for target in (loop.body_node, loop.body_exit_node)):
            continue
        current_id = loop.body_node
        body_nodes: set[str] = set()
        while True:
            if current_id in body_nodes:
                errors.append(f"loop '{loop.id}' body does not reach exit '{loop.body_exit_node}'")
                break
            current = workflow.nodes[current_id]
            if isinstance(current, LoopNode):
                errors.append(f"loop '{loop.id}' nested loops are not supported")
                break
            if not isinstance(current, ActionNode):
                errors.append(f"loop '{loop.id}' body node '{current_id}' must be an action")
                break
            body_nodes.add(current_id)
            if current_id == loop.body_exit_node:
                if current.next_node != loop.id:
                    errors.append(
                        f"loop '{loop.id}' exit '{current_id}' must route to '{loop.id}'"
                    )
                break
            if current.next_node not in workflow.nodes:
                break
            current_id = current.next_node
        overlap = body_nodes & claimed_body_nodes
        if overlap:
            errors.append(f"loop '{loop.id}' body overlaps another loop body")
        claimed_body_nodes.update(body_nodes)

    if not errors:
        states: dict[str, int] = {}
        cycle_nodes: set[str] = set()
        entry_reaches_end = False
        stack = [(workflow.entry_node, False)]
        while stack:
            node_id, exiting = stack.pop()
            if exiting:
                states[node_id] = 2
                continue
            state = states.get(node_id, 0)
            if state == 1:
                cycle_nodes.add(node_id)
                continue
            if state == 2:
                continue
            states[node_id] = 1
            node = workflow.nodes[node_id]
            if isinstance(node, EndNode):
                entry_reaches_end = True
                states[node_id] = 2
                continue
            if node_id in claimed_body_nodes:
                states[node_id] = 2
                continue
            routes = (node.next_node,) if isinstance(node, LoopNode) else _routes(node)
            stack.append((node_id, True))
            for target in reversed(routes):
                if states.get(target) == 1:
                    cycle_nodes.add(target)
                elif states.get(target, 0) == 0:
                    stack.append((target, False))

        for node_id in sorted(cycle_nodes):
            errors.append(f"workflow entry path contains a control-flow cycle at node '{node_id}'")
        if not entry_reaches_end:
            errors.append("workflow entry node does not reach an end node")

    if errors:
        raise WorkflowValidationError(tuple(errors))
