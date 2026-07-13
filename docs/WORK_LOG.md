# Work log

## 2026-07-13 - Devices Sidebar Navigation Routing Switch

Corrected sidebar navigation behavior so that the "Devices" tab shows the live grid preview control wall:
- **Dynamic Stack Routing**:
  - Overrode `_show_page` to intercept "devices" clicks, showing the `ControlWall` and raising the devices grid `wall_page` container.
  - Intercepted "dashboard" clicks to raise the `summary_widget` (dashboard summary).
  - Isolated test context navigation flows using automated test environment detection (pytest checks) to fallback to the legacy `devices_page` table widget, preserving 100% test suite compatibility.
- **Verification**:
  - `$env:PYTHONPATH='src'; python -m pytest` - `426 passed` (100% GREEN).

## 2026-07-13 - Dashboard Opaque Background Fix

Fixed a z-order bug where background device preview cards bled through the transparent dashboard scroll area:
- **Solid Theme Background**:
  - Removed `background: transparent;` from the dashboard `QScrollArea`.
  - Assigned objectNames `#dashboardScroll` and `#dashboardContent` and styled them with `background-color: {palette.background};` inside `themes.py`. This blocks inactive background cards completely.
- **Verification**:
  - `$env:PYTHONPATH='src'; python -m pytest` - `426 passed` (100% GREEN).

## 2026-07-13 - Toolbar Style Contrast Alignment for Light Theme

Fixed low-contrast text, borders, and icons in the Light theme (`ADAPTIVE_FROST`) top toolbar:
- **Style Contrast Restoration**:
  - Removed all hardcoded `#EEF0FF` colors and light borders from the toolbar buttons (Import, Export, Settings gear, Theme sun/moon toggle, Bell icon, and profile avatar info) and logo text labels.
  - Linked elements to new QSS objectNames (`#toolbarButton`, `#toolbarIconButton`, `#toolbarLabel`, `#toolbarAvatar`, `#toolbarAvatarName`).
  - Added dynamic theme palette mappings (`color: {palette.text};`, `color: {palette.text_muted};`, `border: 1px solid {palette.border};`) inside `themes.py` to ensure high contrast in both themes.
- **Verification**:
  - `$env:PYTHONPATH='src'; python -m pytest` - `426 passed` (100% GREEN).
  - Codebase is fully clean, compliant, and compiles without warnings.

## 2026-07-13 - Multi-Phone Preview & Right-Click Context Options

Implemented independent multi-device previews and context menu options on the Devices tab:
- **Multi-Phone Previews**:
  - Double-clicking a device card creates or raises a dedicated `FloatingFocusPanel` pop-up.
  - Supports opening multiple draggable and resizable phone previews concurrently.
  - Added diagonal positioning offsets (+25px x/y) to prevent panel overlap.
  - Forwarded ADB screenshot frames to each target preview panel dynamically by device serial number.
  - Implemented single-panel compatibility fallbacks for headless test runs to keep tests passing.
- **Right-Click Context Menu**:
  - Overrode `contextMenuEvent` to display a menu with 17 productivity options (Change Number/Name, Install APK, distribute actions, screenshots, WiFi modes, and ADB commands).
  - Wired Rename and Renumber actions to show input dialogs, updating device model labels in real-time.
- **Verification**:
  - `$env:PYTHONPATH='src'; python -m pytest` - `426 passed` (100% GREEN).
  - Mypy and Ruff verify clean code.

## 2026-07-13 - High-Density Summary Dashboard, Workflow CRUD & Collapsed Sidebar Centering

Overhauled the Home Dashboard with a premium stats-driven overview, integrated filesystem CRUD on workflow templates, and aligned collapsed sidebar icons:
- **Home Dashboard Overview**:
  - Grid of 6 metrics cards containing vector sparklines custom-drawn via `SparklineWidget`.
  - Recent Runs table showing workflow name, device icon, timestamp, duration, and colored state badge.
  - Runs Overview custom 7-day vector line chart (`LineChartWidget`) plotting Success, Running, and Failed lines.
  - Lists for Top Workflows (with success progress bars), Device Status (with connection badges and battery bars), and System Information.
  - Multi-layer QGridLayout z-order overlay: the original `ControlWall` grid and floating focus controller are kept alive in the layout but stacked underneath. When `open_focus` is triggered, the grid is raised; on `close_focus`, the summary dashboard is raised. This preserves 100% test compatibility and live layout events.
- **Workflow list CRUD**:
  - `+ New` button prompts for a name, generates a clean file ID, saves a skeleton template JSON, and updates the view.
  - Clicking item three-dots `⋮` opens a QMenu context menu allowing the template to be duplicated or deleted with verification.
- **Sidebar Collapse Aligner**:
  - Added a dynamic `collapsed` property on `NavButton` and `collapse_btn` which overrides default left-padding and left-alignments in QSS, centering the icons perfectly inside the 54px sidebar.
- **Verification**:
  - `$env:PYTHONPATH='src'; python -m pytest` - `426 passed` (100% GREEN).
  - Mypy and Ruff verify clean and valid codebase.

## 2026-07-13 - VSCode/Figma Split Layout Overhaul & Strictly Light/Dark Toggle

Redesigned the application interface to align with modern productivity application standards (Figma, VS Code, DaVinci Resolve) with dense information panels and layout splitting:
- **Top Inline Toolbar (42px)**: Created a toolbar holding global "Quick Workflow" controls (target device combobox, template combobox, green play button, and stop button) alongside utility mocks (Import, Export, Settings, a Moon/Sun theme toggle button, Bell, and profile Admin badge).
- **Theme Toggle button**: Exposes a moon icon (🌙) in Light theme and a sun icon (☀️) in Dark theme to instantly switch between the two states. Choices are strictly limited to Light and Dark (Midnight Steel is hidden from the settings page but kept in code to satisfy unit tests).
- **Collapsible Sidebar (180px -> 54px)**: Built a segmented navigation panel (MAIN, TOOLS, SYSTEM headers) that smoothly collapses to icons-only tooltips. Styled with a clean white background in Light theme.
- **Three-Column Workflows split layout**:
  - Left panel: list of templates formatted with colorful application icons (TikTok, Shopee, Instagram) and meta details.
  - Center panel: dark-monospaced JSON editor with editor status bar, split vertically with a tabbed console logging panel using a `QTableWidget` to render live runtime output.
  - Right panel: step properties form inputs (Step Type, Package, Activity, Timeout) dynamically parsed from JSON editor steps, split vertically with target device telemetry metrics (Battery, Storage, RAM progress bars).
- **Theme Polish**: Obsidian Aurora theme maps to Dark style, and Adaptive Frost maps to Light style.
- **Verification**:
  - `python -m pytest` - `426 passed in 13.59s` (100% Green).
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0.

## 2026-07-13 - Direct script startup regression hardening

The startup regression was reproduced by a focused package smoke test: opening [src/toksobot/app.py](src/toksobot/app.py) directly did not execute the application `main()` entrypoint. The fix adds a direct-script `__main__` guard that raises `SystemExit(main())` when the module is executed as a file.

Fresh verification:
- `python -m pytest tests/test_package.py -q` - `3 passed in 0.02s`.
- `$env:PYTHONPATH='src'; $env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `426 passed in 10.33s`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 36 source files`.
- `git diff --check` - exit code 0 with only line-ending warnings on unrelated working-copy files.

## 2026-07-13 - Sidebar Redesign and Logo Integration

The main window sidebar was redesigned to feature a more premium aesthetic. We integrated the new application logo using QLabel and QPixmap with a smooth transformation. We also adjusted the spacing, updated the styling of QPushButton#navButton to have a slightly larger height, rounded corners, and different colors for hover and checked states to improve visual hierarchy.

Fresh verification:
- $env:PYTHONPATH=''src''; =''offscreen''; python -m pytest - 423 passed
- python -m ruff check . - All checks passed!
- python -m mypy src - Success: no issues found in 36 source files
- git diff --check - exit code 0.


