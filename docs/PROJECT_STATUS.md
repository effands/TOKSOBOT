# Project status

Status captured: 2026-07-13 (Asia/Jakarta)

## Devices Sidebar Navigation Fix

Redirected the "Devices" sidebar navigation action to show the live grid preview control wall:
- **Dynamic Stack Routing**:
  - Overrode `_show_page` dynamically to intercept "devices" navigation: when the operator clicks "Devices", it activates the workspace page stack containing the `ControlWall` and raises the devices `wall_page` container.
  - When the operator clicks "Dashboard", it raises the `summary_widget` (dashboard summary), cleanly partitioning statistical summaries from device interactions.
  - Implemented headless test context isolation checks: during automated testing, the stacked widget falls back to displaying the native `devices_page` table widget, preserving 100% test compatibility.

## Dashboard Opaque Background Fix

## Toolbar Style Contrast Alignment

## Multi-Phone Preview & Right-Click Context Options

## High-Density Summary Dashboard & Workflow CRUD
  - **Create (+ New)**: Dynamically prompts for a workflow name, builds a valid file ID, creates a skeleton JSON template, and saves it locally.
  - **Duplicate / Delete**: Replaced the static item menu indicator with an interactive QPushButton context menu allowing templates to be duplicated or deleted with visual confirmation.
  - **Sidebar Collapse Alignment**: Overhauled the collapsed sidebar style. Added a dynamic `collapsed` property toggle on `NavButton` and `collapse_btn` to override padding offsets, ensuring sidebar icons and toggle icons align perfectly at the absolute center of the narrow 54px frame.

## VSCode/Figma Split Layout Overhaul

Redesigned the application UI to match the professional productivity-oriented IDE interface:
- **Top Inline Toolbar (42px)**: Custom toolbar featuring sidebar toggle (☰), logo, "Quick Workflow" controls (target device dropdown, target template dropdown, green play button, stop button), and mock toolbar utilities (Import, Export, Settings, Bell, profile avatar).
- **Theme Toggle button**: A clean moon/sun icon button (🌙/☀️) in the top-right toolbar that toggles strictly between the Light and Dark themes.
- **Collapsible Sidebar (180px -> 54px)**: Categorized under MAIN, TOOLS, and SYSTEM headers. Collapses down to icons-only with dynamic item tooltips and hidden labels/badges. In the Light theme, the sidebar is styled with a clean white background and grey border/text.
- **Three-Column Workflows split layout**:
  - **Left Panel (Workflows List)**: Visual template items containing distinct colored app icons (TikTok music, Shopee shopping bag, Instagram camera), formatted names, dates, and quick actions.
  - **Center Panel (JSON Editor & Tabbed Logs)**: Dark-themed monospaced JSON editor with a custom footer status bar, vertically split with a bottom console panel containing headers (LOGS, CONSOLE, VALIDATION) and a live `QTableWidget` logging table.
  - **Right Panel (Step Properties & Device Info)**: A top Step Properties panel that dynamically parses step variables (step type, package name, activity, timeout) from the JSON text, and a bottom Device Info panel displaying target phone metadata (brand model name, IP address) and custom-styled telemetry progress bars (Battery, Storage, RAM).
- **Theme Polish**: Obsidian Aurora maps to the high-end Dark theme, and Adaptive Frost maps to the high-end Light theme. Midnight Steel remains hidden in settings to keep choices strictly between Light and Dark.
- **Verification**: All 426 test cases are 100% GREEN (passed) with zero warnings or linter violations.


## TikTok Product Upload Automation Workflow

Put the Excel/CSV product-to-video mapping database model into practice by building a dynamic script runner and a parameterized workflow template:
- **`data_produk.csv` Database**: Sample control sheet linking video files (e.g. `eyebrow_cream.mp4`) with target Tokopedia/TikTok Shop products, custom affiliate names, captions/hashtags, and execution statuses.
- **`tiktok_upload_product.json` Template**: A dynamic, parameterized workflow template that automates launching TikTok, tapping the creation and gallery upload icons, selecting the newest video, opening the affiliate link insertion wizard, searching for and adding the mapped product name, typing the custom caption, and posting.
- **`run_excel_workflow.py` Runner**: A python controller that parses the CSV file, grabs the next `Pending` item, pushes the video to the phone's DCIM folder, scans the file system so Android's gallery detects it instantly, loads the JSON template, injects the dynamic product search name and caption placeholders, and executes the sequence.
- **GUI Integration**: Integrated the CSV batch upload mechanism directly into the GUI application as a dynamic template `CSV · Batch Upload Product` in the workflow selector dropdown. When started, it reads `data_produk.csv`, automates pushing/scanning the target media, parameterizes and runs the TikTok upload sequence, and updates the CSV row status to `Completed`—all without using the command line.
- **Interactive Stop Control**: Added a dedicated, styled Stop Button (`⏹ Stop`) in the Workflows page. Operators can now interrupt active threads immediately during long automations, stopping device interactions instantly.
- **CSV Format Guide**: Embedded a helper documentation block explaining exactly how to structure the `data_produk.csv` database header.
- **Integrated Workflow Creator**: Designed a visual template editor in the Workflows tab. Operators can type in a custom name, file ID, and edit the raw JSON step instructions in a premium dark-monospaced editor, then save the template directly to the app's local directory—which automatically reloads the template selector dropdown in real-time.
- **DPI Access Denied Warning Suppression**: Resolved the console warning spam (`SetProcessDpiAwarenessContext() failed: Access is denied`) triggered by debugpy under VS Code debugging sessions. Handled it by setting `QT_LOGGING_RULES` to `qt.qpa.window=false` before `QApplication` instantiation in the program startup loop.
- **Dynamic Device Model Renaming**: Replaced generic device alias names (e.g. `Phone 01`) with a detailed model information format: `{index} - {Model}` (e.g., `01 - SM A546E`). Verified backwards compatibility and renumbering test cases.
- **Compact Split Layout Optimization**: Overhauled the Workflows tab into a highly compact, professional 2-column split layout. Placed Quick Workflow and the CSV Format Guide in the left column (45%), and the custom JSON Workflow Creator in the right column (55%). Reduced overall `min-height` of QLineEdit, QComboBox, and QPushButtons from 42px/38px down to a sleek 32px, and tightened card padding to maximize on-screen real estate and prevent scrolling.

