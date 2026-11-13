"""Phase 2 chunk 5 item 5b on the real window: Offset (reference 6.5, 11, 14.13; departures 40 and 42; U21,
U41). QTest key presses, clicks and moves on the canvas, typing into the dialog's focused field, clicks on the
dialog's buttons and a press-drag of the grip, never the real pointer; the verdicts from screen grabs. The
geometry in detail is ``tests/unit/sketch/test_offset.py``'s and the goldens'."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.badges import badge_rects
from jjcad.core.sketch.model import SketchError
from tests.ui.sketch.conftest import (
    LEFT,
    at,
    click,
    grab_canvas,
    has_colour_near,
    is_background,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk2 import is_accent
from tests.ui.sketch.test_sketch_chunk3_dimensions import is_dimension_grey, painter, text_pixels
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
from tests.ui.sketch.test_sketch_chunk5_fillet import is_grip_amber
from tests.ui.sketch.test_sketch_window_fits_screen import shown_whole
from tests.unit.sketch.conftest import rectangle

CTRL = Qt.KeyboardModifier.ControlModifier
CORNERS = ((-30, -12.5), (30, -12.5), (30, 17.5), (-30, 17.5))  # the 60 x 30 test rectangle


def dialogs(window):
    return window.region("command_dialogs")


def offset_dialog(window):
    widget = dialogs(window).active_widget
    assert widget is not None and widget.objectName() == "offset_dialog", widget
    return widget


def start_offset(window, canvas, session, qtbot):
    """A 60 x 30 rectangle from (-30, -12.5), then O (reference 11): the dialog opens and the tool waits for a curve."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, -30, -12.5, 60, 30)  # L1 bottom, L2 right, L3 top, L4 left
    ed.commit("Test rectangle")
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_O)
    QApplication.instance().processEvents()
    assert ed.tool_id == "offset"
    return ed


def corner_pixels(image, ratio, canvas, session, d: float, predicate=is_sketch_blue) -> list[bool]:
    """Whether each projected corner of the rectangle offset outward by ``d`` shows ``predicate``'s colour."""
    out = []
    for x, y in CORNERS:
        sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1)
        out.append(has_colour_near(image, ratio, at(canvas, session, x + sx * d, y + sy * d), predicate, 1))
    return out


def test_offset_a_rectangle_by_o_one_side_cursor_outside_type_5_ok_draws_the_loop_the_badge_and_the_dimension_and_undo_removes_all(window, canvas, session, qtbot):
    ed = start_offset(window, canvas, session, qtbot)
    dialog = offset_dialog(window)
    assert dialog.direction.currentText() == "One Side" and dialog.curves.text() == "Select a curve"
    click(qtbot, canvas, at(canvas, session, 0, -12.5))  # the bottom line: the whole loop is selected (6.5)
    assert set(ed.selection) == {"L1", "L2", "L3", "L4"} and dialog.curves.text() == "4 curves (a closed chain)"
    move_to(canvas, at(canvas, session, 0, -30))  # the cursor outside: the preview lies outside and follows the cursor's distance
    settle(qtbot, canvas, 3)
    assert ed.tool.side == 1 and ed.tool.preview and abs(float(dialog.distance.text()) - 17.5) < 0.3  # the cursor's distance, to the whole pixel the move landed on (KB B6)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 0, -30), lambda rgb: not is_background(rgb), 2), "no preview under the cursor"
    assert QApplication.focusWidget() is dialog.distance  # the field took the keyboard on the pick
    type_text(qtbot, "5")
    assert ed.tool.distance == 5.0 and dialog.distance.text() == "5"
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None  # one-shot: OK closes the dialog and the tool (14.2)
    s = ed.sketch
    link = next(c for c in s.constraints.values() if c.type == "offset")
    (dimension,) = s.dimensions.values()
    assert dimension.refs == [link.id] and dimension.value == 5.0 and dimension.expr == "5"
    move_to(canvas, at(canvas, session, -60, 40))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert all(corner_pixels(image, ratio, canvas, session, 5.0)), "the copy's corners are not drawn 5 mm out"
    (box,) = painter(window).badge_boxes[link.id]  # where the painter drew it (clear of the dimension's text, chunk 6b item F21)
    anchor = next(a for a, _r in badge_rects(s, painter(window)._project) if a.constraint_id == link.id)
    assert anchor.badge == "offset" and has_colour_near(image, ratio, box.center().toPoint(), is_dimension_grey, 6), "no offset badge pixels"
    assert painter(window).text_for(dimension) == "5" and text_pixels(image, ratio, painter(window).dimension_boxes[dimension.id]) >= 8
    undo_before = len(session.document.undo_stack) if hasattr(session.document, "undo_stack") else None
    key(qtbot, window, Qt.Key.Key_Z, CTRL)  # Ctrl+Z: the copies, the link and the dimension go in one step
    settle(qtbot, canvas, 3)
    assert set(ed.sketch.entities) == {"L1", "L2", "L3", "L4"} and not ed.sketch.dimensions
    assert not any(c.type == "offset" for c in ed.sketch.constraints.values())
    image, ratio = grab_canvas(window, canvas)
    assert not any(corner_pixels(image, ratio, canvas, session, 5.0)), "a copy corner is still drawn after undo"
    del undo_before