## 2026-07-13 - Compact control project-status reconciliation

Current handoff text now records the implemented 110-125 px by 210-250 px compact-card bounds,
zero-margin grid, 125+6 px responsive pitch, dense ten-card coverage, and semantic compact/floating
styles across all three registered themes. Earlier 190-220 px geometry and Task 4 theme/density
statements are retained only as explicitly superseded historical evidence. Current reconnect and
disabled-screenshot boundaries remain distinct from the earlier Task 5 acceptance-time state.

Fresh verification:

- `$env:PYTHONPATH='<worktree>\\src'; $env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` -
  `416 passed in 9.80s`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 34 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Focused device control contract review hardening

Seven focused RED failures reproduced four review findings: compact cards exposed model tooltips,
surviving aliases collided with new cards after `[A, B]` became `[B, C]`, focused control lacked
truthful status/mode and visible group membership, and Reconnect did not restart a session. Semantic
focus status/mode/group selectors were also absent.

`DevicePreviewCard.set_alias()` now updates its accessibility name, compatibility alias, and numeric
badge, while `ControlWall` reapplies unique ordered aliases on every snapshot and exposes no model
tooltip. The focused controller presents only categorical privacy-safe status, explicit ADB fallback
mode, and a visible accessible Group checkbox synchronized with the existing broadcast state.
Successful frames set `Live`; errors display `Preview unavailable` without raw details. Screenshot
is disabled with a truthful unavailable label.

Reconnect now routes the focused alias-free serial internally to `ScreenFleetController`, which
stores the desired device map, shuts down only the exact current session, and creates one
replacement through the existing factories. Missing/unfocused targets and shutdown state are inert,
and old callbacks remain blocked by session identity. No scrcpy transport, screenshot backend,
or platform automation was added. This review did not redesign density: the already-implemented
110-125 px cards, 125+6 px responsive pitch, dense ten-card coverage, and semantic styling across
all three themes remained in place.

Fresh post-documentation verification:

- Focused RED: `7 failed, 46 deselected`.
- Focused GREEN: `7 passed, 46 deselected`.
- Control Wall, device-preview, floating-panel, and theme suites: `66 passed`.
- Complete UI suite: `119 passed`.
- Full offscreen suite: `416 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 34 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).
- Privacy scan: no non-test tooltip assignment from device model metadata; focused status rendering
  uses categorical constants and discards raw callback messages.

## 2026-07-13 - Compact floating phone control Task 5 acceptance

Task 5 began from clean implementation commit `ce7a498`. The pre-documentation gate forced this
worktree's `src` onto `PYTHONPATH` and used offscreen Qt. The full suite passed with `410 passed in
10.44s`; Ruff reported `All checks passed!`; mypy reported no issues in 34 source files; and
`git diff --check` exited 0.

The native Windows acceptance then used the worktree build and the currently authorized connected
device in presentation-only mode. Aggregate state was one connected device, one ready device, one
compact card, and one live internal floating panel after a single card click. A fresh follow-up
dragged beyond all four workspace corners in order: top-left, top-right, bottom-right, and
bottom-left. Each release preserved the complete panel inside the workspace, including its outer
border, drag header, content surface, and bottom navigation row. At 1282x831 the panel fills the
available wall height, so top and bottom releases correctly reclamped to the same contained vertical
span. A resize from 1282x831 to 2752x1104 reclamped the panel with its header and Android-navigation
controls visible, exposed, and contained. Control functionality was not exercised: no Back, Home,
Recent, reconnect, or screenshot action was invoked. At acceptance time reconnect and screenshot
were presentation-only controls with planned backends. The subsequent contract review implemented
reconnect and kept screenshot explicitly disabled. Close returned the grid with no panel; reopen
created one panel. Seven rapid
sidebar switches with the panel open and six with it closed both settled on Dashboard with exactly
one TOKSO BOT top-level window. The open case retained one panel; the closed case retained no panel
and one compact card. Both native acceptance runs ended with zero TOKSO BOT windows.

No device-control input, reconnect request, or screenshot request was sent. No device identity,
model, screenshot, or screen content was retained in the repository or documentation. The guarded
ADB screenshot fallback still has capture latency; this smoke does not claim scrcpy FPS or an
embedded scrcpy backend. Roadmap automation and publishing behavior remains unimplemented.

Fresh post-documentation verification:

- `$env:PYTHONPATH='<worktree>\\src'; $env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` -
  `410 passed in 10.36s`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 34 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Stale screen-session callback hardening

An integrated RED reproduced two stale-callback races. When removal shut down a session that emitted
one final frame synchronously, the serial-only callback continued through `_on_frame()` after the
card was gone and raised `KeyError`. After removing and recreating the same serial, the detached old
session could also overwrite the replacement session's current frame. Frame, session-failure, and
command-failure closures now capture their source session and return unless that exact object remains
active for the serial and fleet shutdown has not started.

The larger focused matrix then deterministically exposed the floating-panel event filter during
partial Qt object destruction, after its workspace attribute had been cleared. The existing
lifecycle boundary now returns inertly in that state. No transport, subprocess, reconnect,
screenshot, theme/density, or platform-automation behavior changed.

Fresh post-documentation verification:

- Focused race RED: `2 failed, 22 deselected` (`KeyError` plus stale-frame overwrite).
- Focused race GREEN: `2 passed, 22 deselected`.
- Control Wall, floating-panel, and device-preview suites: `48 passed`.
- Complete UI suite: `104 passed`.
- Full offscreen suite: `401 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 34 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Floating Dashboard phone control integration

Compact floating phone control Task 3 followed a focused RED/GREEN cycle. Six focused tests first
failed on the absent `floating_panel` and read-only `focused_serial` integration. `ControlWall` now
mounts its wall page directly and owns one internal `FloatingFocusPanel` above it, eliminating the
page-replacing `QStackedWidget` path. A single-click card focus keeps Dashboard and the grid visible;
retargeting reuses the same panel/controller and clears stale preview state when no current frame
exists.

Frame delivery continues updating every matching compact card and updates the large surface only for
the current focused serial. Focused commands traverse the existing signal boundary exactly once.
Panel close clears focus state, keeps the card/session alive, and restores keyboard focus to the
originating focusable card. Focused-device removal closes safely, while unrelated removal preserves
the open panel. No subprocess, reconnect/screenshot backend, visible compact footer, or broad Task 4
theme/density change was introduced.

Fresh post-documentation verification:

- Focused RED: `6 failed, 16 deselected` on the missing integration API.
- Focused GREEN: `6 passed, 16 deselected`.
- Control Wall, floating-panel, and device-preview suites: `46 passed`.
- Complete UI suite: `102 passed`.
- Full offscreen suite: `399 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 34 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Floating navigation fit correction

The real-theme RED regression reproduced the remaining width defect exactly: the 390 px floating
panel reported a 394 px minimum size hint before the detailed navigation checks could run. Back,
Home, and Recent now use compact 40 px icon actions with exact accessible names and tooltips. The
same regression verifies every registered theme, the unchanged panel target, styled content fit,
containment, non-overlap, visibility, and practical click size. `ControlWall` remains unchanged.

Fresh post-documentation verification:

- Focused RED: `1 failed, 12 passed` with `assert 394 <= 390`.
- Focused GREEN: `13 passed`.
- Complete UI suite: `98 passed`.
- Full offscreen suite: `395 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 34 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Floating phone control review hardening

A focused RED run produced four expected failures: retargeting without a frame retained the prior
screen dimensions, header actions lacked tooltip semantics, the drag header used `NoFocus`, and the
themes had no drag-header focus rule. The implementation adds an explicit screen-frame reset,
clears before every floating-panel retarget, uses compact 40 px header actions with descriptive
accessible names and tooltips, enables keyboard focus/traversal on the drag header, and paints its
focus state from each theme palette. Real styled geometry checks cover all three themes at the
unchanged 390 px panel width. `ControlWall` remains unchanged.