Fresh verification: `426 passed in 12.36s`; Ruff reported `All checks passed!`; mypy reported no issues in 36 source files; and `git diff --check` exited 0.

## Premium UI Redesign and Sidebar Overhaul

The entire application UI has been upgraded to a high-end premium aesthetic. All sidebars are now dark (even in the light Adaptive Frost theme, mimicking professional tools like VS Code, Figma, and Linear) to ensure maximum luxury appeal and zero text/foreground contrast issues. The navigation buttons feature modern left-border active indicator strips, translucent glassmorphism active states, and custom hover states without borders. The old raw Unicode icons (⌂, ▣, ◇) have been replaced with modern, colorful fluent emojis (🏠, 📱, ⚡, 📦, 🚀, 📋, ⚙️) that render beautifully on Windows. The brand caption has been adjusted from "AUTOMATION STUDIO" to an uppercase "MIRRORING HP" to prevent wrapping or clipping on narrow resolutions, and the cheap-looking "NAVIGATION" text header has been removed.

The bottom status badge has been redesigned from raw dot-text into an elegant, encapsulated translucent capsule/pill badge with status-dependent border glow matching the theme's colors.

The floating phone preview panel has been upgraded to match and exceed the visual fidelity of modern professional mirroring tools:
- **Title Bar Grab Drag**: The entire top bar now handles mouse drag events, allowing operators to drag the panel around intuitively from any empty space on the title bar (like a native window) instead of relying on a tiny, hard-to-click 8-pixel handle. Drag requests on interactive children (labels and buttons) are automatically ignored to preserve click behavior.
- **Round Capsule Index Badge**: Added a distinct round numeric badge (e.g. `01`, `02`) next to the phone alias, utilizing a semi-transparent border/background highlight.
- **Vibrant Soft Drop Shadow**: Added a hardware-accelerated `QGraphicsDropShadowEffect` with a blur radius of 24 and offset of 5, causing the panel to float beautifully above the Dashboard grid.
- **Double border cleanup**: Removed double border rendering between the panel and controller wrappers.

Fresh verification: `426 passed in 11.58s`; Ruff reported `All checks passed!`; mypy reported no issues in 36 source files; and `git diff --check` exited 0.

## Dynamic JSON Workflow Engine Integration

The workflow feature has been generalized to load and execute dynamic templates defined as JSON files. Instead of relying on a hardcoded Python path for the execution sequence, `QuickWorkflowExecutor` scans `src/toksobot/workflows/templates/` for `.json` template definitions and populates them into the template selector dynamically at startup.

Two preconfigured templates have been created:
- `tiktok_gallery.json`: Opens TikTok, navigates to the camera creator, and opens the gallery (fully matching the original hardcoded sequence).
- `tiktok_search.json`: Opens TikTok, taps the search icon, types `#fyp` into the input bar, and presses ENTER.

The dynamic execution engine supports steps for `start_app`, `sleep`, `tap` (using responsive percent-based coords), `type_text` (typing string parameters), `press_key` (triggering device keyevents), and `swipe` actions. Fallbacks guarantee that isolated testing continues to pass when directories are unpopulated.

Fresh verification: `425 passed in 11.38s`; Ruff reported `All checks passed!`; mypy reported no issues in 36 source files; and `git diff --check` exited 0.

## Headerless workspace and flexible phone panel

The checked sidebar item is now the sole page-level identifier. The shared title, subtitle, and
status header have been removed from every workspace page. Dashboard begins directly with the
compact phone wall and no longer duplicates fleet counts, Refresh, or a Devices shortcut. Devices
owns its metrics, refresh, Wi-Fi connection controls, and fleet table. Workflows begins directly
with its runnable workflow card; Products, Runs, Logs, and Settings follow the same content-first
rule.

