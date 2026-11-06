"""Chunk 6b item N11 (decisions 60, 92, 93; Confirm row U77): how long a refusal stands, and a lone pattern copy's drag.

Decision 60: decision 57's rule reaches the dimension value box and Change Parameters: their refusals are not on a timer.
Decision 92: a refusal on the status bar goes once the field that caused it holds a valid value, as the dialog's own message
line does (decision 65), and the S search keeps a kept message until a command is chosen from it. Decision 93: a drag on a
lone pattern copy leaves it where it is, with a plain message pointing to the seed. Real keys and clicks through QTest; the
verdicts on the status bar's and the canvas's pixels.
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.plugins.sketch.controller import controller
from jjcad.plugins.sketch.parameters_panel import EXPR
from tests.ui.sketch.conftest import (
    CTRL,
    LEFT,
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
from tests.ui.sketch.test_sketch_chunk4_command_line import lit
from tests.ui.sketch.test_sketch_chunk5_move import RECT, dialogs, drawn_at, held_line, press_drag, side_mids, type_field
from tests.ui.sketch.test_sketch_chunk5_offset import offset_dialog, start_offset
from tests.ui.sketch.test_sketch_chunk5_status import EMPTY, READ_WAIT_MS, fillet_a_corner, message_area, rectangle_sketch, text_shown
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button
from tests.ui.test_command_search import open_search
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_pattern import rect

NOT_READ = "nothing is not a parameter or dimension name"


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
    open_table(window, canvas, qtbot)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    empty = lit(message_area(window))
    replace_cell(qtbot, window, "model", "d1", EXPR, "nothing")
    assert full_status(window) == NOT_READ, full_status(window)
    QTest.qWait(READ_WAIT_MS)
    assert text_shown(window, qtbot, empty, True), f"the table's refusal is gone from the status bar {READ_WAIT_MS / 1000:.0f} s on"
    replace_cell(qtbot, window, "model", "d1", EXPR, "45")
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed after an edit was taken: {full_status(window)!r}"
    assert panel(window).message.text() == ""


def test_a_table_refusal_goes_when_the_panel_closes(window, canvas, session, qtbot):
    """With no timer a refusal the panel took with it would stand with no table beside it: it goes with the panel, as a tool's
    own words go with the tool (P38)."""
    line_sketch(qtbot, window, canvas, session)
    open_table(window, canvas, qtbot)
    replace_cell(qtbot, window, "model", "d1", EXPR, "nothing")
    assert full_status(window) == NOT_READ, full_status(window)
    window.docks["parameters"].hide()
    QApplication.instance().processEvents()
    assert full_status(window) != NOT_READ, "the refusal outlived the panel"


def refused_offset(window, canvas, session, qtbot):
    """Offset of the rectangle's loop with 3 typed, then d: OK refuses it, in the dialog's line and on the bar."""
    ed = start_offset(window, canvas, session, qtbot)
    dialog = offset_dialog(window)
    click(qtbot, canvas, at(canvas, session, 0, -12.5))
    move_to(canvas, at(canvas, session, 0, -30))
    settle(qtbot, canvas, 3)
    type_text(qtbot, "3")
    settle(qtbot, canvas)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "d")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    return ed, dialog


def test_a_refused_dialog_value_leaves_the_status_bar_once_the_field_reads_and_not_before(window, canvas, session, qtbot):
    """Decision 92 and `p2c5.step_13_distance_restored`: the dialog's line went when the value read, the status bar kept
    the refusal beside a valid value and a live preview."""
    ed, dialog = refused_offset(window, canvas, session, qtbot)
    refusal = full_status(window)
    assert refusal.startswith("d is not") and dialog.message.text() == refusal, (refusal, dialog.message.text())
    qtbot.mouseClick(dialog.distance, LEFT)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "d1")  # still does not read: the line says why, the bar keeps what OK refused
    settle(qtbot, canvas)
    assert dialog.message.text().startswith("d1 is not") and full_status(window) == refusal, (dialog.message.text(), full_status(window))
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "3")
    settle(qtbot, canvas)
    assert dialog.message.text() == "" and not dialog.message.isVisible()
    assert full_status(window) == "", f"the refusal stayed beside a valid value: {full_status(window)!r}"


def test_a_refused_scale_factor_leaves_the_status_bar_once_the_field_reads(window, canvas, session, qtbot):
    """Decision 92 on a second dialog, through its own field."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    qtbot.mouseClick(modify_button(window, "sketch.scale"), LEFT)
    QApplication.instance().processEvents()
    dialog = dialogs(window).active_widget
    click(qtbot, canvas, at(canvas, session, 0.0, -12.5))
    qtbot.mouseClick(dialog.ok, LEFT)  # no point picked: refused
    settle(qtbot, canvas)
    refusal = full_status(window)
    assert refusal == "Pick the point to scale about" and dialog.message.text() == refusal, (refusal, dialog.message.text())
    qtbot.mouseClick(dialog.factor, LEFT)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "2")
    settle(qtbot, canvas)
    assert dialog.message.text() == "" and full_status(window) == "", (dialog.message.text(), full_status(window))