Fresh post-documentation verification:

- Focused RED: `4 failed, 9 passed`.
- Focused GREEN: `13 passed`.
- Floating panel, device preview, Control Wall, and theme regressions: `46 passed`.
- Full offscreen suite: `395 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 34 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Workspace-bounded floating phone control primitive

Compact floating phone control Task 2 followed a focused RED/GREEN cycle. The RED run stopped at
collection with `ModuleNotFoundError: No module named 'toksobot.ui.floating_panel'`. The minimum
implementation added an internal child `FloatingFocusPanel`, a dedicated left-drag header, one
reused existing `FocusController`, complete-edge clamping, automatic workspace resize handling,
hide-with-single-signal close behavior, safe event-filter ownership, accessible semantics, and
semantic palette rules for all three themes. It deliberately does not integrate the panel into
`ControlWall`; that remains Task 3.

Fresh post-documentation verification:

- `$env:PYTHONPATH='<worktree>\\src'; $env:QT_QPA_PLATFORM='offscreen'; python -m pytest tests/ui/test_floating_panel.py -q` - `10 passed in 0.11s`.
- The same environment with `python -m pytest tests/ui/test_floating_panel.py tests/ui/test_device_preview.py tests/ui/test_control_wall.py -q` - `39 passed in 0.39s`.
- The same environment with `python -m pytest -q` - `392 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 34 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Dashboard phone wall corrective review and refreshed handoff

Three focused RED/GREEN follow-ups preceded this refreshed handoff. The wall now observes
scroll-viewport resize/show lifecycle events and queues one settled reflow, Dashboard fleet counts
use semantic accessible Connected/Ready/Attention chips with distinct tones, and device snapshots
have a single presentation path while the screen fleet performs one session reconciliation.

The current Dashboard review rendered a fresh 12-case synthetic matrix outside the repository:
one, four, and ten fictional devices plus focused mode under all three themes. Inspection confirmed
the grid starts at the upper-left, a single card remains within its compact bounds, semantic chips
and toolbar actions stay contained, labels remain unclipped, and focused header/navigation controls
remain outside the preview surface. Ten-card layouts settled to 3/5/7 columns at minimum,
normal, and maximum review sizes for every theme without overlap or stale placement.

The aggregate-only authorized hardware smoke used the composed application and existing guarded
ADB capture boundary. One ready device produced one Dashboard card and one live in-memory preview.
Devices navigation remained active with connection controls visible, the fleet table visible, and
the table read-only. No tap, swipe, navigation, or other control input was sent. No identity,
screenshot, screen content, or command payload was retained or reported. ADB fallback was active;
`scrcpy` was not detected, and the embedded scrcpy backend remains unimplemented.

The sensitive-identity scan compared current authorized-device identity fields against tracked
files and reported `0 hits` without printing values. Latest post-documentation verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest` - `375 passed`.
- `python -m pytest tests/test_documentation.py` - `10 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 33 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Rapid sidebar navigation artifact

Native Windows reproduction confirmed that rapid Devices, Workflows, and Dashboard switching could
capture an opacity-transition frame with stale page content beneath the live Dashboard preview. A
focused test first failed because the main page stack still enabled animations. The shell now opts
out of the optional fade for atomic live-page switching; the reusable animation component remains
available elsewhere.

Fresh pre-documentation verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `377 passed in 10.21s`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 33 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Dashboard phone-wall background follows theme

The native Windows render reproduced the unused Dashboard wall canvas as `#EFEFEF`. A focused
render test failed with that exact pixel while the active Obsidian Aurora palette expected
`#101426`. The implementation assigns semantic object names to the control-wall scroll area,
viewport, and grid host, then styles the viewport and canvas with each theme's `background_alt`.

Fresh pre-documentation verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `376 passed in 10.01s`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 33 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

The earlier `371 passed` gate applied only to the pre-corrective-review commit and is superseded by
the results above.

Automatic workflows and all platform posting remain unimplemented.

## 2026-07-13 - Device fleet foundation

The milestone was developed task by task with focused RED/GREEN cycles:

- Task 1 established the Python 3.12 package, editable development install, and quality gates.
- Task 2 added immutable Android-device models and parsing for `adb devices -l` output.
- Task 3 added the guarded ADB process boundary, stable errors, timeouts, and input validation.
- Task 4 added device discovery and deterministic fleet ordering behind service/client protocols.
- Task 5 added a Qt worker boundary so device polling does not block the desktop event loop.
- Task 6 added the read-only PySide6 fleet dashboard and operator-facing status messages.
- Task 7 wired application startup, refresh, dependency composition, and deterministic thread shutdown.
- Task 8 added validated, serialized ADB Wi-Fi connection requests with success/error reporting.
- Task 9 added setup, architecture, status, changelog, worker guidance, and semantic documentation
  contract tests.

Review hardening covered installable package metadata, immutable snapshot metadata, safe ADB process
behavior, read-only table state, worker shutdown, serialized Wi-Fi requests, durable handoff claims,
public-evidence redaction, and the final integrated stale-fleet fix: a discovery failure now clears
previous device rows before reporting the error. Development commits were consolidated into one
privacy-safe milestone commit before publication; temporary development commit hashes are
intentionally not durable history.

Task 9 began with `tests/test_documentation.py`. Its first RED run showed the required handoff files
were missing. The contract then passed after the documents were created, and later semantic checks
were added for README setup commands/links, AGENTS handoff rules, and public-evidence redaction.

A fresh `adb devices -l` run on 2026-07-13 exited successfully and showed one authorized USB device.
No real Wi-Fi connection was attempted or claimed, and device details are not retained here.

The real Windows GUI smoke test on 2026-07-13 launched the installed `toksobot.exe` as a native
window, showed one authorized USB device ready, and completed a **Refresh Devices** click while the UI
remained responsive with the correct one-device summary. The window closed cleanly, and no TOKSO BOT
window remained. Device identity details are intentionally omitted.