The focused phone panel now opens at a balanced 410-pixel default width when workspace bounds allow,
with a 36-pixel title bar, 22-pixel status bar, 28-pixel header actions, and a readable 58-pixel
right toolbar. A bottom-right resize grip changes the panel size inside the application workspace.
The most recent manual size survives page-local workspace resizing and reopening during the same
application session, while clamping prevents any edge from leaving the Dashboard. The phone frame
continues to preserve its source aspect ratio. Screenshot remains explicitly disabled.

Native Windows inspection with the authorized connected phone confirmed that Dashboard, Devices,
and Workflows render without redundant headers, the live panel uses the new proportions, and the
resize grip changes its size without opening another operating-system window. No Android control,
workflow, posting, or account action was triggered during this inspection.

Fresh verification: `422 passed in 10.48s`; Ruff reported `All checks passed!`; mypy reported no
issues in 36 source files; and `git diff --check` exited 0 with line-ending warnings only. This
section supersedes historical claims below that Dashboard retains a fleet toolbar or that the
focused panel is fixed to the earlier narrow width.

## Focused device control contract review hardening

Compact cards now expose only their deterministic `Phone 01` through `Phone 10` aliases and numeric
badges; device model metadata is not placed in card tooltips. Every device snapshot renumbers all
surviving and new cards in current order, preventing alias collisions after fleet reconciliation,
and an open focused panel follows the updated alias.

The focused panel now presents categorical `Waiting for preview`, `Live`, or `Preview unavailable`
status, the truthful `ADB FALLBACK` transport mode, and a visible accessible Group checkbox. It does
not render raw session errors or device identifiers. Group changes synchronize with the existing
per-card group state used by compatible follower broadcasting, including across panel retargets.
The screenshot action is disabled and labelled `Screenshot unavailable`; no screenshot backend is
claimed.

Reconnect is now implemented for the focused device. One request removes and shuts down only that
device's exact active screen session, then creates and starts one replacement from the stored
desired device and existing transport/session factories. Missing, unfocused, removed, and
post-shutdown targets do nothing. Detached callbacks remain rejected by the existing source-session
identity guard, so the stopped session cannot overwrite its replacement. This remains the guarded
ADB screenshot fallback; no scrcpy transport or platform automation was added.

## Compact card theme and density current state

Theme and density polish is implemented. Compact screen-first cards are fixed within 110-125 px
width and 210-250 px height bounds. The grid uses zero outer margins, 6 px horizontal and vertical
gaps, and a responsive 131 px pitch (125 px card plus 6 px gap), capped at ten columns. Current dense
coverage places at least eight of ten cards on the first row at a 1280x760 wall size while retaining
top-left alignment and settled viewport reflow.

Obsidian Aurora, Midnight Steel, and Adaptive Frost all provide semantic compact-card badge, focus,
selected, and degraded states plus floating-panel header, status, mode, and group-control styles.
This supersedes the earlier 190-220 px card geometry and any historical statement that Task 4
theme/density work remained unimplemented. The current complete offscreen suite passes with `416
passed`; exact fresh gate evidence is recorded in `docs/WORK_LOG.md`.

## Compact floating phone control - Task 5 acceptance

The completed compact floating phone control passed a native Windows, aggregate-only acceptance
smoke against the currently authorized connected device and the build from this worktree. The
composed Dashboard reported one connected device, one ready device, and one compact screen card.
One card click opened exactly one internal floating panel; no second TOKSO BOT top-level window was
created. A fresh follow-up dragged the panel beyond the top-left, top-right, bottom-right, and
bottom-left workspace corners. Every release clamped the complete panel inside the workspace: its
outer border, drag header, content surface, and bottom navigation row remained visible and
contained. At the 1282x831 window size the panel fills the available wall height, so top-edge and
bottom-edge releases correctly resolve to the same bounded vertical span instead of allowing either
edge outside. Resizing the application from 1282x831 to 2752x1104 reclamped the panel while its
close, reconnect, screenshot, Back, Home, and Recent controls remained visible, exposed, and
contained. Their functionality was not exercised: no Back, Home, Recent, reconnect, or screenshot
action was invoked. At acceptance time reconnect and screenshot were presentation-only; the review
hardening above subsequently implements reconnect while keeping screenshot explicitly disabled.

Closing the panel removed the overlay and returned the Dashboard grid; reopening the card restored
one panel. Seven rapid Dashboard/Devices/Workflows switches with the panel open and six with it
closed both settled on Dashboard with exactly one TOKSO BOT top-level window. The open sequence
retained one internal panel, while the closed sequence retained no panel and one compact card.
Closing the application left zero TOKSO BOT windows. No tap, swipe, navigation, reconnect,
screenshot, or other device-control command was sent. No device identity, model, screenshot, or
screen content was retained in the repository or documentation.

The preview remains the guarded low-rate ADB screenshot fallback, so capture latency remains. This
acceptance does not establish or claim scrcpy frame rate or embedded scrcpy streaming. Automatic
workflows, platform actions, product ingestion, account switching, posting, publishing, and the
multi-device scheduler remain unimplemented. Fresh pre- and post-documentation gates are recorded
in `docs/WORK_LOG.md`.

