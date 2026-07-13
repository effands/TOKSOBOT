import ipaddress
import subprocess
from collections.abc import Callable

from toksobot.devices.adb_parser import parse_adb_devices
from toksobot.devices.models import AndroidDevice

Runner = Callable[..., subprocess.CompletedProcess[str]]


class AdbCommandError(RuntimeError):
    """Raised when ADB cannot run a command successfully."""


def _validate_endpoint(endpoint: str) -> None:
    host, separator, raw_port = endpoint.rpartition(":")
    if not separator or not raw_port.isascii() or not raw_port.isdigit():
        raise ValueError("ADB endpoint must use IPv4:port format")
    try:
        address = ipaddress.ip_address(host)
        port = int(raw_port)
    except ValueError as error:
        raise ValueError("ADB endpoint must use IPv4:port format") from error
    if address.version != 4 or not 1 <= port <= 65535:
        raise ValueError("ADB endpoint must use IPv4:port format")


class AdbClient:
    def __init__(self, executable: str = "adb", runner: Runner = subprocess.run) -> None:
        self._executable = executable
        self._runner = runner

    def _run(self, arguments: list[str], *, timeout: float) -> str:
        command = [self._executable, *arguments]
        try:
            result = self._runner(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except FileNotFoundError as error:
            raise AdbCommandError(f"ADB executable not found: {self._executable}") from error
        except subprocess.TimeoutExpired as error:
            raise AdbCommandError(f"ADB command timed out after {timeout:g}s") from error
        except OSError as error:
            raise AdbCommandError("Unable to run ADB command") from error

        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip() or "unknown ADB error"
            raise AdbCommandError(detail)
        return result.stdout.strip()

    def list_devices(self) -> list[AndroidDevice]:
        return parse_adb_devices(self._run(["devices", "-l"], timeout=10))

    def connect(self, endpoint: str) -> str:
        _validate_endpoint(endpoint)
        message = self._run(["connect", endpoint], timeout=15)
        failure_prefixes = (
            "failed to connect to ",
            "unable to connect to ",
            "cannot connect to ",
        )
        if message.casefold().startswith(failure_prefixes):
            raise AdbCommandError(message)
        return message
