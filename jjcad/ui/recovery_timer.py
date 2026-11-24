"""The window's recovery timer (Phase 2.5 item E13): while the open design has unsaved changes, its recovery copy is
written every few minutes (the preference ``recovery_minutes``; ``jjcad.core.recovery`` holds what a copy is and whose).

It runs only while there is something unsaved, writes nothing while the design is unchanged since the last copy, and
waits while a dialog of a command that works on the design, or a box, is open, or a mouse button is held: "an autosave
will not commence when there is an Extrude command dialog box open." (Autodesk support, "How to find recovery files in
Fusion"); a dialog that holds nothing of the design (the recovery list itself, the shortcut list, the Preferences) may
stay open for hours and is not waited for. What it waited for over, the copy is written at its next look, a second
later at most. The preference is read at each look, so a new
interval counts from the last copy at once.

``install`` also offers the copies an earlier JJ CAD left (Confirm row U122), in the Command panel, so nothing at
launch waits for an answer: at every launch while there is one, as Fusion shows its Recover Documents dialog "on
startup when recovered design data is available" (Autodesk's API, ``isShowRecoverDocumentsOnStartup``, read
2026-11-24).
"""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from jjcad.core import recovery

if TYPE_CHECKING:
    from jjcad.core.session import Session
    from jjcad.ui.main_window import MainWindow

log = logging.getLogger(__name__)

LOOK_MS = 1000  # how often it looks, while something is unsaved
MINUTE_S = 60.0  # the preference's unit; the tests and the hands-on check shorten it
RETRY_S = 30.0  # a copy that could not be written is tried again after this, not after the whole interval
PROBLEM_MS = 8000  # how long "could not be written" stays in the status bar
OFFER_COMMAND = "file.recover"


class RecoveryTimer(QObject):
    """One window's timer; ``look`` is what it does each time."""

    def __init__(self, window: MainWindow, session: Session) -> None:
        super().__init__(window)
        self.window = window
        self.session = session
        self.minute_s = MINUTE_S
        self._since = time.monotonic()  # when the last copy was written, or the design first had something unsaved
        self._problem = ""
        self.timer = QTimer(self)
        self.timer.setInterval(LOOK_MS)
        self.timer.timeout.connect(self.look)
        session.subscribe(self._on_event)
        self._follow()

    @property
    def interval_s(self) -> float:
        return float(self.session.preferences.get("recovery_minutes")) * self.minute_s

    def close(self, keep: bool) -> None:
        """The window closes: no more copies; the design's own goes unless ``keep`` (nobody was asked about it)."""
        self.timer.stop()
        self.session.unsubscribe(self._on_event)
        self.session.recovery.close(keep=keep)

    def _on_event(self, event: str) -> None:
        if event in ("dirty", "document"):
            self._follow(event == "document")

    def _follow(self, another: bool = False) -> None:
        if not self.session.dirty:
            self.timer.stop()
        elif another or not self.timer.isActive():
            self._since = time.monotonic()
            self.timer.start()

    def waits(self) -> bool:
        """Whether something is under way that a copy waits for."""
        return (
            self.window.design_dialog_open()
            or QApplication.activeModalWidget() is not None
            or QGuiApplication.mouseButtons() != Qt.MouseButton.NoButton
            or self.session.active_transaction is not None
        )

    def look(self) -> None:
        if not self.session.dirty:  # cleared with nobody told
            self.timer.stop()
            return
        if time.monotonic() - self._since < self.interval_s or self.waits():
            return
        self.session.recovery.write()
        problem, self._problem = self._problem, self.session.recovery.problem
        self._since = time.monotonic() - (max(0.0, self.interval_s - RETRY_S) if self._problem else 0.0)
        if self._problem and self._problem != problem:
            self.window.statusBar().showMessage(self._problem, PROBLEM_MS)


def install(window: MainWindow) -> RecoveryTimer:
    """The launch's part: the timer, what ended processes left taken away, and the copies they left offered."""
    session = window.session
    timer = RecoveryTimer(window, session)
    window.recovery_timer = timer
    try:
        recovery.sweep()
        left = bool(recovery.copies())
    except OSError:
        log.exception("The recovery copies could not be looked at")
        left = False
    if left:
        QTimer.singleShot(0, lambda: offer(window))
    return timer


def offer(window: MainWindow) -> None:
    """Show the list, once the window stands; never over a dialog the launch has already opened."""
    if shiboken6.isValid(window) and window.session.registry.has_command(OFFER_COMMAND) and not window.command_dialog_open():
        window.session.invoke(OFFER_COMMAND)
