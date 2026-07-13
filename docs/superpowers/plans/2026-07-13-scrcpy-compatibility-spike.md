# Scrcpy Compatibility and Latency Spike Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce reproducible, privacy-safe evidence for the exact official scrcpy version and embedded transport strategy that can deliver persistent low-latency video/control on the authorized Windows setup.

**Architecture:** Add a subprocess-only capability probe and immutable benchmark models outside Qt, then run a guarded native experiment without changing production backend selection. The output is a reviewed protocol decision and a second implementation plan; ADB remains the production fallback throughout this spike.

**Tech Stack:** Python 3.12, subprocess boundary, official scrcpy distribution, pytest, Ruff, mypy, Windows native verification

---

### Task 1: Model sanitized capability and benchmark evidence

**Files:**
- Create: `src/toksobot/screens/capabilities.py`
- Create: `tests/screens/test_capabilities.py`

- [ ] **Step 1: Write failing model tests**

```python
def test_capability_rejects_unbounded_or_sensitive_text() -> None:
    with pytest.raises(ValueError, match="version"):
        ScrcpyCapability(version="", executable_available=True)


def test_latency_sample_requires_finite_positive_measurements() -> None:
    sample = LatencySample(frames=60, elapsed_seconds=2.0, p95_frame_gap_ms=42.0)
    assert sample.frames_per_second == 30.0
```

- [ ] **Step 2: Run tests and confirm RED**

Run `python -m pytest tests/screens/test_capabilities.py -q`. Expected: collection FAIL because the module does not exist.

- [ ] **Step 3: Implement immutable sanitized models**

```python
@dataclass(frozen=True, slots=True)
class ScrcpyCapability:
    version: str
    executable_available: bool

    def __post_init__(self) -> None:
        if not self.version or len(self.version) > 32 or not self.version.isascii():
            raise ValueError("scrcpy version is invalid")


@dataclass(frozen=True, slots=True)
class LatencySample:
    frames: int
    elapsed_seconds: float
    p95_frame_gap_ms: float

    @property
    def frames_per_second(self) -> float:
        return self.frames / self.elapsed_seconds
```

Validate finite positive fields and reject booleans as integers.

- [ ] **Step 4: Run tests and commit**

Expected: PASS.

```powershell
git add src/toksobot/screens/capabilities.py tests/screens/test_capabilities.py
git commit -m "feat: model scrcpy capability evidence"
```

### Task 2: Add a guarded scrcpy version probe

**Files:**
- Create: `src/toksobot/screens/scrcpy_probe.py`
- Create: `tests/screens/test_scrcpy_probe.py`
- Modify: `src/toksobot/screens/dependencies.py`

- [ ] **Step 1: Write failing subprocess-boundary tests**

```python
def test_probe_runs_version_without_window_or_shell() -> None:
    calls: list[tuple[object, ...]] = []

    def runner(command: list[str], **kwargs: object) -> CompletedProcess[str]:
        calls.append((command, kwargs))
        return CompletedProcess(command, 0, stdout="scrcpy 3.3.1\n", stderr="")

    capability = ScrcpyProbe("scrcpy", runner=runner).inspect()

    assert capability.version == "3.3.1"
    assert calls[0][0] == ["scrcpy", "--version"]
    assert calls[0][1]["shell"] is False
    assert calls[0][1]["timeout"] == 5.0


def test_probe_sanitizes_failure() -> None:
    def runner(*_args: object, **_kwargs: object) -> CompletedProcess[str]:
        raise OSError("private path")

    with pytest.raises(ScrcpyProbeError, match="unable to inspect scrcpy"):
        ScrcpyProbe("scrcpy", runner=runner).inspect()
```

- [ ] **Step 2: Run tests and confirm RED**

Expected: module collection failure.

- [ ] **Step 3: Implement the probe using `subprocess.run` injection**

