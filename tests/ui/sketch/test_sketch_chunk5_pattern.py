"""Phase 2 chunk 5 item 7 on the real window: Rectangular Pattern and Circular Pattern (reference 7, 14.2, 14.13;
departures 40, 42 and 43; U38, U60, U63). QTest clicks on the Create panel's buttons, the canvas, the dialogs'
selectors, fields, check boxes and OK, and key presses, never the real pointer; the verdicts from screen grabs.
The geometry in detail is ``tests/unit/sketch/test_pattern.py``'s and the goldens'."""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QApplication

from jjcad.core.sketch.badges import badge_rects
from jjcad.core.sketch.pattern import members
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
    pixel,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk3_dimensions import is_dimension_grey, painter
from tests.ui.sketch.test_sketch_chunk3_value_box import type_text
from tests.ui.sketch.test_sketch_chunk5_offset import choose_direction
from tests.ui.sketch.test_sketch_chunk5_trim import modify_button

CTRL = Qt.KeyboardModifier.ControlModifier
SEED = (-25.0, -10.0)  # the seed circle's centre
RADIUS = 4.0


def dialogs(window):
    return window.region("command_dialogs")


def the_pattern(sketch):
    return next((c for c in sketch.constraints.values() if c.type == "pattern"), None)


def rim(centre):
    """A point on a circle's rim, clear of the grid lines (KB B6: 2.5 mm offsets)."""
    return (centre[0] + RADIUS, centre[1])


def retype(qtbot, field, text: str) -> None:
    """Replace a field's text as the user would: click into it, select all, type."""
    qtbot.mouseClick(field, LEFT)
    field.selectAll()
    type_text(qtbot, text)


