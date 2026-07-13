import subprocess
from collections.abc import Sequence
from subprocess import CompletedProcess

import pytest

from toksobot.devices.adb_client import AdbClient, AdbCommandError


class FakeRunner:
    def __init__(self, *, returncode: int = 0, stdout: str = "", stderr: str = "") -> None:
        self.calls: list[list[str]] = []
        self.kwargs: list[dict[str, object]] = []
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr

    def __call__(self, command: Sequence[str], **kwargs: object) -> CompletedProcess[str]:
        self.calls.append(list(command))
        self.kwargs.append(kwargs)
        return CompletedProcess(command, self.returncode, self.stdout, self.stderr)


class FakeBinaryRunner:
    def __init__(self, stdout: bytes) -> None:
        self.stdout = stdout
        self.calls: list[list[str]] = []
        self.kwargs: list[dict[str, object]] = []

    def __call__(self, command: Sequence[str], **kwargs: object) -> CompletedProcess[bytes]:
        self.calls.append(list(command))
        self.kwargs.append(kwargs)
        return CompletedProcess(command, 0, self.stdout, b"")


def test_list_devices_runs_long_listing_and_parses_empty_output() -> None:
    runner = FakeRunner(stdout="List of devices attached\n")

    devices = AdbClient(runner=runner).list_devices()

    assert devices == []
    assert runner.calls == [["adb", "devices", "-l"]]
    assert runner.kwargs[0]["timeout"] == 10
    assert runner.kwargs[0]["creationflags"] == getattr(subprocess, "CREATE_NO_WINDOW", 0)


def test_run_device_bytes_uses_guarded_binary_mode() -> None:
    runner = FakeBinaryRunner(b"png-bytes")

    output = AdbClient(runner=runner).run_device_bytes(
        "SAFE-DEVICE", ["exec-out", "screencap", "-p"], timeout=5
    )

    assert output == b"png-bytes"
    assert runner.calls == [["adb", "-s", "SAFE-DEVICE", "exec-out", "screencap", "-p"]]
    assert runner.kwargs[0]["text"] is False
    assert runner.kwargs[0]["timeout"] == 5


def test_connect_runs_adb_connect_for_valid_ipv4_endpoint() -> None:
    runner = FakeRunner(stdout="connected to 192.168.1.44:5555\n")

    output = AdbClient(runner=runner).connect("192.168.1.44:5555")

    assert output == "connected to 192.168.1.44:5555"
    assert runner.calls == [["adb", "connect", "192.168.1.44:5555"]]
    assert runner.kwargs[0]["timeout"] == 15


@pytest.mark.parametrize(
    "output",
    [
        "failed to connect to 192.168.1.44:5555",
        "Unable to connect to 192.168.1.44:5555: connection refused",
        "cannot connect to 192.168.1.44:5555: actively refused",
    ],
)
def test_connect_rejects_failure_text_even_when_adb_exits_zero(output: str) -> None:
    runner = FakeRunner(stdout=output)

    with pytest.raises(AdbCommandError, match=output):
        AdbClient(runner=runner).connect("192.168.1.44:5555")


def test_connect_rejects_phone_name_endpoint() -> None:
    with pytest.raises(ValueError, match="IPv4:port"):
        AdbClient(runner=FakeRunner()).connect("my-phone")


@pytest.mark.parametrize(
    "endpoint",
    [
        "192.168.1.44:+5555",
        "192.168.1.44: 5555",
        "192.168.1.44:5555 ",
        "192.168.1.44:5_555",
        "192.168.1.44:0",
        "192.168.1.44:65536",
        "192.168.1.44:",
        "2001:db8::1:5555",
    ],
)
def test_connect_rejects_invalid_ipv4_endpoint(endpoint: str) -> None:
    with pytest.raises(ValueError, match="IPv4:port"):
        AdbClient(runner=FakeRunner()).connect(endpoint)


def test_nonzero_exit_raises_adb_command_error_with_stderr() -> None:
    runner = FakeRunner(returncode=1, stderr="adb server unavailable")

    with pytest.raises(AdbCommandError, match="adb server unavailable"):
        AdbClient(runner=runner).list_devices()


def test_missing_adb_executable_raises_adb_command_error() -> None:
    def missing_runner(command: Sequence[str], **kwargs: object) -> CompletedProcess[str]:
        del command, kwargs
        raise FileNotFoundError

    with pytest.raises(AdbCommandError, match="ADB executable not found: adb"):
        AdbClient(runner=missing_runner).list_devices()


def test_connect_timeout_raises_adb_command_error() -> None:
    def timeout_runner(command: Sequence[str], **kwargs: object) -> CompletedProcess[str]:
        del kwargs
        raise subprocess.TimeoutExpired(command, 15)

    with pytest.raises(AdbCommandError, match="timed out after 15s"):
        AdbClient(runner=timeout_runner).connect("192.168.1.44:5555")


@pytest.mark.parametrize("runner_error", [PermissionError("denied"), OSError("secret path")])
def test_os_error_raises_stable_adb_command_error(runner_error: OSError) -> None:
    def failing_runner(command: Sequence[str], **kwargs: object) -> CompletedProcess[str]:
        del command, kwargs
        raise runner_error

    with pytest.raises(AdbCommandError, match=r"^Unable to run ADB command$") as exc_info:
        AdbClient(runner=failing_runner).list_devices()

    assert exc_info.value.__cause__ is runner_error