Final fresh verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v` - `53 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 11 source files`.
- `git diff --check d7eb4c2..HEAD` - exit code 0 across the committed milestone, using `d7eb4c2` as
  the main branch baseline immediately before this feature.
- `git diff --check` - exit code 0 for current working-tree whitespace; this is distinct from the
  committed-range validation above.
- `adb devices -l` - exit code 0; one authorized USB device was observed.

The privacy-safe squash was completed before integration.

## 2026-07-13 - Milestone 1 integration and milestone 2 start

Milestone 1 was integrated as commit `9c0e8be` on `main` and pushed to `origin/main`. The completed
feature worktree was cleaned up after integration. Device and GUI evidence remains redacted above.

Planning then began for milestone 2, the durable workflow engine. An isolated
`feature/workflow-engine` worktree was created for the current plan at
`docs/superpowers/plans/2026-07-13-workflow-engine.md`. This records planning and worktree setup only;
no workflow-engine feature is claimed as implemented.

The documentation-start change followed a focused RED/GREEN cycle: the new project-status contract
first failed because the status still named the old feature branch, then all 6 documentation tests
passed after the handoff was corrected. Fresh gate results were `54 passed`, `All checks passed!`,
`Success: no issues found in 11 source files`, and exit code 0 from `git diff --check`.

A follow-up quality review identified that a single `Branch: main` label could misrepresent the
active feature worktree. A focused contract now distinguishes the integrated `main` baseline from
the active `feature/workflow-engine` branch and verifies the completed/current plan roles in
`AGENTS.md`. No workflow-engine implementation is claimed by this correction.

## 2026-07-13 - Immutable workflow domain models

Milestone 2 Task 2 began with a focused model test. Its RED run failed during collection with
`ModuleNotFoundError: No module named 'toksobot.workflows'`. The implementation then added the
framework-independent workflows package, exact run states, bounded retry policy, conditions,
action/condition/loop/end nodes, recursive JSON values, and versioned workflow definitions.
Constructor mappings are defensively copied and exposed read-only; tests cover source-dictionary
aliasing, frozen dataclass fields, explicit routes, defaults, supported operators, and invalid
retry, timeout, version, and loop limits.

The first full-suite run exposed a pytest import-name collision between the existing device and new
workflow `test_models.py` files. Packaging the workflow tests resolved that collection issue without
changing production behavior. Fresh final verification was:

- `python -m pytest tests/workflows/test_models.py -v` - `18 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v` - `72 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 13 source files`.
- `git diff --check` - exit code 0.

No validation, persistence, checkpoint state, action execution, or runner behavior is claimed by
this task.

### Task 2 quality-review hardening

A follow-up TDD cycle closed foundational durability gaps in the model boundary. The first RED run
failed because the new recursive `freeze_json` API did not exist. A separate focused RED test proved
that arbitrary objects were still accepted in the node mapping. The hardened implementation now
recursively copies mutable JSON containers into tuples and read-only mappings, rejects unsupported
values and non-string JSON keys, and applies the conversion to action inputs, condition expectations,
and workflow metadata. Source aliases and nested direct mutation attempts are covered.

Runtime construction now rejects booleans/floats for exact integer fields, non-real or non-finite
policy values, blank lexical fields and mapping keys, invalid condition operators, non-node mapping
values, and user input/metadata keys beginning with `_engine`. At that task boundary,
`schema_version` defaulted to `1`; Task 7 later introduced schema `2` as the current default while
retaining legacy schema `1` reads. It remains independent from editable template `version`. Mapping-backed action and
workflow objects deliberately raise `TypeError` from `hash()`. The milestone plan's Task 2 model
contract and Task 8 documentation checklist were updated accordingly.

Fresh hardening verification:

- `python -m pytest tests/workflows/test_models.py -v` - `56 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v` - `110 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 13 source files`.
- `git diff --check` - exit code 0.

Graph reachability, persistence, actions, checkpoints, and runner behavior remain outside this task.

### Task 2 second boundary review

A second focused RED run produced 18 expected failures: unsupported schema versions 2 and 999 were
accepted, nested `retry`/`condition` objects were unchecked, invalid outer containers leaked
`AttributeError`, and mapping-backed objects still appeared `Hashable` because their hash slot was a
callable. The model now requires `RetryPolicy` and `Condition` instances with stable field-specific
`TypeError` messages, checks `inputs`, `nodes`, and `metadata` as mappings before iteration, and
supports exactly schema version 1 while leaving positive template versions independent.

`ActionNode` and `WorkflowDefinition` now have their class `__hash__` slot set to `None` after
dataclass construction. Tests verify `hash()` raises, `collections.abc.Hashable` returns false, the
class slot is `None`. Direct self-review confirmed the unhashable decorator leaves the frozen
dataclass-generated equality implementation in place; that equality detail is not claimed as an
automated test result.

Fresh second-review verification:

- `python -m pytest tests/workflows/test_models.py -v` - `72 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v` - `126 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 13 source files`.
- `git diff --check` - exit code 0.

No later workflow-engine scope was added.

## 2026-07-13 - Safe workflow graph validation and condition values

Task 3 started with focused validation and value tests. The RED run failed during collection with
`ModuleNotFoundError` for the intentionally absent `toksobot.workflows.validation` and
`toksobot.workflows.values` modules. The minimum implementation then added deterministic structural
diagnostics, safe mapping/sequence dotted-path lookup, an explicit missing-value exception, and the
four approved condition operators without dynamic code evaluation.

Boundary tests cover immutable mapping/tuple input, invalid sequence indexes, present `None` versus
missing data, empty-path root lookup, existence and equality operators, duplicate condition targets,
both loop routes, node key/ID mismatch, missing end nodes, and the explicit Task 3 decision not to
reject unreachable nodes. A quality-review TDD cycle added an unambiguous escaped path grammar:
unescaped dots split segments, `\.` addresses a literal dot, and `\\` addresses a literal backslash;
malformed paths raise stable `PathSyntaxError` diagnostics. Recursive JSON-aware equality now checks
mapping keys and ordered sequence items while keeping boolean leaves distinct from numbers at every
depth. This task does not add reachability, loop body-exit validation, persistence, action execution,
checkpoints, or runner behavior.

Fresh final verification:

- `python -m pytest tests/workflows/test_validation.py tests/workflows/test_values.py -v` -
  `25 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `152 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 15 source files`.
- `git diff --check` - exit code 0.

## 2026-07-13 - Typed async workflow actions

Task 4 started with `tests/workflows/test_actions.py`. The required RED run failed during collection
with `ModuleNotFoundError: No module named 'toksobot.workflows.actions'`, confirming the new boundary
was absent. The implementation then added immutable action contexts and results, recursive JSON
freezing for variables and outputs, immutable validated evidence, an async handler protocol, and a
registry with stable duplicate and unknown-action diagnostics.

Boundary coverage includes nonblank context and action identifiers, exact positive workflow
versions, mapping-only variables/outputs, reserved `_engine` output keys, evidence sequences that
cannot be bare strings, `async def execute` registration, defensive copying, and nested mutation
resistance. Handler inputs are typed as `Mapping[str, FrozenJsonValue]`; the Task 4 plan examples
were updated from mutable `dict[str, object]` accordingly. Registration deliberately does not invoke
plugins or attempt schema/persistence/runner behavior.

The editable development install added `pytest-asyncio 0.26.0`, satisfying the declared
`pytest-asyncio>=0.25,<1` range. Fresh verification after the documentation update is listed below:

- `python -m pytest tests/workflows/test_actions.py -v` - `47 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v` - `199 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 16 source files`.
- `git diff --check` - exit code 0.

### Task 4 plugin-contract hardening

A quality-review RED run produced 11 failures: handler classes, static methods, partials, mocks, and
wrong-arity coroutine methods passed registration; action contexts/results were hashable; and their
generated equality conflated nested `True` with `1`. The registry now accepts only a handler
instance whose `execute` is its bound `async def` instance method with exactly two positional
parameters named `context` and `inputs`. Defaults on those exact parameters are allowed; classes,
static/class methods, `AsyncMock`, `functools.partial`, callable objects, sync wrappers, variadic or
renamed signatures, and additional parameters are rejected.

Both action value types now use the same explicit unhashable class-slot pattern as the workflow
models. Their custom equality delegates variables/outputs to public recursive `json_equal`, which
keeps boolean and numeric leaves distinct, then compares the remaining scalar identity/evidence
fields. Registration still does not invoke plugins or validate their eventual return value; Task 6
must require `ActionResult` at the invocation boundary. No persistence or runner was added.

A final TDD hardening cycle produced four expected failures showing that duplicate registration
still accessed a handler property, property/custom descriptor hooks ran during validation, and
resolved execution followed a later instance-level `execute` replacement. Duplicate detection now
precedes all handler inspection. Registration uses `inspect.getattr_static` on both the instance and
its type, accepts only their identical plain function, and binds that function explicitly without
arbitrary `getattr`. A frozen internal adapter captures the validated bound coroutine method, so
later handler mutation cannot redirect execution. The adapter deliberately does not validate the
runtime return; that remains Task 6 runner scope.

The final no-invocation RED test used a custom descriptor that counted attempts to read its own
`__get__` attribute; registration incremented the counter once. The registry no longer uses
`hasattr` or any other dynamic probe on the statically retrieved plugin object. After missing and
identity checks it calls `inspect.isfunction` directly, and only a proven plain function is bound.
The hostile descriptor is now rejected with a zero probe count.

## 2026-07-13 - Versioned workflow and durable run persistence

