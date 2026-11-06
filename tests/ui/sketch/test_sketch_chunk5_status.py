"""Phase 2 chunk 5, Dwayne's finding F5 and decision 57 (session 7c, item 1): a sketch message stays readable.

F5: after Move/Copy Rotate's OK the message naming what turned and the constraints it removed (about 37 words, some
9 s to read) was gone between 3 and 5 s (session 7b's item A by real input): ``_status`` in
``jjcad/plugins/sketch/controller.py`` showed every sketch message for a fixed 4000 ms. Decision 57: a sketch message
stays until the next message replaces it or the next command starts (a tool or command started from the toolbar, a key,
the S search, the strip or the canvas); no timer clears it; the cut-off rest stays in the bar's tooltip (KB B15).
Chunk 6b item N5 (P38, Confirm row U88): that is what a tool did; its own prompt and refusal go when it ends.

Keys go to the widget that holds the keyboard (``focused_key``, ``type_text``), as a user's key would; the verdicts
are screen grabs of the status bar's message area (light pixels of text on the dark bar).
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel

from jjcad.core.sketch.solve import SolveReport
from tests.ui.sketch.conftest import LEFT, NONE, RIGHT, at, click, editor, full_status, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, place_dimension, type_text, value_box
from tests.ui.sketch.test_sketch_chunk4_command_line import lit, strip, turn_on
from tests.ui.sketch.test_sketch_chunk2_constraints import constraint_button
from tests.ui.sketch.test_sketch_chunk4_text import start_text
from tests.ui.sketch.test_sketch_chunk5_move import RECT, choose_move_type, held_line, side_mids
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button
from tests.unit.sketch.conftest import rectangle

CTRL = Qt.KeyboardModifier.ControlModifier
EMPTY = (-60.0, 40.0)  # a click on nothing: the canvas takes the keyboard
READ_WAIT_MS = 8000  # twice the old 4 s timer: F5's message was gone by 5 s


def message_area(window):
    """What is on screen over the status bar's message area: its left half, or less where the permanent labels start
    sooner (the runner's narrower window)."""
    bar = window.statusBar()
    top_left = bar.mapTo(window, QPoint(0, 0))
    width = max(1, min(bar.width() // 2, bar.message_room()))
    return window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), width, bar.height()).toImage()


def text_shown(window, qtbot, empty: int, shown: bool, timeout_ms: int = 1000) -> bool:
    """Whether the message area shows text (``shown``) or none, polled: a grab straight after a key can come before the
    frame reaches the screen (KB B8)."""
    def check() -> bool:
        count = lit(message_area(window))
        return count > empty + 40 if shown else count <= empty + 10

    try:
        qtbot.waitUntil(check, timeout=timeout_ms)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: not so within the time
        return False
    return True


def test_rotates_message_is_still_on_screen_8_s_after_ok_and_goes_when_l_starts_the_line_tool(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, *RECT)  # L1 to L4 held by Horizontal and Vertical constraints
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))  # the canvas holds the keyboard
    empty = lit(message_area(window))
    focused_key(qtbot, Qt.Key.Key_M)  # Move/Copy by its key
    assert ed.tool_id == "move"
    dialog = window.region("command_dialogs").active_widget
    assert dialog is not None and dialog.objectName() == "move_dialog"
    for m in side_mids(*RECT):
        click(qtbot, canvas, at(canvas, session, *m))
    assert sorted(ed.tool.objects) == ["L1", "L2", "L3", "L4"]
    choose_move_type(qtbot, dialog, "Rotate")
    assert ed.tool.move_type == "rotate"
    qtbot.mouseClick(dialog.fields["angle"], LEFT)  # the Angle field takes the keyboard
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "30")
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and window.region("command_dialogs").active_widget is None
    message = full_status(window)
    assert message.startswith("Rotated 4 objects 30 degrees") and "removed the Horizontal constraints" in message, message
    assert text_shown(window, qtbot, empty, True), "no message drawn in the status bar after OK"
    QTest.qWait(READ_WAIT_MS)
    assert text_shown(window, qtbot, empty, True), f"Rotate's message is gone from the status bar {READ_WAIT_MS / 1000:.0f} s after OK"
    focused_key(qtbot, Qt.Key.Key_L)  # the next command: the Line tool by its key
    assert ed.tool_id == "line"
    assert text_shown(window, qtbot, empty, False), "Rotate's message stayed after L started the Line tool"