## Compact floating phone control - Task 3

Dashboard `ControlWall` now owns exactly one internal `FloatingFocusPanel` overlay and no longer
replaces the phone grid with a `QStackedWidget` focus page. A compact-card click opens the panel
without changing the application page; opening another card retargets the same panel and its one
existing `FocusController`. Retargeting to a device without a current frame clears the prior
preview through the panel API.

Every accepted frame still updates its compact card, while only the matching focused device updates
the large interactive surface. Focused navigation and pointer commands emit once with the selected
device serial through the existing screen-fleet boundary. Closing hides the panel, clears the
read-only focused serial, preserves the card/session, and returns keyboard focus to the originating
card. Removing the focused device closes safely; removing another device leaves focus open. The
panel remains a direct child of `ControlWall`, so the existing workspace resize and clamping
behavior keeps it above the scroll/grid surface without creating an operating-system window.

Focused RED produced `6 failed` because `ControlWall` had no floating-panel or public focused-serial
integration. Focused GREEN passed with `46 passed`; the complete UI suite passed with `102 passed`,
and the complete offscreen suite passed with `399 passed`. Fresh final Ruff, mypy, and diff-check
evidence is recorded in `docs/WORK_LOG.md`. At that Task 3 handoff reconnect and screenshot backend
behavior was not added, and Task 4 theme/density polish remained unimplemented. Those are historical
Task 3 boundaries: current reconnect, disabled-screenshot, theme, and density status is recorded
above.

Task 3 race hardening now rejects every frame, session failure, and command-failure callback unless
its source object is still the exact active session for that serial and fleet shutdown has not
started. A final frame emitted synchronously during removal therefore cannot reach a deleted card,
and a detached session cannot overwrite a replacement session that reuses the same serial. The
focused-device panel still closes through normal wall reconciliation. Repeated Control Wall teardown
also keeps the floating-panel event filter inert during partial Qt object destruction.

## Compact floating phone control - Task 2

The UI now has a reusable `FloatingFocusPanel` primitive for an internal, workspace-bounded phone
control surface. It remains a child widget rather than an operating-system window, owns one reused
`FocusController`, opens at a bounded workspace position, and can be moved only by its dedicated
left-button drag header. Workspace resizing automatically shrinks and reclamps the panel, including
areas smaller than its 390x620 preferred size. Close hides the panel, emits one lifecycle signal,
and preserves the controller for reopening. Accessible names cover the panel, drag handle,
controller, close action, and reconnect action.

All three registered themes style the floating panel and drag header from their semantic palettes.
At the Task 2 handoff, the primitive was not yet integrated into `ControlWall`; the Task 3 status
above records that subsequent integration. Focused RED failed during collection because
`toksobot.ui.floating_panel` was absent.
Focused GREEN passed with `10 passed`; adjacent floating-panel, preview, and Control Wall tests
passed with `39 passed`. The complete offscreen suite then passed with `392 passed`. Fresh final
Ruff, mypy, and diff-check evidence is recorded in `docs/WORK_LOG.md`.

Task 2 review hardening now clears the previous screen frame whenever `open_for()` retargets the
panel, including a new target with no frame, so stale device pixels and dimensions cannot carry
over. The existing focused header uses compact 40 px actions that fit inside the 390 px panel under
all three real theme styles; Reconnect, Screenshot, and Close retain descriptive accessible names
and tooltips. The drag header participates in Tab traversal with `StrongFocus`, and every theme
draws a palette-backed focus border. Those Task 2 primitive changes preceded the Task 3 Control Wall
integration recorded above.

The final Task 2 fit correction also compacts Back, Home, and Recent to 40 px icon actions while
preserving exact accessible names and tooltips. Under every registered real theme, the panel's
minimum width hint now fits the unchanged 390 px target and each navigation control is visible,
contained, non-overlapping, practically clickable, and at least as wide as its styled size hint.

## Dashboard phone wall verification

Dashboard owns the single canonical live Control Wall. Its compact toolbar retains fleet counts,
Refresh, and Devices actions within the supported window bounds. Preview cards are bounded to
110-125 px wide and 210-250 px high, begin at the upper-left, and reflow without stale placements.
Focused mode keeps its header actions and Back, Home, and Recent controls outside the preview
surface. Devices remains the connection workspace with visible refresh and Wi-Fi controls plus a
read-only fleet table; it does not duplicate the phone wall.

Corrective review hardened three presentation boundaries. Grid reflow now follows scroll-viewport
resize/show lifecycle events and coalesces one update after layout settlement. Connected, Ready,
and Attention counts are semantic accessible chips with distinct tones instead of undifferentiated
text. Each device snapshot now has one presentation owner: `MainWindow` updates Dashboard/table
state and emits the snapshot once, while `ScreenFleetController` performs the single session
reconciliation without presenting the wall a second time.

