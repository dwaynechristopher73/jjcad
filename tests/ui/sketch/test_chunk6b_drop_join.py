"""Chunk 6b item F24 (decision 287) on the real window: a point dragged and let go on another point is joined to it.

QTest presses, moves, releases and key presses on the canvas, never the real pointer; the verdicts from screen grabs.
While the point is dragged over another point the endpoint marker and the coincident glyph show, as for a drawing
tool's pick (reference 2.3, 14.7); on the release the two ends are one corner (no free-end ring at either, the corner
moving as one), in one undo step; Ctrl held through the release joins nothing; a drop the sketch refuses goes back
and the status bar says why. Autodesk's API, ``SketchPoint.merge``: "This is the equivalent of dragging a sketch
point on top of another sketch point in the user interface." The editor's half is
``tests/unit/sketch/test_drop_join.py``'s.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import QPoint, Qt

from tests.ui.sketch.conftest import (
    CTRL,
    LEFT,
    NONE,
    at,
    click,
    coverage,
    drag,
    draw_lines,
    editor,
    full_status,
    grab_canvas,
    is_sketch_blue,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
)
from tests.ui.sketch.test_sketch_chunk4_command_line import ring_beyond
from tests.ui.sketch.test_sketch_chunk4_inference import count_in, count_near, painter

A = [(-40.0, -15.0), (-12.0, -10.0)]  # L1, off level (no Horizontal is written): its end is dragged
B = [(0.0, -13.0), (5.0, 15.0)]  # L2, off upright: its start is the target, about 12 mm from L1's end
AWAY = (60.0, 35.0)
NEAR = QPoint(3, -2)  # the release, this far from the target: inside the point snap's 8 px


def joints(session) -> list:
    return [c for c in editor(session).sketch.constraints.values() if c.type == "coincident"]


def two_lines(qtbot, window, canvas, session) -> tuple:
    """L1 and L2 drawn by clicks; where the clicks put L1's start and end and L2's start and end."""
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, A, window=window)
    draw_lines(qtbot, canvas, session, B, window=window)
    ed = editor(session)
    assert len(ed.sketch.constraints) == 0 and ed.report.dof == 8
    return tuple(ed.sketch.point(ref) for ref in ("L1.start", "L1.end", "L2.start", "L2.end"))


def drag_and_hold(qtbot, canvas, start: QPoint, end: QPoint, modifiers=NONE, steps: int = 5) -> None:
    """Press on ``start`` and move to ``end``, the button still down."""
    move_to(canvas, start)
    qtbot.mousePress(canvas, LEFT, modifiers, start)
    for i in range(1, steps + 1):
        point = start + (end - start) * i / steps
        move_to(canvas, QPoint(round(point.x()), round(point.y())), LEFT, modifiers)
    settle(qtbot, canvas)


def let_go(qtbot, canvas, session, end: QPoint, modifiers=NONE) -> None:
    qtbot.mouseRelease(canvas, LEFT, modifiers, end)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)


def rings(window, canvas, session) -> tuple[bool, bool]:
    """Whether a free end's ring is drawn at L1's end (beyond it, along the line) and at L2's start (below it)."""
    sketch = editor(session).sketch
    image, ratio = grab_canvas(window, canvas)
    end, start = sketch.point("L1.end"), sketch.point("L2.start")
    back = (sketch.point("L1.start")[0] - end[0], sketch.point("L1.start")[1] - end[1])
    up = (sketch.point("L2.end")[0] - start[0], sketch.point("L2.end")[1] - start[1])
    return ring_beyond(image, ratio, canvas, session, end, back), ring_beyond(image, ratio, canvas, session, start, up)


