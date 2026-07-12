# TOKSO BOT System Design

Date: 2026-07-13  
Status: Approved design; awaiting written-spec review  
Target: Windows desktop controlling multiple Android devices

## 1. Purpose

TOKSO BOT is a Windows application for building, testing, saving, and running resilient Android automation workflows. Its first production workflow targets TikTok Affiliate Indonesia and Google Flow Beta, but the core is a general Android workflow engine rather than a hard-coded TikTok script.

The application must support multiple Android devices over USB and ADB over Wi-Fi. An operator can select devices, configure or record a workflow, test it, save it as a versioned template, and run product batches automatically. Each device continues independently if another device fails.

## 2. Initial Scope

### Included in the first product cycle

- Windows desktop application.
- Discovery and control of one or more Android devices through USB and Wi-Fi.
- Visual workflow builder with reusable templates.
- Recorder/inspector assistance for capturing Android UI selectors.
- Generic workflow primitives: sequence, condition, loop, delay, retry, checkpoint, and manual intervention.
- Import of TikTok product research JSON exported from Kalodata.
- TikTok Indonesia product catalog normalization using product ID, title, metrics, and optional URL.
- Product lookup in TikTok Product Marketplace using Kalodata product ID.
- Tiered product-image acquisition: source URL, app download/share, then screenshot and automatic crop.
- Two video sources:
  - Generate an image/video through Google Flow Beta (`com.google.android.apps.labs.whisk`).
  - Select a prepared video from the Android gallery.
- TikTok posting using the active account or switching to a configured logged-in account.
- Caption, cover, yellow-cart product selection, and publishing.
- Batch execution across devices using split, duplicate, or manual assignment modes.
- Pause, resume, stop, skip, retry, review, and recovery from checkpoints.
- Structured logs, screenshots, UI dumps, and posting evidence.

### Designed for later expansion, but not implemented initially

- Shopee Affiliate posting.
- Shopee country adapters, beginning with Indonesia and later Malaysia, Singapore, Thailand, and other supported markets.
- Non-Windows host operating systems.
- A custom Android companion APK and Accessibility Service.
- Additional Android application plugins.

Shopee expansion must be possible through platform and country adapters without changing the workflow engine or normalized catalog model.

## 3. Chosen Technical Approach

The approved control strategy is hybrid automation:

1. Prefer Android UI selectors from resource IDs, text, accessibility labels, and UI hierarchy.
2. Fall back to OCR and computer-vision template matching when selectors are unavailable.
3. Use coordinates only as a final, resolution-aware fallback.

The planned implementation stack is:

- Python for the application and orchestration engine.
- PySide6 for the Windows desktop interface.
- ADB and `uiautomator2` for device communication and UI automation.
- scrcpy-compatible streaming for live device viewing.
- OpenCV and OCR for visual fallback and screen verification.
- SQLite in WAL mode for durable local state.
- Windows Credential Manager for local secrets that must not appear in workflows or logs.

The architecture must allow a future companion Android agent without requiring callers to change workflow definitions.

## 4. Architecture

### 4.1 Windows Control Center

The desktop UI contains these primary areas:

- Dashboard: fleet status, active jobs, alerts, and progress.
- Devices: USB/Wi-Fi discovery, connection health, labels, and live view.
- Workflows: template library, versions, editor, validation, and testing.
- Products: Kalodata import, normalized catalog, matching, and verification.
- Jobs: batch creation, device/account assignment, queue, and execution history.
- Assets: source images, generated images, videos, covers, and checksums.
- Settings: default failure policies, connection settings, storage, and diagnostics.

### 4.2 Workflow Engine

The engine executes a versioned workflow graph. Each action has a typed input, typed output, preconditions, timeout, retry policy, fallback, checkpoint behavior, and evidence requirements.

Templates are immutable once used by a job. Editing a template creates a new version. A running job always references the exact template version with which it started.

### 4.3 Device Manager and Workers

The Device Manager discovers devices through USB and configured Wi-Fi endpoints. A stable ADB serial identifies each device.