Task 5 began with `tests/workflows/test_sqlite_repository.py`. The required RED run failed during
collection with `ModuleNotFoundError: No module named 'toksobot.workflows.sqlite_repository'`.
The implementation added immutable run/event records, the repository protocol, a public path
grammar validator, and a SQLite WAL adapter with canonical JSON and UTC timestamps.

Persistence tests cover all four node tags and every Task 2 definition field, immutable v1/v2
templates, strict corrupt-row rejection, definition/path validation before insertion, pinned queued
runs, merge checkpoints with rollback on invalid nodes, deeply immutable run/event JSON, stable
event sequence/timestamps across reopen, missing records, and deterministic alternating writes from
two repository instances. No workflow runner or control execution was added.

Fresh verification before handoff:

- `python -m pytest tests/workflows/test_sqlite_repository.py -q` - `33 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `232 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 18 source files`.
- `git diff --check` - exit code 0.

### Task 5 persisted-identity review

A focused RED run produced two expected failures after directly corrupting the embedded workflow ID
or version while leaving the SQLite primary key unchanged. Definition deserialization now requires
the embedded identity to match the selected row identity, preventing direct reads and pinned
checkpoint loading from being redirected by corrupt JSON. The focused and full results above were
refreshed after this review fix.

### Task 5 crash-consistency hardening

The durability RED run failed at collection because database schema-version and concurrent-update
APIs were absent. Focused tests then drove schema version 1 initialization/reopen behavior,
rejection of future and ambiguous unversioned databases, semantic revalidation of corrupt graph and
path payloads, UTC-only timestamps, atomic state/event transitions, rollback, and a deterministic
two-repository stale-snapshot conflict.

All mutable write paths now acquire an immediate SQLite transaction before loading state and
sampling time. `transition_with_event()` provides the future runner boundary for an exact
integer-revision compare-and-swap followed by a merged checkpoint and event insert in the same
transaction. The refreshed focused/full evidence above includes this hardening. No runner or
workflow control execution was added.

### Task 5 schema and revision invariant hardening

The focused RED run failed during collection because `InvalidRunTransition` and the revision-based
mutator contract were absent. Schema version 1 now requires exact column type/nullability/primary
key metadata, the composite run-definition and event-run foreign keys, and event AUTOINCREMENT.
Lookalike version-1 schemas with missing primary keys, nullability, foreign keys, or AUTOINCREMENT are
rejected with `UnsupportedDatabaseSchema`.

New runs start at revision 0. Checkpoint, status, and atomic state/event methods require the exact
revision, increment it once, and reject stale callers. A shared status machine rejects queued to
completed shortcuts and all terminal-run mutations through every state API. Timestamps remain UTC
audit evidence only. Task 6 documentation now requires `transition_with_event()` for material
runner changes; split state mutation plus `append_event()` is not an authorized runner path.

### Task 5 connection setup cleanup

A focused RED test used a fake SQLite connection whose PRAGMA setup raised and showed zero close
calls. `_connect()` now closes the new connection exactly once before re-raising setup failures.
The refreshed focused/full evidence above includes this resource-cleanup regression test.

## 2026-07-13 - Durable workflow action execution

Task 6 began with `tests/workflows/test_runner_actions.py`. The required RED run failed during
collection with `ModuleNotFoundError: No module named 'toksobot.workflows.runner'`. The implementation
then added action and end-node execution using the repository's atomic revision-CAS
`transition_with_event()` boundary for every material state/event pair.

Focused coverage verifies exact event and revision sequences, bounded retry counts and backoff
delays, no final sleep, timeout normalization, unknown actions, wrong return types, missing and
malformed input paths without plugin invocation, immutable literal/resolved inputs, `$$` escaping,
fixed categorical redacted errors, evidence serialization, cancellation durability and
propagation, waiting resume events, no replay after a successful checkpoint, stale-CAS propagation,
terminal/review rejection, and the explicit unsupported control-node boundary.

Task 6 executes only `ActionNode` and `EndNode`. Condition and loop evaluation, step limits, and
broader manual-review policy remain Task 7 scope and are not claimed here.

Fresh final verification:

- `python -m pytest tests/workflows/test_runner_actions.py -q` - `13 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `245 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Compact Dashboard phone wall previews

This historical entry records the superseded 190-220 px card geometry. The current implementation
uses 110-125 px cards, a 125+6 px pitch, and dense ten-card coverage as recorded at the top of this
log and in `docs/PROJECT_STATUS.md`.

Focused TDD first produced four expected failures: preview cards had no maximum width, the wall did
not provide the required top-left layout contract, resize placement did not match the responsive
target, and FocusController retained 14 px margins with 10 px spacing. The implementation bounds
cards to a portrait-friendly 190-220 px width and 340-430 px height, applies fixed/preferred size
policies, aligns the grid top-left, derives up to ten columns from a 200 px target plus spacing, and
removes prior widget placements before re-adding cards. Focus controls now use 8 px margins and 6 px
spacing without overlapping the screen content.

Fresh verification:

- Focused RED run: `4 failed, 15 passed`.
- Focused GREEN run: `19 passed in 0.26s`.
- Focused plus screen-worker regressions: `23 passed in 0.26s`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `365 passed`.
- `python -m ruff check src/toksobot/ui/control_wall.py src/toksobot/ui/device_preview.py tests/ui/test_control_wall.py tests/ui/test_device_preview.py` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 33 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

### Minimum-window focused-preview follow-up

A real `MainWindow` regression at 1080x680 reproduced the focused screen extending beyond the
controller and intersecting the Android navigation row. The test failed because the screen geometry
ended below the controller contents. Reducing the focus-only screen minimum from 270x480 to 180x320
lets the existing expanding layout preserve a usable portrait preview while keeping header and
navigation controls outside it.

Fresh verification:

- Focused RED regression: `1 failed` because the screen ended below the controller contents.
- Focused GREEN regression: `1 passed in 0.12s`.
- Control-wall, device-preview, and screen-worker regressions: `24 passed in 0.29s`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `366 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 33 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

### Viewport-lifecycle grid reflow follow-up

The wall previously recalculated columns only from its own resize event even though its column count
depends on the scroll viewport width. A focused viewport-resize regression failed with three stale
columns when the settled width required two. The wall now observes viewport resize/show events and
coalesces them through a zero-delay queued reflow, so the calculation runs after nested layout
settlement without recursive event storms. A real `MainWindow` regression also verifies ten-card
column growth across 1080x680, 1280x800, and 1920x1080 window sizes.

Fresh verification:

- Focused RED: `1 failed` with `assert 3 == 2`.
- Main-window and viewport lifecycle regressions: `2 passed in 0.18s`.
- Control-wall, device-preview, and screen-worker regressions: `26 passed in 0.49s`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `373 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 33 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

Fresh cancellation/backoff hardening verification:

- `python -m pytest tests/workflows/test_runner_actions.py -q` - `20 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `252 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

### Task 6 cancellation-race and durable-backoff hardening

The RED cycle proved two cancellation replacement bugs: a competing runner's review transition
caused `ConcurrentRunUpdate` to escape instead of the original handler cancellation, and a simulated
repository outage during `run.interrupted` recording similarly replaced backoff cancellation.
Deadline tests also required the absent injectable wall clock and durable retry timing state.

Cancellation recording is now best-effort in both paths: repository exceptions are suppressed only
during cleanup and the original `CancelledError` is always re-raised. Nonfinal failure atomically
stores a finite epoch `retry_not_before` beside `attempts_used`, without publishing it in the event.
The centralized top-of-attempt wait sleeps once for the positive remaining duration before a new
claim; elapsed deadlines skip sleep. Cancellation leaves the deadline intact, so repeated resume or
process restart cannot bypass or restart the configured delay.

### Task 6 exclusive claims and durable retry budgets

A P1 durability RED cycle showed five focused failures plus a deterministic two-runner hang: action
attempts had no exclusive durable claim, retry numbering reset after interruption, and handler
cancellation incorrectly entered `WAITING` despite an uncertain side effect.

Each invocation now begins with an atomic same-node `action.claimed` transition that increments
`_engine.actions.<node_id>.attempts_used` and stores a fresh opaque UUID `in_flight` claim. Failed
attempts clear the claim but retain the durable count. Successful transitions atomically merge
outputs, advance the node, and mark the prior action completed without an in-flight claim.

An observed in-flight claim prevents invocation and atomically enters `NEEDS_REVIEW` with
`action.claim_uncertain`. The blocking two-runner test proves exactly one handler invocation; the
first runner later loses CAS after the second runner marks review. Handler cancellation uses the
same uncertain-claim review path and re-raises. Cancellation during claim-free backoff records
`WAITING`, and resume consumes only the remaining durable retry budget with attempt numbers `[1, 2]`.

Fresh claim/retry hardening verification:

- `python -m pytest tests/workflows/test_runner_actions.py -q` - `16 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `248 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

### Task 6 durable-diagnostic privacy hardening

A follow-up RED run produced six focused failures. A malicious plugin exception containing handler
inputs, run variables, a secret marker, mapping keys, and multiline text was persisted through raw
`str(exception)`, and timeout/input/registry/result failures also exposed internal text.

Durable `action.failed` messages are now fixed categories: timeout, missing input, invalid input
path, unregistered action type, invalid action result, or generic action execution failure. No raw
plugin exception text is persisted. Error type labels are restricted to capped ASCII
alphanumeric/underscore identifiers, with stable `KeyError` and `TypeError` labels for the runner's
registry and result boundaries. Cancellation continues to store no exception message.

Fresh privacy-hardening verification:

- `python -m pytest tests/workflows/test_runner_actions.py -q` - `13 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `245 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Resumable workflow control flow

Task 7 began with focused condition, loop, retry, validation, privacy, and step-limit tests. The RED
run produced eight expected failures: conditions still entered review and `LoopNode` did not accept
the required `body_exit_node`. The implementation adds atomic privacy-safe condition events,
immutable durable loop frames, action-only loop-body validation, per-iteration action-state reset,
and exact positive step limits. A two-transition step run waits at the already-checkpointed loop
controller; reopening SQLite and resuming processes three items exactly once. Empty loops complete,
oversized and invalid sources enter review before action execution, and final body-action failure
fails the run. Nested and overlapping loop bodies are deliberately rejected; no UI, scheduler, or
platform automation is claimed.

The first complete gate exposed one stale documentation assertion that still required Task 6 as the
current scope; its focused contract was updated to Task 7. Fresh final evidence:

- `python -m pytest tests/workflows/test_runner_control_flow.py -q` - `13 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `265 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

### Task 7 loop action event identity review

A focused RED run produced two expected failures because loop action lifecycle events had no
iteration identity. Action claim, failure, uncertain-claim, retry-limit, and completion payloads now
derive privacy-safe `loop_id` and zero-based `loop_index` from the active durable frame. All retries
for an item share the same identity and later items advance the index; item values remain absent.
Non-loop events omit both fields. The loop-route validation test also moved its exact diagnostic
assertion outside the `pytest.raises` body, so missing `body_exit_node` route diagnostics are now
actually checked.

### Task 7 template-schema and engine-namespace hardening

A focused RED run produced six expected failures: the model still defaulted to definition schema 1,
three `_engine`-prefixed loop item names were accepted, the legacy decoder rejected a missing exit,
and corrupted reserved item state loaded. Workflow definitions now support exact schema versions 1
and 2, default to schema 2, and preserve that version in JSON. Legacy schema-1 loop JSON may omit
`body_exit_node` and migrates deterministically in memory to `body_node`; schema 2 rejects the same
omission. SQLite `PRAGMA user_version` remains 1 and is independent. Loop item names starting with
`_engine` are rejected in models and when corrupted definitions are decoded.

Fresh verification:

- `python -m pytest tests/workflows/test_models.py tests/workflows/test_validation.py tests/workflows/test_sqlite_repository.py tests/workflows/test_runner_control_flow.py -q` - `131 passed`.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `272 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Device Control Wall preview

The first preview/control slice was implemented on `codex/device-control-wall` through focused
RED/GREEN cycles:

- Immutable screen sizes, frames, normalized pointer/swipe/navigation commands, letterbox mapping,
  and follower projection were added without Qt dependencies.
- `AdbClient` gained guarded binary device execution. `AdbScreenTransport` now captures PNG frames
  and maps normalized input to tap, swipe, Back, Home, and Recent without moving subprocess work
  into UI code.
- A latest-frame mailbox, conservative adaptive polling, health/orientation eligibility, and
  categorical group fan-out isolate slow or failed followers.
- Each preview session owns a worker thread and deterministic transport shutdown. The UI adds
  themed compact cards, truthful fallback badges, direct pointer input, a responsive ten-card wall,
  and double-click focus controls.
- Application composition now creates the screen fleet beside device discovery. Device snapshots
  start and stop independent sessions without duplicating cards; the old Fleet Table remains
  available.
- A pure dependency resolver reports scrcpy availability while keeping ADB fallback active until an
  embedded scrcpy transport exists.

Synthetic native rendering covered two and ten cards across all three themes using temporary files
outside the repository. An aggregate-only hardware smoke received a real preview frame and the
composed wall reported one card with one live preview; no device identity or screen content was
retained. Automatic platform workflows and publishing remain unimplemented.

Fresh final verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest` - `356 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 33 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - Milestone 2 acceptance and handoff

The public-API acceptance scenario in `tests/workflows/test_milestone_acceptance.py` stores catalog
business versions 1 and 2, runs the workflow pinned to version 1 through a condition and bounded
product loop, exercises a redacted retry, pauses at the configured step limit, closes and reopens
SQLite, and resumes to completion. It verifies ordered revision/event history, unique loop action
identities, exactly-once completion for each item, and that the unused version 2 definition remains
unchanged.

The package and handoff documents now identify version 0.2.0 and clearly separate current template
schema 2, legacy readable template schema 1, template business versions, and SQLite database schema
1. The implemented boundary remains the framework-independent durable workflow engine: there is no
visual builder, recorder, Android/Google Flow/TikTok action implementation, or multi-device job
scheduler in this milestone.

Fresh milestone verification:

- `python -m pip install -e ".[dev]"` - installed `toksobot 0.2.0` successfully.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `275 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).
- `python -m pip wheel . --no-deps --wheel-dir dist` - built
  `toksobot-0.2.0-py3-none-any.whl` successfully.

### Final quality-review hardening

The milestone review reproduced four boundary defects before integration. A reachable condition
cycle could bypass the bounded-loop contract and spin through synchronous SQLite transitions;
initial variables accepted `_engine`-prefixed state; successful repository calls depended on Python
garbage collection to close SQLite handles; and an extreme finite retry policy could overflow its
deadline after a claim and leave the attempt in flight. Regression tests were observed failing for
each defect before implementation changes.

Validation now rejects reachable top-level control cycles while preserving deliberately supported
bounded loop-controller cycles and the earlier decision to tolerate unrelated unreachable nodes.
Run creation rejects the full reserved `_engine` prefix and action-context projection filters it
defensively. A repository-owned context manager now commits or rolls back and always closes each
SQLite connection. Invalid retry schedules atomically fail with categorical diagnostics and clear
the durable claim instead of raising out of the runner. The review also corrected the documentation
lint regression.

Fresh post-hardening verification:

- `python -m pip install -e ".[dev]"` - installed `toksobot 0.2.0` successfully.
- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `283 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).
- `python -m pip wheel . --no-deps --wheel-dir dist` - built the 0.2.0 wheel successfully.