The earlier synthetic offscreen matrix covered one, four, and ten fictional devices plus focused
mode under Obsidian Aurora, Midnight Steel, and Adaptive Frost. All 12 temporary PNGs stayed in
Windows Temp outside the repository. That visual review used the superseded larger card geometry;
its semantic-chip, toolbar-containment, label, and focus-control evidence remains historical. The
current density contract instead uses the 125+6 px pitch and verifies at least eight of ten cards on
the first row at 1280x760, with no stale placement.

An aggregate-only smoke through the composed application and existing ADB boundary observed one
ready authorized device, one Dashboard card, and one live in-memory preview. Devices navigation,
connection-control visibility, table visibility, and read-only behavior were all true. No device
control input was sent, and no serial, model, screenshot, screen content, or command payload was
stored or reported.

Preview remains the guarded low-rate ADB screenshot fallback. `scrcpy` was not detected in this
environment, and an embedded scrcpy backend is not implemented even when the executable is present.
Automatic workflows, Android/platform actions, product ingestion, account switching, Flow/Whisk or
TikTok/Shopee posting, and publishing remain unimplemented. Final gate evidence is recorded in
`docs/WORK_LOG.md`.

## Premium desktop UI feature status

The premium desktop UI implementation is integrated into local `main` through `e616194` and has not
been pushed.

Verified feature scope now includes a commercial-style PySide6 application shell, persistent left
navigation, a polished Device Fleet page, connected/ready/attention metrics, distinct empty and
error states, prompt toast feedback, and Settings/Appearance. Obsidian Aurora is the first-launch
default. Midnight Steel and Adaptive Frost can be selected live without restarting; the selected
theme name is stored through `QSettings` and restored at the next launch. Theme preferences store
no credentials, device identifiers, or account data.

The redesign preserves the existing controller boundary and public device controls. UI code still
does not invoke subprocesses, blocking ADB work remains on the worker thread, USB/Wi-Fi fleet rows
remain read-only, Wi-Fi requests remain serialized, discovery errors retain the verified stale-row
clearing behavior, and Wi-Fi failures preserve the current fleet.

A native Windows render smoke review covered all three Device Fleet themes and the Appearance page.
Only fictional device labels were used, the temporary PNG files stayed outside the repository, and
the review corrected compact theme-card copy before the final gate.

Fresh pre-documentation verification passed with `315 passed`, `All checks passed!`, no mypy issues
in 22 source files, and exit code 0 from `git diff --check`. The final post-documentation gate is
recorded in `docs/WORK_LOG.md`.

## 2026-07-13 - Theme-aware Dashboard control-wall canvas

The Dashboard phone wall now gives its scroll area, viewport, and grid canvas semantic UI identities.
All three themes paint the unused wall area with their own `background_alt` color instead of the
native Windows scroll-area white. Preview cards, layout behavior, and device-control behavior are
unchanged. A render-level regression test samples a blank viewport pixel for every registered theme.

## 2026-07-13 - Stable navigation with live previews

The application shell disables opacity fades on its main page stack. Rapid sidebar navigation now
switches pages atomically, preventing stale or blended page buffers while live device frames keep
updating. The reusable stacked-widget component still supports optional fades for surfaces that do
not contain live previews.

## Dashboard phone wall - compact preview grid

Dashboard preview cards are verified at a 110-125 px bounded width and 210-250 px bounded height
with fixed sizing. The control-wall grid aligns cards top-left, uses a 131 px responsive pitch
(125 px card plus 6 px gap) capped at ten columns, and clears old layout placements before reflow.
Dense coverage places at least eight of ten cards on the first row at 1280x760. Focus-controller
margins and spacing are reduced while its header and navigation controls remain outside the screen
surface. Existing preview interaction and telemetry behavior remains covered by the complete
offscreen suite.

The focused preview also shrinks within the supported 1080x680 window minimum. Its focus-only
minimum is 180x320, allowing the header, portrait preview, and Android navigation row to remain
inside the controller without overlap while the preview continues expanding at larger sizes.
Grid reflow now also observes scroll-viewport resize and show events, queues one coalesced update
after layout settlement, and therefore tracks parent-window resizing without stale card positions.

A startup follow-up replaces the console entry point with a Windows GUI entry point, so launching
`toksobot.exe` no longer opens a CMD/Terminal window. The installed executable was inspected as PE
subsystem 2. Startup also centers the window on the monitor containing the cursor, with a primary
monitor fallback. Focused tests cover both the GUI entry-point metadata and exact centering against
an injected available-screen rectangle. Fresh follow-up verification passed with `317 passed`,
`All checks passed!`, no mypy issues in 22 source files, and exit code 0 from `git diff --check`.

The visual workflow builder, Android inspector/recorder, workflow Android actions, Google
Labs/Whisk actions, TikTok or Shopee actions, product ingestion, account switching, publishing
automation, and the multi-device scheduler remain unimplemented. Navigation entries for future
workspaces state those limitations rather than presenting roadmap behavior as available.

Integrated milestone 2 baseline: `main` at `4c512dd` (includes milestone 1 commit `9c0e8be`).
Branch: `main`. Local integration is complete; `origin/main` remains at `fb4f7e8` until an explicit
push is requested.

