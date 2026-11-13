"""Chunk 6b item F17 on the real window: the Coincident tool on an open spline's own two ends.

QTest clicks, drags and key presses on the canvas and the toolbar, never the real pointer; the verdicts from screen
grabs: before the joint the spline bounds nothing (no fill inside it), after it the inside is shaded as any closed
profile is (theme answer 4), the sketch goes on taking what is drawn next (before F17 every later commit was refused:
"... was not done, so nothing changed: the model could not be rebuilt with the result"), and the joint follows a
drag with the fill still there. Autodesk's API, ``SketchFittedSpline.isClosed``: an open curve whose "start and end
points ... are merged" is "physically closed but is not periodic". The geometry in detail is
``tests/unit/sketch/test_spline_joined_ends.py``'s.
"""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import Qt

from tests.ui.sketch.conftest import (
    at,
    click,
    coverage,
    drag,
    draw_lines,
    editor,
    full_status,
    grab_canvas,
    has_colour_near,
    is_sketch_blue,
    CTRL,
    key,
    move_to,
    settle,
    start_sketch_on_xy,
    toolbar_run,
)
from tests.ui.sketch.test_sketch_chunk2_profiles import fill_median
from tests.ui.sketch.test_sketch_chunk4_spline import choose, curve_points, draw_spline, right_click_list, select

FIT = [(-40.0, -10.0), (-20.0, 15.0), (5.0, 5.0), (0.0, -20.0), (-30.0, -22.0)]  # round a loop; its ends 16 mm apart
INSIDE = (-18.0, -6.0, -8.0, 2.0)  # x0, x1, y0, y1 of a lattice well inside the loop
AWAY = (60.0, 35.0)


def inside_brightness(window, canvas, session) -> float:
    image, ratio = grab_canvas(window, canvas)
    return fill_median(image, ratio, canvas, session, *INSIDE)


def test_coincident_on_a_splines_own_ends_closes_its_profile_and_the_sketch_goes_on(window, canvas, session, qtbot):
    start_sketch_on_xy(qtbot, canvas, session)
    empty = inside_brightness(window, canvas, session)
    draw_spline(window, canvas, session, qtbot, FIT)
    ed = editor(session)
    spline = ed.sketch.entities["S1"]
    assert not spline.closed and len(spline.fit) == 5 and len(ed.regions) == 0
    assert abs(inside_brightness(window, canvas, session) - empty) < 4, "an open spline is shaded inside"

    toolbar_run(qtbot, window, "sketch.constraint.coincident")
    settle(qtbot, canvas)
    assert editor(session).tool_id == "constraint.coincident"
    click(qtbot, canvas, at(canvas, session, *spline.fit[0]))
    click(qtbot, canvas, at(canvas, session, *spline.fit[-1]))
    key(qtbot, window, Qt.Key.Key_Escape)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    ed = editor(session)
    spline = ed.sketch.entities["S1"]
    assert "does not apply" not in full_status(window), full_status(window)
    assert math.dist(spline.fit[0], spline.fit[-1]) < 1e-9 and not spline.closed, "the two ends were not joined"
    joint = spline.fit[0]
    image, ratio = grab_canvas(window, canvas)
    filled = fill_median(image, ratio, canvas, session, *INSIDE)
    assert filled >= empty + 10, (empty, filled)  # the closed profile's fill (57 against 40 measured in chunk 2)
    assert has_colour_near(image, ratio, at(canvas, session, *joint), lambda rgb: is_sketch_blue(rgb) or min(rgb) >= 120, 2), "nothing is drawn at the joint"

    # the sketch goes on taking commits: a line drawn next is kept and drawn
    draw_lines(qtbot, canvas, session, [(25.0, 20.0), (50.0, 28.0)], window=window)
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    ed = editor(session)
    assert "was not done" not in full_status(window), full_status(window)
    assert "L1" in ed.sketch.entities
    line = ed.sketch.entities["L1"]
    image, ratio = grab_canvas(window, canvas)
    assert coverage(image, ratio, at(canvas, session, *line.start), at(canvas, session, *line.end)) >= 0.8, "the line drawn after the joint is not on screen"

    # the joint follows a drag, both ends together, and the profile stays closed
    target = (joint[0] - 8.0, joint[1] - 6.0)
    drag(qtbot, canvas, at(canvas, session, *joint), at(canvas, session, *target))
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    spline = editor(session).sketch.entities["S1"]
    assert math.dist(spline.fit[0], target) < 0.5 and math.dist(spline.fit[0], spline.fit[-1]) < 1e-9, (spline.fit[0], spline.fit[-1], target)
    image, ratio = grab_canvas(window, canvas)
    drawn = lambda rgb: is_sketch_blue(rgb) or min(rgb) >= 120  # the curve's blue, or the grey dot of a fit point over it  # noqa: E731
    assert has_colour_near(image, ratio, at(canvas, session, *spline.fit[0]), drawn, 2), "the joint is not drawn where it was dragged to"
    assert not has_colour_near(image, ratio, at(canvas, session, *joint), is_sketch_blue, 2), "the curve is still drawn at the joint's old place"
    assert fill_median(image, ratio, canvas, session, *INSIDE) >= empty + 10, "the fill went with the drag"