def fillet_a_corner(window, canvas, session, qtbot, first, second, radius: str) -> str:
    """The Modify panel's Fillet, two clicks and a typed radius with Enter: the corner rounded, the tool still running."""
    qtbot.mouseClick(modify_button(window, "sketch.fillet"), LEFT)
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, *first))
    click(qtbot, canvas, at(canvas, session, *second))
    type_text(qtbot, radius)
    focused_key(qtbot, Qt.Key.Key_Return)  # in the Radius box: the fillet is made and the tool stays (U35)
    message = full_status(window)
    assert message.startswith("Filleted") and editor(session).tool_id == "fillet", message
    return message


def test_the_message_stays_when_enter_ends_the_tool_from_the_canvas_and_from_the_command_line(window, canvas, session, qtbot):
    """Decision 77(c) (Dwayne, 2026-10-27; decision 55's explore pass, finding 2): ending a tool with Enter is not the
    next command starting, so a message shown until the next command stays (decision 57). A fillet made, then Enter
    with nothing pending ends Fillet: "Filleted ..." stays on the status bar, from the canvas (where Enter is the
    hidden Accept command; run through ``Session.invoke``, it cleared the message as a new command does) and from the
    command line strip (which ends the tool directly and kept the message before the fix too)."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, -30, -12.5, 60, 30)  # L1 bottom, L2 right, L3 top, L4 left
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    empty = lit(message_area(window))
    message = fillet_a_corner(window, canvas, session, qtbot, (15, -12.5), (30, 2.5), "5")
    assert text_shown(window, qtbot, empty, True), "no message drawn after the fillet"
    focused_key(qtbot, Qt.Key.Key_Return)  # Enter on the canvas with nothing pending: Fillet ends
    assert ed.tool is None
    assert full_status(window) == message, f"Enter on the canvas ended Fillet and the status bar reads {full_status(window)!r}"
    assert text_shown(window, qtbot, empty, True), "the message went from the screen when Enter on the canvas ended Fillet"
    turn_on(window, qtbot)  # the command line strip
    settle(qtbot, canvas)
    message = fillet_a_corner(window, canvas, session, qtbot, (-15, -12.5), (-30, 2.5), "4")
    bar = strip(window)
    qtbot.mouseClick(bar.field, LEFT)  # the strip takes the keyboard
    assert QApplication.focusWidget() is bar.field
    focused_key(qtbot, Qt.Key.Key_Return)  # an empty line: Enter inside the running tool, Fillet ends
    assert ed.tool is None
    assert full_status(window) == message, f"Enter in the strip ended Fillet and the status bar reads {full_status(window)!r}"
    assert text_shown(window, qtbot, empty, True), "the message went from the screen when Enter in the strip ended Fillet"


def test_a_tools_prompt_goes_when_the_tool_ends_with_nothing_on_the_status_bar_after_it(window, canvas, session, qtbot):
    """P38 (decision 184; decision 150's family (a); Confirm row U88): the Dimension tool's prompt stayed beside the
    Command panel's "No active command" after the tool ended."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, *RECT)
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    empty = lit(message_area(window))
    focused_key(qtbot, Qt.Key.Key_D)
    assert ed.tool_id == "dimension" and full_status(window) == "Pick a line, point, circle or arc to dimension"
    assert text_shown(window, qtbot, empty, True), "the prompt is not drawn while the tool runs"
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert ed.tool is None
    assert text_shown(window, qtbot, empty, False), f"the tool's prompt stayed on the status bar: {full_status(window)!r}"


def test_a_tools_refusal_goes_when_the_tool_ends(window, canvas, session, qtbot):
    """P38: Move/Copy's refusal through the editor, then Cancel: nothing was done, and the refusal goes with the command."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    empty = lit(message_area(window))
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert full_status(window) == "This line cannot move that way: its constraints hold it where it is"
    assert text_shown(window, qtbot, empty, True), "the refusal is not drawn"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed on the status bar: {full_status(window)!r}"


def test_a_value_boxs_refusal_goes_when_the_box_takes_a_value(window, canvas, session, qtbot):
    """Decision 150's p2c3.step_10_three_eighths: "A distance must be greater than zero" stayed after the accepted value."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, *RECT)
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    empty = lit(message_area(window))
    place_dimension(qtbot, window, canvas, session, side_mids(*RECT)[0], (-32.5, -25.0))
    open_box(window)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "-5")
    focused_key(qtbot, Qt.Key.Key_Return)
    assert full_status(window) == "A distance must be greater than zero", full_status(window)
    assert text_shown(window, qtbot, empty, True), "the refusal is not drawn"
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "12")
    focused_key(qtbot, Qt.Key.Key_Return)
    assert not value_box(window).is_open
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed on the status bar: {full_status(window)!r}"


