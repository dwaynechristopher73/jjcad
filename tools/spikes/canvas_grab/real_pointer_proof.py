"""The real-pointer helper names what took the pointer (session 4d, the
real-cursor fault: ``test_window_survives_navigation_dock_and_resize_interactions``
twice timed out silently while waiting for the canvas to see the real
pointer). A small window over the canvas centre takes the real pointer in
three ways, each with the real OS pointer and window system: it keeps
moving the pointer off itself, it takes the foreground, or it only lies
there. The wait fails with the plain sentence for each, never a bare
timeout.

An on-demand proof, not part of the suite (Dwayne, 2026-10-22, session 4e):
as ``tests/ui/test_real_pointer.py`` it broke the approved rule that no new
test moves the real pointer, and caused red run 192. Run it whenever
``tests/ui/real_pointer.py`` changes, with nobody at the mouse, from the repo
root inside ``.venv``:

    .venv\\Scripts\\python.exe -m pytest -p tests.conftest -p tests.ui.conftest tools/spikes/canvas_grab/real_pointer_proof.py
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QWidget

from tests.ui.conftest import activate
from tests.ui.real_pointer import hover_with_real_cursor, top_window_at


class Cover(QWidget):
    """A small top-level window: ``pointer`` keeps moving the real pointer
    to ``away`` (another point on the window) whenever it lies on the window
    elsewhere (every 10 ms, as someone at the PC would), ``foreground`` is
    made the active window, ``over`` is shown without taking the focus."""

    def __init__(self, mode: str, away: QPoint) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
        if mode != "foreground":
            flags |= Qt.WindowType.WindowDoesNotAcceptFocus
        super().__init__(None, flags)
        self.mode, self.away = mode, away
        self.setWindowTitle("Covering window")
        self.setStyleSheet("background: #803030;")
        if mode != "foreground":
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._push_away)
        if mode == "pointer":
            self.timer.start(10)

    def _push_away(self) -> None:
        pos = QCursor.pos()
        if self.frameGeometry().contains(pos) and pos != self.away:
            QCursor.setPos(self.away)


@pytest.mark.parametrize(
    ("mode", "sentence"),
    [
        ("pointer", "The pointer was moved outside the test: the test put it on the canvas at"),
        ("foreground", "Another window took the foreground during the wait: 'Covering window'"),
        ("over", "Another window lies over the canvas at"),
    ],
)
def test_a_wait_for_the_real_pointer_says_what_took_it(window, canvas, qtbot, mode, sentence):
    centre = QPoint(canvas.width() // 2, (canvas.height() - canvas.reserved_bottom) // 2)
    target = canvas.mapToGlobal(centre)
    QCursor.setPos(window.mapToGlobal(QPoint(window.width() // 2, 2)))  # parked on the window's top edge, off the canvas
    qtbot.waitUntil(lambda: not canvas.underMouse(), timeout=3000)
    away = target + QPoint(25, 25)  # where the cover pushes the pointer: on the cover too, so the canvas never sees it
    cover = Cover(mode, away)
    qtbot.addWidget(cover)
    cover.setGeometry(QRect(target - QPoint(40, 40), target + QPoint(40, 40)))
    cover.show()
    qtbot.waitExposed(cover)
    # run 192: the window system may put the cover on top a little after it is exposed; until it lies
    # under the hover's points, a real pointer there reaches the canvas and the hover is seen
    qtbot.waitUntil(lambda: all(top_window_at(window, p) == int(cover.winId()) for p in (target, target + QPoint(1, 0), away)), timeout=3000)
    if mode == "foreground":
        activate(cover, qtbot)
    with pytest.raises(AssertionError) as failure:
        hover_with_real_cursor(canvas, centre, qtbot, timeout=600)
    assert str(failure.value).startswith(sentence), str(failure.value)
    cover.close()
    activate(window, qtbot)
