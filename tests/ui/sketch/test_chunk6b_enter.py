"""Chunk 6b item F4 (decision 205, S27): Enter on a refused value keeps the tool and its dialog, as OK does.

Enter on the canvas, the marking menu's OK and Enter in the strip all go through ``consume_enter``, which returned ``make``'s
False, so a refusal went on to end the tool, dialog and typing gone; Enter in a dialog's own field is OK. And OK itself acted on
the last value that read: a Scale Factor of ``d`` scaled by the factor before it. Each tool's path by real keys, the verdicts
on the status bar's and the dialog's pixels.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import CTRL, LEFT, at, click, count_matching, full_status, grab_canvas, has_colour_near, is_sketch_blue, key, settle
from tests.ui.sketch.test_chunk6b_refusals import line_drawn, line_shown, start_tool
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit, strip, turn_on
from tests.ui.sketch.test_sketch_chunk5_move import choose_move_type, dialogs, held_line, type_field
from tests.ui.sketch.test_sketch_chunk5_status import EMPTY, message_area, rectangle_sketch, text_shown

NOT_D = "d is not a parameter or dimension name"
BOTTOM = (0.0, -12.5)
RIGHT_SIDE = (30.0, 2.5)


def typed_in(qtbot, field, text: str) -> None:
    qtbot.mouseClick(field, LEFT)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    type_text(qtbot, text)


def scale_ready(window, canvas, session, qtbot):
    """Scale with the bottom side and the corner picked and d in the Scale Factor."""
    dialog = start_tool(window, canvas, qtbot, "sketch.scale")
    click(qtbot, canvas, at(canvas, session, *BOTTOM))
    qtbot.mouseClick(dialog.point, LEFT)
    click(qtbot, canvas, at(canvas, session, -30.0, -12.5))
    return dialog, dialog.factor, NOT_D


def rectangular_ready(window, canvas, session, qtbot):
    dialog = start_tool(window, canvas, qtbot, "sketch.pattern.rectangular")
    click(qtbot, canvas, at(canvas, session, *BOTTOM))
    return dialog, dialog.distance[1], NOT_D


def circular_ready(window, canvas, session, qtbot):
    dialog = start_tool(window, canvas, qtbot, "sketch.pattern.circular")
    click(qtbot, canvas, at(canvas, session, *BOTTOM))
    qtbot.mouseClick(dialog.center, LEFT)
    click(qtbot, canvas, at(canvas, session, 0.0, 0.0))  # the sketch origin
    return dialog, dialog.quantity, "Quantity must be a whole number"


def offset_ready(window, canvas, session, qtbot):
    dialog = start_tool(window, canvas, qtbot, "sketch.offset")
    click(qtbot, canvas, at(canvas, session, *BOTTOM))
    settle(qtbot, canvas, 3)
    return dialog, dialog.distance, NOT_D


READY = {"scale": scale_ready, "rectangular": rectangular_ready, "circular": circular_ready, "offset": offset_ready}


@pytest.mark.parametrize("road", ["field", "canvas"])
@pytest.mark.parametrize("tool", list(READY))
def test_enter_on_a_value_that_does_not_read_keeps_the_tool_and_the_dialog_with_the_refusal(tool, road, window, canvas, session, qtbot):
    """A value that does not read, then Enter in its own field or on the canvas: refused as OK refuses, nothing made."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, field, reason = READY[tool](window, canvas, session, qtbot)
    settle(qtbot, canvas, 3)
    before, quiet = ed.sketch.to_params(), line_drawn(window, dialog)
    typed_in(qtbot, field, "d")
    settle(qtbot, canvas)
    if road == "field":
        focused_key(qtbot, Qt.Key.Key_Return)
    else:
        click(qtbot, canvas, at(canvas, session, *EMPTY))
        key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool is not None and dialogs(window).active_widget is dialog, f"Enter ended {tool} on a value that does not read"
    assert ed.sketch.to_params() == before, f"Enter made {tool} from the last value that read"
    assert full_status(window) == reason and text_shown(window, qtbot, empty, True), full_status(window)
    assert line_shown(window, qtbot, dialog, quiet, True), "the refusal is not on the dialog's line"
    assert field.text() == "d"


