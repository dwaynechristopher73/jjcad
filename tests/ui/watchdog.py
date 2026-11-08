"""The modal-dialog watchdog for the UI tests (Phase 2 chunk 4 item 6).

A modal box with nobody to click it blocks its test for ever: run 117 on
``48f8920`` hung 33 minutes on the over-constraint dialog until it was
cancelled. ``ModalWatchdog`` polls ``QApplication.activeModalWidget()``;
a modal widget still open ``timeout`` seconds after it was first seen is
recorded (its title and text) and closed, so the nested event loop returns
and the test goes on to fail with the dialog named (the autouse fixture in
``tests/ui/conftest.py`` turns a recorded box into a test failure).
"""

from __future__ import annotations

import os
import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QWidget

TIMEOUT_S = float(os.environ.get("JJCAD_MODAL_TIMEOUT", "10"))  # the watchdog's own test runs a child pytest at 1 s
POLL_MS = 250


def describe(widget: QWidget) -> str:
    title = widget.windowTitle() or type(widget).__name__
    if isinstance(widget, QMessageBox):
        return f"{title}: {widget.text()}"
    return title


class ModalWatchdog:
    def __init__(self, timeout: float = TIMEOUT_S, poll_ms: int = POLL_MS) -> None:
        self.timeout = timeout
        self.closed: list[str] = []
        self._first_seen: dict[int, float] = {}
        self._timer = QTimer()
        self._timer.setInterval(poll_ms)
        self._timer.timeout.connect(self.check)

    def start(self) -> None:
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def check(self) -> None:
        widget = QApplication.activeModalWidget()
        if widget is None or widget.objectName().startswith("dialog:"):
            # a region dialog (the Parameters dialog, F10) is shown, never run in a loop of its own: a test goes on past it
            self._first_seen.clear()
            return
        now = time.monotonic()
        first = self._first_seen.setdefault(id(widget), now)
        if now - first < self.timeout:
            return
        self.closed.append(describe(widget))
        self._first_seen.pop(id(widget), None)
        self.close(widget)

    @staticmethod
    def close(widget: QWidget) -> None:
        if isinstance(widget, QDialog):
            widget.reject()
        else:
            widget.close()
