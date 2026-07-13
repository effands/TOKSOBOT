# Workflow Authoring Editor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task with review
> checkpoints.

**Goal:** Replace the Quick Workflow card with a dense, working hybrid workflow editor that can
record phone controls, add and edit typed Android steps, recover drafts, inspect selector candidates,
save immutable workflow versions, and replay the TikTok Create-to-Gallery flow on one device.

**Architecture:** Keep authoring state in a Qt-free draft domain and persist it in a dedicated SQLite
draft database. Compile saved drafts into the existing `WorkflowDefinition` graph and execute only
actions registered in the workflow engine. Qt widgets render the catalog, timeline, and inspector;
they communicate with injected services and never invoke ADB or subprocesses. Recording listens to
already-routed `ControlWall.command_requested` events, so it adds no second mirroring transport.

**Tech Stack:** Python 3.12, PySide6, SQLite, existing workflow engine, existing ADB screen/control
transport, pytest, pytest-qt, Ruff, mypy.

---

## Scope boundary

This plan implements the first delivery slice from the approved hybrid-recorder design:

- metadata fields: name, country, visibility, data source, package, description;
- searchable action palette containing only executable core Android actions;
- timeline insertion, selection, reorder, duplicate, disable, delete, and failure policy;
- Record/Stop using the current live phone controls;
- best-effort UIAutomator selector inspection with coordinate fallback;
- crash-safe draft recovery and immutable saved workflow versions;
- single-device replay for launch app, tap, swipe, navigation, wait, input text, and screenshot;
- acceptance flow: open TikTok, tap Create, then open Gallery.

It does **not** add Kalodata ingestion, Flow generation, TikTok posting, affiliate product attachment,
account switching, multi-device queue scheduling, or the Automation Runner shown in reference image
6. Those belong to the next two plans. No action chip may be displayed until its input schema and
execution handler both exist.

## Task 1: Add the Qt-free workflow draft model

**Files:**

- Create: `src/toksobot/workflows/drafts.py`
- Create: `tests/workflows/test_drafts.py`

**Step 1: Write failing model tests**

Cover these contracts:

- `WorkflowDraft` rejects a blank id/name and freezes metadata;
- `DraftStep` rejects an unknown action type, invalid normalized coordinates, and blank labels;
- selector candidates preserve priority order and require at least one identifying field;
- `FailurePolicy.REQUIRED` and `FailurePolicy.OPTIONAL` serialize distinctly;
- insert, move, duplicate, disable, edit, and delete return a new draft without mutating the old one;
- step ids remain stable through edits and are regenerated on duplicate.

Run: `python -m pytest tests/workflows/test_drafts.py -q`

Expected RED: import failure for `toksobot.workflows.drafts`.

**Step 2: Implement immutable authoring types**

Add:

- `FailurePolicy(StrEnum)` with `REQUIRED` and `OPTIONAL`;
- `SelectorCandidate` with optional `resource_id`, `content_description`, `text`, `class_name`, and
  normalized bounds;
- `DraftStep` with `step_id`, `action_type`, `label`, frozen inputs, ordered selectors, enabled flag,
  failure policy, retry count, and timeout;
- `WorkflowDraft` with identity, editable metadata, revision, ordered steps, and updated timestamp;
- pure editing functions `insert_step`, `replace_step`, `move_step`, `duplicate_step`, and
  `delete_step`.

Use the existing `freeze_json()` helper. Keep all Qt and ADB imports out of this module.

**Step 3: Verify GREEN and commit**

Run: `python -m pytest tests/workflows/test_drafts.py -q`

Commit: `feat: add immutable workflow drafts`

## Task 2: Persist recoverable drafts in a separate SQLite store

**Files:**

- Create: `src/toksobot/workflows/draft_store.py`
- Create: `tests/workflows/test_draft_store.py`

**Step 1: Write failing persistence tests**

Test save/load round-trip, optimistic revision conflict, draft listing by `updated_at`, deletion,
malformed JSON rejection, schema mismatch rejection, and reopening the database after process-style
store reconstruction.

Run: `python -m pytest tests/workflows/test_draft_store.py -q`

Expected RED: missing draft store.

**Step 2: Implement `SqliteWorkflowDraftStore`**

Use a dedicated `workflow-drafts.sqlite3`, not the strict engine database. Create one table:

```sql
CREATE TABLE IF NOT EXISTS workflow_drafts (
    draft_id TEXT PRIMARY KEY,
    revision INTEGER NOT NULL,
    updated_at REAL NOT NULL,
    payload_json TEXT NOT NULL
)
```

Enable foreign keys, WAL, and a busy timeout. Serialize with an explicit `schema_version`. Perform
updates with `WHERE draft_id=? AND revision=?` and raise a typed `DraftConflictError` if no row is
changed. Never log draft field values or device identifiers.

**Step 3: Verify GREEN and commit**

Run: `python -m pytest tests/workflows/test_draft_store.py -q`

Commit: `feat: persist recoverable workflow drafts`

## Task 3: Define the executable core action catalog and compiler

**Files:**

- Create: `src/toksobot/workflows/catalog.py`
- Create: `src/toksobot/workflows/compiler.py`
- Create: `tests/workflows/test_catalog.py`
- Create: `tests/workflows/test_compiler.py`
- Modify: `src/toksobot/workflows/models.py`
- Modify: `src/toksobot/workflows/runner.py`
- Modify: `src/toksobot/workflows/sqlite_repository.py`
- Modify: `tests/workflows/test_models.py`
- Modify: `tests/workflows/test_runner_actions.py`
- Modify: `tests/workflows/test_sqlite_repository.py`

**Step 1: Write failing catalog/compiler tests**

Assert that the catalog exposes only:

- `android.launch_app`
- `android.tap`
- `android.swipe`
- `android.navigation`
- `android.wait`
- `android.input_text`
- `android.screenshot`

Each descriptor must include category, display label, color token, input fields, defaults, and
validation. Search must match labels and action types case-insensitively. Compilation must omit
disabled steps, create a linear `ActionNode` chain ending in `EndNode`, preserve failure policy in
each action node, increment immutable versions, and pass `validate_workflow()`. Add regression tests
that old schema-version 1 and 2 definitions load as required-on-failure, while schema version 3
round-trips both required and optional actions. The runner must retry first, then advance past a
failed optional action with an explicit event; a required action must still fail the run.

Run:

`python -m pytest tests/workflows/test_catalog.py tests/workflows/test_compiler.py -q`

Expected RED: missing catalog/compiler modules.

**Step 2: Add engine-level failure policy and implement catalog compilation**

Keep field definitions declarative so the inspector form can render them without action-specific Qt
code. Add a validated `failure_policy` field to `ActionNode`, bump newly authored definitions to
schema version 3, and keep repository decoding backward compatible by defaulting older payloads to
required. After retries are exhausted, the runner records `action_skipped` and advances only for an
optional node. Refuse compilation if an enabled step references an action not present in the catalog.

**Step 3: Verify GREEN and commit**

Run:

`python -m pytest tests/workflows/test_catalog.py tests/workflows/test_compiler.py -q`

Commit: `feat: compile workflow drafts into engine definitions`

## Task 4: Register real Android action handlers

**Files:**

- Create: `src/toksobot/workflows/android_actions.py`
- Create: `tests/workflows/test_android_actions.py`
- Modify: `src/toksobot/devices/adb_client.py`

**Step 1: Write failing handler tests with a fake ADB client**

Verify exact device commands and bounded timeouts for package launch, normalized tap/swipe translated
using `wm size`, Back/Home/Recent keys, wait duration, escaped text input, and screenshot capture.
Verify invalid package names, key names, coordinates, duration, and screenshot paths fail before ADB
is called. Verify no handler accepts a device serial from persisted workflow inputs; the selected
device comes from injected run context.

Run: `python -m pytest tests/workflows/test_android_actions.py -q`

Expected RED: missing handler module.

**Step 2: Implement handlers and a registry builder**

Create one handler class per catalog action plus `build_android_action_registry(adb, device_scope)`.
The UI supplies the selected device through a run-scoped resolver. Use injected `sleep` for wait
tests. Screenshot evidence must use an application-owned local directory and a generated name; do
not persist raw device identifiers in filenames.

**Step 3: Verify GREEN and commit**

Run: `python -m pytest tests/workflows/test_android_actions.py -q`

Commit: `feat: execute core Android workflow actions`

## Task 5: Convert live control input into recorded steps

**Files:**

- Create: `src/toksobot/workflows/recorder.py`
- Create: `tests/workflows/test_recorder.py`
- Modify: `src/toksobot/ui/control_wall.py`
- Modify: `tests/ui/test_control_wall.py`

**Step 1: Write failing recorder tests**

Cover:

- pointer Down/Up within the movement threshold becomes one tap;
- pointer movement above the threshold becomes one swipe with measured duration;
- standalone toolbar swipe and navigation commands become steps;
- events from a non-selected device are ignored;
- grouped follower fan-out is not duplicated in the recording;
- Stop flushes a valid pending gesture and ignores a lone Down;
- inactive recorder never changes a draft.

Run: `python -m pytest tests/workflows/test_recorder.py tests/ui/test_control_wall.py -q`

Expected RED: missing recorder and/or missing post-routing signal.

**Step 2: Implement `WorkflowRecorder` and routing observation**

The recorder is Qt-free and accepts `(serial, DeviceCommand, monotonic_time)`. Add a
`command_dispatched(serial, command)` signal to `ScreenFleetController` emitted once for the leader
command after routing validation. Do not observe commands produced for group followers. The app
connects this signal to the recorder; widgets do not import the recorder.

**Step 3: Verify GREEN and commit**

Run: `python -m pytest tests/workflows/test_recorder.py tests/ui/test_control_wall.py -q`

Commit: `feat: record routed phone controls as workflow steps`

## Task 6: Add best-effort UIAutomator inspection without blocking the UI

**Files:**

- Create: `src/toksobot/devices/ui_inspector.py`
- Create: `src/toksobot/ui/inspector_worker.py`
- Create: `tests/devices/test_ui_inspector.py`
- Create: `tests/ui/test_inspector_worker.py`

**Step 1: Write failing parser and worker tests**

Use sanitized XML fixtures to verify hit-testing at normalized coordinates and candidate priority:
resource-id, content-description, text plus class, then coordinate fallback. Test duplicate removal,
malformed XML, ADB timeout, empty hierarchy, worker success, worker fallback, and worker thread-safe
signals.

Run:

`python -m pytest tests/devices/test_ui_inspector.py tests/ui/test_inspector_worker.py -q`

Expected RED: missing inspector modules.

**Step 2: Implement parser, bounded capture, and worker**

Run `uiautomator dump` and read the dump through injected ADB with a short bounded timeout. Parse XML
in domain/service code. The Qt worker only orchestrates the call and emits ordered selector
candidates. Failure returns a visible “coordinate fallback” result; it must never freeze recording,
discard the step, or retry forever.

**Step 3: Verify GREEN and commit**

Run:

`python -m pytest tests/devices/test_ui_inspector.py tests/ui/test_inspector_worker.py -q`

Commit: `feat: inspect Android selectors with safe fallback`

## Task 7: Build the dense workflow editor shell

**Files:**

- Create: `src/toksobot/ui/workflow_editor.py`
- Create: `src/toksobot/ui/workflow_palette.py`
- Create: `src/toksobot/ui/workflow_timeline.py`
- Create: `src/toksobot/ui/workflow_inspector.py`
- Create: `tests/ui/test_workflow_editor.py`
- Create: `tests/ui/test_workflow_palette.py`
- Create: `tests/ui/test_workflow_timeline.py`
- Modify: `src/toksobot/ui/themes.py`
- Modify: `tests/ui/test_themes.py`

**Step 1: Write failing pytest-qt tests**

Verify:

- compact metadata header and labels remain visible in all three themes;
- search filters chips while preserving category headings;
- palette contains exactly the catalog actions and insertion buttons add typed steps;
- timeline cards expose label, action type, state, drag handle, and selected styling;
- reorder, duplicate, disable, delete, required/optional policy, and field edits emit draft changes;
- sticky footer remains visible while the timeline scrolls;
- unsaved close requests confirmation but an unchanged editor closes immediately;
- no Qt widget imports ADB or starts subprocesses.

Run:

`$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_workflow_editor.py tests/ui/test_workflow_palette.py tests/ui/test_workflow_timeline.py -q`

Expected RED: missing editor widgets.

**Step 2: Implement the editor composition**

Use a full Workflows-page workspace, not a small card and not a separate OS window. Layout:

1. compact title bar with name/status/search;
2. collapsible metadata row;
3. searchable grouped palette;
4. scrollable timeline with visible insertion slots and dense colored cards;
5. inspector panel for the selected step;
6. sticky footer with Record/Stop, Inspector, Cancel, Save Workflow.

The widget receives a catalog and draft through constructor injection. It emits intent signals only.
Use theme tokens, not competitor colors or copied branding.

**Step 3: Verify GREEN and commit**

Run the focused offscreen command above.