The runner call must use `capture_output=True`, `text=True`, UTF-8 replacement, `timeout=5.0`,
`check=False`, `shell=False`, and `CREATE_NO_WINDOW`. Parse only the first line matching
`scrcpy <ASCII_VERSION>` and convert every OS, timeout, parse, or nonzero-exit failure into the fixed
message `unable to inspect scrcpy`.

- [ ] **Step 4: Run tests and commit**

```powershell
python -m pytest tests/screens/test_scrcpy_probe.py tests/screens/test_dependencies.py -q
git add src/toksobot/screens/scrcpy_probe.py src/toksobot/screens/dependencies.py tests/screens/test_scrcpy_probe.py tests/screens/test_dependencies.py
git commit -m "feat: add guarded scrcpy capability probe"
```

### Task 3: Run the official-build protocol experiment

**Files:**
- Create: `docs/superpowers/research/2026-07-13-scrcpy-windows-compatibility.md`

- [ ] **Step 1: Verify the artifact before execution**

Use an official scrcpy release selected by the operator. Record only release version, download source,
license identifier, archive checksum, and whether signature/checksum verification passed. Do not
record paths containing usernames or any device identifier. Never download silently at application runtime.

- [ ] **Step 2: Measure the existing fallback baseline**

Run the current app on one authorized device for at least 60 seconds and record only aggregate FPS,
median frame gap, p95 frame gap, CPU range, and whether commands remained responsive. Do not retain
frames, screenshots, serials, models, foreground packages, or command payloads.

- [ ] **Step 3: Compare two supported embedding strategies**

Evaluate these exact candidates against the pinned official release:

1. Direct scrcpy server socket protocol with a Python-owned H.264 decoder and control socket.
2. Headless scrcpy process plus a documented stream/control integration surface, only if the pinned
   release officially exposes one suitable for embedding.

Reject any candidate that requires scraping an external window, unsupported private CLI behavior,
runtime downloads, shell command construction, or duplicate per-device streams. Record connection
lifecycle, frame format, rotation handling, control mapping, shutdown behavior, and dependency size.

- [ ] **Step 4: Run a bounded native proof**

The selected candidate must demonstrate one persistent session, latest-frame-only delivery, pointer
and Android navigation control, clean unplug/shutdown, and measured presentation rate. Target evidence
is 15 FPS compact and 30 FPS focused, but failure to reach it is recorded honestly rather than tuned
away or reported as success.

- [ ] **Step 5: Commit the sanitized research record**

Before staging, scan the document for the active device identity values without printing them. Then:

```powershell
git add docs/superpowers/research/2026-07-13-scrcpy-windows-compatibility.md
git commit -m "docs: record scrcpy Windows compatibility evidence"
```

### Task 4: Write the production backend implementation plan from measured evidence

**Files:**
- Create: `docs/superpowers/plans/2026-07-13-scrcpy-stream-backend.md`
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/WORK_LOG.md`

- [ ] **Step 1: Gate the result**

Proceed only if Task 3 identifies a supported, license-reviewed, cleanly stoppable persistent approach.
If neither candidate passes, document the blocker and keep ADB fallback active; do not invent a third
unreviewed integration during this spike.

- [ ] **Step 2: Write an exact TDD production plan**

The follow-up plan must name the selected version and adapter, define exact created/modified files,
include real protocol fixtures that contain no device identity, cover bounded reconnect and fallback,
show latest-frame-only decoder code, compose the selected transport in `app.py`, and include native
latency acceptance commands. Every decision must be concrete and supported by Task 3 evidence.

- [ ] **Step 3: Run repository gates**

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest
python -m ruff check .
python -m mypy src
git diff --check
```

Expected: all exit 0; the production backend is still unchanged at the end of this spike.

- [ ] **Step 4: Update status and commit**

Record exact evidence and explicitly distinguish capability proof from implemented production behavior.

```powershell
git add docs/superpowers/plans/2026-07-13-scrcpy-stream-backend.md docs/PROJECT_STATUS.md docs/WORK_LOG.md
git commit -m "docs: plan measured scrcpy stream backend"
```
