# Work log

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

The privacy-safe squash is complete. The feature branch remains pending final controller review,
merge, and push; this task does not push it.