def test_enter_on_a_mirror_with_no_line_keeps_the_tool_and_the_dialog(window, canvas, session, qtbot):
    """Mirror has no value: what OK refuses is a missing pick, on Enter as on OK."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog = start_tool(window, canvas, qtbot, "sketch.mirror")
    click(qtbot, canvas, at(canvas, session, *BOTTOM))
    quiet = line_drawn(window, dialog)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool_id == "mirror" and dialogs(window).active_widget is dialog
    assert full_status(window).startswith("Pick the mirror line") and text_shown(window, qtbot, empty, True), full_status(window)
    assert line_shown(window, qtbot, dialog, quiet, True), "the refusal is not on the dialog's line"


def test_enter_in_the_strip_refuses_as_enter_on_the_canvas_does(window, canvas, session, qtbot):
    """The third road S27 names: an empty line in the command line strip."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    turn_on(window, qtbot)
    settle(qtbot, canvas)
    dialog = start_tool(window, canvas, qtbot, "sketch.mirror")
    click(qtbot, canvas, at(canvas, session, *BOTTOM))
    quiet = line_drawn(window, dialog)
    bar = strip(window)
    qtbot.mouseClick(bar.field, LEFT)
    assert QApplication.focusWidget() is bar.field
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool_id == "mirror" and dialogs(window).active_widget is dialog, "Enter in the strip ended Mirror on a refusal"
    assert full_status(window).startswith("Pick the mirror line") and text_shown(window, qtbot, empty, True), full_status(window)
    assert line_shown(window, qtbot, dialog, quiet, True), "the refusal is not on the dialog's line"


def test_ok_on_a_factor_that_does_not_read_scales_by_nothing(window, canvas, session, qtbot):
    """The fault under Scale's Enter: a factor of 2 typed over by d, and OK scaled by 2 with d in the field."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, field, reason = scale_ready(window, canvas, session, qtbot)
    typed_in(qtbot, field, "2")
    settle(qtbot, canvas)
    typed_in(qtbot, field, "d")
    settle(qtbot, canvas)
    before = ed.sketch.to_params()
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.sketch.to_params() == before and dialogs(window).active_widget is dialog, "OK scaled by the factor before the one in the field"
    assert full_status(window) == reason and text_shown(window, qtbot, empty, True), full_status(window)
    typed_in(qtbot, field, "1.2")
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed beside a valid value: {full_status(window)!r}"
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 40.0, -12.5), is_sketch_blue), "Enter on a valid factor did not scale"
    assert ed.tool is None


def test_enter_on_a_valid_dialog_still_makes_it_and_ends_the_tool(window, canvas, session, qtbot):
    """What Enter is for: Offset with a distance that reads, from the canvas."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    image, _ratio = grab_canvas(window, canvas)
    drawn = count_matching(image, is_sketch_blue)
    dialog, field, _reason = offset_ready(window, canvas, session, qtbot)
    typed_in(qtbot, field, "5")
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    image, _ratio = grab_canvas(window, canvas)
    assert count_matching(image, is_sketch_blue) > drawn, "Enter did not make the offset"
    assert ed.tool is None


def test_a_half_typed_move_refused_then_taken_back_gives_the_line_and_the_bar_oks_first_words(window, canvas, session, qtbot):
    """F4's review, blocker 1: OK on 12.5x wrote its reason over what OK had refused, and Backspace to the move OK refused left
    that reason beside a value that reads, on the line and the bar."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    refused, held = grab(window, dialog.message), full_status(window)
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    type_text(qtbot, "x")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert full_status(window) != held and dialog.message.text() == full_status(window), full_status(window)
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    focused_key(qtbot, Qt.Key.Key_Backspace)
    settle(qtbot, canvas)
    assert dialog.fields["dy"].text() == "12.5"
    qtbot.waitUntil(lambda: grab(window, dialog.message) == refused, timeout=1000)  # OK's first words, pixel for pixel
    assert full_status(window) == held, full_status(window)


def test_a_refused_field_the_dialog_rewrites_leaves_no_refusal_beside_it(window, canvas, session, qtbot):
    """F4's review, blocker 1: d in Distance 1 refused, a selector clicked: the dialog puts the last value back in the field that
    lost the keyboard, and the refusal stood beside it."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, field, reason = rectangular_ready(window, canvas, session, qtbot)
    settle(qtbot, canvas, 3)
    quiet = line_drawn(window, dialog)
    typed_in(qtbot, field, "d")
    settle(qtbot, canvas)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert full_status(window) == reason and text_shown(window, qtbot, empty, True), full_status(window)
    qtbot.mouseClick(dialog.direction[1], LEFT)
    settle(qtbot, canvas, 3)
    assert field.text() != "d", "the selector left d in the field: this test needs the rewrite"
    assert text_shown(window, qtbot, empty, False), f"the refusal stood beside a field that reads: {full_status(window)!r}"
    assert line_shown(window, qtbot, dialog, quiet, False), "the line stood beside a field that reads"