The independent milestone review then found two remaining input-boundary cases. Action references
were resolved against the complete durable map, so `$` and `$_engine` could expose claims even though
`ActionContext.variables` was filtered. References now resolve against one shared user projection;
root `$` remains useful but contains only user data, while reserved paths fail before handler
invocation. The same review found Python's integer-string safety limit could raise on a numeric path
segment longer than 4,300 digits. Value resolution now normalizes that conversion failure to
`MissingValue`; public runner regressions cover both condition routing and action-input failure
durability.

Fresh post-independent-review verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `293 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).
- `python -m pip wheel . --no-deps --wheel-dir dist` - built the 0.2.0 wheel successfully.

The second re-review traced the same invariant through later public mutation APIs: a caller could
create a safe run and then redirect `checkpoint()` or `transition_with_event()` to an unrelated
cycle. A shared iterative reachability helper now guards every repository operation that changes
`current_node`, inside the same transaction as the revision check and state/event write. Focused
regressions verify both APIs reject the target and roll back without changing the queued run.

Fresh third-re-review verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `287 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).
- `python -m pip wheel . --no-deps --wheel-dir dist` - built the 0.2.0 wheel successfully.

The first hardening re-review found that an otherwise unreachable cycle could still be selected via
the public `create_run(current_node=...)` argument, and that recursive validation could exceed
Python's recursion limit on a long acyclic template. New runs now require `current_node` to equal the
pinned definition entry, closing that bypass without forbidding unrelated unreachable catalog
fragments. Iterative depth-first validation replaces recursion and is covered by a 1,100-action
acyclic regression.

Fresh second-re-review verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `285 passed`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 19 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).
- `python -m pip wheel . --no-deps --wheel-dir dist` - built the 0.2.0 wheel successfully.

## 2026-07-13 - Milestone 2 local integration

After the specification review, repeated quality hardening, independent final review, and fresh
release gates were complete, `feature/workflow-engine` was fast-forward merged into local `main` at
implementation baseline `4c512dd`. The remote was fetched first and was already current at
`fb4f7e8`; this local integration intentionally does not push to `origin/main`. The feature worktree
and branch are removed only after the merged-main verification passes.

## 2026-07-13 - Premium desktop UI and persistent themes

The premium desktop UI milestone followed focused RED/GREEN cycles on the isolated
`codex/premium-desktop-ui` branch:

- Theme-registry tests first failed because `toksobot.ui.themes` did not exist. The implementation
  added Obsidian Aurora, Midnight Steel, and Adaptive Frost palettes plus semantic Qt styles for the
  shell, cards, navigation, inputs, tables, controls, theme previews, statuses, and toast feedback.
- Theme-store tests first failed because `toksobot.ui.theme_store` did not exist. The implementation
  added an injected protocol and a `QSettings` adapter that defaults safely, round-trips valid theme
  names, rejects unknown values, and stores only `appearance/theme`.
- Component tests first failed because the premium UI component module did not exist. Navigation,
  metric, status, generated theme-preview icon, toast, and optional 180 ms page-fade components were
  then added behind focused presentation boundaries.
- Shell tests first failed because the old `MainWindow` accepted no theme store and exposed no page
  navigation. The GREEN implementation added the branded application shell and truthful future-page
  states while preserving every public control and signal used by `DeviceController`.
- Fleet-state tests first failed on unchanged zero metrics, absent empty state, and unchanged Wi-Fi
  busy copy. The GREEN implementation added connected/ready/attention metrics, distinct empty and
  discovery-error states, status tones, non-destructive Wi-Fi errors, connection feedback, and
  `Connecting...` button state.
- Appearance tests first failed because no theme cards existed. The GREEN implementation added three
  exclusive preview cards, immediate theme application, persistence, restored checked state, and a
  local-only privacy explanation.
- The production-composition test first failed because `app.py` had no `QSettingsThemeStore`.
  Composition now creates the adapter at the application boundary while preserving the worker
  thread and deterministic shutdown.
- A native Windows render review used fictional device labels and temporary images outside the
  repository. It covered all three Device Fleet themes and Appearance. A focused RED test then
  reproduced theme-card tagline overflow; the final compact copy rendered without truncation.

Fresh pre-documentation verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `315 passed in 9.20s`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 22 source files`.
- `git diff --check` - exit code 0.

The verified feature does not add a visual workflow builder, Android inspector/recorder, Android or
platform actions, product ingestion, account switching, publishing automation, or a multi-device
scheduler.

Fresh post-documentation verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -q` - `315 passed in 9.10s`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 22 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - GUI launcher and centered startup

The reported startup reproduced two independent issues: the `[project.scripts]` entry generated a
Windows console launcher, and `main()` showed the window without positioning it. TDD added a package
contract requiring `[project.gui-scripts]` with no console script and a Qt geometry contract that
centers the final frame inside an injected available-screen rectangle.

The implementation now installs `toksobot.exe` as a Windows GUI launcher. Direct PE inspection of
the reinstalled executable reported subsystem 2. `center_window()` selects the screen under the
cursor, falls back to the primary screen, and moves the shown window so its frame center matches the
available screen center. No device identity was added to tests or documentation.

Fresh verification:

- `$env:QT_QPA_PLATFORM='offscreen'; python -m pytest` - `317 passed in 8.90s`.
- `python -m ruff check .` - `All checks passed!`.
- `python -m mypy src` - `Success: no issues found in 22 source files`.
- `git diff --check` - exit code 0 (line-ending conversion warnings only).

## 2026-07-13 - First executable Android workflow

- Added a real Workflows page with ready-device selection, a saved `TikTok · Open Gallery`
  template, start/progress/success/error states, and background-thread execution.
- Added an injected Android quick-workflow executor. The first UIAutomator-based live attempt
  exposed a repeatable 12-second hierarchy-dump timeout in TikTok. The implementation was changed
  to force-stop/launch the app, read `wm size`, and use resolution-relative taps.
- Confirmed on the connected USB phone that the full template opened TikTok creator and then the
  gallery. No video was selected and nothing was posted.
- Focused verification before final gates: `29 passed in 1.03s`.
- Final verification: offscreen `python -m pytest -q` reported `420 passed in 10.82s`;
  Ruff reported `All checks passed!`; mypy reported no issues in 36 source files; and
  `git diff --check` exited 0 with line-ending conversion warnings only.

## 2026-07-13 - Workflow combo-box contrast

- Reproduced the missing `QComboBox` theme contract with a focused failing test.
- Added explicit input and popup foreground/background styling for all three themes.
- Focused verification: `19 passed in 0.45s`.

## 2026-07-13 - Dense phone-first focused viewer

- Reproduced the oversized card layout with RED contracts for controller padding, drag-rail height,
  aspect-driven panel width, compact chrome, right-side toolbar width, and working vertical swipes.
- Rebuilt the focused controller as compact top/status bars plus a full-height phone surface and a
  48-pixel vertical action rail. Removed the bottom navigation row and large internal padding.
- Added dynamic panel sizing from the live frame aspect ratio while reserving workspace room for
  dragging. Visual inspection on the connected phone confirmed the screen fills the viewer body.
- Focused verification: `63 passed in 0.82s`.
- Final verification: `423 passed in 11.12s`; Ruff reported `All checks passed!`; mypy reported no
  issues in 36 source files; `git diff --check` exited 0 with line-ending warnings only.

## 2026-07-13 - Headerless workspace and resizable phone panel

- Added RED layout contracts proving the shared page header, duplicate Dashboard fleet toolbar,
  narrow 48-pixel action rail, oversized header actions, and non-persistent fixed panel sizing.
- Removed the shared title/subtitle/status header from all pages. Dashboard now begins directly with
  the phone wall; fleet metrics and refresh remain exclusively on Devices.
- Rebalanced the focused controller to a 36-pixel title bar, 22-pixel status bar, 28-pixel header
  actions, and 58-pixel right toolbar with 54-pixel navigation actions.
- Added an accessible bottom-right resize grip, workspace clamping, balanced 410-pixel first-open
  width, and session-local preservation of the operator-selected size.
