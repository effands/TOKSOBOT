# TOKSO BOT Durable Workflow Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a framework-independent, durable workflow engine with versioned templates, typed actions, safe conditions and loops, bounded retry/timeout policies, checkpoints, and resumable runs.

**Architecture:** Workflow definitions are immutable domain objects validated before persistence. Async action handlers are resolved through a registry, while a runner advances a deterministic graph and persists every material state transition through repository protocols. SQLite adapters provide local durability, but the domain and runner do not import Qt, ADB, TikTok, or Google Flow.

**Tech Stack:** Python 3.12, standard-library `asyncio`, `dataclasses`, `enum`, `json`, `sqlite3`, pytest, Ruff, mypy

---

## Scope Boundary

This milestone implements the workflow core only. It does not implement the visual builder, Android recorder, Google Flow actions, TikTok posting actions, or job scheduling across devices. Those later systems consume the interfaces created here.

## File Map

- `src/toksobot/workflows/models.py` — immutable workflow, node, policy, run, and event value objects.
- `src/toksobot/workflows/validation.py` — graph validation with deterministic diagnostics.
- `src/toksobot/workflows/values.py` — safe dotted-path value lookup and condition evaluation.
- `src/toksobot/workflows/actions.py` — async action protocol, execution context, result, and registry.
- `src/toksobot/workflows/repositories.py` — repository protocols and serialization helpers.
- `src/toksobot/workflows/sqlite_repository.py` — SQLite template/run/checkpoint/event persistence.
- `src/toksobot/workflows/runner.py` — async graph execution, retry, timeout, checkpoints, and resume.
- `tests/workflows/` — focused domain, persistence, and runner tests.
- `docs/ARCHITECTURE.md` — implemented workflow boundary.
- `docs/PROJECT_STATUS.md` — current verified state.
- `docs/WORK_LOG.md` — milestone history and evidence.

### Task 1: Correct the Integrated Handoff State

**Files:**
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`
- Modify: `AGENTS.md`
- Test: `tests/test_documentation.py`

- [ ] **Step 1: Write a failing documentation-state test**

```python
# Append to tests/test_documentation.py
def test_project_status_describes_integrated_main_branch() -> None:
    status = Path("docs/PROJECT_STATUS.md").read_text(encoding="utf-8")
    assert "Branch: `main`" in status
    assert "pushed to `origin/main`" in status
    assert "merge and push are pending" not in status
```

- [ ] **Step 2: Run the focused test and verify RED**

Run: `python -m pytest tests/test_documentation.py::test_project_status_describes_integrated_main_branch -v`

Expected: FAIL because the current handoff still describes the completed feature branch as pending integration.

- [ ] **Step 3: Correct the durable handoff**

Update `docs/PROJECT_STATUS.md` to state that milestone 1 is integrated at commit `9c0e8be` on `main` and pushed to `origin/main`. Preserve the redacted hardware and verification evidence.

Add a 2026-07-13 integration entry to `docs/WORK_LOG.md` recording the merge/push and worktree cleanup. Update `AGENTS.md` so the ordered reading list identifies both the completed device-fleet plan and this workflow-engine plan, with this plan marked current.

- [ ] **Step 4: Run documentation and full quality gates**

Run: `python -m pytest tests/test_documentation.py -v`

Expected: all documentation tests pass.

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q; python -m ruff check .; python -m mypy src`

Expected: all commands exit 0.

- [ ] **Step 5: Commit the corrected handoff**

```powershell
git add AGENTS.md docs/PROJECT_STATUS.md docs/WORK_LOG.md tests/test_documentation.py
git commit -m "docs: start durable workflow engine milestone"
```

### Task 2: Define Immutable Workflow Domain Models

**Files:**
- Create: `src/toksobot/workflows/__init__.py`
- Create: `src/toksobot/workflows/models.py`
- Create: `tests/workflows/test_models.py`

- [ ] **Step 1: Write failing model tests**

```python
# tests/workflows/test_models.py
from types import MappingProxyType

import pytest

from toksobot.workflows.models import (
    ActionNode,
    Condition,
    ConditionNode,
    EndNode,
    LoopNode,
    RetryPolicy,
    WorkflowDefinition,
)


def test_workflow_definition_defensively_freezes_nodes_and_metadata() -> None:
    nodes = {"finish": EndNode(id="finish")}
    metadata = {"source": "test"}
    workflow = WorkflowDefinition(
        workflow_id="wf-1", name="Example", version=1, entry_node="finish",
        nodes=nodes, metadata=metadata,
    )
    nodes.clear()
    metadata.clear()
    assert list(workflow.nodes) == ["finish"]
    assert workflow.metadata["source"] == "test"
    assert isinstance(workflow.nodes, MappingProxyType)


def test_retry_policy_rejects_unbounded_or_negative_values() -> None:
    with pytest.raises(ValueError, match="max_attempts"):
        RetryPolicy(max_attempts=0)
    with pytest.raises(ValueError, match="delay_seconds"):
        RetryPolicy(max_attempts=1, delay_seconds=-1)


def test_control_nodes_expose_explicit_routes() -> None:
    action = ActionNode(id="make", action_type="test.echo", next_node="check")
    condition = ConditionNode(
        id="check", condition=Condition(path="result.ok", operator="equals", expected=True),
        when_true="loop", when_false="finish",
    )
    loop = LoopNode(
        id="loop", items_path="products", item_name="product",
        body_node="make", body_exit_node="make", next_node="finish", max_iterations=100,
    )
    assert action.next_node == "check"
    assert condition.when_true == "loop"
    assert loop.max_iterations == 100
```

