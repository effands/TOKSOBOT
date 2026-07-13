# TOKSO BOT Device Control Wall Design

**Date:** 2026-07-13
**Status:** Approved in conversation; awaiting written-spec review
**Scope:** Live multi-device preview and direct/group Android control on Windows

## 1. Purpose

Add a real Device Control Wall to TOKSO BOT so an operator can see and control connected Android
devices from the existing premium desktop application. The first delivery must prove that USB and
Wi-Fi devices are connected through live screens, support direct interaction in both compact and
focused views, and support synchronized leader-follower control across selected devices.

This milestone implements viewing and generic device control. It deliberately does not claim the
later TikTok publishing workflow, Google Labs/Whisk generation workflow, selector recorder, or
visual workflow builder.

## 2. User Experience

The Devices workspace exposes two modes:

- **Fleet Table** retains the verified discovery, metrics, USB/Wi-Fi connection, and table behavior.
- **Control Wall** displays live device screens in a responsive grid.

The selected mode remains local UI state. A device discovered in Fleet Table is available to the
Control Wall without a second discovery mechanism.

### 2.1 Control Wall Grid

The wall supports at least ten simultaneous device cards. The grid selects between two and five
columns based on available width. Each card contains:

- live screen with preserved aspect ratio and dark letterboxing;
- operator-visible local device label;
- USB or Wi-Fi connection badge;
- stream status, health, FPS, and orientation;
- group-selection checkbox;
- reconnect and pause/resume preview actions;
- clear loading, fallback, reconnecting, disconnected, and error states.

A single click selects a card. Mouse/touch interaction inside the screen area controls that device
directly. A double-click opens the Focus Controller. Cards outside the visible viewport or behind a
focused controller automatically reduce their target FPS.

### 2.2 Focus Controller

The focused view keeps the selected device screen large while other device sessions remain alive at
reduced preview rate. It provides:

- pointer tap, drag/swipe, long press, and scroll gestures;
- keyboard text input and clipboard paste;
- Home, Back, Recent Apps, rotate, volume, and power actions;
- screenshot, reconnect, fullscreen, and close-focus actions;
- connection, FPS, orientation, active transport, and health indicators.

Closing focus returns to the same Control Wall selection and scroll position. No external scrcpy,
terminal, or console window becomes visible to the operator.

### 2.3 Group Control

The operator can select devices, choose one leader, start or stop synchronization, and save a local
named group for reuse. While sync is active, supported input on the leader is broadcast to eligible
followers.

Pointer coordinates use normalized screen-space values and are projected into each follower's
content rectangle. Key, navigation, clipboard, and text commands use typed device commands rather
than coordinates.

Before broadcast, a follower must be online, controllable, in the same orientation, and showing the
same foreground application identity when that identity is available. A non-matching follower is
skipped and receives a visible warning. Commands are never forced into a known mismatched device.
One skipped or disconnected follower must not delay commands to eligible followers.

## 3. Streaming and Control Architecture

### 3.1 Primary Transport

The primary implementation uses a scrcpy-compatible server/session per device. TOKSO BOT owns the
desktop UI, frame decoding, health state, and command routing. The user does not interact with an
external scrcpy window.

Each session has four independent responsibilities:

1. video transport and frame decode;
2. control transport for typed input commands;
3. health, orientation, screen-size, and foreground-app observations;
4. lifecycle and reconnect policy.

USB and already-configured ADB-over-Wi-Fi devices use the same session contract. Device serials and
transport identifiers remain internal routing values and are not persisted in public artifacts.

### 3.2 Fallback Transport

If primary streaming cannot start or repeatedly fails, the session enters degraded mode using
bounded ADB screenshot polling. Generic control uses validated ADB input commands where supported.
The card and focused controller visibly identify fallback mode and its lower frame rate.

Fallback is per device. It must not lower the quality or stop the sessions of compatible devices.
TOKSO BOT never downloads an arbitrary binary at runtime; required compatible components are
resolved through an explicit configured installation/bundle boundary.

### 3.3 Device Session Isolation

Each device owns a `DeviceSession` behind protocols that do not import Qt. A session has:

- immutable device/session identity values;
- a lifecycle state machine;
- a bounded latest-frame buffer;
- a serialized state-mutating command queue;
- independent cancellation, timeout, and reconnect controls;
- rate and health observations safe for presentation.

Frame production may replace an unconsumed old frame; it must not accumulate an unbounded queue.
Control commands remain ordered. Only one state-mutating command executes on a device at a time.

Qt adapters subscribe to session events and render frames. UI code does not invoke subprocesses or
open sockets. Domain/session code does not import Qt.

## 4. Adaptive Performance

Default targets are:

- visible compact card: 6-10 FPS;
- focused or leader device: 25-30 FPS when supported;
- non-visible, minimized, or background card: 1-2 FPS or paused decode;
- fallback screenshot mode: bounded low FPS based on measured completion time.

Settings exposes quality presets and optional per-device overrides. The controller may reduce frame
rate or resolution when decode latency, dropped-frame ratio, memory pressure, or CPU load exceeds a
safe threshold. Control-channel responsiveness takes priority over preview frame rate.

Decoded frames are scaled for their display surface. Compact cards do not retain unnecessary
full-resolution frame history. A slow renderer drops stale frames and displays the newest frame.