def test_a_line_end_dropped_on_another_lines_end_joins_them_as_one_corner_in_one_undo_step(window, canvas, session, qtbot):
    a0, a1, b0, b1 = two_lines(qtbot, window, canvas, session)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    assert rings(window, canvas, session) == (True, True), "the two free ends show no ring before the drop"
    history = session.undo.labels()[0]
    target = at(canvas, session, *b0)

    # over the target, the button still down: the endpoint marker on it and the coincident glyph beside the pointer
    drag_and_hold(qtbot, canvas, at(canvas, session, *a1), target + NEAR)
    ed = editor(session)
    assert ed.drop is not None and ed.drop.ref == "L2.start", ed.drop
    image, ratio = grab_canvas(window, canvas)
    glyph = painter(window).glyph_rect
    assert glyph is not None and glyph.center().x() > (target + NEAR).x() and glyph.center().y() < (target + NEAR).y(), "no glyph beside the pointer"
    assert count_near(image, ratio, target, 7) >= 8 and count_in(image, ratio, glyph) >= 6, (count_near(image, ratio, target, 7), count_in(image, ratio, glyph))
    assert joints(session) == [], "the join was written before the release"

    let_go(qtbot, canvas, session, target + NEAR)
    ed = editor(session)
    (joint,) = joints(session)
    assert joint.refs == ["L2.start", "L1.end"] and joint.badge is False
    assert ed.sketch.point("L1.end") == pytest.approx(b0, abs=1e-9) and ed.sketch.point("L2.start") == pytest.approx(b0, abs=1e-9), (
        "the target did not keep its place"
    )
    assert ed.report.dof == 6 and ed.sketch.free_endpoints() == ["L1.start", "L2.end"]
    assert session.undo.labels()[0] == [*history, "Drag (Sketch1)"], "the drag and the join are not one undo step"
    assert painter(window).glyph_rect is None and painter(window).marker_rect is None, "the marker stayed after the release"
    image, ratio = grab_canvas(window, canvas)
    assert count_near(image, ratio, target, 7) <= 2, "the marker is still drawn"
    assert coverage(image, ratio, at(canvas, session, *a0), target) >= 0.8, "L1 is not drawn to the corner"
    assert rings(window, canvas, session) == (False, False), "a free-end ring is still drawn at the corner"

    # the corner moves as one
    moved = target + QPoint(30, -24)
    drag(qtbot, canvas, target, moved)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    ed = editor(session)
    assert math.dist(ed.sketch.point("L1.end"), ed.sketch.point("L2.start")) < 1e-9
    assert (at(canvas, session, *ed.sketch.point("L1.end")) - moved).manhattanLength() <= 2
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, *a0), moved) >= 0.8 and coverage(image, ratio, moved, at(canvas, session, *b1)) >= 0.8
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas)

    # one Ctrl+Z takes the join and the drag back together; Ctrl+Y brings both again
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    ed = editor(session)
    assert joints(session) == [] and ed.sketch.point("L1.end") == pytest.approx(a1, abs=1e-9) and session.undo.labels()[0] == history
    assert rings(window, canvas, session) == (True, True)
    key(qtbot, window, Qt.Key.Key_Y, CTRL)
    key(qtbot, window, Qt.Key.Key_Y, CTRL)  # the join's step again, then the corner's own drag: both were on the redo list
    settle(qtbot, canvas, 3)
    assert len(joints(session)) == 1

    # Delete Coincident from the right-click list frees the two ends, as it frees a drawn chain's joint
    session_point = at(canvas, session, *editor(session).sketch.point("L1.end"))
    click(qtbot, canvas, session_point)
    qtbot.mouseClick(canvas, Qt.MouseButton.RightButton, NONE, session_point)
    menu = window.marking_menu
    row = next(i for i in menu.list_items if i.spec.id == "sketch.delete_coincident")
    qtbot.mouseClick(menu, LEFT, NONE, row.rect.center())
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    assert joints(session) == [] and {"L1.end", "L2.start"} <= set(editor(session).sketch.free_endpoints())


def test_ctrl_held_through_the_release_joins_nothing(window, canvas, session, qtbot):
    a0, a1, b0, b1 = two_lines(qtbot, window, canvas, session)
    target = at(canvas, session, *b0)
    drag_and_hold(qtbot, canvas, at(canvas, session, *a1), target + NEAR, modifiers=CTRL)
    image, ratio = grab_canvas(window, canvas)
    assert editor(session).drop is None and painter(window).glyph_rect is None and painter(window).marker_rect is None
    assert count_near(image, ratio, target + QPoint(-5, 5), 2) == 0, "a marker is drawn though Ctrl is held"
    let_go(qtbot, canvas, session, target + NEAR, modifiers=CTRL)
    ed = editor(session)
    assert joints(session) == [] and ed.report.dof == 8
    assert (at(canvas, session, *ed.sketch.point("L1.end")) - (target + NEAR)).manhattanLength() <= 2, "the drag itself was not kept"
    assert rings(window, canvas, session)[1], "L2's start lost its free-end ring"

    # found without Ctrl on the way, Ctrl pressed for the release alone: still nothing joined
    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas)
    drag_and_hold(qtbot, canvas, at(canvas, session, *a1), target + NEAR)
    assert editor(session).drop is not None
    let_go(qtbot, canvas, session, target + NEAR, modifiers=CTRL)
    assert joints(session) == [] and editor(session).report.dof == 8