- [ ] **Step 2: Run tests and verify the workflow package is missing**

Run: `python -m pytest tests/workflows/test_models.py -v`

Expected: collection fails with `ModuleNotFoundError: No module named 'toksobot.workflows'`.

- [ ] **Step 3: Implement the immutable model layer**

The model boundary is responsible for durable value integrity, not graph semantics. It must:

- recursively copy JSON lists/tuples to tuples and JSON mappings to read-only mappings through a
  public `freeze_json()` helper; reject unsupported values and non-string JSON object keys;
- deep-freeze action input values, condition expected values, and workflow metadata values;
- require exact, non-boolean positive integers for attempts, iterations, and template versions;
  `schema_version` is independent, supports legacy version `1`, and defaults to current version `2`;
- require finite, non-boolean real values for delay, backoff, and timeout before applying bounds;
- runtime-check the four condition operators and require nonblank identifiers, names, action types,
  routes, paths, item names, and top-level mapping keys;
- reserve every user input or metadata key beginning with `_engine` for engine-owned state (values
  may still contain engine references used by later internal features);
- defensively proxy the node mapping without performing Task 3 graph/key-to-node validation; and
- runtime-check that `retry` is a `RetryPolicy`, `condition` is a `Condition`, and the outer
  `inputs`, `nodes`, and `metadata` containers are mappings; and
- make mapping-backed `ActionNode` and `WorkflowDefinition` use Python's true unhashable protocol
  (`__hash__ is None`) while preserving frozen dataclass equality.

```python
# src/toksobot/workflows/__init__.py
"""Framework-independent durable workflow engine."""
```

```python
# src/toksobot/workflows/models.py
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Literal

type JsonScalar = None | bool | int | float | str
type JsonValue = JsonScalar | list[JsonValue] | tuple[JsonValue, ...] | Mapping[str, JsonValue]
type FrozenJsonValue = JsonScalar | tuple[FrozenJsonValue, ...] | Mapping[str, FrozenJsonValue]


def freeze_json(value: object) -> FrozenJsonValue:
    """Recursively copy supported JSON values into their immutable representation."""
    # Validate scalars, reject non-finite floats, convert sequences to tuples, and recursively
    # copy string-keyed mappings into MappingProxyType. See the checked-in implementation/tests.
    ...


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    WAITING = "waiting"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int = 1
    delay_seconds: float = 0.0
    backoff_multiplier: float = 1.0

    def __post_init__(self) -> None:
        # Require an exact positive int plus finite, non-boolean bounded real values.
        ...


@dataclass(frozen=True, slots=True)
class Condition:
    path: str
    operator: Literal["equals", "not_equals", "exists", "not_exists"]
    expected: JsonValue = None

    def __post_init__(self) -> None:
        # Validate the path/operator at runtime and deep-freeze expected.
        ...


@dataclass(frozen=True, slots=True)
class ActionNode:
    id: str
    action_type: str
    next_node: str
    inputs: Mapping[str, JsonValue] = field(default_factory=dict)
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    timeout_seconds: float = 30.0

    def __post_init__(self) -> None:
        # Validate lexical fields, RetryPolicy type, finite positive timeout, and Mapping inputs;
        # reject blank/reserved keys and deep-freeze values. The class has __hash__ set to None.
        ...


@dataclass(frozen=True, slots=True)
class ConditionNode:
    id: str
    condition: Condition
    when_true: str
    when_false: str


@dataclass(frozen=True, slots=True)
class LoopNode:
    id: str
    items_path: str
    item_name: str
    body_node: str
    next_node: str
    max_iterations: int = 1000

    def __post_init__(self) -> None:
        if self.max_iterations < 1:
            raise ValueError("max_iterations must be at least 1")


@dataclass(frozen=True, slots=True)
class EndNode:
    id: str


type WorkflowNode = ActionNode | ConditionNode | LoopNode | EndNode


@dataclass(frozen=True, slots=True)
class WorkflowDefinition:
    workflow_id: str
    name: str
    version: int
    entry_node: str
    nodes: Mapping[str, WorkflowNode]
    metadata: Mapping[str, JsonValue] = field(default_factory=dict)
    schema_version: int = 2

    def __post_init__(self) -> None:
        # Validate lexical fields, exact positive version, schema_version in {1, 2}, Mapping containers,
        # node value types, and nonblank node keys; proxy nodes, reject blank/reserved metadata keys,
        # and deep-freeze metadata values. The class has __hash__ set to None.
        ...
```

- [ ] **Step 4: Run model tests and quality gates**

Run: `python -m pytest tests/workflows/test_models.py -v`

Expected: all model tests pass.

Run: `python -m ruff check src/toksobot/workflows tests/workflows; python -m mypy src`

Expected: both commands exit 0.

- [ ] **Step 5: Commit domain models**

```powershell
git add src/toksobot/workflows tests/workflows/test_models.py
git commit -m "feat: define immutable workflow domain"
```

### Task 3: Validate Graphs and Evaluate Safe Conditions

**Files:**
- Create: `src/toksobot/workflows/validation.py`
- Create: `src/toksobot/workflows/values.py`
- Create: `tests/workflows/test_validation.py`
- Create: `tests/workflows/test_values.py`

- [ ] **Step 1: Write failing graph and expression tests**

