# TOKSO BOT Compact Phone Wall and Low-Latency Control Design

**Date:** 2026-07-13  
**Status:** Approved in conversation; awaiting written-spec review  
**Scope:** Windows desktop, Android devices over the existing USB/Wi-Fi ADB discovery boundary

## Goal

Make the Dashboard phone wall dense enough for multi-device operation and make focused control feel
responsive. A device appears as a screen-first thumbnail. Selecting it opens a movable internal
control panel. A persistent scrcpy-compatible video/control session replaces repeated PNG capture as
the preferred backend, while the existing guarded ADB capture remains a truthful fallback.

This milestone does not add TikTok, Flow, Shopee, product, account-switching, or publishing workflow
actions.

## Approved interaction design

### Compact thumbnail

The chosen direction is **C - Screen Only**.

- A thumbnail contains the live device screen and a small numeric alias overlay such as `01`.
- It does not show a device name, transport name, FPS, live label, group checkbox, or large header.
- Its target width is 110-125 px, with aspect ratio derived from the current device frame.
- Margins and inter-card gaps are minimal but remain large enough to preserve distinct click targets.
- A single click selects the thumbnail and opens the focused control panel.
- Connection trouble may be represented by a small semantic border or badge. Raw identifiers and
  sensitive device details are never shown in the compact card.

### Floating focused control panel

- The focused controller is an internal child of the Dashboard workspace, not an operating-system
  popup and not a replacement page in the navigation stack.
- It opens at a useful default position inside the available workspace and is raised above the phone
  grid.
- The operator can drag it using a dedicated header.
- Dragging and application resize clamp the complete panel to the workspace bounds.
- One focused panel is active at a time in this milestone. Selecting another device retargets that
  panel rather than opening another stream or overlapping panel.
- Closing the panel hides focused control without stopping the device session or its thumbnail.
- The panel exposes the existing focused screen and Android navigation controls plus reconnect and
  close actions. Status and transport detail belong here, not on the compact thumbnail.
- The last panel position may be retained only in memory for the current application session. It is
  not keyed by or persisted with a real device identifier.

## Streaming architecture

### Boundaries

The existing architecture boundaries remain mandatory:

- UI widgets do not invoke subprocesses, ADB, scrcpy, sockets, or decoders.
- Domain models and policies do not import Qt.
- Infrastructure owns external-process and byte-stream operations.
- A controller coordinates sessions and presents decoded frames to Qt through the existing worker
  boundary.

### Preferred scrcpy-compatible session

Each connected device gets at most one persistent screen session. The preferred Windows backend
starts and manages a compatible scrcpy server/control connection in the infrastructure layer. It
receives the encoded video stream continuously, decodes only the most recent useful frame, and
exposes control messages for pointer, swipe, text, Back, Home, and Recent operations.

The compact thumbnail and focused panel consume the same session and latest-frame state. Opening the
panel must not create a second device stream.

The implementation plan must include a focused compatibility spike before committing to concrete
scrcpy launch/protocol details. It must pin and verify the supported scrcpy version, use official
artifacts or an explicitly reviewed dependency, and document licensing and installation behavior.
No binary is silently downloaded at runtime.

### Adaptive performance policy

- Initial target: 15 FPS for visible compact thumbnails and 30 FPS for the focused panel.
- The focused device receives priority, but it still uses the same underlying stream.
- When multiple devices or decoder load exceed a bounded budget, background thumbnails reduce their
  presentation rate before the focused panel is degraded.
- Queues are latest-frame-only. Stale encoded or decoded presentation frames are dropped rather than
  accumulated.
- Performance reporting uses measured presentation/capture timing, never invented values.

### ADB fallback

The existing `adb exec-out screencap -p` transport remains available when the preferred backend is
unavailable or cannot establish a healthy session. Fallback status is truthful in the focused panel.
The system does not claim low latency while using this mode.

## Session lifecycle and recovery

- Discovery adds and removes sessions by the existing in-memory device key without persisting it.
- A preferred session has explicit starting, streaming, degraded, reconnecting, fallback, and stopped
  states.
- Missing frames or a terminated process trigger a bounded reconnect policy.
- Repeated failure selects ADB fallback without blocking the UI thread.
- Manual reconnect retries the preferred backend and reports the result without exposing raw command
  lines, identifiers, or exception payloads.
- Unplug, application shutdown, and session replacement stop workers, sockets, decoder resources,
  server processes, and timers deterministically.
- A failed session cannot freeze or stop healthy sessions for other devices.

## Control behavior

- Screen coordinates are normalized against the displayed frame and mapped to the current device
  dimensions and orientation.
- Independent control targets only the selected device.
- Existing group-control policy remains outside the compact thumbnail. It is not expanded by this
  milestone.
- The design never bypasses CAPTCHA, OTP, MFA, device verification, account verification, or any
  platform security mechanism.

## Accessibility and themes

- The thumbnail exposes a safe accessible alias such as `Phone 01` even though visible text is only
  `01`.
- The floating header is keyboard reachable, the close and reconnect controls have accessible names,
  and focus returns to the originating thumbnail when the panel closes.
- Borders, selected state, degraded state, focused panel, and controls use semantic colors from all
  three registered themes.
- The internal panel remains usable at the supported minimum application size.

## Verification and acceptance criteria

Focused tests are written RED before implementation and cover:

1. Compact thumbnails contain only the screen and numeric overlay in visible presentation.
2. Thumbnail sizing and grid reflow fit substantially more devices than the current 190-220 px card.
3. One click opens one internal focused panel without changing the application page.
4. Header dragging moves the panel and clamps it within workspace bounds.
5. Window resize reclamps an open panel.
6. Selecting another device retargets the existing panel and stream.
7. Closing restores focus and leaves the device session active.
8. One preferred session supplies both thumbnail and focused presentation.
9. Latest-frame-only buffering drops stale frames under decoder/presentation pressure.
10. Preferred-backend failure performs bounded reconnect and truthful ADB fallback.
11. Device removal and application shutdown release every owned resource exactly once.
12. Independent device failure does not stop healthy sessions.

Native Windows verification uses an authorized connected device and records only aggregate results.
It confirms compact layout, click/open, drag/clamp, live control, rapid sidebar navigation, measured
responsiveness, fallback presentation, and clean shutdown without retaining screen content or device
identity.

Before handoff, the repository must pass the full offscreen `python -m pytest` suite,
`python -m ruff check .`, `python -m mypy src`, and `git diff --check`. `docs/PROJECT_STATUS.md` and
`docs/WORK_LOG.md` receive fresh evidence, and planned performance is never reported as verified
performance until the native backend measurement exists.

## Explicit non-goals

- Multiple simultaneous floating focused panels.
- Persisting panel position per real device.
- Remote control over the public internet.
- Silent dependency downloads or auto-installation.
- TikTok, Flow, Shopee, affiliate, catalog, account, or publishing automation.
- CAPTCHA, OTP, MFA, platform-security, or account-verification bypasses.