def test_a_pick_that_answers_a_refused_ok_clears_the_dialogs_line(window, canvas, session, qtbot):
    """A selector is a field: Mirror's OK with no line, then the line picked: the line kept "Pick the mirror line" beside it."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    qtbot.mouseClick(modify_button(window, "sketch.mirror"), LEFT)
    QApplication.instance().processEvents()
    dialog = dialogs(window).active_widget
    click(qtbot, canvas, at(canvas, session, 0.0, -12.5))  # the bottom side, an object
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert dialog.message.text().startswith("Pick the mirror line"), dialog.message.text()
    qtbot.mouseClick(dialog.line, LEFT)
    click(qtbot, canvas, at(canvas, session, 0.0, 17.5))  # the top side, the mirror line
    settle(qtbot, canvas)
    assert ed.tool.line_id == "L3"
    assert dialog.message.text() == "" and not dialog.message.isVisible(), dialog.message.text()
    assert full_status(window).startswith("Mirror line:"), full_status(window)


def test_a_grip_dragged_after_a_refused_move_clears_the_refusal_beside_the_live_preview(window, canvas, session, qtbot):
    """PL4's open point, `p2c6b.step_03_dragged`: after a refusal an arrow's drag previews again, and the dialog's line and the
    status bar kept the refusal of the move that was no longer asked for (decision 92)."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert dialog.message.text() == "This line cannot move that way: its constraints hold it where it is", dialog.message.text()
    x_grip = painter(window).grip_rects["x"].center().toPoint()
    press_drag(qtbot, canvas, x_grip, [x_grip + QPoint(20, 0), x_grip + QPoint(40, 0)])
    settle(qtbot, canvas, 3)
    assert dialog.message.text() == "" and not dialog.message.isVisible(), dialog.message.text()
    assert full_status(window) == "", full_status(window)


def test_a_new_value_typed_after_a_refused_move_clears_the_refusal_and_the_same_value_keeps_it(window, canvas, session, qtbot):
    """Decision 92 on Move/Copy: a typed move that is another move clears the refusal; the same move again is the same refusal."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    refusal = dialog.message.text()
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    type_text(qtbot, "0")  # 12.50: the same move
    settle(qtbot, canvas)
    assert dialog.message.text() == refusal and full_status(window) == refusal, (dialog.message.text(), full_status(window))
    assert not drawn_at(window, canvas, session, -40.0, 17.5), "the refused move is previewed again"
    type_field(qtbot, dialog, "dy", "7")
    settle(qtbot, canvas)
    assert dialog.message.text() == "" and full_status(window) == "", (dialog.message.text(), full_status(window))


def test_a_tools_value_box_refusal_goes_once_the_box_reads(window, canvas, session, qtbot):
    """Decision 92 on the create tools' boxes: a click refused for a box that does not read, then the box put right."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    key(qtbot, window, Qt.Key.Key_L)
    start = at(canvas, session, -60.0, 30.0)
    click(qtbot, canvas, start)
    move_to(canvas, at(canvas, session, -40.0, 30.0))
    settle(qtbot, canvas)
    type_text(qtbot, "nothing")
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, -40.0, 35.0))
    refusal = full_status(window)
    assert refusal == f"Length: {NOT_READ}", refusal
    qtbot.mouseClick(controller(session).tool_boxes.open_widgets[0], LEFT)  # the click took the keyboard: back into the box
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, "30")
    settle(qtbot, canvas)
    assert full_status(window) == "", f"the refusal stayed beside a valid value: {full_status(window)!r}"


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