def test_a_drop_the_sketch_refuses_goes_back_and_the_status_bar_says_why(window, canvas, session, qtbot):
    a0, a1, b0, b1 = two_lines(qtbot, window, canvas, session)
    ed = editor(session)
    ed.sketch.add_constraint("fix", ["L1.start"])
    ed.sketch.add_dimension("distance", ["L1.start", "L1.end"], math.dist(a0, a1))  # the end cannot leave its circle, of about 28 mm
    ed.sketch.add_constraint("fix", ["L2"])  # and the target, 40 mm from L1's start, cannot come to it
    assert ed.commit("Hold both").ok
    settle(qtbot, canvas)
    history = session.undo.labels()[0]
    target = at(canvas, session, *b0)
    drag_and_hold(qtbot, canvas, at(canvas, session, *a1), target + NEAR)
    assert editor(session).drop is not None and editor(session).drop.ref == "L2.start"
    let_go(qtbot, canvas, session, target + NEAR)
    ed = editor(session)
    status = full_status(window)
    assert "was not joined and went back" in status and "d1" in status, status
    assert joints(session) == [] and session.undo.labels()[0] == history, "a refused drop left a step in the undo list"
    assert ed.sketch.point("L1.end") == pytest.approx(a1, abs=1e-9), "the end is not back where the drag began"
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, *a0), at(canvas, session, *a1)) >= 0.8, "L1 is not drawn where it was"
    assert count_near(image, ratio, target, 7) <= 2, "the marker is still drawn"


def test_a_lines_end_dropped_on_its_own_start_is_refused_with_a_message(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, A, window=window)
    history = session.undo.labels()[0]
    a0, a1 = editor(session).sketch.point("L1.start"), editor(session).sketch.point("L1.end")
    own = at(canvas, session, *a0)
    drag_and_hold(qtbot, canvas, at(canvas, session, *a1), own + NEAR)
    ed = editor(session)
    assert ed.drop is not None and ed.drop.ref == "L1.start" and ed.drop_refusal
    assert painter(window).glyph_rect is None and painter(window).marker_rect is None, "a marker promises a join that is refused"
    let_go(qtbot, canvas, session, own + NEAR)
    ed = editor(session)
    assert "two points of the same curve cannot be joined" in full_status(window), full_status(window)
    assert joints(session) == [] and session.undo.labels()[0] == history
    assert ed.sketch.point("L1.end") == pytest.approx(a1, abs=1e-9) and ed.sketch.point("L1.start") == pytest.approx(a0, abs=1e-9)
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, *a0), at(canvas, session, *a1), is_sketch_blue) >= 0.8, "the line is not drawn where it was"


def test_a_drop_on_a_fully_held_point_joins_and_the_held_line_stays_where_it_is_drawn(window, canvas, session, qtbot):
    a0, a1, b0, b1 = two_lines(qtbot, window, canvas, session)
    ed = editor(session)
    ed.sketch.add_constraint("fix", ["L2"])
    assert ed.commit("Hold L2").ok
    settle(qtbot, canvas)
    target = at(canvas, session, *b0)
    drag_and_hold(qtbot, canvas, at(canvas, session, *a1), target + NEAR)
    let_go(qtbot, canvas, session, target + NEAR)
    ed = editor(session)
    assert [c.refs for c in joints(session)] == [["L2.start", "L1.end"]]
    assert (
        ed.sketch.point("L1.end") == pytest.approx(b0, abs=1e-9)
        and ed.sketch.point("L2.start") == pytest.approx(b0, abs=1e-9)
        and ed.sketch.point("L2.end") == pytest.approx(b1, abs=1e-9)
    )
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, *a0), target) >= 0.8, "L1 is not drawn to the held point"
    assert coverage(image, ratio, target, at(canvas, session, *b1), lambda rgb: max(rgb) - min(rgb) >= 40) >= 0.8, "the held line is not drawn where it was"
