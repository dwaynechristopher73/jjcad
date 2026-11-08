"""Chunk 6b item N11 (decisions 60, 92, 93; Confirm row U77): how long a refusal stands, and a lone pattern copy's drag.

Decision 60: decision 57's rule reaches the dimension value box and Change Parameters: their refusals are not on a timer.
Decision 92: a refusal on the status bar goes once the field that caused it holds a valid value, as the dialog's own message
line does (decision 65), and the S search keeps a kept message until a command is chosen from it. Decision 93: a drag on a
lone pattern copy leaves it where it is, with a plain message pointing to the seed. Real keys and clicks through QTest; what
is on screen judged on the status bar's, the dialog's and the canvas's pixels, ``full_status`` reading only the words.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.plugins.sketch.controller import controller
from jjcad.plugins.sketch.parameters_panel import EXPR
from tests.ui.sketch.conftest import (
    CTRL,
    LEFT,
    NONE,
    at,
    click,
    drag,
    full_status,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter
from tests.ui.sketch.test_sketch_chunk3_parameters import line_sketch, panel, replace_cell, toolbar_button
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, open_box, place_dimension, type_text, value_box
from tests.ui.sketch.test_sketch_chunk4_command_line import changed, grab, lit
from tests.ui.sketch.test_sketch_chunk5_move import RECT, dialogs, drawn_at, held_line, press_drag, side_mids, type_field
from tests.ui.sketch.test_sketch_chunk5_offset import offset_dialog, start_offset
from tests.ui.sketch.test_sketch_chunk5_pattern import retype
from tests.ui.sketch.test_sketch_chunk5_status import EMPTY, READ_WAIT_MS, fillet_a_corner, message_area, rectangle_sketch, text_shown
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button
from tests.ui.test_command_search import open_search
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_pattern import rect

NOT_READ = "nothing is not a parameter or dimension name"
HELD = "This line cannot move that way: its constraints hold it where it is"


def line_drawn(window, dialog) -> int:
    """The light pixels of a dialog's footer: its OK and Cancel, and its message line when one is drawn."""
    return lit(grab(window, dialog.button_row))


def line_shown(window, qtbot, dialog, quiet: int, shown: bool) -> bool:
    """Whether the dialog's message line is drawn (``shown``) or not, against ``quiet``, the footer with no line, polled."""

    def check() -> bool:
        count = line_drawn(window, dialog)
        return count > quiet + 40 if shown else count <= quiet + 20

    try:
        qtbot.waitUntil(check, timeout=1000)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: not so within the time
        return False
    return True


def test_a_value_boxs_refusal_stays_past_the_old_timer_and_goes_once_the_box_holds_a_valid_value(window, canvas, session, qtbot):
    """Decisions 60 and 92: the box said its refusal for 6 s, and the bar kept it until Enter whatever was typed after it."""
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
    QTest.qWait(READ_WAIT_MS)
    assert text_shown(window, qtbot, empty, True), f"the box's refusal is gone from the status bar {READ_WAIT_MS / 1000:.0f} s on"
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "nothing")
    assert text_shown(window, qtbot, empty, True), "the refusal went while the box held what does not read"
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "12")
    assert value_box(window).is_open, "typing closed the box"
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed beside a valid value: {full_status(window)!r}"


def open_table(window, canvas, qtbot):
    qtbot.mouseClick(toolbar_button(window, "sketch", "parameters.change"), LEFT)
    settle(qtbot, canvas, 3)


def test_a_table_refusal_stays_past_the_old_timer_and_goes_with_the_next_edit_taken(window, canvas, session, qtbot):
    """Decisions 60 and 92: a refused cell goes back to what it held at once, so its refusal is not cleared by that, or nobody
    would read it; it stands until an edit is taken."""
    line_sketch(qtbot, window, canvas, session)
    click(qtbot, canvas, at(canvas, session, *EMPTY))  # before the dialog, which holds the window while it is open (F10)
    open_table(window, canvas, qtbot)
    empty = lit(message_area(window))
    replace_cell(qtbot, window, "model", "d1", EXPR, "nothing")
    assert full_status(window) == NOT_READ, full_status(window)
    QTest.qWait(READ_WAIT_MS)
    assert text_shown(window, qtbot, empty, True), f"the table's refusal is gone from the status bar {READ_WAIT_MS / 1000:.0f} s on"
    replace_cell(qtbot, window, "model", "d1", EXPR, "45")
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed after an edit was taken: {full_status(window)!r}"