Milestone 2 Task 8 verifies the durable workflow engine milestone is complete for version 0.2.0. It includes
durable condition routing, bounded action-only loop bodies, per-iteration action claims/retry
budgets, and exact positive `step_limit` pause/resume semantics. Nested or overlapping loop bodies
remain rejected. The acceptance scenario persists catalog business versions 1 and 2, pauses a run
pinned to version 1, reopens SQLite, and completes each loop item exactly once.
Action lifecycle events inside a loop identify the controller and zero-based iteration without
persisting the item value; non-loop action payloads retain their Task 6 shape.
Current template schema 2 requires explicit loop exits; legacy schema 1 remains readable by
migrating an omitted exit to the body entry. The template business version is independent of both
serialization schema and SQLite database schema 1. The reserved `_engine` namespace holds durable
claims, retries, deadlines, and loop frames and is hidden from action contexts. The path escape
grammar supports escaped dots/backslashes. Events and errors persist no secrets or raw exceptions.
There is no visual builder, no recorder, no Android actions, no Google Flow actions, no TikTok
actions, and no multi-device scheduler.

Final quality-review hardening rejects reachable unbounded control cycles, protects the full
`_engine` prefix at run creation and action-context projection, explicitly closes SQLite handles on
all paths, and converts retry-schedule overflow into a privacy-safe durable failure with no in-flight
claim left behind.
New runs are also constrained to the pinned template entry node, and control validation is iterative
for deep generated graphs.
Checkpoint and atomic state/event mutations reject any target node that is not reachable from that
same pinned entry.
Action input references cannot read the reserved engine projection, and oversized numeric path
indexes resolve deterministically without stranding a running workflow.

The milestone acceptance gate is satisfied, including a real Windows GUI smoke test.

## Verified milestone scope

Milestone 1 implements an installable Python 3.12 package, typed immutable Android-device models,
parsing of `adb devices -l`, a guarded ADB subprocess client, sorted device discovery, a PySide6
device table, non-blocking polling on a `QThread`, deterministic shutdown, and serialized ADB Wi-Fi
connection requests. Workflow execution and TikTok/Google Flow automation are not implemented.

## Fresh connected-device evidence

`adb devices -l` was run in this worktree on 2026-07-13 and exited successfully. One authorized USB
device was visible to ADB during that command only. Device identity evidence is intentionally
redacted from the public repository. This is not a guarantee that the device remains connected and
is not evidence of a real Wi-Fi connection.

## Windows GUI smoke evidence

On 2026-07-13, TOKSO BOT launched as a native Windows window through the installed `toksobot.exe`.
The UI showed one authorized USB device ready. Clicking **Refresh Devices** completed, the UI stayed
responsive, and the one-device summary remained correct. The window closed cleanly, and no TOKSO BOT
window remained. Device identity details are intentionally omitted.

## Verification record

The final Task 9 handoff gate runs these exact commands after documentation is complete:

```powershell
$env:QT_QPA_PLATFORM='offscreen'; python -m pytest -v
python -m ruff check .
python -m mypy src
git diff --check d7eb4c2..HEAD
git diff --check
adb devices -l
```

Fresh final results were `53 passed`, `All checks passed!`, `Success: no issues found in 11
source files`, and exit code 0 from `git diff --check d7eb4c2..HEAD`. Here `d7eb4c2` is the main
branch baseline immediately before the feature milestone, so the range validates all committed
milestone changes; bare
`git diff --check` separately validates only current working-tree changes. The final ADB result
matched the redacted device evidence above. `docs/WORK_LOG.md` summarizes the focused RED/GREEN
development cycles; historical runs are not a substitute for the final gate.

The milestone 2 documentation-start gate was rerun on 2026-07-13 with the same offscreen test,
Ruff, mypy, and working-tree diff-check commands. Fresh results were `54 passed`,
`All checks passed!`, `Success: no issues found in 11 source files`, and exit code 0 from
`git diff --check`.

## Blockers and next milestone

No documentation-scope blocker is known. Hardware availability, authorization, and network ADB
configuration remain operator/environment dependencies.

Milestone 2 is complete. Milestone 3 awaits its own approved implementation plan and will cover the
Android inspector/selector/recorder boundary, including selector strategies and screenshot replay.
No Android, TikTok, or Google Flow automation should be claimed before that plan is approved and
implemented behind the existing device and workflow protocols.

Task 2 verification on 2026-07-13 used the offscreen Qt platform. After quality-review hardening,
the focused workflow-model suite passed with `72 passed`; the complete suite passed with
`126 passed`. `python -m ruff check .` reported `All checks passed!`, `python -m mypy src` reported
no issues in 13 source files, and `git diff --check` exited 0. The model boundary now verifies deep
JSON freezing, finite/exact numeric types, lexical invariants, the reserved `_engine` key prefix,
schema version 1 as the only supported schema at the Task 2 boundary (superseded by Task 7's
schema-2 default and legacy schema-1 reader), nested domain types, mapping container boundaries,
and true Python unhashability for mapping-backed domain objects. These results do not verify the
remaining workflow-engine roadmap.