def rectangle_sketch(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, -30, -12.5, 60, 30)  # L1 bottom, L2 right, L3 top, L4 left
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    return ed, lit(message_area(window))


def test_what_a_tool_did_stays_after_a_refusal_of_its_own_when_it_ends(window, canvas, session, qtbot):
    """N5's review, major 5: the bar drops the tool's words only while they are its last message: a parallel pair refused,
    the fillet made, Esc: "Filleted ..." stays."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    qtbot.mouseClick(modify_button(window, "sketch.fillet"), LEFT)
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, 15.0, -12.5))
    click(qtbot, canvas, at(canvas, session, 15.0, 17.5))  # the top side, parallel: refused, the first pick kept
    refusal = full_status(window)
    assert refusal and ed.tool_words == refusal, refusal
    click(qtbot, canvas, at(canvas, session, 30.0, 2.5))
    type_text(qtbot, "5")
    focused_key(qtbot, Qt.Key.Key_Return)
    message = full_status(window)
    assert message.startswith("Filleted"), message
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert ed.tool is None and full_status(window) == message, full_status(window)
    assert text_shown(window, qtbot, empty, True), "what Fillet did went with its refusal"


def test_a_refusal_said_on_enter_stays_to_be_read(window, canvas, session, qtbot):
    """N5's review, major 2: Enter with nothing to mirror refused and the words were wiped before they were drawn. Since
    decision 205 the tool and its dialog stay with them, as OK's do."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    qtbot.mouseClick(modify_button(window, "sketch.mirror"), LEFT)
    QApplication.instance().processEvents()
    assert ed.tool_id == "mirror"
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert ed.tool_id == "mirror" and full_status(window) == "Select the objects to mirror", full_status(window)
    assert text_shown(window, qtbot, empty, True), "the refusal is not drawn"


def test_a_refused_commit_goes_when_the_tool_goes_on_and_then_ends(window, canvas, session, qtbot, monkeypatch):
    """N5's review, major 3: the create tools repeat, so a commit's refusal is said while the tool runs and goes with it."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    monkeypatch.setattr(ed, "commit", lambda _label, **_kw: SolveReport("failed", 0, message="The solution would collapse this line"))
    qtbot.mouseClick(modify_button(window, "sketch.point"), LEFT)  # Point: one click, one commit
    QApplication.instance().processEvents()
    assert ed.tool_id == "point"
    click(qtbot, canvas, at(canvas, session, -60.0, -15.0))
    assert ed.tool_id == "point" and full_status(window) == "The solution would collapse this line", full_status(window)
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed on the status bar: {full_status(window)!r}"


def test_the_text_tools_refusal_goes_when_its_dialog_is_cancelled(window, canvas, session, qtbot):
    """N5's review, major 4: ``place_text``'s refusal reached the bar unmarked, so it stayed after Text ended."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog = start_text(window, canvas, session, qtbot)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert full_status(window) == "Type the text first", full_status(window)
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)
    assert ed.tool is None
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed on the status bar: {full_status(window)!r}"


