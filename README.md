# TOKSO BOT

TOKSO BOT is a Windows desktop foundation for discovering and displaying Android devices over
USB or ADB Wi-Fi. The current milestone provides a responsive PySide6 device dashboard, a safe
ADB process boundary, fleet parsing/sorting, and Wi-Fi connection input. Workflow execution and
TikTok automation are planned work, not current capabilities.

## Operator quick start

Prerequisites:

- Windows and Python 3.12 or newer.
- [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools), with
  the directory containing `adb.exe` added to `PATH`.
- An Android device with Developer options and USB debugging enabled. Connect it by USB, unlock
  it, and accept the computer's RSA authorization prompt before expecting state `device`.

From PowerShell in the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
adb devices -l
```

An authorized device appears under `List of devices attached` with state `device`. If it says
`unauthorized`, approve the prompt on the phone and run the command again. Then launch:

```powershell
python -m toksobot
```

The dashboard refreshes discovery outside the UI thread. Its Wi-Fi field accepts an IPv4 endpoint
such as `192.168.1.44:5555`; the phone and PC must already be configured for ADB over the network.

## Developer checks

Qt tests must use the offscreen platform in non-interactive terminals:

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest -v
python -m ruff check .
python -m mypy src
git diff --check
```

See [the architecture](docs/ARCHITECTURE.md), [project status](docs/PROJECT_STATUS.md), and
[work log](docs/WORK_LOG.md) before extending the milestone.

## Current limitations

This foundation does not yet execute or persist workflows, automate TikTok or Google Flow, manage
accounts/products/assets/jobs, stream screens, perform OCR, or bypass CAPTCHA/OTP. Device discovery
is operator-triggered, and Wi-Fi pairing/setup is outside the application. The next milestone is the
workflow engine described as planned in the approved design.