def choose_direction(qtbot, dialog, label: str) -> None:
    """The Direction list by a real press, the arrow keys and Return (KB B17: a click on the open list is swallowed)."""
    combo = dialog.direction
    qtbot.mousePress(combo, LEFT)
    view = combo.view()
    qtbot.waitUntil(lambda: view.isVisible(), timeout=3000)
    QTest.qWait(250)
    target = next(i for i in range(combo.count()) if combo.itemText(i) == label)
    for _ in range(abs(target - combo.currentIndex())):
        QTest.keyClick(view, Qt.Key.Key_Down if target > combo.currentIndex() else Qt.Key.Key_Up)
    QTest.keyClick(view, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: not view.isVisible(), timeout=3000)
    QApplication.instance().processEvents()


def test_the_preview_takes_the_cursors_side_the_grip_drags_the_distance_two_sides_previews_both_and_cancel_leaves_nothing(window, canvas, session, qtbot):
    ed = start_offset(window, canvas, session, qtbot)
    dialog = offset_dialog(window)
    click(qtbot, canvas, at(canvas, session, 0, -12.5))
    move_to(canvas, at(canvas, session, 0, -2.5))  # inside the rectangle: the preview lies inside
    settle(qtbot, canvas, 3)
    assert ed.tool.side == -1 and ed.tool.preview
    inner = [e for e in ed.tool.preview if e.type == "line"]
    assert min(e.start[1] for e in inner) > -12.5
    move_to(canvas, at(canvas, session, 0, -22.5))  # outside, 10 mm off: the preview follows
    settle(qtbot, canvas, 3)
    assert ed.tool.side == 1 and abs(float(dialog.distance.text()) - 10.0) < 0.3  # the cursor's distance, to the pixel (KB B6)
    grip = painter(window).grip_rects.get("distance")
    assert grip is not None, "no distance grip drawn"
    centre = grip.center().toPoint()
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, centre, is_grip_amber, 1), "the grip's pixels are not there"
    target = at(canvas, session, 0, -26.5)  # 14 mm off the bottom line (at 15 the inner loop of this 30 mm tall rectangle has no height)
    qtbot.mousePress(canvas, LEFT, Qt.KeyboardModifier.NoModifier, centre)
    for i in range(1, 6):
        p = centre + (target - centre) * i / 5
        move_to(canvas, QPoint(round(p.x()), round(p.y())), LEFT)
    qtbot.mouseRelease(canvas, LEFT, Qt.KeyboardModifier.NoModifier, target)
    settle(qtbot, canvas, 3)
    assert abs(ed.tool.distance - 14.0) < 0.5 and abs(float(dialog.distance.text()) - 14.0) < 0.5  # the grip set the distance
    move_to(canvas, at(canvas, session, 0, -40))
    settle(qtbot, canvas, 2)
    assert abs(ed.tool.distance - 14.0) < 0.5  # a dragged distance no longer follows the cursor
    choose_direction(qtbot, dialog, "Two Sides")
    assert ed.tool.mode == "two" and len(ed.tool.preview) == 8  # a loop each side
    qtbot.mouseClick(dialog.flip, LEFT)
    QApplication.instance().processEvents()
    assert ed.tool.side == -1  # Flip: the other side
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None
    assert set(ed.sketch.entities) == {"L1", "L2", "L3", "L4"} and not ed.sketch.dimensions  # Cancel leaves nothing