def test_a_commit_that_keeps_the_selection_keeps_its_label(window, canvas, session, qtbot):
    """N5's review, the blocker: the viewer re-reading the 3D selection on every history event blanked the sketch's own
    label: X (Normal/Construction) on a selected line, then Ctrl+Z."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    label = window.findChild(QLabel, "status:selection")

    def drawn() -> int:
        top_left = label.mapTo(window, QPoint(0, 0))
        return lit(window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), label.width(), label.height()).toImage())

    click(qtbot, canvas, at(canvas, session, 15.0, -12.5))
    assert ed.selection == ["L1"]
    qtbot.waitUntil(lambda: drawn() > 20, timeout=1000)
    focused_key(qtbot, Qt.Key.Key_X)
    assert ed.sketch.entities["L1"].linetype == "construction" and ed.selection == ["L1"]
    settle(qtbot, canvas)
    assert drawn() > 20, "X blanked the selection label"
    focused_key(qtbot, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas)
    assert ed.sketch.entities["L1"].linetype == "normal" and ed.selection == ["L1"] and drawn() > 20, "Ctrl+Z blanked the selection label"


def test_a_note_on_a_constraint_added_stays_when_the_tool_ends(window, canvas, session, qtbot):
    """The whole-script run's p2c2 views: a Fix repeating what holds already is added, and its note is what the tool did,
    so it stays through the tool's end (decision 57), where a refused constraint's words go."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line((-40.0, -10.0), (-10.0, -10.0))
    ed.sketch.add_constraint("fix", ["L1"])
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    empty = lit(message_area(window))
    qtbot.mouseClick(constraint_button(window, "fix"), LEFT)
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, -10.0, -10.0))
    message = full_status(window)
    assert message.endswith("already satisfied by the other constraints."), message
    focused_key(qtbot, Qt.Key.Key_Escape)
    assert ed.tool is None and full_status(window) == message, full_status(window)
    assert text_shown(window, qtbot, empty, True), "the note went with the tool"


ENDINGS = {"esc": "Esc on the canvas", "ok": "the marking menu's OK", "cancel": "the marking menu's Cancel"}


@pytest.mark.parametrize("ending", list(ENDINGS))
def test_the_message_stays_when_esc_or_the_marking_menus_ok_or_cancel_ends_the_tool(ending, window, canvas, session, qtbot):
    """Decision 85 (Dwayne, 2026-10-28; session 8d's open point (ssssss)): Esc and the marking menu's OK and Cancel end
    a tool from inside it, as Enter does (decision 77(c)), so a message shown until the next command stays (decision
    57). Each ran through ``Session.invoke``, which tells the window a command starts (``command_starting``) and so
    cleared "Filleted ..."; ``select.clear``, ``sketch.ok_tool`` and ``sketch.cancel_tool`` now register with
    ``within_command=True`` (API 1.10). A fillet made, then the ending with nothing pending ends Fillet."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, -30, -12.5, 60, 30)  # L1 bottom, L2 right, L3 top, L4 left
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    empty = lit(message_area(window))
    message = fillet_a_corner(window, canvas, session, qtbot, (15, -12.5), (30, 2.5), "5")
    assert text_shown(window, qtbot, empty, True), "no message drawn after the fillet"
    if ending == "esc":
        focused_key(qtbot, Qt.Key.Key_Escape)  # the canvas holds the keyboard: Esc is the window's Clear selection
    else:
        place = at(canvas, session, *EMPTY)
        move_to(canvas, place)
        qtbot.mouseClick(canvas, RIGHT, NONE, place)  # opens the marking menu, OK and Cancel beside its centre
        menu = window.marking_menu
        direction, label = ("e", "OK") if ending == "ok" else ("w", "Cancel")
        assert menu is not None and menu.isVisible() and menu.items[direction].label == label
        qtbot.mouseClick(menu, LEFT, NONE, menu.item_rect(direction).center())
    settle(qtbot, canvas)
    assert ed.tool is None, f"{ENDINGS[ending]} did not end Fillet"
    assert full_status(window) == message, f"{ENDINGS[ending]} ended Fillet and the status bar reads {full_status(window)!r}"
    assert text_shown(window, qtbot, empty, True), f"the message went from the screen when {ENDINGS[ending]} ended Fillet"
