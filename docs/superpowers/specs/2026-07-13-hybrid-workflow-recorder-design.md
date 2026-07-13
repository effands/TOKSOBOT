# TOKSO BOT Hybrid Workflow Recorder + Inspector Design

**Date:** 2026-07-13  
**Status:** Approved direction (Option C)  
**Scope:** Desktop workflow authoring for Android devices

## Goal

Let an operator create reusable Android workflows without writing code. The operator controls a
phone through TOKSO BOT's existing mirror preview, and the application records those interactions
as editable workflow steps. Each recorded tap is enriched with inspectable Android UI metadata when
available and retains a resolution-relative fallback when metadata is unavailable.

This is an action recorder, not video screen recording. Video recording is unsuitable for reliable
replay because it contains pixels but no actionable tap, input, selector, wait, or retry data.

## Primary User Flow

1. Open **Workflows** and choose **New Workflow**.
2. Name the workflow and select one connected phone as the recording device.
3. Press **Record** and operate the phone through the enlarged mirror preview.
4. TOKSO BOT appends one timeline step for each supported interaction.
5. Press **Stop**, inspect or edit the captured timeline, and test individual steps.
6. Replace reusable values with variables such as `{caption}`, `{product_id}`, and `{video_path}`.
7. Save a versioned template and run it on one device first.
8. Once verified, run the same template for a product queue or a selected device group.

## Editor Layout

The Workflows page uses three resizable regions:

- **Device preview:** live phone screen, recording indicator, device selector, Record/Stop controls.
- **Timeline:** ordered step cards with drag reorder, enable/disable, duplicate, delete, and run-from-
  here actions.
- **Inspector:** selector candidates, fallback coordinates, input variables, timeout, retry, and a
  test-step action for the selected timeline item.

The existing Quick Workflow remains available as a starter template until the editor can express
and run the same sequence.

### Reference-derived UX contract

The approved competitive references clarify the authoring density and interaction model. TOKSO BOT
uses the same useful product patterns without copying branding, exact colors, or proprietary labels:

- a full-workspace editor rather than a small settings card;
- a compact metadata header for title, country, visibility, data source, package, and description;
- a searchable action palette grouped by Basic, Writing, Clipboard, Media, Logic, Product, and
  Platform categories;
- colored action chips that insert typed steps, but only for actions backed by a schema and handler;
- visible insertion slots between step cards, drag reorder, duplicate, disable, and delete;
- expanded property cards for the selected step with required/optional failure behavior;
- selector alternatives expressed as ordered IF/ELSE candidates rather than one brittle selector;
- a sticky bottom action bar containing Record/Stop, Inspector, Cancel, and Save Workflow;
- dense spacing suitable for long workflows without hiding field labels or execution state.

The Automation Runner shown in the references is a separate workspace. It consumes saved workflow
versions and displays product queue, per-device progress, structured logs, selected devices, and a
single start/stop control. It is not embedded into the authoring editor.

## Recorded Step Types

The first authoring milestone supports:

- `launch_app(package)`
- `tap(target)` and `long_press(target)`
- `swipe(start, end, duration)`
- `input_text(value_or_variable)`
- `key(back|home|recent|enter)`
- `wait_for(target, timeout)` and `wait(seconds)`
- `screenshot_checkpoint(name)`

Platform-specific helpers such as `select_gallery_media`, TikTok product attachment, caption entry,
cover selection, and posting are composed from these primitives or added later as explicit actions
when a primitive sequence is not sufficiently stable.

## Target and Selector Strategy

Every tap stores an ordered target strategy:

1. Android `resource-id` when present.
2. Stable `content-description`.
3. Visible text plus class/package context.
4. Relative screen coordinates in the range 0..1.
5. Optional image anchor in a later milestone for canvas-style or inaccessible controls.

Recording never depends solely on an absolute pixel coordinate. Relative coordinates scale across
similar screen resolutions. Selectors are preferred during replay because they tolerate position
changes. TikTok and other canvas-heavy screens may expose incomplete accessibility trees, so the
coordinate fallback is mandatory.