def test_a_table_refusal_goes_when_the_panel_closes(window, canvas, session, qtbot):
    """With no timer a refusal the panel took with it would stand with no table beside it: it goes with the panel, as a tool's
    own words go with the tool (P38): the dialog closed by Esc (F10), the bar's words gone from the screen, and the
    table opened again with an empty line under it."""
    line_sketch(qtbot, window, canvas, session)
    click(qtbot, canvas, at(canvas, session, *EMPTY))  # before the dialog, which holds the window while it is open (F10)
    open_table(window, canvas, qtbot)
    empty, quiet = lit(message_area(window)), grab(window, panel(window).message)
    replace_cell(qtbot, window, "model", "d1", EXPR, "nothing")
    assert text_shown(window, qtbot, empty, True), "the refusal is not drawn"
    refused = message_area(window)
    qtbot.keyClick(panel(window).tree, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert not window.dialog_visible("parameters")
    qtbot.waitUntil(lambda: message_area(window) != refused, timeout=1000)
    open_table(window, canvas, qtbot)
    qtbot.waitUntil(lambda: grab(window, panel(window).message) == quiet, timeout=1000)


def test_closing_the_table_leaves_a_line_that_is_no_refusal(window, canvas, session, qtbot):
    """N11's review, round 2, a note: the panel's hide drops a refusal and nothing else: with Automatic Compute off the line
    still says what waits when the table comes back."""
    line_sketch(qtbot, window, canvas, session)
    open_table(window, canvas, qtbot)
    p = panel(window)
    qtbot.mouseClick(p.auto, LEFT, NONE, QPoint(8, p.auto.height() // 2))
    replace_cell(qtbot, window, "model", "d1", EXPR, "45")
    settle(qtbot, canvas)
    waits = grab(window, p.message)
    qtbot.keyClick(p.tree, Qt.Key.Key_Escape)  # Esc closes with the edit still waiting (OK would apply it)
    settle(qtbot, canvas)
    open_table(window, canvas, qtbot)
    qtbot.waitUntil(lambda: grab(window, p.message) == waits, timeout=1000)


def test_a_refused_dialog_value_leaves_the_status_bar_once_the_field_reads_and_not_before(window, canvas, session, qtbot):
    """Decision 92 and `p2c5.step_13_distance_restored`: the dialog's line went when the value read, the status bar kept
    the refusal beside a valid value and a live preview."""
    start_offset(window, canvas, session, qtbot)
    dialog = offset_dialog(window)
    click(qtbot, canvas, at(canvas, session, 0, -12.5))
    move_to(canvas, at(canvas, session, 0, -30))
    settle(qtbot, canvas, 3)
    type_text(qtbot, "3")
    settle(qtbot, canvas)
    empty, quiet = lit(message_area(window)), line_drawn(window, dialog)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "d")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    refusal = full_status(window)
    assert refusal.startswith("d is not") and text_shown(window, qtbot, empty, True) and line_shown(window, qtbot, dialog, quiet, True), refusal
    qtbot.mouseClick(dialog.distance, LEFT)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "d1")  # still does not read: the line says why, the bar keeps what OK refused
    settle(qtbot, canvas)
    assert full_status(window) == refusal and text_shown(window, qtbot, empty, True), full_status(window)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "3")
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed beside a valid value: {full_status(window)!r}"
    assert line_shown(window, qtbot, dialog, quiet, False), "the dialog's line stayed beside a valid value"


def start_tool(window, canvas, qtbot, command: str) -> object:
    qtbot.mouseClick(modify_button(window, command), LEFT)
    QApplication.instance().processEvents()
    settle(qtbot, canvas)
    return dialogs(window).active_widget


