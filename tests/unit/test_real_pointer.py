"""The end-to-end test's hover (``tests/ui/real_pointer.py``) when its two placements of the pointer reach the canvas as
one: the fault of 2026-11-23 and 2026-11-24 (decision 373). No real pointer and no window here: the clock, the pointer
and the canvas are the test's own, and the canvas answers as Qt's Windows plugin does, which keeps the first move into
a window for its Enter alone and gives the widget no move for it."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from PySide6.QtCore import QPoint

from tests.ui import real_pointer


class Desk:
    """The pointer, the queue and the clock: a placement is delivered ``lag`` ms after the first one not yet delivered,
    the last placement of those waiting, as Windows keeps one move in the queue and makes it when it is asked for."""

    def __init__(self, lag: int) -> None:
        self.lag, self.now, self.at, self.due = lag, 0, QPoint(-1000, 200), None
        self.entered, self.moves = False, 0

    def set_pos(self, point: QPoint) -> None:
        self.at = point
        if self.due is None:
            self.due = self.now + self.lag

    def wait(self, ms: int) -> None:
        for _ in range(ms):
            self.now += 1
            if self.due is not None and self.now >= self.due:
                self.due = None
                if self.entered:
                    self.moves += 1
                self.entered = True

    def wait_until(self, condition, timeout: int) -> None:
        for _ in range(timeout):
            if condition():
                return
            self.wait(1)
        raise self.TimeoutError

    class TimeoutError(Exception):  # noqa: A001 - pytest-qt's own name on its bot
        pass


@pytest.mark.parametrize("lag", [1, 30, 80, 300], ids=lambda ms: f"{ms} ms")
def test_the_hover_is_seen_however_late_the_first_placement_is_delivered(monkeypatch, lag):
    desk = Desk(lag)
    canvas = SimpleNamespace(mapToGlobal=lambda point: point + QPoint(100, 100), underMouse=lambda: desk.entered, hovered=None, window=lambda: None)
    monkeypatch.setattr(real_pointer, "QCursor", SimpleNamespace(setPos=desk.set_pos, pos=lambda: desk.at))
    monkeypatch.setattr(real_pointer, "QTest", SimpleNamespace(qWait=desk.wait), raising=False)
    monkeypatch.setattr(real_pointer, "why_not_seen", lambda _canvas, target, moved, what="": f"moved {moved}, {what or 'not entered'}")
    qtbot = SimpleNamespace(waitUntil=desk.wait_until, TimeoutError=Desk.TimeoutError)
    put = real_pointer.hover_with_real_cursor(canvas, QPoint(5, 6), qtbot, until=lambda: desk.moves > 0, what="the top face hovered")
    assert desk.moves >= 1 and put == desk.at == QPoint(106, 106)


def test_a_pointer_moved_by_hand_before_the_canvas_saw_it_is_still_named(monkeypatch):
    desk = Desk(100)
    canvas = SimpleNamespace(mapToGlobal=lambda point: point, underMouse=lambda: False, hovered=None, window=lambda: None)
    monkeypatch.setattr(real_pointer, "QCursor", SimpleNamespace(setPos=desk.set_pos, pos=lambda: QPoint(900, 900)))
    monkeypatch.setattr(real_pointer, "QTest", SimpleNamespace(qWait=desk.wait), raising=False)
    monkeypatch.setattr(real_pointer, "why_not_seen", lambda _canvas, target, moved, what="": f"target {target.x()}, moved to {moved.x()}")
    qtbot = SimpleNamespace(waitUntil=desk.wait_until, TimeoutError=Desk.TimeoutError)
    with pytest.raises(AssertionError, match="target 5, moved to 900"):
        real_pointer.hover_with_real_cursor(canvas, QPoint(5, 6), qtbot)