def test_a_half_typed_offset_distance_is_explained_as_soon_as_it_is_typed_and_the_message_goes_when_it_reads(window, canvas, session, qtbot):
    """Decision 65 (Dwayne, 2026-10-27): Offset explains a half-typed value as soon as it is typed, as the other five
    modify dialogs do, not only at OK. O, a click on the rectangle, "d" typed into Offset position (it has the
    keyboard): the message line reads the same plain-English reason OK gives, at once, drawn beside OK (decision 63);
    Backspace and "5": the line goes. Keys go to the field that holds the keyboard; the verdicts are screen grabs."""
    ed = start_offset(window, canvas, session, qtbot)
    dialog = offset_dialog(window)
    click(qtbot, canvas, at(canvas, session, 0, -12.5))  # the bottom line: the loop
    move_to(canvas, at(canvas, session, 0, -30))
    settle(qtbot, canvas, 3)
    assert QApplication.focusWidget() is dialog.distance
    with pytest.raises((SketchError, ValueError)) as caught:
        ed.evaluate_text("d", "mm")
    reason = str(caught.value)
    assert reason, "the expression error has no text"
    type_text(qtbot, "d")
    settle(qtbot, canvas)
    assert dialog.message.text() == reason, f"typing 'd' showed '{dialog.message.text()}', not OK's reason '{reason}'"
    assert shown_whole(window, dialog.message) and lit(grab(window, dialog.message)) > 20, "the reason is not drawn in view"
    assert ed.tool is not None and dialogs(window).active_widget is dialog  # nothing made: the dialog stays
    focused_key(qtbot, Qt.Key.Key_Backspace)
    type_text(qtbot, "5")
    settle(qtbot, canvas)
    assert dialog.message.text() == "" and not dialog.message.isVisible(), "the reason stayed after the value read"
    assert ed.tool.distance == 5.0
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)