## 5. Commands and Coordinate Mapping

The session boundary accepts validated typed commands such as:

- `PointerDown`, `PointerMove`, `PointerUp`, and `Scroll`;
- `KeyEvent`, `Back`, `Home`, and `RecentApps`;
- `InputText` and `PasteClipboard`;
- `Rotate`, `SetVolume`, `Power`, and `CaptureScreenshot`.

UI coordinates are first mapped from the displayed content rectangle into normalized portrait or
landscape device space. Letterbox regions reject pointer input. Group broadcast projects normalized
coordinates into each eligible follower's current content size. Rotation changes invalidate active
pointer gestures and require a fresh gesture.

Text and clipboard commands have explicit size limits. Logs record command category and result, not
the entered text or clipboard contents.

## 6. Lifecycle and Error Handling

Session states are explicit: stopped, starting, streaming, degraded, reconnecting, disconnected,
and failed. State transitions are observable and deterministic.

- Start has a timeout and bounded retry policy.
- Unexpected transport loss triggers independent reconnect with backoff.
- Manual pause stops unnecessary decode work but retains the device record.
- Device disappearance stops its session and disables control immediately.
- Decoder corruption drops the frame and attempts bounded recovery.
- Repeated primary failures enter fallback rather than restart forever.
- Shutdown cancels all sessions, drains no new commands, and leaves no child process or forwarded
  ADB port behind.

Operator errors are concise and actionable. Durable/public logs contain no serial, model, device
fingerprint, screen contents, clipboard values, entered text, credentials, or raw exception data.

## 7. Security and Platform Boundaries

The feature provides legitimate local control of devices already authorized through ADB. It does
not bypass Android authorization, lock screens, CAPTCHA, OTP, MFA, account verification, or platform
security. Later workflows may pause for legitimate operator intervention when those states appear.

Automatic TikTok posting, including product-link/yellow-cart selection, is an approved later
workflow goal. That later workflow may run through Post without a routine confirmation dialog, but
it remains outside this Control Wall milestone and must receive its own Android-action and platform
workflow specification.

## 8. UI Components

Expected presentation units are:

- Devices mode switcher;
- responsive Control Wall viewport;
- `DevicePreviewCard` with aspect-ratio screen surface;
- selection and saved-group toolbar;
- `FocusController` with large screen and control rail;
- stream/fallback/error overlays;
- group synchronization summary and skipped-device warnings;
- Control Wall quality settings.

All components use existing semantic theme tokens and support Obsidian Aurora, Midnight Steel, and
Adaptive Frost. Components receive state and emit intent; they do not own device processes.

## 9. Testing Strategy

Development follows focused RED/GREEN TDD. Automated coverage includes:

- session lifecycle and independent reconnect state transitions;
- latest-frame replacement and bounded memory behavior;
- adaptive rate selection for visible, focused, hidden, and fallback devices;
- exact letterbox-aware coordinate mapping across portrait and landscape sizes;
- normalized group projection across different resolutions;
- group eligibility and skip reasons for offline, orientation, app, and health mismatch;
- ordered per-device commands and non-blocking fan-out;
- primary failure to fallback transition;
- ten fake simultaneous sessions without Qt or real-device dependencies;
- Qt card grid, focus double-click, compact direct control, group toolbar, overlays, and themes;
- deterministic shutdown with no retained session/process/forward resources;
- privacy tests ensuring frames, identifiers, clipboard, and typed text are not logged.

Fixture frames and device identities are synthetic. Real-device smoke testing verifies one connected
authorized device first, then multiple devices when available. Smoke evidence records only aggregate
counts and behavior, never identifiers or screen contents.

## 10. Delivery Sequence

Implementation is divided into testable vertical slices within one milestone:

1. session contracts, lifecycle, command values, and frame buffers;
2. scrcpy-compatible process/transport boundary and explicit dependency resolution;
3. fallback screenshot/control adapter;
4. single-device live preview and focused control;
5. responsive ten-device Control Wall and adaptive rates;
6. compact direct control and group leader-follower broadcast;
7. settings, recovery states, shutdown, visual review, and real-device smoke verification.

The next separately designed milestone adds Android selector/inspection actions and the first
end-to-end Gallery-to-TikTok affiliate workflow: select prepared video, caption, cover, product link,
yellow cart, and automatic Post.

## 11. Acceptance Criteria

The milestone is complete when:

1. An authorized USB or Wi-Fi Android device appears as a live embedded preview without an external
   console or mirroring window.
2. Compact preview input controls its device, and double-click opens a functional focused controller.
3. Ten fake sessions render and update independently in automated tests; one slow or failed session
   does not block another.
4. Group control broadcasts normalized commands only to eligible synchronized followers and reports
   every skipped device.
5. Primary stream failure degrades per device to visible fallback behavior.
6. Adaptive FPS prioritizes focused/control responsiveness and bounds frame buffering.
7. USB and ADB-over-Wi-Fi use the same session contract.
8. Shutdown leaves no active session, child process, or ADB forwarding resource.
9. All three themes remain readable across grid, focused, fallback, and error states.
10. The full offscreen test suite, Ruff, mypy, and diff checks pass with fresh evidence recorded in
    project documentation.