Inspector capture is best-effort and bounded. A slow or unavailable hierarchy dump must not freeze
the UI or block recording; the step is saved immediately with its coordinate fallback and can be
enriched later.

## Recording Data Flow

The mirror surface already converts pointer events to normalized device coordinates. In recording
mode, those same commands pass through a framework-independent recorder before dispatch:

1. UI produces a typed screen command.
2. Recorder appends an immutable draft step with normalized coordinates and timestamp ordering.
3. Command dispatcher sends the action to the selected phone.
4. A background inspector attempts to associate Android metadata with the recorded step.
5. The timeline receives the enriched step without blocking live control.

The UI does not invoke ADB or subprocesses. Device transport and inspection stay behind injected
interfaces, and workflow domain modules do not import Qt.

## Persistence and Versioning

Draft workflows are saved locally in the existing SQLite workflow repository. Saving creates an
immutable workflow-definition version. Editing a saved workflow creates the next version rather
than mutating an executed definition. Draft recovery is stored separately so an application crash
does not destroy an unfinished recording.

No credentials, account cookies, device serials, screenshots containing personal data, or private
media paths are embedded in committed templates. Runtime device bindings and variable values remain
local operational data.

## Execution and Variables

Templates accept runtime variables and device selection. Text values that change per product are
recorded as variables rather than copied literals. Sensitive account state remains inside the
installed Android applications.

The durable runner records current step, attempts, timestamps, and sanitized failure categories.
Replay uses explicit waits and bounded retries. A failed selector may attempt its stored fallback;
an exhausted step stops that device run with evidence instead of continuing blindly.

## Multi-device Behavior

Recording always uses one reference device. Replay can target:

- one selected phone;
- several independent phones with separate progress;
- a synchronized group for deterministic navigation steps.

The first implementation ships one-device recording and replay. Group replay is added only after
single-device timeline execution is reliable.

## Error Handling

- Disconnected device: pause the draft/run and offer reconnect.
- Inspector timeout: retain coordinate fallback and mark selector metadata unavailable.
- Target not found: retry within the configured budget, then attempt the fallback.
- Unexpected screen: stop the affected device and retain a sanitized screenshot checkpoint only in
  local runtime storage when explicitly enabled.
- Application crash: recover the latest draft and durable run checkpoint.

CAPTCHA, OTP, MFA, platform-security, and account-verification bypasses are out of scope.

## Testing and Acceptance

Implementation follows focused RED/GREEN cycles. Required coverage includes domain serialization,
coordinate normalization, selector priority, recorder ordering, inspector timeout fallback,
timeline editing, worker-thread boundaries, draft recovery, and one live-device smoke test.

The first milestone is accepted when an operator can record **open TikTok -> tap Create -> open
Gallery**, stop recording, see three editable steps, save the template, and replay it successfully
on the same connected phone without writing code.

## Deferred Scope

- Full visual node/branch editor
- OCR or computer-vision selector authoring
- Image-anchor matching
- Multi-device synchronized replay
- Flow image/video generation workflow
- TikTok caption, cover, product-link, account switch, and final posting actions
- Shopee workflows and country expansion

Those features build on the recorded-step format but are not claimed by the first recorder
milestone.

## Delivery decomposition

To keep each release usable, delivery is split into independent plans:

1. **Workflow Authoring Editor:** metadata, searchable real-action palette, recorder, timeline,
   inspector fallback, local draft recovery, save, and single-device replay of core actions.
2. **Affiliate Action Packs:** gallery selection, caption, product attachment, cover, posting,
   Flow generation, Kalodata ingestion, and TikTok account switching.
3. **Automation Runner:** product queue, device assignment, per-device logs/progress, retry controls,
   loop scheduling, and multi-device/group execution.

The first plan must produce the reference acceptance workflow—open TikTok, tap Create, and open the
Gallery—from recorded and editable steps. Later plans may add palette categories only when their
actions have executable handlers.
