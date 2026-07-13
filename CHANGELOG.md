# Changelog

All notable project changes are recorded here.

## Unreleased

### Added

- Python 3.12 package and Windows-oriented development quality gates.
- Immutable Android device snapshots and parsing for `adb devices -l` output.
- Safe ADB command boundary with errors, timeouts, endpoint validation, and Wi-Fi connect support.
- Device discovery service with deterministic fleet ordering.
- PySide6 device dashboard with read-only fleet display, refresh, status feedback, and Wi-Fi input.
- Background `QThread` worker wiring so ADB discovery and connection do not block the UI event loop.
- Durable setup, architecture, project-status, and work-log documentation.
- Version 0.2.0 durable workflow core with immutable versioned templates, validation, SQLite WAL
  persistence, typed async actions, bounded retries/timeouts, action claims, checkpoints, events,
  condition routing, bounded loops, step-limit pause, and reopen/resume behavior.

### Not yet implemented

- Visual workflow builder, recorder, Android/Google Flow/TikTok actions, and multi-device scheduler.
- Kalodata, product, account, asset, OCR, or screen-stream automation.

The workflow engine is framework-independent and safe for local development; Unreleased must not be
interpreted as a usable Android or social-platform automation workflow.
