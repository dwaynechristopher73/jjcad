"""Phase 2.5 item E6b: a refusal with a fix shows the sentence, unchanged, and the fix beside it as an offer one click
runs (ROADMAP's E6 test). Fillet on two lines that do not meet: the status bar says why and offers "Fix: extend both
lines to their corner"; a click on it brings both lines to their corner as one undo step. QTest presses, clicks and
keys on the real window; what is seen is judged on a screen grab of the status bar."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QToolButton

from tests.ui.sketch.conftest import at, click, full_status, key, settle, start_sketch_on_xy, toolbar_run

FIX_LABEL = "Fix: extend both lines to their corner"


def bar_shot(window):
    """The status bar as the screen shows it, and its top-left in the window."""
    bar = window.statusBar()
    corner = bar.mapTo(window, QPoint(0, 0))
    return window.screen().grabWindow(window.winId(), corner.x(), corner.y(), bar.width(), bar.height()).toImage(), bar


def bright(colour) -> bool:
    """Text on the dark bar: light grey or white."""
    return min(colour.red(), colour.green(), colour.blue()) >= 150


def test_a_fillet_refused_for_lines_that_do_not_meet_offers_its_fix_and_a_click_runs_it_as_one_undo_step(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    for a, b in (((0.0, -20.0), (20.0, -20.0)), ((30.0, -15.0), (30.0, 10.0))):
        assert session.execute("sketch.line", {"points": [{"at": list(a)}, {"at": list(b)}]}).ok
    settle(qtbot, canvas, 3)
    toolbar_run(qtbot, window, "sketch.fillet")
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, 15, -20))  # the first line
    click(qtbot, canvas, at(canvas, session, 30, 0))  # the second: they do not meet, so the fillet is refused
    settle(qtbot, canvas, 3)
    assert full_status(window).startswith("The lines do not meet: the fillet would touch"), full_status(window)
    offer = window.statusBar().findChild(QToolButton, "status_offer")
    assert offer is not None
    shot, bar = bar_shot(window)
    left, right = offer.x(), offer.x() + offer.width()
    lit = sum(bright(shot.pixelColor(x, y)) for x in range(max(0, left), min(shot.width(), right)) for y in range(shot.height()))
    assert lit >= 40, f"no offer drawn beside the sentence ({lit} light pixels where the button stands, x {left} to {right})"
    text_right = max((x for x in range(0, max(0, left)) for y in range(shot.height()) if bright(shot.pixelColor(x, y))), default=-1)
    assert 0 < left - text_right <= 20, f"the offer does not stand right after the sentence (its text ends at x {text_right}, the button starts at {left})"
    assert offer.isVisible() and offer.text() == FIX_LABEL, (offer.isVisible(), offer.text())
    depth = session.undo.depth
    qtbot.mouseClick(offer, Qt.MouseButton.LeftButton)
    settle(qtbot, canvas, 3)
    lines = ed.sketch.entities
    assert lines["L1"].end == (30.0, -20.0) and lines["L2"].start == (30.0, -20.0), (lines["L1"].end, lines["L2"].start)
    assert session.undo.depth == depth + 1 and not offer.isVisible(), (session.undo.depth, depth, offer.isVisible())
    assert full_status(window).startswith("Extended "), full_status(window)
    key(qtbot, window, Qt.Key.Key_Escape)  # Fillet ends
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    lines = ed.sketch.entities
    assert lines["L1"].end == (20.0, -20.0) and lines["L2"].start == (30.0, -15.0), "one Ctrl+Z did not take both lines back"