def test_a_valid_field_leaves_a_refusal_it_did_not_cause_and_the_pick_that_answers_it_clears_it(window, canvas, session, qtbot):
    """Decision 92: the field that caused it. Scale's OK with no Point: a valid Scale Factor is not what was missing, so the
    words stand; the Point picked answers them."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog = start_tool(window, canvas, qtbot, "sketch.scale")
    click(qtbot, canvas, at(canvas, session, 0.0, -12.5))
    quiet = line_drawn(window, dialog)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert full_status(window) == "Pick the point to scale about", full_status(window)
    assert text_shown(window, qtbot, empty, True) and line_shown(window, qtbot, dialog, quiet, True)
    qtbot.mouseClick(dialog.factor, LEFT)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "2")
    settle(qtbot, canvas)
    assert full_status(window) == "Pick the point to scale about" and line_shown(window, qtbot, dialog, quiet, True), (
        "a valid factor took a refusal it did not cause"
    )
    qtbot.mouseClick(dialog.point, LEFT)
    click(qtbot, canvas, at(canvas, session, -30.0, -12.5))  # the rectangle's corner
    settle(qtbot, canvas)
    assert ed.tool.point_ref is not None and line_shown(window, qtbot, dialog, quiet, False), "the line stayed beside the Point picked"


def test_a_pick_that_answers_a_refused_ok_clears_the_dialogs_line(window, canvas, session, qtbot):
    """A selector is a field: Mirror's OK with no line, then the line picked: the line kept "Pick the mirror line" beside it."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog = start_tool(window, canvas, qtbot, "sketch.mirror")
    click(qtbot, canvas, at(canvas, session, 0.0, -12.5))  # the bottom side, an object
    qtbot.mouseClick(dialog.objects, LEFT)  # the Objects selector stays the active one
    quiet = line_drawn(window, dialog)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert full_status(window).startswith("Pick the mirror line") and line_shown(window, qtbot, dialog, quiet, True), full_status(window)
    click(qtbot, canvas, at(canvas, session, 30.0, 2.5))  # another object: the line is still what is missing
    settle(qtbot, canvas)
    assert len(ed.tool.objects) == 2 and line_shown(window, qtbot, dialog, quiet, True), "a pick that did not answer the refusal took it"
    qtbot.mouseClick(dialog.line, LEFT)
    click(qtbot, canvas, at(canvas, session, 0.0, 17.5))  # the top side, the mirror line
    settle(qtbot, canvas)
    assert ed.tool.line_id == "L3" and line_shown(window, qtbot, dialog, quiet, False), "the line stayed beside the mirror line picked"
    assert full_status(window).startswith("Mirror line:"), full_status(window)


@pytest.mark.parametrize("kind", ["rectangular", "circular"])
def test_a_pattern_refused_for_its_quantity_clears_once_the_field_holds_a_value_it_can_take(kind, window, canvas, session, qtbot):
    """Decision 92 on the pattern dialogs: OK refuses the cap (departure 43), a Quantity under it answers the refusal."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle((-30.0, 0.0), 4.0)
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    dialog = start_tool(window, canvas, qtbot, f"sketch.pattern.{kind}")
    empty = lit(message_area(window))
    click(qtbot, canvas, at(canvas, session, -26.0, 0.0))
    if kind == "circular":
        qtbot.mouseClick(dialog.center, LEFT)
        click(qtbot, canvas, at(canvas, session, 0.0, 0.0))  # the sketch origin
    field = dialog.quantity[1] if kind == "rectangular" else dialog.quantity
    settle(qtbot, canvas)
    quiet = line_drawn(window, dialog)
    retype(qtbot, field, "2000")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert "JJ CAD allows about" in full_status(window) and line_shown(window, qtbot, dialog, quiet, True), full_status(window)
    retype(qtbot, field, "3")
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed beside a Quantity the pattern can take: {full_status(window)!r}"
    assert line_shown(window, qtbot, dialog, quiet, False), "the line stayed beside a Quantity the pattern can take"


@pytest.mark.parametrize("kind", ["rectangular", "circular"])
def test_an_emptied_pattern_field_keeps_oks_words_on_the_line(kind, window, canvas, session, qtbot):
    """N11's review, round 2, a note: an empty Distance or Total Angle is no value, so it answers nothing: the line kept losing
    OK's words while the bar kept them."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle((-30.0, 0.0), 4.0)
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    dialog = start_tool(window, canvas, qtbot, f"sketch.pattern.{kind}")
    click(qtbot, canvas, at(canvas, session, -26.0, 0.0))
    if kind == "circular":
        qtbot.mouseClick(dialog.center, LEFT)
        click(qtbot, canvas, at(canvas, session, 0.0, 0.0))  # the sketch origin
        dialog.spacing.setCurrentIndex(dialog.spacing.findData("angle"))
    field = dialog.distance[1] if kind == "rectangular" else dialog.angle
    quantity = dialog.quantity[1] if kind == "rectangular" else dialog.quantity
    settle(qtbot, canvas)
    quiet = line_drawn(window, dialog)
    retype(qtbot, quantity, "2000")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert line_shown(window, qtbot, dialog, quiet, True), full_status(window)
    qtbot.mouseClick(field, LEFT)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    focused_key(qtbot, Qt.Key.Key_Delete)
    settle(qtbot, canvas)
    assert field.text() == "" and line_shown(window, qtbot, dialog, quiet, True), "emptying a field took OK's words from the line"