def test_a_pick_leaves_the_refusal_of_a_field_that_still_does_not_read(window, canvas, session, qtbot):
    """F4's review, major 2: d refused by OK, then another Point picked: the words went with d still in the field."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, field, reason = scale_ready(window, canvas, session, qtbot)
    settle(qtbot, canvas, 3)
    quiet = line_drawn(window, dialog)
    typed_in(qtbot, field, "d")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.point, LEFT)
    click(qtbot, canvas, at(canvas, session, 30.0, -12.5))  # the other corner
    settle(qtbot, canvas)
    assert field.text() == "d" and text_shown(window, qtbot, empty, True) and line_shown(window, qtbot, dialog, quiet, True), full_status(window)


def test_a_valid_field_leaves_the_refusal_of_another_that_does_not_read(window, canvas, session, qtbot):
    """F4's review, round 2, major 5: d refused in X Distance, a valid Y Distance typed: X Distance still does not read. On
    Move/Copy, whose fields keep what was typed; a pattern's field that loses the keyboard is put back, which the rewrite test holds."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    empty, quiet = lit(message_area(window)), line_drawn(window, dialog)
    type_field(qtbot, dialog, "dx", "d")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    type_field(qtbot, dialog, "dy", "7")
    settle(qtbot, canvas)
    assert dialog.fields["dx"].text() == "d" and full_status(window) == NOT_D, full_status(window)
    assert line_shown(window, qtbot, dialog, quiet, True) and text_shown(window, qtbot, empty, True), "a valid field took the words of one that does not read"


def test_the_same_move_typed_while_another_row_does_not_read_keeps_that_rows_words(window, canvas, session, qtbot):
    """F4's review, round 2, major 5: Move/Copy's held branch with a reading standing."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    type_field(qtbot, dialog, "dx", "d")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    reading = grab(window, dialog.message)
    assert full_status(window) == NOT_D, full_status(window)
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    type_text(qtbot, "0")  # 12.50: the same move, X Distance still d
    settle(qtbot, canvas)
    qtbot.waitUntil(lambda: grab(window, dialog.message) == reading, timeout=1000)


def test_an_older_refusal_answered_leaves_the_reading_and_it_goes_once_the_field_reads(window, canvas, session, qtbot):
    """F4's review, round 2, blocker, road (a): OK refused the held move, then 12.5x, then a valid X Distance answered the older
    refusal: the reading went with it, the line emptied beside 12.5x, and Backspace left the bar's words beside a value that reads."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    empty, quiet = lit(message_area(window)), line_drawn(window, dialog)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    type_text(qtbot, "x")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    type_field(qtbot, dialog, "dx", "7")
    settle(qtbot, canvas)
    assert line_shown(window, qtbot, dialog, quiet, True), "the line emptied beside a field that does not read"
    qtbot.mouseClick(dialog.fields["dy"], LEFT)
    focused_key(qtbot, Qt.Key.Key_End)
    focused_key(qtbot, Qt.Key.Key_Backspace)
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, False), f"the words stood beside a value that reads: {full_status(window)!r}"
    assert line_shown(window, qtbot, dialog, quiet, False), "the line stood beside a value that reads"


def test_the_sketch_changing_under_a_refused_field_leaves_no_words_beside_what_the_dialog_put_back(window, canvas, session, qtbot):
    """F4's review, round 2, blocker, road (b): d refused in a pattern, the canvas clicked, Ctrl+Z: the dialog put the value back
    and the words stood beside it."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    ed.sketch.add_line((-60.0, 30.0), (-40.0, 30.0))
    ed.commit("A step to undo")
    settle(qtbot, canvas, 3)
    dialog, field, reason = rectangular_ready(window, canvas, session, qtbot)
    settle(qtbot, canvas, 3)
    quiet = line_drawn(window, dialog)
    typed_in(qtbot, field, "d")
    settle(qtbot, canvas)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert full_status(window) == reason, full_status(window)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    assert field.text() != "d", "the dialog left d in the field: this test needs the rewrite"
    assert text_shown(window, qtbot, empty, False), f"the words stood beside what the dialog put back: {full_status(window)!r}"
    assert line_shown(window, qtbot, dialog, quiet, False), "the line stood beside what the dialog put back"


def test_offsets_refusal_stands_through_a_flip_while_its_field_does_not_read(window, canvas, session, qtbot):
    """F4's review, round 2, major 2: Offset's OK read its field but its refusal was the other kind, so Flip took it."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, field, reason = offset_ready(window, canvas, session, qtbot)
    quiet = line_drawn(window, dialog)
    typed_in(qtbot, field, "d")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.flip, LEFT)
    settle(qtbot, canvas, 3)
    assert field.text() == "d" and full_status(window) == reason, full_status(window)
    assert text_shown(window, qtbot, empty, True) and line_shown(window, qtbot, dialog, quiet, True), "Flip took the refusal of a field that does not read"


