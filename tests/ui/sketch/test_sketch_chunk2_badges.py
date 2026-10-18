"""Phase 2 chunk 2: constraint badges on screen (reference 9.2, 6.8, 14.9).

A badge appears beside the line after Horizontal/Vertical (light-grey
pixels in its box, background before); hovering it takes the hover colour;
a click selects it (accent) and Del removes the constraint, the dof going
back up; Ctrl+click toggles and never removes (U24); a chain joint has no
badge; Show Constraints off hides them all. ``qtbot``/``QTest`` input only."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt

from jjcad.ui import theme
from tests.ui.sketch.conftest import (
    CTRL,
    at,
    click,
    draw_lines,
    editor,
    grab_canvas,
    has_colour_near,
    is_background,
    key,
    move_to,
    pixel,
    settle,
    start_sketch_on_xy,
    status_label,
)


def is_badge_grey(rgb) -> bool:
    r, g, b = rgb
    return min(r, g, b) >= 150 and max(r, g, b) - min(r, g, b) <= 25


def is_accent(rgb) -> bool:
    r, g, b = rgb
    return r < 90 and b > 170 and b > r + 100


def is_hover(rgb) -> bool:
    r, g, b = rgb
    return 150 <= r < 215 and g >= 200 and b >= 240  # (170, 220, 255): whiter than the sketch blue, not the constrained white (225)


def badge_centre(window, constraint_id: str) -> QPoint:
    painter = window.canvas_overlay.painter("sketch")
    boxes = painter.badge_boxes.get(constraint_id)
    assert boxes, (constraint_id, painter.badge_boxes)
    return boxes[0].center().toPoint()


def test_badge_appears_is_hoverable_selectable_and_deletable(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-20, -4)], window=window)
    ed = editor(session)
    dof = ed.report.dof
    assert not window.canvas_overlay.painter("sketch").badge_boxes  # no badge yet
    before, ratio = grab_canvas(window, canvas)
    row = window.region("toolbar").panel_row("sketch")
    qtbot.mouseClick(row.button("sketch.constraint.horizontal_vertical"), Qt.MouseButton.LeftButton)
    click(qtbot, canvas, at(canvas, session, -35, -7))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas)
    ed = editor(session)
    kid = next(c.id for c in ed.sketch.constraints.values() if c.type == "horizontal")
    centre = badge_centre(window, kid)
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, centre, is_badge_grey, radius=7), pixel(image, ratio, centre)
    assert not has_colour_near(before, ratio, centre, is_badge_grey, radius=7)  # background there before
    # hover: the badge takes the hover colour
    move_to(canvas, centre)
    settle(qtbot, canvas)
    assert ed.hover == kid
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, centre, is_hover, radius=7)
    # click selects it (accent), Ctrl+click toggles it off and on, never removes it
    click(qtbot, canvas, centre)
    assert ed.selection == [kid] and status_label(window) == f"Sketch1: {dof - 1} degrees of freedom"
    image, ratio = grab_canvas(window, canvas)
    assert has_colour_near(image, ratio, centre, is_accent, radius=7)
    click(qtbot, canvas, centre, modifiers=CTRL)
    assert ed.selection == [] and kid in ed.sketch.constraints
    click(qtbot, canvas, centre, modifiers=CTRL)
    assert ed.selection == [kid]
    # Del removes the constraint: the badge is gone and the dof is back up
    key(qtbot, window, Qt.Key.Key_Delete)
    settle(qtbot, canvas)
    ed = editor(session)
    assert kid not in ed.sketch.constraints and ed.report.dof == dof and status_label(window) == f"Sketch1: {dof} degrees of freedom"
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert not has_colour_near(image, ratio, centre, is_badge_grey, radius=7)
    assert not window.canvas_overlay.painter("sketch").badge_boxes


def test_chain_joint_has_no_badge_and_show_constraints_hides_them(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, [(-50, -10), (-30, 8), (-10, -12)], window=window)
    ed = editor(session)
    assert any(c.type == "coincident" for c in ed.sketch.constraints.values())
    assert not window.canvas_overlay.painter("sketch").badge_boxes  # the joint shows no badge (14.9)
    row = window.region("toolbar").panel_row("sketch")
    qtbot.mouseClick(row.button("sketch.constraint.parallel"), Qt.MouseButton.LeftButton)
    click(qtbot, canvas, at(canvas, session, -40, -1))
    click(qtbot, canvas, at(canvas, session, -20, -2))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, 60, 40))
    settle(qtbot, canvas)
    ed = editor(session)
    kid = next(c.id for c in ed.sketch.constraints.values() if c.type == "parallel")
    boxes = window.canvas_overlay.painter("sketch").badge_boxes[kid]
    assert len(boxes) == 2  # one per line
    image, ratio = grab_canvas(window, canvas)
    centres = [b.center().toPoint() for b in boxes]
    assert all(has_colour_near(image, ratio, c, is_badge_grey, radius=7) for c in centres)
    ed.sketch.options["show_constraints"] = False
    ed.notify("sketch")
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert not any(has_colour_near(image, ratio, c, is_badge_grey, radius=7) for c in centres)
    assert not window.canvas_overlay.painter("sketch").badge_boxes
    ed.sketch.options["show_constraints"] = True
    ed.notify("sketch")
    settle(qtbot, canvas)
    image, ratio = grab_canvas(window, canvas)
    assert all(has_colour_near(image, ratio, c, is_badge_grey, radius=7) for c in centres)