def test_a_grip_dragged_after_a_refused_move_clears_the_refusal_beside_the_live_preview(window, canvas, session, qtbot):
    """PL4's open point, `p2c6b.step_03_dragged`: after a refusal an arrow's drag previews again, and the dialog's line and the
    status bar kept the refusal of the move that was no longer asked for (decision 92)."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    empty, quiet = lit(message_area(window)), line_drawn(window, dialog)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert full_status(window) == HELD and line_shown(window, qtbot, dialog, quiet, True), full_status(window)
    x_grip = painter(window).grip_rects["x"].center().toPoint()
    press_drag(qtbot, canvas, x_grip, [x_grip + QPoint(20, 0), x_grip + QPoint(40, 0)])
    settle(qtbot, canvas, 3)
    assert line_shown(window, qtbot, dialog, quiet, False), "the line stayed beside the live preview"
    assert text_shown(window, qtbot, empty, False), f"the status bar kept the refusal: {full_status(window)!r}"


def test_a_move_refused_by_enter_on_the_canvas_says_so_on_the_line_and_clears_the_same_way(window, canvas, session, qtbot):
    """N11's review, blocker 2: Enter went round the dialog, so its line stayed empty and the refusal it said was never taken
    back: the status bar kept it beside the live preview."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    click(qtbot, canvas, at(canvas, session, -60.0, -15.0))  # the canvas takes the keyboard; a click on nothing picks nothing
    settle(qtbot, canvas)
    empty, quiet = lit(message_area(window)), line_drawn(window, dialog)
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert full_status(window) == HELD and line_shown(window, qtbot, dialog, quiet, True), "Enter's refusal is not on the dialog's line"
    x_grip = painter(window).grip_rects["x"].center().toPoint()
    press_drag(qtbot, canvas, x_grip, [x_grip + QPoint(20, 0), x_grip + QPoint(40, 0)])
    settle(qtbot, canvas, 3)
    assert text_shown(window, qtbot, empty, False), f"the status bar kept Enter's refusal beside the live preview: {full_status(window)!r}"
    assert line_shown(window, qtbot, dialog, quiet, False)


def test_a_new_value_typed_after_a_refused_move_clears_the_refusal_and_the_same_value_keeps_it(window, canvas, session, qtbot):
    """Decision 92 on Move/Copy: a typed move that is another move clears the refusal; the same move again is the same refusal."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    empty, quiet = lit(message_area(window)), line_drawn(window, dialog)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    type_text(qtbot, "0")  # 12.50: the same move
    settle(qtbot, canvas)
    assert full_status(window) == HELD and text_shown(window, qtbot, empty, True) and line_shown(window, qtbot, dialog, quiet, True), full_status(window)
    assert not drawn_at(window, canvas, session, -40.0, 17.5), "the refused move is previewed again"
    type_field(qtbot, dialog, "dy", "7")
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, False) and line_shown(window, qtbot, dialog, quiet, False), full_status(window)


def test_a_half_typed_value_taken_back_to_the_refused_move_puts_oks_words_back_on_the_line(window, canvas, session, qtbot):
    """N11's review, blocker 3: 12.5x said why it does not read, and Backspace back to 12.5, the move OK refused, left that
    false sentence beside a value that reads."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    refused = grab(window, dialog.message)
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    type_text(qtbot, "x")
    settle(qtbot, canvas)
    assert changed(qtbot, window, dialog.message, refused), "the half-typed value's reason is not drawn"
    focused_key(qtbot, Qt.Key.Key_Backspace)
    settle(qtbot, canvas)
    assert dialog.fields["dy"].text() == "12.5"
    qtbot.waitUntil(lambda: grab(window, dialog.message) == refused, timeout=1000)  # OK's words drawn again, pixel for pixel


