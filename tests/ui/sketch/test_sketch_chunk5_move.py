"""Phase 2 chunk 5 item 9 on the real window: Move/Copy (reference 6.7, 14.2, 14.14; U40, U64; P20; decision 39;
departures 40 to 42). QTest key presses, clicks and press-drags on the canvas (a window box for the selection, the
manipulator's X arrow and ring dragged), clicks on the dialog's check box, list and OK, never the real pointer; the
verdicts from screen grabs and the status bar's full text. The model in detail is ``tests/unit/sketch/test_move.py``'s."""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFormLayout

from jjcad.core.sketch.dimension_display import value_text
from jjcad.plugins.sketch.move_tools import ARROW_PIXELS, RING_GRIP_ANGLE, RING_PIXELS
from jjcad.plugins.sketch.pattern_tools import pattern_params
from tests.ui.sketch.conftest import (
    typed_line,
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
    pixel,
    settle,
    start_sketch_on_xy,
    typed,
    typed_circle,
    typed_rectangle,
    typed_dimension,
)
from tests.ui.sketch.test_sketch_chunk3_dimensions import painter
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk5_fillet import is_grip_amber
from tests.unit.sketch.test_pattern import rect

NONE = Qt.KeyboardModifier.NoModifier
RECT = (-45.0, -12.0, 20.0, 15.0)  # x, y, width, height: L1 bottom, L2 right, L3 top, L4 left
AWAY = (-60.0, 40.0)


def dialogs(window):
    return window.region("command_dialogs")


def side_mids(x: float, y: float, w: float, h: float):
    """The midpoints of a rectangle's four sides, 2.5 mm off the grid lines (KB B6)."""
    return [(x + w / 2 + 2.5, y), (x + w, y + h / 2 + 2.5), (x + w / 2 + 2.5, y + h), (x, y + h / 2 + 2.5)]


def visible_labels(dialog) -> list[str]:
    form = dialog.form
    return [form.itemAt(i, QFormLayout.ItemRole.LabelRole).widget().text() for i in range(form.rowCount()) if form.isRowVisible(i)]


def choose_move_type(qtbot, dialog, label: str) -> None:
    """The Move Type list by a real press, the arrow keys and Return (KB B17: a click on the open list is swallowed)."""
    combo = dialog.move_type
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


def press_drag(qtbot, canvas, start: QPoint, points: list[QPoint]) -> None:
    """A press at ``start``, moves through ``points`` with the button held, a release at the last."""
    move_to(canvas, start)
    qtbot.mousePress(canvas, LEFT, NONE, start)
    for p in points:
        move_to(canvas, p, LEFT)
    qtbot.mouseRelease(canvas, LEFT, NONE, points[-1])
    settle(qtbot, canvas, 3)