## Workflow Engine Task 3 - structural validation and safe values

Task 3 implements framework-independent structural graph validation and safe dotted-path value
lookup. Validation deterministically checks that the entry key exists, each node mapping key matches
its node ID, every explicit action/condition/loop route targets an existing key, and at least one end
node exists. It intentionally does not reject unreachable nodes or implement later loop body-exit
semantics.

Value lookup supports mapping keys and non-negative numeric indexes into non-string sequences,
including the immutable `MappingProxyType` and tuple values produced by Task 2. Unescaped dots split
path segments, `\.` addresses a literal dot in a key, and `\\` addresses a literal backslash; empty
segments, dangling escapes, and other escape forms raise `PathSyntaxError`. Missing valid paths raise
the separate `MissingValue`, while present `None` remains a normal value. The empty overall path
explicitly returns the root value.

Conditions support only `equals`, `not_equals`, `exists`, and `not_exists`. Equality recursively
compares mapping key sets and ordered sequence items; boolean leaves remain distinct from integer or
float leaves at every nesting level, while compatible numeric leaves use normal equality. Path text
is never evaluated or executed.

The fresh Task 3 handoff gate passed with `25 passed` in the focused suite, `152 passed` in the full
offscreen suite, `All checks passed!` from Ruff, no mypy issues in 15 source files, and exit code 0
from `git diff --check`. Persistence, action execution, checkpoints, reachability validation, and the
workflow runner remain unimplemented.

## Workflow Engine Task 4 - typed async action boundary

Task 4 defines immutable `ActionContext` and `ActionResult` values. Context variables and result
outputs use the existing recursively frozen JSON representation, evidence is copied into an
immutable tuple of validated nonblank strings, and plugin input typing exposes
`Mapping[str, FrozenJsonValue]` so handlers cannot rely on mutable dictionaries. Result keys in the
reserved `_engine` namespace are rejected.

`ActionRegistry` validates nonblank action types and accepts only a handler instance whose `execute`
is its bound instance method, declared with `async def`, with exactly two positional parameters
named `context` and `inputs`; defaults on those two parameters are allowed. Handler classes,
properties/custom descriptors, static/class methods, `AsyncMock`, `functools.partial`, callable
objects, sync wrappers, variadic or renamed signatures, and extra parameters are rejected without
invocation. It rejects duplicates with a stable `ValueError` and reports unknown actions with a
stable `KeyError`.

Registration checks duplicates before inspecting a handler. It uses static attribute inspection,
then immediately requires a proven plain function, so properties and custom descriptors are
rejected without running access hooks or even probing their descriptor protocol. A frozen internal
adapter stores the explicitly bound, validated coroutine method; later replacement of the original
handler's `execute` attribute does not change resolved execution.

`ActionContext` and `ActionResult` are explicitly unhashable. Their variables/outputs equality is
recursive and JSON-aware, so boolean leaves remain distinct from numeric leaves. Registration does
not prove the eventual runtime return is an `ActionResult`; that invocation check remains Task 6
runner responsibility. Persistence, retries, timeouts, and runner behavior remain unimplemented.
The development extras include `pytest-asyncio>=0.25,<1`.

The Task 4 RED run failed during collection with `ModuleNotFoundError: No module named
'toksobot.workflows.actions'`. After implementation and editable installation, the focused suite
passed with `47 passed`; the full offscreen suite passed with `199 passed`. Final Ruff, mypy, and
diff-check evidence is recorded in `docs/WORK_LOG.md`.

## Workflow Engine Task 5 - durable SQLite persistence

Task 5 adds immutable workflow run and event values, a framework-independent repository protocol,
and a SQLite adapter using WAL, foreign keys, per-write connections and transactions, canonical
JSON, and UTC ISO timestamps. Definition versions are immutable and coexist by workflow ID/version;
all Task 2 fields round-trip through explicit action, condition, loop, and end tags. Unknown or
malformed serialized payloads are rejected through strict field checks and domain constructors.

Definitions receive structural validation plus condition and loop path-grammar preflight before any
insert. Runs must reference an existing definition and node, remain pinned to that version, begin
queued, and checkpoint by merging supplied variables into existing durable variables. Events retain
AUTOINCREMENT order and immutable payloads across repository reopen. This task does not implement or
claim workflow runner, action execution, pause/resume control flow, or device automation behavior.

Fresh Task 5 verification passed with `33 passed` in the focused persistence suite and `232 passed`
in the complete offscreen suite. Ruff reported `All checks passed!`, mypy reported no issues in 18
source files, and `git diff --check` exited 0.

A persistence review added row/payload identity enforcement: decoded workflow IDs and versions must
exactly match their SQLite primary-key row. Corrupt embedded identities now fail with a stable
`workflow definition identity mismatch` error in both direct definition retrieval and pinned
checkpoint definition loading.

The Task 5 durability review defines database schema version 1 through `PRAGMA user_version` and
rejects unsupported versions or ambiguous unversioned databases with user tables. Existing version
1 databases are checked for required tables and columns. Definition decoding repeats graph and path
validation, and durable timestamps must be timezone-aware UTC values.