```python
# tests/workflows/test_validation.py
import pytest

from toksobot.workflows.models import ActionNode, EndNode, WorkflowDefinition
from toksobot.workflows.validation import WorkflowValidationError, validate_workflow


def test_validation_reports_missing_entry_and_route() -> None:
    workflow = WorkflowDefinition(
        workflow_id="bad", name="Bad", version=1, entry_node="missing",
        nodes={"start": ActionNode(id="start", action_type="test.echo", next_node="gone")},
    )
    with pytest.raises(WorkflowValidationError) as caught:
        validate_workflow(workflow)
    assert caught.value.errors == (
        "entry node 'missing' does not exist",
        "node 'start' routes to missing node 'gone'",
    )


def test_validation_accepts_reachable_end_node() -> None:
    workflow = WorkflowDefinition(
        workflow_id="ok", name="OK", version=1, entry_node="start",
        nodes={
            "start": ActionNode(id="start", action_type="test.echo", next_node="end"),
            "end": EndNode(id="end"),
        },
    )
    validate_workflow(workflow)
```

```python
# tests/workflows/test_values.py
import pytest

from toksobot.workflows.models import Condition
from toksobot.workflows.values import MissingValue, evaluate_condition, resolve_value


def test_resolve_value_reads_nested_mappings_and_list_indexes() -> None:
    data = {"products": [{"id": "p-1"}]}
    assert resolve_value(data, "products.0.id") == "p-1"


def test_missing_value_is_distinct_from_present_none() -> None:
    assert resolve_value({"value": None}, "value") is None
    with pytest.raises(MissingValue):
        resolve_value({}, "value")


def test_conditions_do_not_evaluate_code() -> None:
    data = {"result": {"ok": True}}
    assert evaluate_condition(data, Condition("result.ok", "equals", True)) is True
    assert evaluate_condition(data, Condition("result.missing", "not_exists")) is True
```

- [ ] **Step 2: Run the focused tests and verify RED**

Run: `python -m pytest tests/workflows/test_validation.py tests/workflows/test_values.py -v`

Expected: collection fails because both modules are missing.

- [ ] **Step 3: Implement deterministic validation and safe lookup**

```python
# src/toksobot/workflows/values.py
from collections.abc import Mapping, Sequence
from typing import Any

from toksobot.workflows.models import Condition


class MissingValue(LookupError):
    pass


def resolve_value(data: Any, path: str) -> Any:
    current = data
    for part in path.split("."):
        if isinstance(current, Mapping) and part in current:
            current = current[part]
        elif isinstance(current, Sequence) and not isinstance(current, (str, bytes)) and part.isdigit():
            try:
                current = current[int(part)]
            except IndexError as error:
                raise MissingValue(path) from error
        else:
            raise MissingValue(path)
    return current


def evaluate_condition(data: Any, condition: Condition) -> bool:
    try:
        value = resolve_value(data, condition.path)
        exists = True
    except MissingValue:
        value, exists = None, False
    if condition.operator == "exists":
        return exists
    if condition.operator == "not_exists":
        return not exists
    if not exists:
        return False
    if condition.operator == "equals":
        return value == condition.expected
    return value != condition.expected
```

```python
# src/toksobot/workflows/validation.py
from dataclasses import dataclass

from toksobot.workflows.models import ActionNode, ConditionNode, EndNode, LoopNode, WorkflowDefinition


@dataclass(frozen=True, slots=True)
class WorkflowValidationError(ValueError):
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
```

- [ ] **Step 4: Run focused and full workflow tests**

Run: `python -m pytest tests/workflows/test_validation.py tests/workflows/test_values.py -v`

Expected: all focused tests pass.

Run: `python -m ruff check .; python -m mypy src`

Expected: both commands exit 0.

- [ ] **Step 5: Commit validation and values**

```powershell
git add src/toksobot/workflows/validation.py src/toksobot/workflows/values.py tests/workflows
git commit -m "feat: validate workflow graphs safely"
```

### Task 4: Define Typed Async Actions and Registry

**Files:**
- Create: `src/toksobot/workflows/actions.py`
- Create: `tests/workflows/test_actions.py`

- [ ] **Step 1: Write failing registry and execution-context tests**

```python
# tests/workflows/test_actions.py
from collections.abc import Mapping

import pytest

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import FrozenJsonValue


class EchoAction:
    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult:
        return ActionResult(outputs={"echo": inputs["value"], "run": context.run_id})


@pytest.mark.asyncio
async def test_registry_resolves_and_executes_typed_action() -> None:
    registry = ActionRegistry()
    registry.register("test.echo", EchoAction())
    action = registry.resolve("test.echo")
    result = await action.execute(ActionContext("run-1", "wf-1", 1, {}), {"value": "hello"})
    assert result.outputs == {"echo": "hello", "run": "run-1"}


def test_registry_rejects_duplicate_and_unknown_actions() -> None:
    registry = ActionRegistry()
    registry.register("test.echo", EchoAction())
    with pytest.raises(ValueError, match="already registered"):
        registry.register("test.echo", EchoAction())
    with pytest.raises(KeyError, match="unknown action"):
        registry.resolve("missing")
```

- [ ] **Step 2: Run tests and verify the action module is missing**

Run: `python -m pytest tests/workflows/test_actions.py -v`

Expected: collection fails because `toksobot.workflows.actions` is missing.

- [ ] **Step 3: Implement the async action boundary**