def test_create_copy_of_a_rectangle_by_a_drag_of_the_x_arrow_by_real_input_leaves_the_original_and_draws_the_copy(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    typed_rectangle(session, *RECT)  # a typed step (item E5d)
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_M)  # Move/Copy's key (reference 11; departure 40's alias is M too)
    assert ed.tool_id == "move"
    dialog = dialogs(window).active_widget
    assert dialog is not None and dialog.objectName() == "move_dialog"
    assert visible_labels(dialog) == ["Move Object", "Move Type", "Set Pivot", "X Distance", "Y Distance", "Angle", "Create Copy"]  # Free Move's rows (6.7)
    assert dialog.move_type.currentText() == "Free Move" and dialog.objects.isChecked() and dialog.objects.text() == "Select"
    assert painter(window).grip_rects == {}  # no manipulator before a selection
    for m in side_mids(*RECT):
        click(qtbot, canvas, at(canvas, session, *m))
    assert sorted(ed.tool.objects) == ["L1", "L2", "L3", "L4"] and dialog.objects.text() == "4 selected"
    assert dialog.pivot.text() == "The centre of the selection" and dialog.fields["dx"].text() == "0"
    qtbot.mouseClick(dialog.copy_box, LEFT, NONE, QPoint(8, dialog.copy_box.height() // 2))  # the box's indicator (the row has no text of its own)
    assert ed.tool.copy and dialog.copy_box.isChecked()
    settle(qtbot, canvas, 3)
    grips = painter(window).grip_rects
    assert set(grips) == {"x", "y", "ring"}, grips
    x_grip = grips["x"].center().toPoint()
    hub = at(canvas, session, *ed.tool.hub())
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, x_grip, is_grip_amber, 1), "the X arrow's grip is not drawn"
    assert has_colour_near(image, ratio, QPoint(hub.x() + (x_grip.x() - hub.x()) // 4, hub.y()), is_grip_amber, 1), "the X arrow's shaft is not drawn"
    assert has_colour_near(image, ratio, QPoint(hub.x() + round(RING_PIXELS), hub.y()), is_grip_amber, 1), "the ring is not drawn"
    target = QPoint(x_grip.x() + 100, x_grip.y())
    press_drag(qtbot, canvas, x_grip, [x_grip + (target - x_grip) * i / 5 for i in range(1, 6)])
    dx = ed.tool.dx
    mm = 100.0 / (at(canvas, session, 50.0, 0.0).x() - at(canvas, session, -50.0, 0.0).x())  # millimetres per pixel, measured over 100 mm
    assert abs(dx - 100 * mm) <= 2 * mm and ed.tool.dy == 0.0 and ed.tool.angle == 0.0, (dx, mm)  # the tip followed the pointer along X
    assert dialog.fields["dx"].text() == value_text(dx, "mm") and len(ed.tool.preview) == 4  # the field follows the drag
    assert painter(window).grip_rects["x"].center().toPoint().x() - x_grip.x() in range(98, 103)  # the manipulator moved with the preview
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None  # one-shot: OK closes the dialog and the tool (14.2)
    s = ed.sketch
    assert len([e for e in s.entities.values() if e.type == "line"]) == 8 and s.entities["L1"].start == (RECT[0], RECT[1])  # the original stays
    assert full_status(window).startswith("Copied 4 objects"), full_status(window)
    copies = [e for i, e in s.entities.items() if i not in ("L1", "L2", "L3", "L4")]
    assert sorted(round(e.start[0] - dx, 6) for e in copies) == sorted(round(s.entities[i].start[0], 6) for i in ("L1", "L2", "L3", "L4"))  # the copy dx to the right
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for m in side_mids(*RECT):
        assert has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1), f"the original's side at {m} is gone"
    for m in side_mids(RECT[0] + dx, RECT[1], RECT[2], RECT[3])[1:3]:
        assert has_colour_near(image, ratio, at(canvas, session, *m), is_sketch_blue, 1), f"no copy side drawn at {m}"


def test_rotate_a_slot_30_degrees_by_a_drag_of_the_ring_by_real_input_turns_it_and_the_status_bar_names_the_dropped_horizontal(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    # the slot straight_slot builds, by the Slot's typed step (its sides, caps and construction centreline L3), then
    # the centreline made Horizontal, its length and a cap's radius dimensioned
    typed(session, "sketch.slot", {"points": [{"at": [-20.0, -5.0]}, {"at": [20.0, -5.0]}, {"at": [20.0, 0.0]}]})
    ids = sorted(ed.sketch.entities)
    centreline = next(eid for eid, e in ed.sketch.entities.items() if e.linetype == "construction")
    typed(session, "sketch.constraint.horizontal_vertical", {"refs": [centreline]})
    typed_dimension(session, "distance", [f"{centreline}.start", f"{centreline}.end"])
    typed_dimension(session, "radius", [next(eid for eid, e in ed.sketch.entities.items() if e.type == "arc")])
    settle(qtbot, canvas, 3)
    drag(qtbot, canvas, at(canvas, session, -32.0, 5.0), at(canvas, session, 32.0, -15.0))  # a window box round the whole slot
    assert sorted(ed.selection) == sorted(ids), ed.selection
    key(qtbot, window, Qt.Key.Key_M)
    assert ed.tool_id == "move" and ed.tool.objects == ed.tool.objects and len(ed.tool.objects) == 5
    dialog = dialogs(window).active_widget
    assert dialog is not None and dialog.objects.text() == "5 selected"
    choose_move_type(qtbot, dialog, "Rotate")
    assert ed.tool.move_type == "rotate" and visible_labels(dialog) == ["Move Object", "Move Type", "Set Pivot", "Angle", "Create Copy"]
    settle(qtbot, canvas, 3)
    grips = painter(window).grip_rects
    assert set(grips) == {"ring"}, grips  # Rotate shows the ring alone
    hub_mm = ed.tool.hub()
    assert hub_mm == (0.0, -5.0)  # the centre of the selection
    hub = at(canvas, session, *hub_mm)
    ring_grip = grips["ring"].center().toPoint()
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, ring_grip, is_grip_amber, 1), "the ring's grip is not drawn"
    assert has_colour_near(image, ratio, QPoint(hub.x() - round(RING_PIXELS), hub.y()), is_grip_amber, 1), "the ring is not drawn"
    radius = RING_PIXELS * ed.tool.mm_per_pixel()
    bottom = QPoint(hub.x(), hub.y() + round(RING_PIXELS))  # the ring's lowest point, no grip there: the ring is grabbed anywhere round it
    path = [at(canvas, session, hub_mm[0] + radius * math.cos(a), hub_mm[1] + radius * math.sin(a)) for a in (math.radians(d) for d in (-85, -78, -70, -63, -60))]
    press_drag(qtbot, canvas, bottom, path)  # from the bottom of the ring (-90 degrees) round to -60: a 30 degree turn
    turned = math.degrees(ed.tool.angle)
    assert 28.0 < turned < 32.0, turned
    assert abs(float(dialog.fields["angle"].text()) - turned) < 0.05 and len(ed.tool.preview) == 5  # the Angle field follows the ring
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None
    status = full_status(window)
    assert status.startswith("Rotated 5 objects") and "removed the Horizontal constraint on the third line" in status, status  # departure 41, U40
    s = ed.sketch
    assert not any(c.type == "horizontal" for c in s.constraints.values()) and sum(c.type == "tangent" for c in s.constraints.values()) == 4
    line = s.entities["L3"]
    assert math.isclose(math.degrees(math.atan2(line.end[1] - line.start[1], line.end[0] - line.start[0])), turned, abs_tol=1e-6)
    a = math.radians(turned)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for x, y in ((25.0, 0.0), (0.0, 5.0), (0.0, -5.0)):  # the right cap's tip and the two sides' middles, relative to the centre, turned
        turned_point = (hub_mm[0] + x * math.cos(a) - y * math.sin(a), hub_mm[1] + x * math.sin(a) + y * math.cos(a))
        assert has_colour_near(image, ratio, at(canvas, session, *turned_point), is_sketch_blue, 1), f"the slot is not drawn at {turned_point}"
    assert not has_colour_near(image, ratio, at(canvas, session, 25.0, -5.0), is_sketch_blue, 1), "the slot is still drawn where it was"


def held_line(qtbot, window, canvas, session):
    """A level line (-45, 5) to (-25, 5) held 5 mm above the origin by a vertical dimension (X15), Move/Copy on it,
    Translate, Y Distance 12.5 typed: a move its constraints refuse, the preview 12.5 mm up."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    typed_line(session, (-45.0, 5.0), (-25.0, 5.0))  # typed steps (item E5f): the line, then its dimension
    typed(session, "sketch.dimension", {"type": "distance_y", "refs": ["origin", "L1.start"], "value": "5"})
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_M)
    click(qtbot, canvas, at(canvas, session, -32.5, 5.0))
    dialog = dialogs(window).active_widget
    choose_move_type(qtbot, dialog, "Translate")
    type_field(qtbot, dialog, "dy", "12.5")
    settle(qtbot, canvas, 3)
    return ed, dialog


def type_field(qtbot, dialog, name: str, text: str) -> None:
    qtbot.mouseClick(dialog.fields[name], LEFT)
    focused_key(qtbot, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    type_text(qtbot, text)
    QApplication.instance().processEvents()


def drawn_at(window, canvas, session, x: float, y: float) -> bool:
    image, ratio = grab_canvas(window, canvas)
    return has_colour_near(image, ratio, at(canvas, session, x, y), is_sketch_blue, 1)


def amber_at(window, canvas, point: QPoint) -> bool:
    image, ratio = grab_canvas(window, canvas)
    return has_colour_near(image, ratio, point, is_grip_amber, 1)


def amber_count(window, canvas, point: QPoint) -> int:
    """Amber pixels in a 7 px square: a grip fills it, the ring only crosses it."""
    image, ratio = grab_canvas(window, canvas)
    return sum(is_grip_amber(pixel(image, ratio, point + QPoint(dx, dy))) for dx in range(-3, 4) for dy in range(-3, 4))


def test_a_refused_move_is_no_longer_previewed_and_the_manipulator_stands_where_the_line_is_held(window, canvas, session, qtbot):
    """P37 (N4, decision 184; Confirm row U87): Y Distance refused left the line and its manipulator drawn at the refused
    place while the document held the line where it was. The dialog keeps what was typed, beside the refusal, and a new
    value previews again."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    move_to(canvas, at(canvas, session, -60.0, -15.0))
    settle(qtbot, canvas, 3)
    assert drawn_at(window, canvas, session, -40.0, 17.5), "the move is not previewed before OK"  # left of the hub: the X arrow lies over the rest
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert full_status(window) == "This line cannot move that way: its constraints hold it where it is", full_status(window)
    assert ed.tool_id == "move" and dialog.fields["dy"].text() == "12.5"
    assert not drawn_at(window, canvas, session, -40.0, 17.5), "the refused move is still previewed"
    assert drawn_at(window, canvas, session, -40.0, 5.0), "the line is not drawn where the document holds it"
    hub, refused_hub = at(canvas, session, -35.0, 5.0), at(canvas, session, -35.0, 17.5)
    tip = hub + QPoint(0, -round(ARROW_PIXELS))
    assert amber_at(window, canvas, tip) and amber_at(window, canvas, hub + QPoint(round(ARROW_PIXELS) // 2, 0)), "the arrows do not stand on the held line"
    assert not amber_at(window, canvas, refused_hub + QPoint(round(ARROW_PIXELS) // 2, 0)), "the X arrow is still drawn at the refused place"
    type_field(qtbot, dialog, "dy", "0")
    type_field(qtbot, dialog, "dx", "12.5")
    settle(qtbot, canvas, 3)
    assert drawn_at(window, canvas, session, -24.0, 5.0), "a new value does not preview"  # past the line's end, short of the hub
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and ed.sketch.entities["L1"].start == (-32.5, 5.0)


def test_an_arrow_dragged_after_a_refusal_starts_from_where_the_line_is_held(window, canvas, session, qtbot):
    """The tip follows the pointer from the held place: the refused Y Distance does not come back under the drag."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    x_grip = painter(window).grip_rects["x"].center().toPoint()
    press_drag(qtbot, canvas, x_grip, [x_grip + QPoint(20, 0), x_grip + QPoint(40, 0)])
    mm = 100.0 / (at(canvas, session, 50.0, 0.0).x() - at(canvas, session, -50.0, 0.0).x())  # millimetres per pixel
    assert abs(ed.tool.dx - 40 * mm) <= 1.5 * mm and ed.tool.dy == 0.0, (ed.tool.dx, ed.tool.dy, mm)
    assert dialog.fields["dy"].text() == "0"
    move_to(canvas, at(canvas, session, -60.0, -15.0))
    settle(qtbot, canvas, 3)
    assert amber_at(window, canvas, x_grip + QPoint(40, 0)), "the X arrow's tip did not go with the drag"
    assert drawn_at(window, canvas, session, -45.0 + ed.tool.dx + 3.0, 5.0), "the preview is not level with the held line"
    assert not drawn_at(window, canvas, session, -40.0, 17.5), "the refused Y came back under the drag"
    key(qtbot, window, Qt.Key.Key_Escape)


def test_enter_on_the_canvas_keeps_the_tool_and_the_dialog_when_the_move_is_refused(window, canvas, session, qtbot):
    """N4's review, major 1: ``consume_enter`` returned ``make``'s False, so Enter on a refused move went on to end the tool,
    the dialog and what was typed gone, where OK keeps them (U87)."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    click(qtbot, canvas, at(canvas, session, -60.0, -15.0))  # the canvas takes the keyboard; a click on nothing picks nothing
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    assert ed.tool_id == "move" and dialogs(window).active_widget is dialog and dialog.fields["dy"].text() == "12.5"
    assert full_status(window) == "This line cannot move that way: its constraints hold it where it is", full_status(window)
    assert not drawn_at(window, canvas, session, -40.0, 17.5), "the refused move is still previewed"


def test_a_refused_free_move_of_a_lone_pattern_copy_stands_its_arrows_and_ring_at_the_held_place(window, canvas, session, qtbot):
    """N4's review, major 2: a refusal the tool gives before the editor runs: a pattern copy without its seed, refused for
    every move type (decision 89). The preview was never drawn, but the manipulator stood displaced and its ring's grip
    turned; the arrows and the grip stand back at the held hub, the grip 45 degrees round, as before any move."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    typed_circle(session, (-30.0, 0.0), 4.0)  # a typed step (item E5d)
    typed(session, "sketch.pattern.rectangular", pattern_params(["C1"], rect(q1=2, q2=1, d1=15.0, d2=15.0), None))
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_M)
    click(qtbot, canvas, at(canvas, session, -15.0 + 4.0, 0.0))
    dialog = dialogs(window).active_widget
    assert len(ed.tool.objects) == 1 and ed.tool.objects != ["C1"], ed.tool.objects
    type_field(qtbot, dialog, "dy", "12.5")
    type_field(qtbot, dialog, "angle", "90")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert full_status(window).endswith("is a pattern copy, driven by its seed: move the seed to move every copy"), full_status(window)
    hub = at(canvas, session, -15.0, 0.0)
    assert amber_at(window, canvas, hub + QPoint(round(ARROW_PIXELS) // 2, 0)), "the X arrow is not on the held copy"
    grip = round(RING_PIXELS * math.cos(RING_GRIP_ANGLE))
    first, turned = amber_count(window, canvas, hub + QPoint(grip, -grip)), amber_count(window, canvas, hub + QPoint(-grip, -grip))
    assert first > turned + 8, f"the ring's grip is not back at its first place ({first} amber pixels there, {turned} where the refused turn had it)"


def test_an_undo_under_the_dialog_previews_a_refused_move_again(window, canvas, session, qtbot):
    """N4's review, major 3: Ctrl+Z takes the dimension that held the line off, so the move may now be made: the canvas
    shows it again."""
    ed, dialog = held_line(qtbot, window, canvas, session)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert not drawn_at(window, canvas, session, -40.0, 17.5)
    click(qtbot, canvas, at(canvas, session, -60.0, -15.0))
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    assert not ed.sketch.dimensions and ed.tool_id == "move"
    assert drawn_at(window, canvas, session, -40.0, 17.5), "the move is not previewed again once nothing holds it"


def test_a_press_on_the_x_arrow_moved_2_px_leaves_the_move_and_6_px_drags_it(window, canvas, session, qtbot):
    """Decision 83 (Dwayne, 2026-10-28; session 8d's (qqqqqq)): the manipulator's grips drag only once the pointer has
    moved more than the click slop (3 px) from the press; a press on the X arrow's tip with a hand's 2 px of movement
    is a click and moves nothing, 6 px drags the tip. Before the fix every move while a grip was held went to it.
    Zoomed out a step further than the other tests: at their zoom on a 450 px canvas the X arrow's tip, 60 px from the
    hub, stands 4 px from the rectangle's right side, and the click the press is counted as picks that side."""
    ed = start_sketch_on_xy(qtbot, canvas, session, zoom=0.4)
    typed_rectangle(session, *RECT)  # a typed step (item E5d)
    settle(qtbot, canvas, 3)
    key(qtbot, window, Qt.Key.Key_M)
    for m in side_mids(*RECT):
        click(qtbot, canvas, at(canvas, session, *m))
    settle(qtbot, canvas, 3)
    x_grip = painter(window).grip_rects["x"].center().toPoint()
    nudge = x_grip + QPoint(2, 0)  # a hand's 2 px, within the click slop
    move_to(canvas, x_grip)
    qtbot.mousePress(canvas, LEFT, NONE, x_grip)
    move_to(canvas, nudge, LEFT)
    assert ed.tool.dx == 0.0, f"2 px with the X arrow held moved it {ed.tool.dx} mm"
    qtbot.mouseRelease(canvas, LEFT, NONE, nudge)
    settle(qtbot, canvas, 3)
    assert ed.tool.dx == 0.0 and sorted(ed.tool.objects) == ["L1", "L2", "L3", "L4"], (ed.tool.dx, ed.tool.objects)
    mm = 100.0 / (at(canvas, session, 50.0, 0.0).x() - at(canvas, session, -50.0, 0.0).x())  # millimetres per pixel
    press_drag(qtbot, canvas, x_grip, [x_grip + QPoint(6, 0)])  # 6 px: past the click slop, the grip's drag
    assert abs(ed.tool.dx - 6 * mm) <= 1.5 * mm, (ed.tool.dx, mm)
    key(qtbot, window, Qt.Key.Key_Escape)