Each device has an isolated worker and command queue. A frozen application or disconnected device must not block the UI or other workers. Only one state-mutating action may control a device at a time.

### 4.4 Action and Platform Plugins

The action library is separated into:

- Generic Android actions: open/close app, tap, input text, swipe, wait, screenshot, UI dump, transfer media, and verify state.
- Google Flow actions: import reference, generate image, select result, animate, configure generation, wait for completion, and download.
- TikTok actions: switch account, create post, select video, edit cover, enter caption, find/add affiliate product, publish, and verify success.
- Future Shopee actions and market-specific adapters.

Plugins depend on stable engine interfaces and cannot directly mutate another job's state.

### 4.5 Product Sources and Normalization

Kalodata JSON is a discovery and ranking source for TikTok. A normalized product record includes:

- Platform and market/country.
- External product ID.
- Product URL when available.
- Title and search keywords.
- Product image URL when available.
- Price, currency, commission, sales, revenue, rating, creator count, and source metadata.
- Verification status and last verified time.

The supplied JSON contains TikTok product IDs and useful research metrics but no product URLs or image URLs. TOKSO BOT therefore searches TikTok Product Marketplace by product ID, verifies the returned item against available title and price information, and caches the mapping.

Shopee initially uses product URLs as canonical input. Domain and adapter metadata will later determine the market.

## 5. Workflow Builder and Recorder

The builder provides ready-to-run templates and an editable visual graph. The operator can add, remove, reorder, connect, and configure action blocks. Supported control blocks include loop, condition, retry, delay, checkpoint, and manual approval.

Recorder/Inspector mode assists rather than blindly recording coordinates. While the operator demonstrates a step on a connected phone, it captures:

- Foreground package and activity.
- UI hierarchy and candidate selectors.
- Screenshot and selected screen region.
- Screen size, orientation, and application version.
- Action performed and expected postcondition.

The operator confirms or adjusts the generated action before saving it. A validation pass rejects disconnected variables, missing required inputs, impossible branches, and unbounded retries.

## 6. Job and Asset Lifecycle

Every execution is linked by immutable identifiers:

- `job_id`: one product execution.
- `product_id`: normalized external product identity.
- `device_id`: stable ADB device identity.
- `account_id`: operator-defined alias for the intended TikTok account.
- `asset_id`: content selected or generated for the job.
- `template_version`: exact workflow definition executed.

A typical generated-content workflow is:

1. Import and normalize Kalodata records.
2. Select a product and assign it to a job.
3. Search and verify the TikTok product by ID.
4. Acquire a product image through URL, app download/share, or screenshot/crop.
5. Store and transfer the image using a product/job-based filename.
6. Open Google Flow Beta and generate a modified image.
7. Select the desired result and animate it.
8. Wait for a positive completion signal and download the video.
9. Open TikTok and switch to the target logged-in account if requested.
10. Create a post, select the correct video, apply caption and cover, and add the verified product.
11. Publish and capture success evidence.

The prepared-video workflow starts from an existing Android gallery asset or an asset transferred from the laptop, then joins the same TikTok publishing stages.

Asset paths use `product_id` and `job_id`, while the database stores content checksums. A job cannot silently consume an asset belonging to another job.

## 7. Multi-Device Distribution

Each batch supports three assignment modes:

- Split: products are distributed across selected devices without intentional duplication.
- Duplicate: the same product list is assigned to multiple devices/accounts.
- Manual: the operator assigns individual products to devices and accounts.

The scheduler respects device availability, worker capacity, account targeting, and job dependencies. Duplicate mode remains explicit in the audit record so it cannot be confused with an accidental duplicate.

## 8. Account Handling

TOKSO BOT uses accounts already logged into the TikTok Android application. It may keep the active account or switch to a selected account alias. Before publishing, the workflow must verify the visible account identity.

Account aliases and verification hints may be stored locally, but account passwords, OTP values, and session secrets must not be stored in workflow files or logs. CAPTCHA, OTP, forced login, and security challenges require manual intervention.