@pytest.mark.parametrize("tool", ["scale", "rectangular", "offset", "move"])
def test_enter_with_nothing_picked_and_a_value_that_does_not_read_keeps_the_tool(tool, window, canvas, session, qtbot):
    """F4's review, round 2, major 3: something is typed, so it is no empty Enter: OK refuses it, and Enter as OK does.
    Move/Copy since F8 (its review's major): its Enter with nothing picked takes this road too."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    command = {"scale": "sketch.scale", "rectangular": "sketch.pattern.rectangular", "offset": "sketch.offset", "move": "sketch.move"}[tool]
    dialog = start_tool(window, canvas, qtbot, command)
    field = {
        "scale": lambda: dialog.factor,
        "rectangular": lambda: dialog.distance[1],
        "offset": lambda: dialog.distance,
        "move": lambda: dialog.fields["dx"],  # X Distance, shown for Free Move
    }[tool]()
    typed_in(qtbot, field, "d")
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool is not None and dialogs(window).active_widget is dialog, f"Enter ended {tool} with a value that does not read"
    assert full_status(window) == NOT_D and text_shown(window, qtbot, empty, True), full_status(window)


def test_an_emptied_field_keeps_a_readings_words_on_the_line(window, canvas, session, qtbot):
    """F4's review, round 2, major 4: d refused, then the Distance emptied: the line blanked with the bar's words standing."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, field, reason = rectangular_ready(window, canvas, session, qtbot)
    settle(qtbot, canvas, 3)
    quiet = line_drawn(window, dialog)
    typed_in(qtbot, field, "d")
    settle(qtbot, canvas)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    focused_key(qtbot, Qt.Key.Key_Backspace)
    settle(qtbot, canvas)
    assert field.text() == "" and line_shown(window, qtbot, dialog, quiet, True), "emptying the field took the words from the line"


def test_a_quantity_too_large_for_a_number_is_refused_in_words(window, canvas, session, qtbot):
    """F4's review, a note: 1e999 reads as infinity, which no whole number is: it raised past the refusal into a crash report."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, _field, _reason = rectangular_ready(window, canvas, session, qtbot)
    typed_in(qtbot, dialog.quantity[1], "1e999")
    settle(qtbot, canvas)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert full_status(window) == "Quantity must be a whole number" and dialogs(window).active_widget is dialog, full_status(window)


def test_a_move_refuses_a_row_that_does_not_read_and_a_hidden_row_refuses_nothing(window, canvas, session, qtbot):
    """F4's review, major 3: MoveDialog.unread: what OK reads is the rows the move type shows."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    empty, quiet = lit(message_area(window)), line_drawn(window, dialog)
    type_field(qtbot, dialog, "dx", "d")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert full_status(window) == NOT_D and dialogs(window).active_widget is dialog, full_status(window)
    assert text_shown(window, qtbot, empty, True) and line_shown(window, qtbot, dialog, quiet, True)
    choose_move_type(qtbot, dialog, "Rotate")
    type_field(qtbot, dialog, "angle", "30")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None, f"a hidden row refused the move: {full_status(window)!r}"


def test_a_circular_total_angle_that_does_not_read_is_refused_and_an_emptied_distance_says_so(window, canvas, session, qtbot):
    """F4's review, major 3: the Total Angle where it shows, and a field left empty."""
    ed, empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, _field, _reason = circular_ready(window, canvas, session, qtbot)
    dialog.spacing.setCurrentIndex(dialog.spacing.findData("angle"))
    settle(qtbot, canvas, 3)
    typed_in(qtbot, dialog.angle, "d")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert full_status(window) == NOT_D and dialogs(window).active_widget is dialog, full_status(window)
    typed_in(qtbot, dialog.angle, "90")
    settle(qtbot, canvas)
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)
    dialog, field, _reason = rectangular_ready(window, canvas, session, qtbot)
    qtbot.mouseClick(field, LEFT)
    focused_key(qtbot, Qt.Key.Key_A, CTRL)
    focused_key(qtbot, Qt.Key.Key_Delete)
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert full_status(window) == "Type a value or an expression" and dialogs(window).active_widget is dialog, full_status(window)


NOTHING = {
    "sketch.mirror": "mirror",
    "sketch.scale": "scale",
    "sketch.pattern.rectangular": "pattern.rectangular",
    "sketch.offset": "offset",
    "sketch.move": "move",  # chunk 6b item F8 (decision 208, S44): Move/Copy ends as every other tool does
}


@pytest.mark.parametrize("command", list(NOTHING))
def test_enter_with_nothing_picked_ends_the_tool(command, window, canvas, session, qtbot):
    """Reference, Mechanics shared by every tool: Enter with nothing typed ends the tool. Nothing picked is no refused value, so
    decision 205 leaves it: the road it had."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    start_tool(window, canvas, qtbot, command)
    assert ed.tool_id == NOTHING[command]
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None, f"Enter with nothing picked kept {command}"