Commit: `feat: build dense workflow authoring editor`

## Task 8: Wire recording, draft recovery, save, and replay into the application

**Files:**

- Modify: `src/toksobot/ui/main_window.py`
- Modify: `src/toksobot/app.py`
- Create: `src/toksobot/ui/workflow_controller.py`
- Create: `src/toksobot/ui/workflow_worker.py`
- Create: `tests/ui/test_workflow_controller.py`
- Modify: `tests/ui/test_main_window.py`
- Modify: `tests/ui/test_app.py`

**Step 1: Write failing integration tests**

Test the complete operator route:

- Workflows opens the editor instead of Quick Workflow;
- New Workflow creates and autosaves a draft;
- Record selects one ready phone, switches to Dashboard, and opens its floating panel;
- a compact persistent recording strip shows elapsed time, step count, and Stop;
- Stop returns to Workflows and selects the newest recorded step;
- Inspector updates selector candidates without blocking;
- Save compiles and stores the next immutable definition version;
- Run selects one ready device, creates a run, and streams status back to the editor;
- shutdown stops inspector/execution threads before QApplication exits.

Run:

`$env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_workflow_controller.py tests/ui/test_main_window.py tests/ui/test_app.py -q`

Expected RED: controller/workflow integration is absent.

**Step 2: Implement application composition**

Create `WorkflowController` as the Qt boundary. It owns the active draft id, autosave debounce,
recording state, inspector requests, and worker lifecycle. `build_window()` injects:

- `SqliteWorkflowDraftStore` at the application data directory;
- existing `SqliteWorkflowRepository` at a separate engine database path;
- catalog, compiler, action registry, recorder, and inspector service;
- one background worker for execution and one for inspection.

Keep `MainWindow` declarative and replace the old Quick Workflow card only after the editor path is
green. Preserve the old `QuickWorkflowExecutor` until the new acceptance test passes, then remove its
unused UI wiring in this same task.

**Step 3: Verify GREEN and commit**

Run the focused offscreen command above.

Commit: `feat: connect workflow authoring to live devices`

## Task 9: Prove the TikTok gallery acceptance workflow

**Files:**

- Create: `tests/workflows/test_authoring_acceptance.py`
- Modify: `tests/devices/test_quick_workflow.py`
- Modify: `src/toksobot/devices/quick_workflow.py`

**Step 1: Add an end-to-end fake-device acceptance test**

Record two taps, insert TikTok launch and waits, edit labels, save, reload, compile, execute, and
assert the exact ordered fake-ADB operations open TikTok, tap Create, and tap Gallery. Also verify an
optional failed screenshot does not hide a required tap failure.

Run: `python -m pytest tests/workflows/test_authoring_acceptance.py -q`

Expected RED: one or more integration seams are still incomplete.

**Step 2: Make the minimum integration fixes and retire duplicate template code**

Move any still-useful TikTok package/default sequence data into an example draft factory. Remove the
old hard-coded executor only after no production caller remains. Keep one migration-free starter
workflow visible to existing users.

**Step 3: Verify GREEN and commit**

Run: `python -m pytest tests/workflows/test_authoring_acceptance.py -q`

Commit: `test: prove recorded TikTok gallery workflow`

## Task 10: Full verification, documentation, and local live smoke test

**Files:**

- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`
- Modify: `README.md`

**Step 1: Run the required repository verification**

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest
python -m ruff check .
python -m mypy src
git diff --check
```

All commands must exit 0. Record exact counts and timings rather than reusing old evidence.

**Step 2: Run a physical-device smoke test**

With one authorized connected phone:

1. open TOKSO BOT from source without a visible console;
2. create a workflow and start recording;
3. perform the TikTok Create and Gallery taps in the focused mirror;
4. stop and verify the step cards appear;
5. inspect one tap and confirm selector or coordinate fallback is visible;
6. save, reload, and run on the same selected device;
7. confirm the UI stays responsive and execution status is visible.

Do not include device identifiers, account data, screenshots, captions, product ids, or tokens in
logs or documentation.

**Step 3: Update documentation with verified behavior only**

Document the implemented editor, supported core actions, current single-device boundary, exact test
evidence, and any physical-device limitation encountered. Keep Affiliate Action Packs and Automation
Runner clearly marked as planned.

**Step 4: Review the final diff and commit**

Run:

```powershell
git status --short
git diff --stat
git diff --check
```

Commit: `docs: record workflow authoring verification`
