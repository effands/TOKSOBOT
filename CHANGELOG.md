# Changelog

All notable project changes are recorded here. The project is still in foundation development and
does not yet have a released workflow automation version.

## Unreleased

### Added

- Python 3.12 package and Windows-oriented development quality gates.
- Immutable Android device snapshots and parsing for `adb devices -l` output.
- Safe ADB command boundary with errors, timeouts, endpoint validation, and Wi-Fi connect support.
- Device discovery service with deterministic fleet ordering.
- PySide6 device dashboard with read-only fleet display, refresh, status feedback, and Wi-Fi input.
- Background `QThread` worker wiring so ADB discovery and connection do not block the UI event loop.
- Durable setup, architecture, project-status, and work-log documentation.

### Not yet implemented

- Workflow definitions/execution, persistence, retries/checkpoints, job scheduling, and evidence.
- TikTok, Google Flow, Kalodata, product, account, asset, OCR, or screen-stream automation.

The Unreleased scope is the device-fleet foundation only; it must not be interpreted as a usable
social-platform automation workflow.
