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

from tests.ui.sketch.conftest import CTRL, LEFT, at, click, full_status, key, settle
from tests.ui.sketch.test_chunk6b_refusals import line_drawn, line_shown, start_tool
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk4_command_line import strip, turn_on
from tests.ui.sketch.test_sketch_chunk5_move import dialogs
from tests.ui.sketch.test_sketch_chunk5_status import EMPTY, rectangle_sketch, text_shown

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
    bar = strip(window)
    qtbot.mouseClick(bar.field, LEFT)
    assert QApplication.focusWidget() is bar.field
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool_id == "mirror" and dialogs(window).active_widget is dialog, "Enter in the strip ended Mirror on a refusal"
    assert full_status(window).startswith("Pick the mirror line"), full_status(window)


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
    typed_in(qtbot, field, "2")
    settle(qtbot, canvas)
    assert text_shown(window, qtbot, empty, False), f"the refusal stayed beside a valid value: {full_status(window)!r}"
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and ed.sketch.to_params() != before, "Enter on a valid factor did not scale"


def test_enter_on_a_valid_dialog_still_makes_it_and_ends_the_tool(window, canvas, session, qtbot):
    """What Enter is for: Offset with a distance that reads, from the canvas."""
    ed, _empty = rectangle_sketch(window, canvas, session, qtbot)
    dialog, field, _reason = offset_ready(window, canvas, session, qtbot)
    typed_in(qtbot, field, "5")
    settle(qtbot, canvas)
    click(qtbot, canvas, at(canvas, session, *EMPTY))
    count = len(ed.sketch.entities)
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and len(ed.sketch.entities) > count, "Enter did not make the offset"