```python
# src/toksobot/workflows/actions.py
from dataclasses import dataclass, field
from inspect import Parameter, getattr_static, iscoroutinefunction, isfunction, signature
from types import MappingProxyType
from typing import Mapping, Protocol

from toksobot.workflows.models import FrozenJsonValue


@dataclass(frozen=True, slots=True)
class ActionContext:
    run_id: str
    workflow_id: str
    workflow_version: int
    variables: Mapping[str, FrozenJsonValue]

    def __post_init__(self) -> None:
        object.__setattr__(self, "variables", MappingProxyType(dict(self.variables)))


@dataclass(frozen=True, slots=True)
class ActionResult:
    outputs: Mapping[str, FrozenJsonValue] = field(default_factory=dict)
    evidence: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "outputs", MappingProxyType(dict(self.outputs)))


class ActionHandler(Protocol):
    async def execute(
        self, context: ActionContext, inputs: Mapping[str, FrozenJsonValue]
    ) -> ActionResult: ...


class ActionRegistry:
    def __init__(self) -> None:
        self._actions: dict[str, ActionHandler] = {}

    def register(self, action_type: str, handler: ActionHandler) -> None:
        if action_type in self._actions:
            raise ValueError(f"action '{action_type}' is already registered")
        if isinstance(handler, type):
            raise TypeError("handler must provide a bound async execute method")
        raw = getattr_static(handler, "execute", _MISSING)
        class_raw = getattr_static(type(handler), "execute", _MISSING)
        if raw is not class_raw:
            raise TypeError("handler must provide a bound async execute method")
        if not isfunction(raw):
            raise TypeError("handler.execute must be a plain instance method")
        execute = raw.__get__(handler, type(handler))
        if not iscoroutinefunction(execute):
            raise TypeError("handler.execute must be an async function")
        parameters = tuple(signature(execute).parameters.values())
        if (
            len(parameters) != 2
            or tuple(parameter.name for parameter in parameters) != ("context", "inputs")
            or any(
                parameter.kind
                not in {Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD}
                for parameter in parameters
            )
        ):
            raise TypeError("handler.execute must accept exactly context and inputs")
        self._actions[action_type] = _RegisteredAction(execute)

    def resolve(self, action_type: str) -> ActionHandler:
        try:
            return self._actions[action_type]
        except KeyError as error:
            raise KeyError(f"unknown action '{action_type}'") from error
```

The durable plugin ABI is intentionally narrow: registration accepts a handler instance only when
`handler.execute` is its bound instance method, declared with `async def`, with exactly the two
positional parameters named `context` and `inputs`. Defaults on those two parameters are allowed.
Handler classes, properties/custom descriptors, static/class methods, `AsyncMock`,
`functools.partial`, callable objects, sync
methods/wrappers, variadic signatures, renamed parameters, and any additional parameters are
rejected. Static inspection never invokes a property or custom descriptor and never probes a
plugin-supplied object's descriptor attributes; `inspect.isfunction` must prove it is a plain
function before explicit binding. A frozen internal adapter captures the validated bound method, so
replacing `handler.execute` after registration cannot alter resolved execution. Registration
validates shape only; Task 6's invocation boundary must verify that the runtime return value is an
`ActionResult`.

`ActionContext` and `ActionResult` are explicitly unhashable and use recursive JSON-aware equality
for variables/outputs, preserving the distinction between boolean and numeric leaves.

- [ ] **Step 4: Add `pytest-asyncio` and run checks**

Add `pytest-asyncio>=0.25,<1` to the `dev` dependencies in `pyproject.toml`.

Run: `python -m pip install -e ".[dev]"; python -m pytest tests/workflows/test_actions.py -v`

Expected: action tests pass.

Run: `python -m ruff check .; python -m mypy src`

Expected: both commands exit 0.

- [ ] **Step 5: Commit typed actions**

```powershell
git add pyproject.toml src/toksobot/workflows/actions.py tests/workflows/test_actions.py
git commit -m "feat: add typed async workflow actions"
```

### Task 5: Persist Versioned Templates and Durable Runs in SQLite

**Files:**
- Create: `src/toksobot/workflows/repositories.py`
- Create: `src/toksobot/workflows/sqlite_repository.py`
- Create: `tests/workflows/test_sqlite_repository.py`

- [x] **Step 1: Write failing persistence tests**

```python
# tests/workflows/test_sqlite_repository.py
from pathlib import Path

import pytest

from toksobot.workflows.models import ActionNode, EndNode, RunStatus, WorkflowDefinition
from toksobot.workflows.sqlite_repository import SQLiteWorkflowRepository


def example_workflow(version: int = 1) -> WorkflowDefinition:
    return WorkflowDefinition(
        workflow_id="wf-1", name="Example", version=version, entry_node="start",
        nodes={
            "start": ActionNode(id="start", action_type="test.echo", next_node="end"),
            "end": EndNode(id="end"),
        },
    )


def test_template_versions_are_immutable(tmp_path: Path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    repository.save_definition(example_workflow())
    with pytest.raises(ValueError, match="already exists"):
        repository.save_definition(example_workflow())
    repository.save_definition(example_workflow(version=2))
    assert repository.get_definition("wf-1", 1).version == 1
    assert repository.get_definition("wf-1", 2).version == 2


def test_run_checkpoint_and_events_survive_reopen(tmp_path: Path) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    repository.create_run("run-1", "wf-1", 1, "start", {"product": "p-1"})
    run = repository.get_run("run-1")
    repository.checkpoint("run-1", run.revision, "end", RunStatus.RUNNING, {"done": True})
    repository.append_event("run-1", "action.completed", {"node": "start"})
    reopened = SQLiteWorkflowRepository(path)
    run = reopened.get_run("run-1")
    assert run.current_node == "end"
    assert run.variables["done"] is True
    assert reopened.list_events("run-1")[0].event_type == "action.completed"
```