def test_a_grip_dragged_over_a_half_typed_value_takes_its_reason_off_the_line(window, canvas, session, qtbot):
    """N11's review, round 2, a note: the drag rewrites the field, so what the half-typed text said no longer stands."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    quiet = line_drawn(window, dialog)
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    type_text(qtbot, "x")
    settle(qtbot, canvas)
    assert line_shown(window, qtbot, dialog, quiet, True), "the half-typed value's reason is not drawn"
    x_grip = painter(window).grip_rects["x"].center().toPoint()
    press_drag(qtbot, canvas, x_grip, [x_grip + QPoint(20, 0), x_grip + QPoint(40, 0)])
    settle(qtbot, canvas, 3)
    assert line_shown(window, qtbot, dialog, quiet, False), "a false reason stayed beside the field the drag rewrote"


@pytest.mark.parametrize("command", ["sketch.offset", "sketch.move"])
def test_a_valid_value_leaves_the_refusal_of_a_pick_still_missing(command, window, canvas, session, qtbot):
    """N11's review, round 2, a note: each tool's own ``refusal``: nothing picked is not answered by a value."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog = start_tool(window, canvas, qtbot, command)
    quiet = line_drawn(window, dialog)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert full_status(window) == REFUSED_WITH_NOTHING[command] and line_shown(window, qtbot, dialog, quiet, True), full_status(window)
    qtbot.mouseClick(dialog.distance if command == "sketch.offset" else dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "5")
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, True) and line_shown(window, qtbot, dialog, quiet, True), "a value took the refusal of a pick still missing"


def test_a_tools_value_box_refusal_goes_once_the_box_reads(window, canvas, session, qtbot):
    """Decision 92 on the create tools' boxes: a click refused for a box that does not read, then the box put right."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -60.0, 30.0))
    move_to(canvas, at(canvas, session, -40.0, 30.0))
    settle(qtbot, canvas)
    type_text(qtbot, "nothing")
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -40.0, 35.0))
    assert full_status(window) == f"Length: {NOT_READ}" and text_shown(window, qtbot, empty, True), full_status(window)
    qtbot.mouseClick(controller(session).tool_boxes.open_widgets[0], LEFT)  # the click took the keyboard: back into the box
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "30")
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed beside a valid value: {full_status(window)!r}"


def test_a_tools_value_box_refused_by_tab_goes_once_the_box_reads(window, canvas, session, qtbot):
    """N11's review, blocker 1: Tab says the same refusal by its own road, and that road never marked it as the box's."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    key(qtbot, window, Qt.Key.Key_L)
    click(qtbot, canvas, at(canvas, session, -60.0, 30.0))
    move_to(canvas, at(canvas, session, -40.0, 30.0))
    settle(qtbot, canvas)
    type_text(qtbot, "nothing")
    settle(qtbot, canvas)
    focused_key(qtbot, Qt.Key.Key_Tab)
    settle(qtbot, canvas)
    assert full_status(window) == f"Length: {NOT_READ}" and text_shown(window, qtbot, empty, True), full_status(window)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "30")
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, False), f"Tab's refusal stayed beside a valid value: {full_status(window)!r}"


REFUSED_WITH_NOTHING = {
    "sketch.mirror": "Select the objects to mirror",
    "sketch.scale": "Select the entities to scale",
    "sketch.pattern.rectangular": "Select the objects to pattern",
    "sketch.pattern.circular": "Select the objects to pattern",
    "sketch.offset": "Click a curve to offset; its chain is selected whole",
    "sketch.move": "Select the objects to move",
}


