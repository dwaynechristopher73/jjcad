"""Phase 2.5 item E14: a sketch too large to count at each change says so in the status bar in one sentence and offers
the count beside it; a click counts its degrees of freedom in a worker (the ``sketch.count`` job) while the window
stays live, and the status bar shows the count. The bound is set low so two joined lines stand for a large sketch.
QTest clicks on the real window; what is seen is judged on a screen grab of the status bar."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QToolButton

from jjcad.core.sketch import solve as solve_module
from tests.ui.sketch.conftest import full_status, settle, start_sketch_on_xy
from tests.ui.sketch.test_refusal_offer import bar_shot, bright

SENTENCE = "Degrees of freedom not counted: a piece of 2 curves is too large to count at each change"


def test_a_sketch_too_large_to_count_says_so_and_a_click_on_the_offer_counts_it_in_a_worker(window, canvas, session, qtbot, monkeypatch):
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    ed = start_sketch_on_xy(qtbot, canvas, session)
    assert session.execute("sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 0.0]}]}).ok
    assert session.execute("sketch.line", {"points": [{"at": [20.0, 0.0], "joins": "L1.end"}, {"at": [20.0, 15.0]}]}).ok
    settle(qtbot, canvas, 3)
    assert ed.report.uncounted == 2 and full_status(window) == SENTENCE, full_status(window)
    offer = window.statusBar().findChild(QToolButton, "status_offer")
    assert offer is not None and offer.isVisible() and offer.text() == "Count them", (offer, offer and offer.text())
    shot, _bar = bar_shot(window)
    left, right = offer.x(), offer.x() + offer.width()
    lit = sum(bright(shot.pixelColor(x, y)) for x in range(max(0, left), min(shot.width(), right)) for y in range(shot.height()))
    assert lit >= 40, f"no offer drawn beside the sentence ({lit} light pixels where the button stands, x {left} to {right})"
    qtbot.mouseClick(offer, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: full_status(window) == "Sketch1: 6 degrees of freedom", timeout=30000)
    assert ed.report.dof == 6 and not ed.report.uncounted and not offer.isVisible()
    # the bound back before the replay-parity check: a count is a read, with no line in the record of commands, and
    # with the real bound the replay counts two joined lines at each change, the state the count gave the window
    monkeypatch.undo()
