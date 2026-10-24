"""Phase 2 chunk 5 item 0: two wording fixes on the real window (question 3,
answered with Dwayne's approval of 2026-10-24).

Session 4g's finding (a): hiding Change Parameters by its title bar's x
said "Show it again from the View menu", but the View menu has no such
entry; its toolbar button brings it back. Real QTest clicks on the dock's
x and on the toolbar button; the status bar's message in full."""

from __future__ import annotations

from tests.ui.sketch.conftest import LEFT, full_status, settle
from tests.ui.sketch.test_sketch_chunk3_parameters import toolbar_button


def test_hiding_change_parameters_says_its_toolbar_button_shows_it_again(window, canvas, session, qtbot):
    button = toolbar_button(window, "solid", "parameters.change")
    qtbot.mouseClick(button, LEFT)
    settle(qtbot, canvas)
    assert window.dock_visible("parameters")
    close = window.docks["parameters"].titleBarWidget().close_button
    assert close is not None and close.isVisible()
    qtbot.mouseClick(close, LEFT)
    settle(qtbot, canvas)
    assert not window.dock_visible("parameters")
    assert full_status(window) == "Change Parameters hidden. Its toolbar button shows it again."
    qtbot.mouseClick(button, LEFT)  # and it does
    settle(qtbot, canvas)
    assert window.dock_visible("parameters")