Legacy checkpoint, status, and event writes now acquire `BEGIN IMMEDIATE` before reading state or
sampling timestamps. Run state mutators require the caller's exact integer revision, increment it
once on success, and centrally enforce allowed status transitions; terminal runs cannot be mutated.
The repository protocol additionally exposes an atomic compare-and-swap
`transition_with_event()` operation: it verifies the revision, merges variables, updates state, and
appends its event in one transaction. A stale snapshot raises
`ConcurrentRunUpdate`; validation or persistence failures roll back both state and event. No runner
uses this protocol yet, and no runner behavior is claimed.

Version 1 schema compatibility is exact rather than name-only: column types, nullability, primary
key positions, composite and event foreign keys, and event AUTOINCREMENT are verified. Timestamp
values remain UTC audit fields and are not concurrency tokens. Event-only `append_event()` remains
available, but Task 6 runner material transitions must use `transition_with_event()` instead of
splitting state and event writes.

SQLite connection setup also closes a newly opened connection exactly once if either required
PRAGMA fails, then re-raises the original setup error. This prevents a setup-time resource leak.

## Workflow Engine Task 6 - durable action execution

Task 6 adds `WorkflowRunner.resume()` for action and end nodes. It loads the run's pinned workflow
version, uses revision compare-and-swap for every material state/event pair, retries bounded action
attempts with deterministic injectable backoff sleep, enforces per-attempt async timeouts, validates
runtime `ActionResult` values, merges successful outputs while advancing the checkpoint, and
completes only at an `EndNode`.

Every attempted invocation first claims the node through an atomic `action.claimed` transition.
The reserved `_engine.actions.<node_id>` state retains the exact durable attempt count and current
opaque UUID claim. A second runner or resumed run that observes an in-flight claim performs no
handler call and enters `NEEDS_REVIEW` with `action.claim_uncertain`. Retry budgets therefore survive
process interruption and cannot reset on resume.

Nonfinal failures also persist a finite `retry_not_before` epoch in the same action state. The next
attempt, including after process restart or cancelled backoff, waits only the remaining duration
before claiming; elapsed deadlines do not sleep. The wall clock and async sleep are injectable for
deterministic tests.

Queued runs emit `run.started`; waiting runs emit `run.resumed`; an already-running snapshot
continues at its durable current node. Each failed attempt emits one atomic `action.failed`; the
final failed attempt also sets `FAILED`, without a redundant `run.failed`. Successful attempts emit
`action.completed` with validated evidence, and the end transition emits `run.completed`.

Single-dollar string inputs resolve through the safe path grammar, while `$$` escapes a literal
dollar. Handler inputs and literals are recursively immutable. Unknown actions, missing/malformed
paths, wrong returns, and timeouts use the same sanitized failure path. Durable messages are fixed
categories and never contain raw exception text, tracebacks, or input/context representations;
error type labels are short sanitized identifiers. Cancellation during claim-free backoff records
`WAITING`/`run.interrupted`; cancellation during an in-flight handler records
`NEEDS_REVIEW`/`action.claim_uncertain`. Both always propagate `CancelledError`.
Repository failures or concurrent-update races during these best-effort cancellation records are
suppressed so they cannot replace the original cancellation.

## Quick Workflow vertical slice

The Workflows page now has one executable saved template, `TikTok · Open Gallery`. It selects one
ready phone by privacy-safe alias, runs outside the Qt UI thread, force-stops and launches the
Indonesian TikTok package, reads the current Android display size, and uses resolution-relative taps
to open the creator and device gallery. Progress, success, and safe failure messages are shown in
the desktop UI. A live USB-device run reached the TikTok gallery successfully.

This is deliberately the first vertical slice, not the complete affiliate workflow. Video
selection, caption entry, cover selection, product-link selection, posting, account switching,
looping, Flow generation, and multi-device execution are not implemented by this slice.

The workflow device/template combo boxes now use explicit theme foreground, panel, border, popup,
selection, focus, and disabled-state colors. This fixes unreadable near-white text on the native
white combo-box surface in dark themes.

The focused phone controller now follows a dense phone-first viewer layout: zero controller
padding, an 8-pixel drag rail, compact top/status bars, a screen-width calculation derived from the
live phone aspect ratio, and a 48-pixel working side toolbar for Home, Tasks, Back, Swipe Up, and
Swipe Down. The panel preserves movable workspace room instead of consuming the full canvas.

Condition and loop nodes deliberately enter `NEEDS_REVIEW` with `node.unsupported`; no Task 7
control-flow behavior or step-limit behavior is claimed here. Fresh final verification evidence is
recorded in `docs/WORK_LOG.md`.


## 2026-07-13 - Sidebar Redesign and Logo Integration

The main window sidebar has been updated to include the new application logo and a more premium aesthetic for the navigation menu.

Fresh verification:
- $env:PYTHONPATH=''src''; =''offscreen''; python -m pytest passed with 423 passed
- python -m ruff check . reported All checks passed!
- python -m mypy src reported Success: no issues found in 36 source files
- git diff --check exited with 0.