@pytest.mark.parametrize("command", list(REFUSED_WITH_NOTHING))
def test_a_refusal_goes_from_the_line_when_the_sketch_changes_under_the_dialog(command, window, canvas, session, qtbot):
    """What held it may be gone: Ctrl+Z under a refused dialog, in each of the six."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    ed.sketch.add_line((-60.0, 30.0), (-40.0, 30.0))
    ed.commit("A step to undo")
    settle(qtbot, canvas, 3)
    dialog = start_tool(window, canvas, qtbot, command)
    quiet = line_drawn(window, dialog)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert full_status(window) == REFUSED_WITH_NOTHING[command] and line_shown(window, qtbot, dialog, quiet, True), full_status(window)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas)
    assert "L5" not in ed.sketch.entities and dialogs(window).active_widget is dialog
    assert line_shown(window, qtbot, dialog, quiet, False), "the refusal stayed on the line after the sketch changed under it"


def test_the_s_search_keeps_a_message_until_a_command_is_chosen_from_it(window, canvas, session, qtbot):
    """Decision 92 (`p2c5`'s S views): S cleared a kept message as the box opened, and Esc did not bring it back."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    message = fillet_a_corner(window, canvas, session, qtbot, (15, -12.5), (30, 2.5), "5")
    focused_key(qtbot, Qt.Key.Key_Return)  # Enter on the canvas: Fillet ends, what it did stays
    assert ed.tool is None and full_status(window) == message
    search = open_search(window, qtbot, QApplication.focusWidget())
    assert full_status(window) == message and text_shown(window, qtbot, empty, True), f"S took the message: {full_status(window)!r}"
    QTest.keyClick(search.field, Qt.Key.Key_Escape)
    settle(qtbot, canvas)
    assert window.command_search is None and full_status(window) == message, full_status(window)
    assert text_shown(window, qtbot, empty, True), "Esc took the message from the screen"
    search = open_search(window, qtbot, QApplication.focusWidget())
    type_text(qtbot, "Line")
    QTest.keyClick(search.field, Qt.Key.Key_Return)
    settle(qtbot, canvas)
    assert ed.tool_id == "line", ed.tool_id
    assert text_shown(window, qtbot, empty, False), f"a command chosen from the box left the message: {full_status(window)!r}"


def test_a_drag_on_a_lone_pattern_copy_leaves_it_where_it_is_and_points_to_the_seed(window, canvas, session, qtbot):
    """Decision 93 (U77): by its centre or its rim a copy stays where it is, with a message: the drag moved the seed and every
    copy with none, and a rim drag lagged the pointer (radius 4.69 for a rim dragged to 8 mm). The seed still drags them all."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle((-30.0, 0.0), 4.0)
    ed.commit("Test geometry")
    assert ed.pattern("rectangular", ["C1"], rect(q1=2, q2=1, d1=15.0, d2=15.0)), ed.message
    settle(qtbot, canvas, 3)
    copy = next(i for i in ed.sketch.entities if i != "C1")

    def drawn(x: float, y: float) -> bool:
        image, ratio = grab_canvas(window, canvas)
        return has_colour_near(image, ratio, at(canvas, session, x, y), is_sketch_blue)

    assert drawn(-15.0 + 4.0, 0.0) and drawn(-30.0 + 4.0, 0.0)
    for name, start in (("centre", at(canvas, session, -15.0, 0.0)), ("rim", at(canvas, session, -15.0 + 4.0, 0.0))):
        steps = len(session.undo._undo)
        drag(qtbot, canvas, start, start + QPoint(40, -25))
        settle(qtbot, canvas, 3)
        assert full_status(window).endswith("is a pattern copy, driven by its seed: drag the seed to change every copy"), (name, full_status(window))
        assert drawn(-15.0 + 4.0, 0.0) and drawn(-30.0 + 4.0, 0.0), f"a drag on the copy's {name} moved the pattern"
        assert ed.sketch.entities[copy].radius == 4.0 and ed.sketch.entities["C1"].center == (-30.0, 0.0), name
        assert len(session.undo._undo) == steps, f"a refused drag left an undo step ({name})"
    drag(qtbot, canvas, at(canvas, session, -30.0, 0.0), at(canvas, session, -30.0, 15.0))
    settle(qtbot, canvas, 3)
    assert drawn(-15.0 + 4.0, 15.0) and drawn(-30.0 + 4.0, 15.0), "the seed's drag did not take the copy with it"
