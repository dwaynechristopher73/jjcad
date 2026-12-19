"""The window's side of ``core.collecting``: a timer that collects on the window's thread (Phase 2.5 item E28).

``install`` is called by every ``MainWindow`` as it is made: from then on this process collects Python's cycles on the
window's thread alone, a few times a second while its event loop runs. Nothing is collected while the window's thread
is at work, and no other thread ever destroys a Qt object a cycle held.
"""

from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QObject, QTimer

from jjcad.core import collecting

LOOK_MS = 200
NAME = "window_collector"


class WindowCollector(QObject):
    """One application's timer, its child: ``look`` is what it does each time."""

    def __init__(self, app: QCoreApplication) -> None:
        super().__init__(app)
        self.setObjectName(NAME)
        self.keeper = collecting.keep()
        self.timer = QTimer(self)
        self.timer.setInterval(LOOK_MS)
        self.timer.timeout.connect(self.look)
        self.timer.start()

    def look(self) -> None:
        self.keeper.look()


def install() -> WindowCollector:
    """The application's collector, made the first time it is asked for."""
    app = QCoreApplication.instance()
    if app is None:
        raise RuntimeError("The window's collector needs the application")
    return app.findChild(WindowCollector, NAME) or WindowCollector(app)
