"""Phase 2 chunk 5 item 0: two wording fixes on the real window (question 3,
answered with Dwayne's approval of 2026-10-24).

Session 4g's finding (a): hiding Change Parameters by its title bar's x
said "Show it again from the View menu", but the View menu has no such
entry; its toolbar button brings it back. Real QTest clicks on the dock's
x and on the toolbar button; the status bar's message in full.

The Command panel's header read "No active command" while a sketch tool
ran (session 4g fix 7, research only): a tool with no dialog is running,
so it reads "No command dialog" then, and "No active command" once it
ends. Naming the running tool is Fusion's toolbar highlight, which JJ CAD
has. Real keys: L starts Line, Esc ends it."""

from __future__ import annotations

from PySide6.QtCore import Qt

from tests.ui.sketch.conftest import LEFT, full_status, key, settle, start_sketch_on_xy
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


def test_the_command_panel_header_says_no_command_dialog_while_a_sketch_tool_runs(window, canvas, session, qtbot):
    header = window.region("command_dialogs").header_label
    assert header.text() == "No active command"
    ed = start_sketch_on_xy(qtbot, canvas, session)
    assert header.text() == "No active command"  # in the sketch, no tool yet
    key(qtbot, window, Qt.Key.Key_L)
    settle(qtbot, canvas)
    assert ed.tool_id == "line" and header.isVisible()
    assert header.text() == "No command dialog"
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert ed.tool is None and header.text() == "No active command"