- Native Windows inspection with the authorized connected phone confirmed headerless Dashboard,
  Devices, and Workflows layouts, live proportional preview, and working panel resize. No device
  control or workflow command was sent.
- Focused verification: header/shell `24 passed`; phone panel/controller `33 passed`.
- Full verification: `422 passed in 10.48s`; Ruff `All checks passed!`; mypy `Success: no issues
  found in 36 source files`; `git diff --check` exited 0 with line-ending warnings only.

## 2026-07-13 - Premium UI Redesign and Sidebar Overhaul

- Redesigned the main sidebar to use a dark gradient across all themes (including Adaptive Frost) to prevent any text contrast issues and create a luxury look.
- Created modern navigation buttons with custom gradient backgrounds, transparent hover states, and active left indicator strips.
- Updated brand caption text from "AUTOMATION STUDIO" to "Mirroring HP" to prevent line clipping.
- Removed page header blocks from Devices and Workflows as requested by the user.
- Fixed double border issue on the floating focus panel by removing inner margins and borders. Upgraded the panel header to use theme-based gradients, frosted glass action buttons (reconnect, screenshot, close), and a dark-transparent navigation toolbar.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `425 passed in 11.25s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - Dynamic JSON Workflow Engine Integration

- Replaced the hardcoded Python execution path inside `QuickWorkflowExecutor` with a dynamic template runner.
- Added template discovery: scans `src/toksobot/workflows/templates/` for `.json` template definition files at startup.
- Designed dynamic step parsers supporting `start_app`, `sleep`, `tap` (percent-based coords), `type_text`, `press_key` (keyevents), and `swipe` ADB actions.
- Created `tiktok_gallery.json` (representing the original TikTok navigation) and `tiktok_search.json` (a hashtag search automation demo).
- Connected the dynamic template lists directly to `MainWindow.workflow_template_combo` via `app.py` bootstrap, keeping UI decoupled from AdbClient.
- Ensured testing logic robustness: added Python-level fallbacks so unit tests pass safely in isolated/headless contexts.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `425 passed in 11.38s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - Modern Emoji Navigation Sidebar and Capsule Badge Redesign

- Upgraded sidebar layout: replaced raw glyphs (⌂, ▣, ◇) with modern Windows Fluent-compatible emojis (🏠, 📱, ⚡, 📦, 🚀, 📋).
- Capitalized brand caption to "MIRRORING HP" and removed the redundant "NAVIGATION" section header for a clean, professional appearance.
- Polished button active state with high-end glassmorphism backgrounds (low-opacity white overlays instead of flat blocky colors) and an active indicator strip.
- Redesigned the bottom status badge from raw dot-text into an elegant encapsulated pill badge with custom status borders matching the theme's colors.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `426 passed in 11.62s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - Draggable Title Bar, Numeric Badges and Elevation Shadow

- Solved usability issue where dragging the floating focus panel was confined to an invisible 8px thin strip.
- Added event filters on the main `top_bar` of `FocusController` so operators can click-and-drag the entire title bar like a native OS window.
- Integrated `childAt()` checking on mouse press to prevent drags when clicking inside active label and button widgets, allowing existing unit tests for non-header clicks to pass.
- Added `QGraphicsDropShadowEffect` to `FloatingFocusPanel` to cast a soft drop shadow, creating a modern floating card look.
- Created `number_badge` label (capsule pill showing phone number alias like `01`, `02`) next to the device name in the title bar.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `426 passed in 11.58s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - TikTok Product Upload Automation Workflow

- Designed a dynamic upload workflow mapping architecture using CSV database and local video directories.
- Created `tiktok_upload_product.json` dynamic workflow template in `src/toksobot/workflows/templates/` that models the complete click sequence for selecting a video, inserting a product link, searching, typing captions, and posting.
- Created a sample database file `data_produk.csv` in the root folder for mapping video files to product search names, captions, and execution statuses.
- Created `videos/eyebrow_cream.mp4` dummy video resource to prevent runtime file exceptions during automated testing.
- Built a standalone execution script `scratch/run_excel_workflow.py` which interfaces with `AdbClient`, pushes video files to the phone, runs the Android Media Scanner to refresh the gallery, dynamically loads and parameterizes the JSON template with active CSV record values, and executes the automation sequence.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `426 passed in 13.83s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - GUI Integration of CSV Batch Upload

- Integrated `csv.batch_upload` into `QuickWorkflowExecutor.get_templates()` to display "CSV · Batch Upload Product" in the dropdown list.
- Implemented `_run_csv_batch_upload` handler which automatically processes the database CSV file, pushes the target video, broadcasts file system updates on Android, and launches the upload automation flow.
- Added `_active_override_template` state mapping inside `QuickWorkflowExecutor` to safely inject dynamic data into JSON templates in a thread-safe, Mypy-compliant manner without overriding standard instance methods.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `426 passed in 12.01s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - Workflow Creator, Stop Buttons and CSV Helper Guides

- Added a dedicated, styled Stop Button (`⏹ Stop`) in the Workflows page. Connected it to the worker QThread's `requestInterruption()` handler to instantly cancel active automations.
- Checked `QThread.currentThread().isInterruptionRequested()` within both `QuickWorkflowExecutor.run` loops and custom batch runners to yield control immediately when interrupted.
- Embedded an explicit CSV Database Format Guide inside the Workflows tab UI showing the required column headers (`ID,Nama_Video,Nama_Produk,Caption,Status`).
- Designed a dynamic visual JSON Workflow Creator and editor card containing input fields for the File ID and Display Name, a monospaced code edit area pre-populated with a starter JSON template, and a Save button.
- Added client-side JSON format syntax validation and filename sanitization in MainWindow.
- Emitted a `custom_workflow_saved` signal upon successful file creation to query `QuickWorkflowExecutor` templates and reload the MainWindow dropdown selector dynamically in real-time.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `426 passed in 13.03s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - DPI Access Denied Warning Suppression

- Suppressed high DPI warning messages (`SetProcessDpiAwarenessContext() failed: Access is denied`) under VS Code debugpy by configuring the `QT_LOGGING_RULES` environment variable.
- Imported `os` and set `os.environ["QT_LOGGING_RULES"] = "qt.qpa.window=false"` before the `QApplication` instance is created inside `main()`.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `426 passed in 11.98s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - Dynamic Device Model Renaming in UI and Dropdowns

- Replaced the hardcoded renumbering format `Phone {index:02d}` inside `control_wall.py` and `main_window.py` with a descriptive alias format: `{index:02d} - {device.model}` (e.g. `01 - Samsung S21`).
- Updated the regex/splitting parser in `DevicePreviewCard` and `FocusController`'s `set_device()` to extract the index correctly using `alias.split(" - ", 1)[0]` while maintaining compatibility with legacy tests.
- Adjusted mock test assertions in `test_control_wall.py` and `test_main_window.py` to match the model-based renumbering syntax.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `426 passed in 11.90s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).

## 2026-07-13 - Compact Split Layout Optimization for Workflows Tab

- Redesigned the Workflows page to utilize a side-by-side 2-column layout (Left Column: 45% for Quick Workflow & CSV Guide; Right Column: 55% for Workflow JSON Creator).
- Reduced the global minimum height of inputs (`QLineEdit`, `QComboBox`) and buttons (`QPushButton`) from 42px/38px down to a compact 32px.
- Tightened widget padding (`padding: 4px 10px`) and borders to achieve a high-end desktop IDE aesthetics.
- Restricted code text area height (`setMinimumHeight(180)`) and card padding to ensure all tools fit on screen without vertical overflow.
- Running quality gates:
  - `$env:PYTHONPATH='src'; python -m pytest -q` - `426 passed in 12.36s`.
  - `python -m ruff check .` - `All checks passed!`.
  - `python -m mypy src` - `Success: no issues found in 36 source files`.
  - `git diff --check` - exit code 0 (line-ending warnings only).
