from collections.abc import Callable
from typing import Protocol

from PySide6.QtCore import QObject, Signal, Slot

from toksobot.devices.quick_workflow import QuickWorkflowError


class QuickWorkflowService(Protocol):
    def run(
        self,
        serial: str,
        template_id: str,
        progress: Callable[[str], None],
    ) -> str: ...


class QuickWorkflowWorker(QObject):
    progress = Signal(str)
    succeeded = Signal(str)
    failed = Signal(str)
    completed = Signal()

    def __init__(self, service: QuickWorkflowService) -> None:
        super().__init__()
        self._service = service

    @Slot(str, str)
    def run_once(self, serial: str, template_id: str) -> None:
        try:
            result = self._service.run(serial, template_id, self.progress.emit)
        except QuickWorkflowError as error:
            self.failed.emit(str(error))
        except Exception:
            self.failed.emit("Android command failed")
        else:
            self.succeeded.emit(result)
        finally:
            self.completed.emit()