- [x] **Step 2: Run tests and verify repository modules are missing**

Run: `python -m pytest tests/workflows/test_sqlite_repository.py -v`

Expected: collection fails because persistence modules are missing.

- [x] **Step 3: Implement protocols, JSON serialization, and SQLite schema**

Define in `repositories.py` immutable `WorkflowRun` and `WorkflowEvent` dataclasses plus a
`WorkflowRepository` protocol with `save_definition()`, `get_definition()`, `create_run()`,
`get_run()`, merge-based `checkpoint()`, `update_run_status()`, `append_event()`, and
`list_events()`. Every run mutator requires the exact previously read integer `revision` as its
compare-and-swap token. The protocol also exposes `transition_with_event()` for one atomic run
checkpoint plus event append.

Implement `SQLiteWorkflowRepository` with:

```sql
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS workflow_definitions (
  workflow_id TEXT NOT NULL,
  version INTEGER NOT NULL,
  definition_json TEXT NOT NULL,
  PRIMARY KEY (workflow_id, version)
);
CREATE TABLE IF NOT EXISTS workflow_runs (
  run_id TEXT NOT NULL PRIMARY KEY,
  workflow_id TEXT NOT NULL,
  workflow_version INTEGER NOT NULL,
  current_node TEXT NOT NULL,
  status TEXT NOT NULL,
  variables_json TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  revision INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS workflow_events (
  sequence INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
```

Use explicit node type tags (`action`, `condition`, `loop`, `end`) in serialized definitions and
serialize every Task 2 field, including `schema_version`, retry policy, conditions, inputs, metadata,
timeout, and loop bounds. Use `json.dumps(..., sort_keys=True, separators=(",", ":"))` and UTC ISO
timestamps. Each public write uses its own connection and transaction. Duplicate template versions
raise `ValueError("workflow definition already exists")`; missing records raise `KeyError`.
Definitions are structurally validated and all condition/loop paths are grammar-preflighted before
insertion. Runs are pinned by foreign key to an immutable definition version, checkpoints merge the
supplied variables into existing durable variables, and events use stable AUTOINCREMENT ordering.
SQLite database schema version 1 is recorded in `PRAGMA user_version`; future/unknown versions and
unversioned databases containing user tables are rejected rather than guessed or migrated. Durable
timestamps are UTC-only. Definition reads repeat graph and path validation, and the atomic
transition raises `ConcurrentRunUpdate` for a stale snapshot while rolling back state and event
together on every failure.

The SQLite database schema version is independent of workflow-definition `schema_version`.
Definition schema 1 is legacy read compatibility: a loop missing `body_exit_node` migrates in memory
to `body_exit_node=body_node`. Definition schema 2 is the current default and requires the explicit
field. Serialization preserves the definition schema version; `PRAGMA user_version` remains 1.
Schema compatibility verifies exact column types, nullability, primary-key positions, foreign keys,
and event AUTOINCREMENT semantics. New runs start at revision 0 and each successful state mutation
increments it once. Central transition rules reject illegal status changes and every mutation of a
terminal run.

- [x] **Step 4: Run persistence and full workflow tests**

Run: `python -m pytest tests/workflows/test_sqlite_repository.py -v`

Expected: both persistence tests pass after closing/reopening the database.

Run: `python -m ruff check .; python -m mypy src`

Expected: both commands exit 0.

- [x] **Step 5: Commit durable persistence**

```powershell
git add src/toksobot/workflows/repositories.py src/toksobot/workflows/sqlite_repository.py tests/workflows/test_sqlite_repository.py
git commit -m "feat: persist workflow templates and runs"
```

### Task 6: Execute Actions with Retry, Timeout, and Checkpoints

**Files:**
- Create: `src/toksobot/workflows/runner.py`
- Create: `tests/workflows/test_runner_actions.py`

- [ ] **Step 1: Write failing execution tests**

```python
# tests/workflows/test_runner_actions.py
import asyncio

import pytest

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import ActionNode, EndNode, RetryPolicy, RunStatus, WorkflowDefinition
from toksobot.workflows.runner import WorkflowRunner
from toksobot.workflows.sqlite_repository import SQLiteWorkflowRepository


class FlakyAction:
    def __init__(self) -> None:
        self.attempts = 0

    async def execute(self, context: ActionContext, inputs: dict[str, object]) -> ActionResult:
        self.attempts += 1
        if self.attempts < 2:
            raise RuntimeError("temporary")
        return ActionResult(outputs={"answer": 42}, evidence=("memory://proof",))


@pytest.mark.asyncio
async def test_runner_retries_checkpoints_and_completes(tmp_path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    workflow = WorkflowDefinition(
        workflow_id="wf", name="Retry", version=1, entry_node="work",
        nodes={
            "work": ActionNode(
                id="work", action_type="test.flaky", next_node="end",
                retry=RetryPolicy(max_attempts=2), timeout_seconds=1,
            ),
            "end": EndNode(id="end"),
        },
    )
    repository.save_definition(workflow)
    repository.create_run("run", "wf", 1, "work", {})
    action = FlakyAction()
    registry = ActionRegistry()
    registry.register("test.flaky", action)
    await WorkflowRunner(repository, registry).resume("run")
    run = repository.get_run("run")
    assert action.attempts == 2
    assert run.status is RunStatus.COMPLETED
    assert run.variables["answer"] == 42
    assert [event.event_type for event in repository.list_events("run")] == [
        "run.started", "action.failed", "action.completed", "run.completed",
    ]


class SlowAction:
    async def execute(self, context: ActionContext, inputs: dict[str, object]) -> ActionResult:
        await asyncio.sleep(1)
        return ActionResult()


@pytest.mark.asyncio
async def test_timeout_exhaustion_fails_run(tmp_path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    workflow = WorkflowDefinition(
        workflow_id="slow", name="Slow", version=1, entry_node="work",
        nodes={
            "work": ActionNode(
                id="work", action_type="test.slow", next_node="end",
                retry=RetryPolicy(max_attempts=1), timeout_seconds=0.01,
            ),
            "end": EndNode(id="end"),
        },
    )
    repository.save_definition(workflow)
    repository.create_run("slow", "slow", 1, "work", {})
    registry = ActionRegistry()
    registry.register("test.slow", SlowAction())
    await WorkflowRunner(repository, registry).resume("slow")
    assert repository.get_run("slow").status is RunStatus.FAILED
    failed = [event for event in repository.list_events("slow") if event.event_type == "action.failed"]
    assert failed[-1].payload["error_type"] == "TimeoutError"
```

