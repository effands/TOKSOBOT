# Implemented architecture

This document describes the device-fleet foundation implemented at the end of milestone 1. The
broader system in the approved design is a roadmap and is not represented here as working code.

## Dependency flow

```text
PySide6 MainWindow (UI)
        -> DeviceController
        -> DiscoveryService / DeviceClient protocols
        -> DeviceService
        -> AdbClient
        -> adb.exe

DeviceController -> DevicePollWorker -> DeviceService
                    (worker object lives on a dedicated QThread)
```

The UI emits operator intent and renders immutable device snapshots. `DeviceController` owns Qt
signal wiring and thread lifecycle. `DevicePollWorker` receives poll and Wi-Fi requests on its
`QThread`, calls the service protocol, and reports devices/errors back by signals. `DeviceService`
sorts devices by operational state and refreshes the fleet after a Wi-Fi connection. `AdbClient`
validates process-boundary input, invokes `adb.exe` with timeouts and hidden-window flags, and maps
process failures to `AdbCommandError`. The parser converts `adb devices -l` text into domain models.

## Module responsibilities

- `src/toksobot/app.py`: composition root, `DeviceController`, application startup and deterministic
  worker-thread shutdown.
- `src/toksobot/ui/main_window.py`: widgets, operator events, fleet rendering and status messages.
- `src/toksobot/ui/device_worker.py`: narrow `DiscoveryService` protocol and background Qt worker.
- `src/toksobot/devices/service.py`: framework-independent discovery/Wi-Fi use cases behind the
  `DeviceClient` protocol.
- `src/toksobot/devices/adb_client.py`: the sole implemented subprocess boundary for ADB.
- `src/toksobot/devices/adb_parser.py`: pure parsing of ADB output.
- `src/toksobot/devices/models.py`: frozen device snapshots and state/connection enums.

## Boundary rules

UI modules must not call `subprocess` or `adb.exe` directly. Domain models, parsers, services, and
client protocols must not import Qt. ADB output parsing stays pure and independently testable.
Blocking device operations run through the worker thread, never on the GUI thread. Dependencies are
provided at the composition root so tests can substitute protocol implementations without launching
real processes.

## Lifecycle

`build_window()` constructs `MainWindow -> DeviceController -> DevicePollWorker -> DeviceService ->
AdbClient`. The controller moves the worker to a new `QThread`, connects queued request/result
signals, and starts the thread. Startup emits an initial poll. During shutdown it blocks new work,
disconnects request paths, requests interruption, quits the event loop, and waits for thread exit.
Wi-Fi submissions are serialized until the worker emits completion.

## Current extension seams

The service/client protocols permit a future device transport without changing widgets. The worker
can gain additional non-blocking device use cases while retaining signal-based results. The frozen
`AndroidDevice` snapshot can be consumed by a later fleet manager. The next workflow engine should
remain independent of Qt and depend on explicit device/action protocols; it is not implemented yet.