def test_close_spline_on_the_joined_spline_closes_it_smooth_in_one_undo_step(window, canvas, session, qtbot):
    """Chunk 6b item F25 (decision 287, backlog P71): before it the right-click Close Spline on this spline was refused,
    "Two fit points of a spline are on top of each other". Autodesk's API, ``SketchFittedSpline.isClosed``, gives no
    exception for merged ends."""
    start_sketch_on_xy(qtbot, canvas, session)
    empty = inside_brightness(window, canvas, session)
    draw_spline(window, canvas, session, qtbot, FIT)
    toolbar_run(qtbot, window, "sketch.constraint.coincident")
    settle(qtbot, canvas)
    spline = editor(session).sketch.entities["S1"]
    click(qtbot, canvas, at(canvas, session, *spline.fit[0]))
    click(qtbot, canvas, at(canvas, session, *spline.fit[-1]))
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    ed = editor(session)
    spline = ed.sketch.entities["S1"]
    assert math.dist(spline.fit[0], spline.fit[-1]) < 1e-9 and not spline.closed
    joined_fit, history = list(spline.fit), session.undo.labels()[0]
    cornered = curve_points(spline, 400)  # the joined, open curve: a corner at the joint

    pos = select(qtbot, canvas, session, spline)
    menu = right_click_list(qtbot, canvas, window, pos)
    assert next(i for i in menu.list_items if i.spec.id == "sketch.spline.open_close").label == "Close Spline"
    choose(qtbot, canvas, menu, "sketch.spline.open_close")
    key(qtbot, window, Qt.Key.Key_Escape)  # the selection off, so the curve is drawn in its own colour
    move_to(canvas, at(canvas, session, *AWAY))
    settle(qtbot, canvas, 3)
    ed = editor(session)
    spline = ed.sketch.entities["S1"]
    assert "on top of each other" not in full_status(window) and "was not done" not in full_status(window), full_status(window)
    assert spline.closed and len(spline.fit) == 4, "the joined spline was not closed through its four fit points"
    assert spline.fit == [pytest.approx(q, abs=1e-9) for q in joined_fit[:4]]
    assert not any(c.type == "coincident" for c in ed.sketch.constraints.values()), "the joint between the two ends stayed"
    assert session.undo.labels()[0] == [*history, "Close Spline (Sketch1)"], "Close Spline is not one undo step"
    image, ratio = grab_canvas(window, canvas)
    assert fill_median(image, ratio, canvas, session, *INSIDE) >= empty + 10, "the closed spline's inside is not shaded"
    drawn = lambda rgb: is_sketch_blue(rgb) or min(rgb) >= 120  # the curve's blue, or the grey dot of a fit point over it  # noqa: E731
    assert has_colour_near(image, ratio, at(canvas, session, *spline.fit[0]), drawn, 2), "nothing is drawn at the first fit point"
    # the corner is gone: 2.5 mm before and after the first fit point the curve runs one way (within 25 degrees)
    from jjcad.core.sketch import splines

    curve = splines.curve2d(spline.poles, spline.knots, spline.mults, spline.degree, spline.closed)
    span = curve.LastParameter() - curve.FirstParameter()
    into, out = (curve.Value(curve.LastParameter() - span * 0.01), curve.Value(curve.FirstParameter() + span * 0.01))
    first = spline.fit[0]
    a = math.atan2(first[1] - into.Y(), first[0] - into.X())
    b = math.atan2(out.Y() - first[1], out.X() - first[0])
    assert abs(math.remainder(a - b, 2 * math.pi)) < math.radians(25), "the curve still turns a corner at its first fit point"
    # judged on the screen where the two curves part most: the smooth curve is drawn there, the cornered one no longer
    smooth = curve_points(spline, 400)
    here = max(smooth, key=lambda q: min(math.dist(q, c) for c in cornered))
    gone = max(cornered, key=lambda c: min(math.dist(c, q) for q in smooth))
    apart = min(math.dist(here, c) for c in cornered), min(math.dist(gone, q) for q in smooth)
    assert min(apart) * abs(at(canvas, session, 10.0, 0.0).x() - at(canvas, session, 0.0, 0.0).x()) / 10.0 >= 5, f"the two curves never part by 5 px ({apart} mm)"
    assert has_colour_near(image, ratio, at(canvas, session, *here), is_sketch_blue, 1), "the smooth closed curve is not drawn where it leaves the cornered one"
    assert not has_colour_near(image, ratio, at(canvas, session, *gone), is_sketch_blue, 1), "the cornered curve is still drawn"

    key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    ed = editor(session)
    spline = ed.sketch.entities["S1"]
    assert not spline.closed and spline.fit == [pytest.approx(q, abs=1e-9) for q in joined_fit], "Ctrl+Z did not give the joined, open spline back"
    assert any(c.type == "coincident" for c in ed.sketch.constraints.values()) and session.undo.labels()[0] == history
    key(qtbot, window, Qt.Key.Key_Y, CTRL)
    settle(qtbot, canvas, 3)
    spline = editor(session).sketch.entities["S1"]
    assert spline.closed and len(spline.fit) == 4 and not any(c.type == "coincident" for c in editor(session).sketch.constraints.values()), "Ctrl+Y did not close it again"