- [ ] **Step 2: Replace the timeout-test ellipsis with complete setup, then verify RED**

Use the same complete repository/workflow/registry setup as the retry test, registering `SlowAction`, and assert `repository.get_run("slow").status is RunStatus.FAILED` plus an `action.failed` event payload whose error type is `TimeoutError`.

Run: `python -m pytest tests/workflows/test_runner_actions.py -v`

Expected: collection fails because `WorkflowRunner` is missing.

- [ ] **Step 3: Implement deterministic async action execution**

`WorkflowRunner.resume(run_id)` must:

1. Load the durable run and its exact workflow version.
2. Reject terminal runs with `ValueError`.
3. Transition `QUEUED` to `RUNNING` with `run.started`, or `WAITING` to `RUNNING` with
   `run.resumed`, atomically using the snapshot revision. Runs already in `RUNNING` continue from
   their durable current node without another start event.
4. Before every handler invocation, atomically increment durable
   `_engine.actions.<node_id>.attempts_used`, set a fresh UUID `in_flight` claim, and emit
   `action.claimed`. If a claim is already in flight, do not invoke; atomically enter
   `NEEDS_REVIEW` with `action.claim_uncertain`.
5. Resolve the handler and call it inside `asyncio.timeout(node.timeout_seconds)` only after the
   claim transaction succeeds.
6. Retry against the durable attempt count up to `max_attempts`. A nonfinal failed attempt stores a
   finite epoch `retry_not_before = clock() + delay_seconds * backoff_multiplier ** (attempt - 1)`.
   Before the next claim, sleep once for `max(0, retry_not_before - clock())`; an elapsed deadline
   performs no sleep.
7. Append `action.failed` for every failed attempt with node, durable attempt, exception class, and sanitized message; clear `in_flight` while retaining `attempts_used` and any pending retry deadline.
8. On success, merge outputs, mark the completed node state without `in_flight`, and checkpoint the next node together with the `action.completed`
   evidence event through `transition_with_event()` using the run's current revision. The runner
   must not split a material state mutation across legacy mutation and `append_event()` calls.
9. When attempts are exhausted, transition to `FAILED` with its failure event atomically and return
   without advancing.
10. At `EndNode`, transition to `COMPLETED` with `run.completed` atomically.

Inputs beginning with one `$` resolve from run variables using `resolve_value`; `$$` escapes one
leading dollar and other JSON inputs remain recursively copied immutable literals. Unknown actions,
missing or malformed input paths, timeouts, and non-`ActionResult` returns fail through the same
sanitized event path. Durable messages are fixed categorical diagnostics and never include raw
exception text, tracebacks, or context/input representations; error type labels are restricted to
short ASCII alphanumeric/underscore names. External cancellation atomically transitions the current action to `WAITING` with
`run.interrupted` when cancellation occurs during claim-free retry backoff. Cancellation during an
in-flight handler atomically enters `NEEDS_REVIEW` with `action.claim_uncertain`, retains the claim,
and re-raises `CancelledError`. Both cancellation cleanup transitions are best-effort: repository
errors are suppressed only while recording cancellation and never replace the original cancellation.

Task 6 does not execute `ConditionNode` or `LoopNode`. Encountering either atomically moves the run
to `NEEDS_REVIEW` with `node.unsupported`; Task 7 owns their execution and broader resume policy.

- [ ] **Step 4: Run action-runner and full tests**

Run: `python -m pytest tests/workflows/test_runner_actions.py -v`

Expected: retry and timeout tests pass without real sleeps longer than the configured test timeout.

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q; python -m ruff check .; python -m mypy src`

Expected: all commands exit 0.

- [ ] **Step 5: Commit action execution**

```powershell
git add src/toksobot/workflows/runner.py tests/workflows/test_runner_actions.py
git commit -m "feat: execute durable workflow actions"
```

### Task 7: Add Conditions, Bounded Loops, and Resume Semantics

**Files:**
- Modify: `src/toksobot/workflows/runner.py`
- Create: `tests/workflows/test_runner_control_flow.py`

- [x] **Step 1: Write failing condition and loop tests**

```python
# tests/workflows/test_runner_control_flow.py
import pytest

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import (
    ActionNode, Condition, ConditionNode, EndNode, LoopNode, RunStatus, WorkflowDefinition,
)
from toksobot.workflows.runner import WorkflowRunner
from toksobot.workflows.sqlite_repository import SQLiteWorkflowRepository