def test_a_click_on_the_distance_grip_over_another_curve_picks_that_curve(window, canvas, session, qtbot):
    """Decision 71 (Dwayne, 2026-10-27; session 8c's (jjjjjj)): a press on Offset's grip let go without a drag is a
    click, and picks the curve under it, as Move/Copy's is (KB B20). Two lines 10 mm apart: the upper one picked and
    10 typed with the cursor below puts the grip on the lower one; a click on the grip picks the lower line, drawn
    selected. Before the fix the release only let the grip go and the upper line stayed picked."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line((-30.0, 2.5), (30.0, 2.5))  # L1
    ed.sketch.add_line((-30.0, -7.5), (30.0, -7.5))  # L2: where L1's offset 10 mm down lies
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_O)
    QApplication.instance().processEvents()
    dialog = offset_dialog(window)
    click(qtbot, canvas, at(canvas, session, 12.5, 2.5))  # L1
    move_to(canvas, at(canvas, session, 12.5, -20))  # the cursor below: the offset goes down
    settle(qtbot, canvas, 3)
    assert ed.tool.chain_id == "L1" and QApplication.focusWidget() is dialog.distance
    type_text(qtbot, "10")
    move_to(canvas, at(canvas, session, -45, -30))  # off both lines, still below
    settle(qtbot, canvas, 3)
    grip = painter(window).grip_rects.get("distance")
    assert grip is not None, "no distance grip drawn"
    centre = grip.center().toPoint()
    assert abs(centre.y() - at(canvas, session, 0, -7.5).y()) <= 1, "the grip is not on the lower line"
    move_to(canvas, centre)
    qtbot.mouseClick(canvas, LEFT, Qt.KeyboardModifier.NoModifier, centre)  # a press on the grip, let go without a drag
    settle(qtbot, canvas)
    assert ed.tool.chain_id == "L2", f"the click on the grip picked {ed.tool.chain_id}, not the line under it"
    move_to(canvas, at(canvas, session, -45, -30))
    settle(qtbot, canvas, 3)
    assert ed.selection == ["L2"] and dialog.curves.text() == "1 curve"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, -20, -7.5), is_accent, 1), "the lower line is not drawn selected"
    assert not has_colour_near(image, ratio, at(canvas, session, -20, 2.5), is_accent, 1), "the upper line is still drawn selected"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)


def test_a_press_on_the_distance_grip_moved_2_px_is_a_click_that_picks_and_6_px_drags_the_distance(window, canvas, session, qtbot):
    """Decision 83 (Dwayne, 2026-10-28; session 8d's (qqqqqq)): a grip's drag starts only once the pointer has moved
    more than the click slop (3 px) from the press, so a real click on the grip, whose hand moves 1 to 3 px, leaves the
    distance as it was and picks the line under the grip (decision 71); 6 px drags it. Before the fix every move while
    a grip was held went to the grip, so the 2 px changed the distance before the click picked."""
    none = Qt.KeyboardModifier.NoModifier
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line((-30.0, 2.5), (30.0, 2.5))  # L1
    ed.sketch.add_line((-30.0, -7.5), (30.0, -7.5))  # L2: where L1's offset 10 mm down lies
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_O)
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, 12.5, 2.5))  # L1
    move_to(canvas, at(canvas, session, 12.5, -20))  # the cursor below: the offset goes down
    settle(qtbot, canvas, 3)
    type_text(qtbot, "10")
    move_to(canvas, at(canvas, session, -45, -30))
    settle(qtbot, canvas, 3)
    centre = painter(window).grip_rects["distance"].center().toPoint()
    nudge = centre + QPoint(0, 2)  # a hand's 2 px down, within the click slop
    move_to(canvas, centre)
    qtbot.mousePress(canvas, LEFT, none, centre)
    move_to(canvas, nudge, LEFT)
    assert ed.tool.distance == 10.0, f"2 px with the grip held moved the distance to {ed.tool.distance}"
    qtbot.mouseRelease(canvas, LEFT, none, nudge)
    settle(qtbot, canvas)
    assert ed.tool.chain_id == "L2" and ed.tool.distance == 10.0, (ed.tool.chain_id, ed.tool.distance)  # a click: it picked the line under the grip
    move_to(canvas, at(canvas, session, -45, -30))
    settle(qtbot, canvas, 3)
    centre = painter(window).grip_rects["distance"].center().toPoint()  # now on L2's offset, 10 mm below it
    mm = 100.0 / (at(canvas, session, 50.0, 0.0).x() - at(canvas, session, -50.0, 0.0).x())  # millimetres per pixel
    move_to(canvas, centre)
    qtbot.mousePress(canvas, LEFT, none, centre)
    move_to(canvas, centre + QPoint(0, 6), LEFT)  # 6 px: past the click slop, the grip's drag
    qtbot.mouseRelease(canvas, LEFT, none, centre + QPoint(0, 6))
    settle(qtbot, canvas)
    assert ed.tool.chain_id == "L2" and abs(ed.tool.distance - (10.0 + 6 * mm)) <= 1.5 * mm, (ed.tool.distance, mm)
    qtbot.mouseClick(offset_dialog(window).cancel_button, LEFT)
    settle(qtbot, canvas)