## 9. Failure Handling and Recovery

Settings provide a default failure policy, and a template or job may override it:

- Pause the affected device and request manual assistance.
- Retry with a bounded attempt count and configurable delay/backoff.
- Skip the current job and continue.
- Stop the whole batch.

Other devices may continue when one device is paused or failed.

Every action records its start, outcome, duration, selected strategy, and relevant evidence. On failure it captures a screenshot, foreground package/activity, and UI hierarchy when available.

Job statuses are `queued`, `running`, `waiting`, `needs_review`, `failed`, `completed`, and `cancelled`.

The engine checkpoints after material milestones such as verified product, transferred image, completed Flow generation, downloaded video, verified account, added product, and confirmed post. Before repeating a risky action such as Publish, the engine checks the checkpoint and most recent evidence. Ambiguous outcomes become `needs_review`; they are not automatically posted again.

## 10. Testing Strategy

- Unit tests cover workflow validation, state transitions, retry logic, template versioning, product normalization, assignment modes, and asset isolation.
- Fake-device adapters test engine behavior without a physical phone.
- Saved screenshots and UI hierarchy dumps enable deterministic selector/OCR regression tests.
- Integration tests exercise ADB connection, media transfer, generic UI actions, pause/resume, and disconnection recovery.
- Real-device smoke tests validate each supported application/version before a plugin is marked compatible.
- Destructive actions such as Publish use a dry-run boundary or explicit test workflow during development.

## 11. Observability and Operations

The dashboard exposes per-device state, current action, product, account alias, elapsed time, retry count, and last screenshot. Logs are structured and filterable by batch, job, device, product, account, and template version.

Compatibility records include TOKSO BOT version, plugin version, workflow template version, Android version, screen characteristics, and target application version. This data supports diagnosis after Google Flow or TikTok UI updates.

## 12. Documentation and Git Continuity

The repository is the durable source of truth. It will contain:

- `README.md`: setup and operator quick start.
- `AGENTS.md`: rules and context for future AI agents and developers.
- `docs/ARCHITECTURE.md`: current architecture and module boundaries.
- `docs/PROJECT_STATUS.md`: current state, verified capabilities, open issues, and next work.
- `docs/WORK_LOG.md`: chronological implementation history.
- `docs/decisions/`: architecture decision records.
- `docs/superpowers/specs/`: approved designs.
- `docs/superpowers/plans/`: implementation plans.
- `CHANGELOG.md`: versioned user-visible changes.

Commits should be small, intentional, and tied to a verified milestone. `docs/PROJECT_STATUS.md` and `docs/WORK_LOG.md` are updated at meaningful handoff points so another AI can resume by reading the repository rather than relying on chat history.

The configured GitHub destination is `https://github.com/effands/TOKSOBOT`.

## 13. Acceptance Criteria for the First End-to-End Milestone

The first milestone is successful when an operator can:

1. Connect at least one Android device by USB and one supported device by Wi-Fi.
2. See and select devices in the desktop application.
3. Import the supplied Kalodata JSON and select a TikTok product.
4. Build or load a versioned workflow template.
5. Run either a Google Flow-generated video path or a prepared-gallery video path.
6. Reach TikTok's final posting flow with the correct account, video, caption, cover, and product.
7. Execute Publish only when the workflow is configured for live mode.
8. Persist checkpoints, logs, screenshots, assets, and final evidence.
9. Recover safely from a forced device disconnect without silently duplicating a post.
10. Resume work from repository documentation on another development session.

## 14. Explicit Non-Goals and Safety Boundaries

- The system does not bypass CAPTCHA, OTP, account security, or platform enforcement.
- The system does not store TikTok credentials.
- The first milestone does not promise support for every TikTok or Google Flow UI version, screen size, language, or region; compatibility is established through recorded fixtures and real-device tests.
- The first milestone does not implement Shopee posting, even though extension points and normalized data fields are reserved for it.
- Automatic retries are always bounded.