class RecordingAction:
    async def execute(self, context: ActionContext, inputs: dict[str, object]) -> ActionResult:
        seen = list(context.variables.get("seen", []))
        seen.append(inputs["value"])
        return ActionResult(outputs={"seen": seen})


@pytest.mark.asyncio
async def test_condition_routes_from_durable_variables(tmp_path) -> None:
    repository = SQLiteWorkflowRepository(tmp_path / "workflow.db")
    workflow = WorkflowDefinition(
        workflow_id="condition", name="Condition", version=1, entry_node="check",
        nodes={
            "check": ConditionNode(
                id="check", condition=Condition("approved", "equals", True),
                when_true="yes", when_false="no",
            ),
            "yes": EndNode(id="yes"), "no": EndNode(id="no"),
        },
    )
    repository.save_definition(workflow)
    repository.create_run("run", "condition", 1, "check", {"approved": True})
    await WorkflowRunner(repository, ActionRegistry()).resume("run")
    events = repository.list_events("run")
    assert any(event.payload.get("selected") == "yes" for event in events)


@pytest.mark.asyncio
async def test_loop_processes_each_item_once_and_survives_resume(tmp_path) -> None:
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    workflow = WorkflowDefinition(
        workflow_id="loop", name="Loop", version=1, entry_node="products",
        nodes={
            "products": LoopNode(
                id="products", items_path="products", item_name="product",
                body_node="record", body_exit_node="record", next_node="end", max_iterations=3,
            ),
            "record": ActionNode(
                id="record", action_type="test.record", next_node="products",
                inputs={"value": "$product"},
            ),
            "end": EndNode(id="end"),
        },
    )
    repository.save_definition(workflow)
    repository.create_run(
        "run", "loop", 1, "products", {"products": ["p-1", "p-2", "p-3"], "seen": []},
    )
    registry = ActionRegistry()
    registry.register("test.record", RecordingAction())
    await WorkflowRunner(repository, registry, step_limit=2).resume("run")
    assert repository.get_run("run").status is RunStatus.WAITING
    reopened = SQLiteWorkflowRepository(path)
    await WorkflowRunner(reopened, registry).resume("run")
    run = reopened.get_run("run")
    assert run.status is RunStatus.COMPLETED
    assert run.variables["seen"] == ["p-1", "p-2", "p-3"]
```

- [x] **Step 2: Complete the loop test and verify RED**

Implement a `RecordingAction` whose outputs append the current item to a durable `seen` list. Use a runner `step_limit=2` test hook that returns the run as `WAITING` after two node transitions; this is a production constructor option used by pause/step mode, not a test-only method. Reopen SQLite, create a new runner without a step limit, resume, and assert `seen == ["p-1", "p-2", "p-3"]` and status `COMPLETED`.

Run: `python -m pytest tests/workflows/test_runner_control_flow.py -v`

Expected: tests fail because control-flow routing and `step_limit` are not implemented.

- [x] **Step 3: Implement durable control-flow frames**

Condition nodes evaluate against variables, then checkpoint the selected target together with
`condition.evaluated` through the atomic transition API.

Loop state is stored under `_engine.loops.<node_id>` with immutable copied `items`, `index`,
`next_index`, `active`, and `completed` state. Lists and tuples are accepted; strings, bytes, mappings,
missing paths, and other non-sequences enter review without exposing values. Completion retains a
completed merge-only frame and routes to `next_node`. A limit violation atomically enters review
before the body. Per-iteration entry clears only the validated body action states, so claims and retry
budgets are independent for each item while non-loop action state remains unchanged.
Loop-body `action.claimed`, `action.failed`, and `action.completed` events include privacy-safe
`loop_id` and exact nonnegative `loop_index` fields. Retries preserve the same identity and the next
iteration receives the next index; item values are never added to lifecycle event payloads.

`LoopNode.body_exit_node` is required in the current strict schema-version-2 JSON representation.
Legacy schema-version-1 rows may omit it and migrate in memory to the single body entry. Validation
requires an action-only deterministic body chain whose exit routes to the controller; nested and
overlapping loop bodies are rejected for this milestone. Sequential disjoint loops remain valid.

After each completed node transition, increment a local transition count. Lifecycle events and
same-node action claims/failures do not count. If `step_limit` is reached,
transition the current node to `WAITING` with `run.waiting` atomically. Resume continues from that
durable node without replaying the preceding action.

- [x] **Step 4: Run control-flow, workflow, and full gates**

Run: `python -m pytest tests/workflows/test_runner_control_flow.py -v`

Expected: condition and loop/resume tests pass.

Run: `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q; python -m ruff check .; python -m mypy src; git diff --check`

Expected: all commands exit 0.

- [x] **Step 5: Commit control flow**

```powershell
git add src/toksobot/workflows tests/workflows
git commit -m "feat: add resumable workflow control flow"
```

### Task 8: Document and Verify the Workflow Engine Milestone

**Files:**
- Modify: `README.md`
- Modify: `docs/ARCHITECTURE.md`
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`
- Modify: `CHANGELOG.md`
- Create: `tests/workflows/test_milestone_acceptance.py`

Task 8 documentation must describe the workflow-definition `schema_version` separately from the
editable template `version`: schema `1` is legacy readable and schema `2` is the current default.
It must also distinguish both from the unchanged SQLite database schema version `1`. It must
also describe the recursively immutable JSON representation and reserved `_engine` user-key
namespace. It must not claim graph validation, persistence, or execution merely because these
Task 2 model invariants exist.

