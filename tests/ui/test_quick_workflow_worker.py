from toksobot.devices.quick_workflow import QuickWorkflowError
from toksobot.ui.quick_workflow_worker import QuickWorkflowWorker


class SuccessfulExecutor:
    def run(self, serial: str, template_id: str, progress: object) -> str:
        assert serial == "SAFE-1"
        assert template_id == "tiktok.gallery"
        progress("Opening TikTok")  # type: ignore[operator]
        return "TikTok gallery is open"


class FailingExecutor:
    def run(self, serial: str, template_id: str, progress: object) -> str:
        del serial, template_id, progress
        raise QuickWorkflowError("Button not found: Upload")


def test_worker_forwards_progress_and_success() -> None:
    worker = QuickWorkflowWorker(SuccessfulExecutor())
    progress: list[str] = []
    succeeded: list[str] = []
    worker.progress.connect(progress.append)
    worker.succeeded.connect(succeeded.append)

    worker.run_once("SAFE-1", "tiktok.gallery")

    assert progress == ["Opening TikTok"]
    assert succeeded == ["TikTok gallery is open"]


def test_worker_exposes_safe_workflow_error() -> None:
    worker = QuickWorkflowWorker(FailingExecutor())
    failed: list[str] = []
    worker.failed.connect(failed.append)

    worker.run_once("SAFE-1", "tiktok.gallery")

    assert failed == ["Button not found: Upload"]
