import ipaddress
import re
import subprocess
from collections.abc import Callable
from typing import cast

from toksobot.devices.adb_parser import parse_adb_devices
from toksobot.devices.models import AndroidDevice

Runner = Callable[..., subprocess.CompletedProcess[str] | subprocess.CompletedProcess[bytes]]
_SERIAL_PATTERN = re.compile(r"[A-Za-z0-9._:-]+")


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


def _validate_serial(serial: str) -> None:
    if not serial or _SERIAL_PATTERN.fullmatch(serial) is None:
        raise ValueError("ADB serial contains unsupported characters")


class AdbClient:
    def __init__(self, executable: str = "adb", runner: Runner = subprocess.run) -> None:
        self._executable = executable
        self._runner = runner

    def _run(self, arguments: list[str], *, timeout: float) -> str:
        command = [self._executable, *arguments]
        try:
            raw_result = self._runner(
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

        result = cast(subprocess.CompletedProcess[str], raw_result)
        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip() or "unknown ADB error"
            raise AdbCommandError(detail)
        return result.stdout.strip()

    def _run_bytes(self, arguments: list[str], *, timeout: float) -> bytes:
        command = [self._executable, *arguments]
        try:
            raw_result = self._runner(
                command,
                capture_output=True,
                text=False,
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

        result = cast(subprocess.CompletedProcess[bytes], raw_result)
        if result.returncode != 0:
            detail_bytes = result.stderr.strip() or result.stdout.strip()
            detail = (
                detail_bytes.decode("utf-8", errors="replace")
                if detail_bytes
                else "unknown ADB error"
            )
            raise AdbCommandError(detail)
        return bytes(result.stdout)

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

    def run_device_bytes(
        self, serial: str, arguments: list[str], *, timeout: float
    ) -> bytes:
        _validate_serial(serial)
        return self._run_bytes(["-s", serial, *arguments], timeout=timeout)

    def run_device_text(
        self, serial: str, arguments: list[str], *, timeout: float
    ) -> str:
        _validate_serial(serial)
        return self._run(["-s", serial, *arguments], timeout=timeout)