Task 8 acceptance must pin a queued run to template version 1 after version 2 is added, exercise a
privacy-safe condition and a three-item resumable loop, and assert no `_engine` state is exposed to
action handlers. It must assert distinct loop identities on action claim/completion events and the
same identity across retries. It must not claim a visual builder, scheduler, or TikTok/Google Flow
integration.

- [ ] **Step 1: Write a failing end-to-end acceptance test**

```python
# tests/workflows/test_milestone_acceptance.py
import pytest

from toksobot.workflows.actions import ActionContext, ActionRegistry, ActionResult
from toksobot.workflows.models import (
    ActionNode, Condition, ConditionNode, EndNode, LoopNode, RunStatus, WorkflowDefinition,
)
from toksobot.workflows.runner import WorkflowRunner
from toksobot.workflows.sqlite_repository import SQLiteWorkflowRepository


class CollectAction:
    async def execute(self, context: ActionContext, inputs: dict[str, object]) -> ActionResult:
        collected = list(context.variables.get("collected", []))
        collected.append(inputs["value"])
        return ActionResult(outputs={"collected": collected})


@pytest.mark.asyncio
async def test_versioned_workflow_resumes_after_repository_reopen(tmp_path) -> None:
    """Persist v1 and v2, run v1 through action/condition/loop, pause, reopen, resume.

    Assert the run remains pinned to v1, every product is processed exactly once,
    status becomes completed, and the event sequence contains no duplicate
    action.completed entries for the same node/loop index.
    """
    path = tmp_path / "workflow.db"
    repository = SQLiteWorkflowRepository(path)
    version_one = WorkflowDefinition(
        workflow_id="catalog", name="Catalog", version=1, entry_node="approved",
        nodes={
            "approved": ConditionNode(
                id="approved", condition=Condition("approved", "equals", True),
                when_true="products", when_false="end",
            ),
            "products": LoopNode(
                id="products", items_path="products", item_name="product",
                body_node="collect", body_exit_node="collect", next_node="end", max_iterations=10,
            ),
            "collect": ActionNode(
                id="collect", action_type="test.collect", next_node="products",
                inputs={"value": "$product"},
            ),
            "end": EndNode(id="end"),
        },
    )
    version_two = WorkflowDefinition(
        workflow_id="catalog", name="Catalog v2", version=2, entry_node="end",
        nodes={"end": EndNode(id="end")},
    )
    repository.save_definition(version_one)
    repository.save_definition(version_two)
    repository.create_run(
        "run", "catalog", 1, "approved",
        {"approved": True, "products": ["p-1", "p-2"], "collected": []},
    )
    registry = ActionRegistry()
    registry.register("test.collect", CollectAction())
    await WorkflowRunner(repository, registry, step_limit=3).resume("run")
    assert repository.get_run("run").status is RunStatus.WAITING
    reopened = SQLiteWorkflowRepository(path)
    await WorkflowRunner(reopened, registry).resume("run")
    run = reopened.get_run("run")
    assert run.workflow_version == 1
    assert run.status is RunStatus.COMPLETED
    assert run.variables["collected"] == ["p-1", "p-2"]
    completed = [
        (event.payload.get("node"), event.payload.get("loop_index"))
        for event in reopened.list_events("run")
        if event.event_type == "action.completed"
    ]
    assert len(completed) == len(set(completed)) == 2
```

- [ ] **Step 2: Replace the ellipsis with the complete public-API scenario and verify RED if any integration is missing**

Run: `python -m pytest tests/workflows/test_milestone_acceptance.py -v`

Expected: the test fails only if an integration contract is incomplete; fix the smallest workflow-engine defect with a focused regression test before returning to this acceptance test.

- [ ] **Step 3: Update durable documentation with implemented facts**

Document:

- Workflow module boundaries and dependency direction.
- Immutable versioned templates and SQLite WAL persistence.
- Supported node types and safe condition operators.
- Async timeout/retry behavior and bounded retries.
- Durable statuses, checkpoints, events, pause/step, and resume guarantees.
- Reserved `_engine` variables and prohibition on user inputs using that prefix.
- Explicit limitations: no visual builder, recorder, Android actions, Google Flow, TikTok, or multi-device scheduler yet.
- Exact commands and fresh results.

Update `AGENTS.md` reading order so `docs/superpowers/plans/2026-07-13-workflow-engine.md` is the completed/current reference until the next plan is approved.

- [ ] **Step 4: Run the complete fresh verification gate**

Run:

```powershell
python -m pip install -e ".[dev]"
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v
python -m ruff check .
python -m mypy src
git diff --check
python -m pip wheel . --no-deps --wheel-dir dist
```

Expected: editable install and wheel build succeed; all tests pass; Ruff, mypy, and diff checks exit 0.

- [ ] **Step 5: Commit the milestone handoff**

```powershell
git add README.md AGENTS.md CHANGELOG.md docs tests/workflows
git commit -m "docs: complete durable workflow engine milestone"
```

## Milestone Completion Gate

Do not mark milestone 2 complete until:

- Immutable definitions are validated before persistence.
- Duplicate template versions cannot overwrite prior definitions.
- Conditions use explicit operators and never `eval` or `exec`.
- Action timeout and retry exhaustion are covered by deterministic tests.
- Every material transition is checkpointed and evented.
- A paused run resumes after repository reopen without replaying completed actions.
- Loop iteration is bounded and durable.
- Runs remain pinned to their original template version.
- Full tests, Ruff, mypy, diff check, editable install, and wheel build pass.
- Documentation distinguishes workflow-core capability from unimplemented Android/TikTok/Flow actions.
