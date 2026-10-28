"""Phase 2 chunk 5 item 4 on the real window: Fillet (reference 6.1, 14.2;
correction A of 2026-10-24, U35; API 1.10 grips). QTest presses, moves,
releases and key clicks on the canvas, the Modify panel's button (scrolled
into view by real clicks on the row's scroll bar on a small screen) and the
focused Radius box, never the real pointer; the verdicts from screen grabs.
The geometry in detail is ``tests/unit/sketch/test_fillet.py``'s."""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from tests.ui.sketch.conftest import (
    LEFT,
    arc_point,
    at,
    click,
    editor,
    full_status,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk2 import is_accent
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter, text_pixels
from tests.ui.sketch.test_sketch_chunk3_tool_boxes import open_boxes
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, is_box_background, type_text
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button
from tests.unit.sketch.conftest import rectangle

AWAY = (-45.0, 30.0)  # a cursor place off every curve


def is_grip_amber(rgb) -> bool:
    r, g, b = rgb
    return r >= 200 and g >= 150 and b <= 140 and r > b + 80


def start_fillet(window, canvas, session, qtbot):
    """A 60 x 30 rectangle from (-30, -12.5), then the Modify panel's Fillet button (it has no key, reference 11)."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, -30, -12.5, 60, 30)  # L1 bottom, L2 right, L3 top, L4 left
    ed.commit("Test rectangle")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(modify_button(window, "sketch.fillet"), LEFT)
    QApplication.instance().processEvents()
    assert ed.tool_id == "fillet"
    return ed


def arc_drawn(image, ratio, canvas, session, centre, radius, angles) -> bool:
    return all(has_colour_near(image, ratio, arc_point(canvas, session, centre, radius, math.radians(a)), is_sketch_blue, 1) for a in angles)


def test_fillet_rounds_a_corner_at_the_typed_radius_then_the_next_pair_at_once_and_enter_ends_it(window, canvas, session, qtbot):
    ed = start_fillet(window, canvas, session, qtbot)
    click(qtbot, canvas, at(canvas, session, 15, -12.5))  # the bottom line
    click(qtbot, canvas, at(canvas, session, 30, 2.5))  # the right line: the fillet waits with the Radius box open
    type_text(qtbot, "5")
    focused_key(qtbot, Qt.Key.Key_Return)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert arc_drawn(image, ratio, canvas, session, (25, -7.5), 5, (-80, -65, -25, -10)), "no R5 arc at the bottom right corner"
    assert not has_colour_near(image, ratio, at(canvas, session, 30, -12.5), is_sketch_blue, 1)  # the corner itself is gone
    (radius,) = [d for d in ed.sketch.dimensions.values() if d.type == "radius"]
    assert painter(window).text_for(radius) == "R5" and text_pixels(image, ratio, painter(window).dimension_boxes[radius.id]) >= 10
    assert ed.tool_id == "fillet"  # the tool stays (correction A, U35)
    click(qtbot, canvas, at(canvas, session, 30, 7.5))  # the right line again, near the top corner
    click(qtbot, canvas, at(canvas, session, 15, 17.5))  # the top line: filleted at once with the carried 5 mm
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert arc_drawn(image, ratio, canvas, session, (25, 12.5), 5, (10, 25, 65, 80)), "the next pair was not rounded at once"
    assert not has_colour_near(image, ratio, at(canvas, session, 30, 17.5), is_sketch_blue, 1)
    assert sorted(d.value for d in ed.sketch.dimensions.values() if d.type == "radius") == [5.0, 5.0]
    assert ed.tool_id == "fillet"
    key(qtbot, window, Qt.Key.Key_Return)  # Enter with nothing pending ends it
    assert ed.tool is None


def test_the_radius_grip_drags_the_pending_fillet_enter_makes_it_and_esc_drops_a_pending_pair(window, canvas, session, qtbot):
    ed = start_fillet(window, canvas, session, qtbot)
    click(qtbot, canvas, at(canvas, session, 15, -12.5))
    click(qtbot, canvas, at(canvas, session, 30, 2.5))  # pending at the first radius: a fifth of the 30 mm side
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    grip = painter(window).grip_rects.get("radius")
    assert grip is not None, "no radius grip drawn"
    centre = grip.center().toPoint()
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, centre, is_grip_amber, 1), "the grip's pixels are not there"
    k = 1 - 1 / math.sqrt(2)  # an R r arc in this corner has its middle at (30 - r k, -12.5 + r k)
    first = ed.tool.radius
    target_r = first + 4.0
    target = at(canvas, session, 30 - target_r * k, -12.5 + target_r * k)
    move_to(canvas, centre)
    qtbot.mousePress(canvas, LEFT, Qt.KeyboardModifier.NoModifier, centre)
    for i in range(1, 6):
        p = centre + (target - centre) * i / 5
        move_to(canvas, QPoint(round(p.x()), round(p.y())), LEFT)
    qtbot.mouseRelease(canvas, LEFT, Qt.KeyboardModifier.NoModifier, target)
    settle(qtbot, canvas, 3)
    dragged = ed.tool.radius
    assert abs(dragged - target_r) < 1.0 and dragged > first + 2, (first, dragged)  # the grip followed the pointer along the bisector
    focused_key(qtbot, Qt.Key.Key_Return)  # Enter (in the Radius box, nothing typed) makes the pending pair at the dragged radius
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    (radius,) = [d for d in ed.sketch.dimensions.values() if d.type == "radius"]
    assert radius.value == dragged and ed.tool_id == "fillet"
    image, ratio = grab_canvas(window, canvas)
    assert arc_drawn(image, ratio, canvas, session, (30 - dragged, -12.5 + dragged), dragged, (-80, -65, -25, -10))
    entities = len(ed.sketch.entities)
    click(qtbot, canvas, at(canvas, session, -30, 2.5))  # the left line
    click(qtbot, canvas, at(canvas, session, -15, 17.5))  # the top line: filleted at once with the carried radius
    assert len(ed.sketch.entities) == entities + 1
    click(qtbot, canvas, at(canvas, session, -15, -12.5))  # the bottom line, then Esc before the second pick
    key(qtbot, window, Qt.Key.Key_Escape)
    assert ed.tool is None and len(ed.sketch.entities) == entities + 1


def test_a_refused_radius_keeps_the_pending_pair_and_its_radius_box_and_the_next_radius_makes_the_fillet(window, canvas, session, qtbot):
    """Decision 77(a) (Dwayne, 2026-10-27; decision 55's explore pass, finding 1): a typed radius the editor refuses
    keeps the picked pair and its Radius box, as a zero radius does (U49: only Esc drops a pending fillet); the refusal
    shows in the status bar; the next typed radius and Enter make the fillet. Before the fix ``FilletTool._make``
    cleared the pair before ``editor.fillet`` refused, so the box went, the next radius went nowhere and Enter ended
    the tool. Keys go to the widget that holds the keyboard; the verdicts are screen grabs."""
    ed = start_fillet(window, canvas, session, qtbot)
    click(qtbot, canvas, at(canvas, session, 15, -12.5))  # the bottom line
    click(qtbot, canvas, at(canvas, session, 30, 2.5))  # the right line: the fillet waits with the Radius box open
    type_text(qtbot, "1000")
    focused_key(qtbot, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert "does not fit" in full_status(window), full_status(window)
    assert ed.tool_id == "fillet" and ed.tool.second is not None, "the refused radius dropped the pending pair"
    (box,) = open_boxes(window).values()
    top_left = box.mapTo(window, QPoint(0, 0))
    shot = window.screen().grabWindow(window.winId(), top_left.x(), top_left.y(), box.width(), box.height()).toImage()
    field = sum(is_box_background((c.red(), c.green(), c.blue())) for c in (shot.pixelColor(x, y) for x in range(shot.width()) for y in range(shot.height())))
    assert field >= 0.5 * shot.width() * shot.height(), f"the Radius box is not drawn ({field} of {shot.width() * shot.height()} pixels are the field's)"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, at(canvas, session, 15, -12.5), is_accent, 1), "the first curve is no longer drawn picked"
    assert has_colour_near(image, ratio, at(canvas, session, 30, -10), is_sketch_blue, 1), "the corner was changed by a refused radius"
    focused_key(qtbot, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)  # the box keeps the keyboard: the next radius
    type_text(qtbot, "5")
    focused_key(qtbot, Qt.Key.Key_Return)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    (radius,) = [d for d in ed.sketch.dimensions.values() if d.type == "radius"]
    assert radius.value == 5.0 and ed.tool_id == "fillet"
    image, ratio = grab_canvas(window, canvas)
    assert arc_drawn(image, ratio, canvas, session, (25, -7.5), 5, (-80, -65, -25, -10)), "no R5 arc after the refused radius"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_a_press_on_the_radius_grip_moved_2_px_leaves_the_radius_and_6_px_drags_it(window, canvas, session, qtbot):
    """Decision 83 (Dwayne, 2026-10-28; session 8d's (qqqqqq)): the radius grip drags only once the pointer has moved
    more than the click slop (3 px) from the press; a press with a hand's 2 px of movement is a click, which leaves
    the pending pair and its radius as they were (U49, decision 82). Before the fix every move while the grip was held
    went to the grip."""
    none = Qt.KeyboardModifier.NoModifier
    ed = start_fillet(window, canvas, session, qtbot)
    click(qtbot, canvas, at(canvas, session, 15, -12.5))
    click(qtbot, canvas, at(canvas, session, 30, 2.5))  # pending at the first radius
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    first = ed.tool.radius
    centre = painter(window).grip_rects["radius"].center().toPoint()
    nudge = centre + QPoint(-2, 0)  # a hand's 2 px, within the click slop
    move_to(canvas, centre)
    qtbot.mousePress(canvas, LEFT, none, centre)
    move_to(canvas, nudge, LEFT)
    assert ed.tool.radius == first, f"2 px with the grip held moved the radius from {first} to {ed.tool.radius}"
    qtbot.mouseRelease(canvas, LEFT, none, nudge)
    settle(qtbot, canvas)
    assert ed.tool.radius == first and ed.tool.second is not None, (ed.tool.radius, ed.tool.second)  # still pending, as it was
    move_to(canvas, centre)
    qtbot.mousePress(canvas, LEFT, none, centre)
    move_to(canvas, centre + QPoint(-6, 0), LEFT)  # 6 px: past the click slop, the grip's drag
    qtbot.mouseRelease(canvas, LEFT, none, centre + QPoint(-6, 0))
    settle(qtbot, canvas)
    assert ed.tool.radius > first + 0.5 and ed.tool.second is not None, (first, ed.tool.radius)  # outwards along the bisector: a larger radius
    key(qtbot, window, Qt.Key.Key_Escape)