def test_a_3_x_2_rectangular_pattern_of_a_circle_by_real_input_shows_six_circles_and_one_badge_and_undo_and_redo_take_all_six(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle(SEED, RADIUS)  # C1
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    copies = [(SEED[0] + i * 20.0, SEED[1] + j * 15.0) for j in (0, 1) for i in (0, 1, 2) if (i, j) != (0, 0)]
    image, ratio = grab_canvas(window, canvas)
    assert not any(has_colour_near(image, ratio, at(canvas, session, *rim(c)), is_sketch_blue, 1) for c in copies)  # nothing there yet
    qtbot.mouseClick(modify_button(window, "sketch.pattern.rectangular"), LEFT)  # the Create panel's Rectangular Pattern (no key, reference 11)
    QApplication.instance().processEvents()
    assert ed.tool_id == "pattern.rectangular"
    dialog = dialogs(window).active_widget
    assert dialog is not None and dialog.objectName() == "pattern_rectangular_dialog"
    assert dialog.objects.isChecked() and dialog.objects.text() == "Select"  # the Objects selector first
    assert dialog.quantity[1].text() == "3" and dialog.distance[1].text() == "10" and dialog.distance_type.currentText() == "Extent" and dialog.direction_type[1].currentText() == "One Direction"  # decision 28 (U60)
    click(qtbot, canvas, at(canvas, session, *rim(SEED)))
    assert ed.tool.objects == ["C1"] and dialog.objects.text() == "1 selected"
    choose_direction(qtbot, type("D", (), {"direction": dialog.distance_type})(), "Spacing")  # the Distance Type list by a real press and the arrow keys (KB B17)
    assert ed.tool.params["distance_type"] == "spacing"
    retype(qtbot, dialog.distance[1], "20")
    retype(qtbot, dialog.quantity[2], "2")
    retype(qtbot, dialog.distance[2], "15")
    assert ed.tool.params["direction1"]["distance"] == 20.0 and ed.tool.params["direction2"] == {"line": None, "quantity": 2, "distance": 15.0, "symmetric": False}
    settle(qtbot, canvas, 3)
    assert len(ed.tool.preview) == 5 and len(ed.tool.checks.widgets) == 5 and all(b.isVisible() and b.isChecked() for b in ed.tool.checks.widgets.values())  # a check box at each copy (U38)
    image, ratio = grab_canvas(window, canvas)
    # the preview is drawn in the sketch blue (painter.py, the rubber band's SKETCH_UNDER); until decision 73 the check
    # here passed on the opaque check box's own grey over each rim point, not on the preview
    assert all(has_colour_near(image, ratio, at(canvas, session, *rim(c)), is_sketch_blue, 2) for c in copies), "no preview drawn at the copies"
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None  # one-shot: OK closes the dialog and the tool (14.2)
    link = the_pattern(ed.sketch)
    assert link is not None and len(members(link)[1]) == 5 and ed.report.dof == 3
    move_to(canvas, at(canvas, session, -50.0, 35.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for c in copies:
        assert has_colour_near(image, ratio, at(canvas, session, *rim(c)), is_sketch_blue, 1), f"no copy drawn at {c}"
    assert has_colour_near(image, ratio, at(canvas, session, *rim(SEED)), is_sketch_blue, 1), "the seed is gone"
    rects = [(a, r) for a, r in badge_rects(ed.sketch, painter(window)._project) if a.constraint_id == link.id]
    assert len(rects) == 1 and rects[0][0].badge == "pattern"
    rect = rects[0][1]
    centre = QPoint(round((rect[0] + rect[2]) / 2), round((rect[1] + rect[3]) / 2))
    assert has_colour_near(image, ratio, centre, is_dimension_grey, 6), "no pattern badge beside the seed"
    assert abs(rects[0][0].at[0] - (SEED[0] + RADIUS)) < 1e-9  # beside the seed (U63)
    key(qtbot, window, Qt.Key.Key_Z, CTRL)  # Ctrl+Z: the whole pattern goes in one step
    settle(qtbot, canvas, 3)
    assert set(ed.sketch.entities) == {"C1"} and the_pattern(ed.sketch) is None
    image, ratio = grab_canvas(window, canvas)
    assert not any(has_colour_near(image, ratio, at(canvas, session, *rim(c)), is_sketch_blue, 1) for c in copies), "a copy is still drawn after undo"
    key(qtbot, window, Qt.Key.Key_Y, CTRL)  # Ctrl+Y: all six back
    settle(qtbot, canvas, 3)
    assert the_pattern(ed.sketch) is not None and len(ed.sketch.entities) == 6
    image, ratio = grab_canvas(window, canvas)
    assert all(has_colour_near(image, ratio, at(canvas, session, *rim(c)), is_sketch_blue, 1) for c in copies), "a copy is missing after redo"


def test_a_check_box_unticks_one_copy_and_the_badges_double_click_reopens_the_dialog_to_edit_the_pattern(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle(SEED, RADIUS)
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    ed.set_selection(["C1"])  # selected before the tool starts: the Objects
    qtbot.mouseClick(modify_button(window, "sketch.pattern.rectangular"), LEFT)
    QApplication.instance().processEvents()
    dialog = dialogs(window).active_widget
    assert ed.tool.objects == ["C1"] and dialog.objects.text() == "1 selected"
    choose_direction(qtbot, type("D", (), {"direction": dialog.distance_type})(), "Spacing")
    retype(qtbot, dialog.distance[1], "20")
    retype(qtbot, dialog.quantity[2], "2")
    retype(qtbot, dialog.distance[2], "15")
    settle(qtbot, canvas, 3)
    box = ed.tool.checks.widgets[(2, 1)]
    assert box.isVisible() and box.isChecked()
    qtbot.mouseClick(box, LEFT)  # untick the far copy
    QApplication.instance().processEvents()
    assert ed.tool.params["suppressed"] == [[2, 1]] and len(ed.tool.preview) == 4
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    link = the_pattern(ed.sketch)
    assert link is not None and sorted(tuple(i) for i, _ids in members(link)[1]) == [(0, 1), (1, 0), (1, 1), (2, 0)]
    far = (SEED[0] + 40.0, SEED[1] + 15.0)
    move_to(canvas, at(canvas, session, -50.0, 35.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    assert not has_colour_near(image, ratio, at(canvas, session, *rim(far)), is_sketch_blue, 1), "the unticked copy is drawn"
    kept = {tuple(i): ids[0] for i, ids in members(link)[1]}
    rect = next(r for a, r in badge_rects(ed.sketch, painter(window)._project) if a.constraint_id == link.id)
    centre = QPoint(round((rect[0] + rect[2]) / 2), round((rect[1] + rect[3]) / 2))
    qtbot.mouseDClick(canvas, LEFT, Qt.KeyboardModifier.NoModifier, centre)  # the badge's double-click: the dialog with the values (U38)
    QApplication.instance().processEvents()
    assert ed.tool_id == "pattern.rectangular" and ed.tool.editing == link.id
    dialog = dialogs(window).active_widget
    assert dialog is not None and dialog.quantity[1].text() == "3" and dialog.distance[1].text() == "20" and dialog.quantity[2].text() == "2" and not dialog.objects.isEnabled()
    retype(qtbot, dialog.quantity[1], "2")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    link = the_pattern(ed.sketch)
    now = {tuple(i): ids[0] for i, ids in members(link)[1]}
    assert sorted(now) == [(0, 1), (1, 0), (1, 1)] and now[(1, 0)] == kept[(1, 0)] and now[(1, 1)] == kept[(1, 1)]  # the copies that stay keep their IDs (decision 21)
    assert kept[(2, 0)] not in ed.sketch.entities
    image, ratio = grab_canvas(window, canvas)
    assert not has_colour_near(image, ratio, at(canvas, session, *rim((SEED[0] + 40.0, SEED[1]))), is_sketch_blue, 1), "the removed copy is still drawn"
    assert has_colour_near(image, ratio, at(canvas, session, *rim((SEED[0] + 20.0, SEED[1] + 15.0))), is_sketch_blue, 1)


def test_copies_closer_than_a_check_box_still_show_through_the_boxes_and_every_tick_is_drawn(window, canvas, session, qtbot):
    """Decision 73 (Dwayne, 2026-10-27; session 8c's (llllll)): the pattern dialogs' copy check boxes are see-through,
    so a copy under a box still shows, the tick itself staying clear. ``p2c5`` step 15's case: a 4 mm circle patterned
    by the dialog's defaults (3 x 3, Extent 10 mm: copies 5 mm apart) at 2.8 px per mm, so the copies lie closer than a
    box is wide. Every copy's rim is drawn where a box covers it and every box still draws its tick. Before the fix each
    box filled its square with the theme's background and the copies under the block of boxes were gone."""
    seed, radius = (-25.0, -10.0), 2.0
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle(seed, radius)  # C1
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    click(qtbot, canvas, at(canvas, session, seed[0] + radius, seed[1]))  # C1 selected before the tool: the Objects
    assert ed.selection == ["C1"]
    canvas.scene.zoom(2.8 / ((at(canvas, session, 10.0, 0.0).x() - at(canvas, session, 0.0, 0.0).x()) / 10.0))
    settle(qtbot, canvas, 3)
    ppm = (at(canvas, session, 10.0, 0.0).x() - at(canvas, session, 0.0, 0.0).x()) / 10.0
    qtbot.mouseClick(modify_button(window, "sketch.pattern.rectangular"), LEFT)
    QApplication.instance().processEvents()
    dialog = dialogs(window).active_widget
    assert ed.tool.objects == ["C1"] and dialog.distance_type.currentText() == "Extent"  # decision 28's 3 x 3 over 10 mm
    settle(qtbot, canvas, 4)
    boxes = ed.tool.checks.widgets
    assert len(boxes) == 8 and all(b.isVisible() for b in boxes.values())
    width = next(iter(boxes.values())).width()
    assert 5.0 * ppm < width, f"the copies ({5.0 * ppm:.1f} px apart) are not closer than a box ({width} px)"
    rects = [QRect(canvas.mapFromGlobal(b.mapToGlobal(QPoint(0, 0))), b.size()) for b in boxes.values()]
    image, ratio = grab_canvas(window, canvas)

    def drawn(rgb) -> bool:
        return not is_background(rgb) and sum(rgb) > 120

    under = 0
    for i, j in ((i, j) for j in (0, 1, 2) for i in (0, 1, 2) if (i, j) != (0, 0)):
        centre = (seed[0] + 5.0 * i, seed[1] + 5.0 * j)
        rim_points = [at(canvas, session, centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)) for a in (2 * math.pi * k / 24 for k in range(24))]
        covered = [p for p in rim_points if any(r.contains(p) for r in rects)]
        under += len(covered)
        shown = [p for p in covered if has_colour_near(image, ratio, p, drawn, 1)]
        assert len(shown) >= 0.85 * len(covered), f"copy {(i, j)}: {len(covered) - len(shown)} of the {len(covered)} rim points under a check box are not drawn"
    assert under >= 40, f"only {under} rim points lie under a check box: the case is not tested"
    for key, rect in zip(boxes, rects):
        tick = sum(1 for y in range(rect.top(), rect.bottom() + 1) for x in range(rect.left(), rect.right() + 1) if sum(pixel(image, ratio, QPoint(x, y))) > 400)
        assert tick >= 3, f"the check box of copy {key} draws no tick ({tick} light pixels)"
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas)


def test_a_circular_pattern_of_six_about_the_origin_by_real_input_shows_six_circles_and_the_badge_at_the_origin(window, canvas, session, qtbot):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    centre0 = (22.0, 0.0)
    ed.sketch.add_circle(centre0, RADIUS)  # C1
    ed.commit("Test geometry")
    settle(qtbot, canvas, 3)
    copies = [(22.0 * math.cos(k * math.pi / 3), 22.0 * math.sin(k * math.pi / 3)) for k in range(1, 6)]
    qtbot.mouseClick(modify_button(window, "sketch.pattern.circular"), LEFT)
    QApplication.instance().processEvents()
    assert ed.tool_id == "pattern.circular"
    dialog = dialogs(window).active_widget
    assert dialog is not None and dialog.objectName() == "pattern_circular_dialog"
    assert dialog.spacing.currentText() == "Full" and dialog.quantity.text() == "3" and not dialog.angle.isVisible() and dialog.center.text() == "Select"  # decision 28 (U60); the centre waits for a pick
    click(qtbot, canvas, at(canvas, session, *rim(centre0)))
    assert ed.tool.objects == ["C1"] and ed.tool.params["center"] is None and not ed.tool.preview
    qtbot.mouseClick(dialog.ok, LEFT)  # OK without a centre: refused, nothing made
    assert ed.tool is not None and dialog.message.text() == "Pick the centre point of the pattern"
    qtbot.mouseClick(dialog.center, LEFT)  # the Center Point selector, then the sketch origin (P20)
    assert dialog.center.isChecked()
    click(qtbot, canvas, at(canvas, session, 0.0, 0.0))
    assert ed.tool.params["center"] == "origin" and dialog.center.text() == "The sketch origin"
    retype(qtbot, dialog.quantity, "6")
    assert ed.tool.params["quantity"] == 6
    settle(qtbot, canvas, 3)
    assert len(ed.tool.preview) == 5
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert ed.tool is None and dialogs(window).active_widget is None
    link = the_pattern(ed.sketch)
    assert link is not None and link.params["kind"] == "circular" and len(members(link)[1]) == 5 and ed.report.dof == 3
    move_to(canvas, at(canvas, session, -50.0, 40.0))
    settle(qtbot, canvas, 3)
    image, ratio = grab_canvas(window, canvas)
    for c in copies:
        assert has_colour_near(image, ratio, at(canvas, session, *rim(c)), is_sketch_blue, 1), f"no copy drawn at {c}"
    anchor, rect = next((a, r) for a, r in badge_rects(ed.sketch, painter(window)._project) if a.constraint_id == link.id)
    assert anchor.badge == "pattern_circular" and anchor.at == (0.0, 0.0)  # at the centre point (U63)
    centre = QPoint(round((rect[0] + rect[2]) / 2), round((rect[1] + rect[3]) / 2))
    assert has_colour_near(image, ratio, centre, is_dimension_grey, 6), "no pattern badge at the origin"
