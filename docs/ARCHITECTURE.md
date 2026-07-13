# Implemented architecture

TOKSO BOT 0.2.0 contains three independent implemented areas: the PySide6/ADB device-fleet
foundation, its live Device Control Wall, and the framework-independent durable workflow engine.
Planned platform automation is not present.

## Dependency and data flow

```text
PySide6 UI -> DeviceController -> worker/service protocol -> DeviceService -> AdbClient -> adb.exe
Control Wall -> ScreenFleetController -> per-device QThread -> AdbScreenTransport -> AdbClient

Application composition -> WorkflowRunner -> ActionRegistry -> typed async action handler
                                      |-> WorkflowRepository protocol -> SQLite adapter
WorkflowDefinition -> validate_workflow() -> SQLite catalog -> pinned WorkflowRun
WorkflowRun + event + expected revision -> atomic CAS transaction -> checkpoint and next revision
```

UI modules never invoke subprocesses. Device domain code does not import Qt. Workflow models,
validation, actions, runner, and repository protocol import neither Qt nor ADB/platform modules.
Only the SQLite adapter knows SQL. Action plugins depend on immutable engine contracts and cannot
mutate repository state directly through an action context.

## Workflow modules

- `models.py` owns recursively immutable JSON, definitions, nodes, policies, and statuses.
- `values.py` performs safe path lookup and explicit condition evaluation without `eval`/`exec`.
- `validation.py` checks graph routes and bounded action-only loop bodies before persistence.
- `actions.py` defines immutable contexts/results and validates typed async handler registration.
- `repositories.py` defines run/event values and the persistence protocol.
- `sqlite_repository.py` stores immutable definitions, pinned runs, checkpoints, and ordered events
  in SQLite WAL mode.
- `runner.py` advances actions, conditions, bounded loops, and end nodes through public repository
  operations.

## Versions and durable invariants

Current template schema 2 requires an explicit loop body exit. Legacy schema 1 is read-only
compatible and deterministically supplies the legacy single-action exit when absent. The template
business version is independently incremented whenever a catalog entry changes. Both are separate
from SQLite database schema 1 (`PRAGMA user_version = 1`). Runs retain their exact workflow ID and
business version, so adding version 2 cannot alter a run pinned to version 1.

Definitions, action inputs/results, run variables, checkpoints, and events recursively freeze JSON
mappings and sequences. User-owned keys beginning with the reserved `_engine` prefix are rejected;
that state stores durable action claims, attempt counts, retry deadlines, and loop frames, and is
removed from handler contexts. The path escape grammar treats unescaped dots as separators, `\.` as
a literal dot, and `\\` as a literal backslash; malformed escapes are rejected.

Each action attempt obtains an exclusive durable claim using revision compare-and-swap (CAS).
Retries are bounded and preserve attempt counts/deadlines across reopen. An uncertain in-flight
claim enters review rather than replaying a potentially completed side effect. Material transitions
atomically update status/checkpoint and append an ordered event. Events expose categorical failures,
not raw exception/input text; secrets must never be placed in events or errors. Loop counts and
iteration identities are bounded and durable, while item values stay out of lifecycle payloads.
Reachable top-level control-flow cycles are rejected; only validated bounded loop bodies may cycle
back to their controller. Initial user variables reject every `_engine`-prefixed key, action contexts
filter the same prefix defensively, invalid retry deadlines fail durably while clearing the claim,
and every SQLite operation explicitly closes its connection after commit or rollback.
New queued runs must start at their pinned definition's entry node, preventing callers from jumping
into unrelated unreachable graph fragments. Control-graph validation uses iterative traversal so
large generated templates do not depend on Python's recursion limit.
The same entry reachability invariant is enforced transactionally by every repository API that can
change `current_node`; status-only and event-only mutations cannot redirect execution.
Action input references resolve against the same filtered user-variable projection as action
contexts, so `$` contains no engine state and `_engine`-prefixed paths resolve as missing. Oversized
numeric sequence indexes are also classified as missing values rather than escaping as raw integer
conversion errors.

## Device modules and boundaries

`app.py` composes Qt dependencies; `ui/` renders and schedules worker calls; `devices/service.py`
implements discovery behind a protocol; `devices/adb_client.py` is the sole subprocess boundary;
and `devices/adb_parser.py` remains pure. Blocking ADB operations run on the worker thread.

The Control Wall keeps screen values, normalized commands, adaptive-rate policy, and group
eligibility in the Qt-free `screens/` package. `ScreenSurface` performs only PNG decoding, painting,
and normalized pointer-event emission. Every active device owns an independent
`ScreenSessionController`/`QThread`; the worker calls the transport, drops stale presentation state,
serializes control commands, and closes deterministically. The current transport is the explicitly
labelled ADB fallback: `exec-out screencap -p` for preview plus guarded `input` tap, swipe, Back,
Home, and Recent commands. Group fan-out starts with normalized commands and skips followers whose
known health or orientation is incompatible. No UI module invokes a subprocess.

## Explicit limitations

The current code has no visual workflow builder, recorder, selector engine, Google Flow/Whisk
actions, affiliate product actions, or multi-device workflow scheduler. It has no TikTok actions;
the Control Wall is manual screen control only. It does not
implement product/asset jobs, OCR, embedded scrcpy video streaming, real-device workflow execution,
CAPTCHA/OTP/MFA bypass, or account verification. A pure dependency resolver reports whether
`scrcpy` exists, but the active backend remains the truthful ADB polling fallback until the embedded
scrcpy protocol is implemented and verified.
