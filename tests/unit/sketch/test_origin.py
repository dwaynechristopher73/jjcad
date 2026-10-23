"""Session 4g fix 6: the sketch origin, a point of every sketch (reference
2.3, 6.9; an Autodesk engineering director's forum answer: the origin is a
point in every sketch that cannot be deleted, drawn only when selected, and
a line started there is a separate end joined to it by a coincident; a line
drawn from it turns black at once, and its end cannot be dragged away until
that coincident is deleted). Headless: the model, the solver, the drag, the
snap table and the plain-English message; the click and the typed 0,0 on
the real window are in ``tests/ui/sketch/test_sketch_chunk4_command_line.py``."""

from __future__ import annotations

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.drag import DragSession
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.snaps import SnapQuery, build_context, find, snap_constraints
from jjcad.core.sketch.solve import solve_sketch

SCALE = 0.5  # mm per pixel


def joined_line() -> Sketch:
    """A line whose start a click on the origin joined to it."""
    s = Sketch()
    s.add_line((0.0, 0.0), (30.0, 20.0))
    s.add_constraint("coincident", ["origin", "L1.start"], badge=False)
    return s


def test_a_point_joined_to_the_origin_is_held_there_and_is_not_a_free_end():
    s = joined_line()
    assert s.is_point_ref("origin") and s.point("origin") == (0.0, 0.0) and "origin" not in s.point_refs()
    assert s.free_endpoints() == ["L1.end"]  # no hollow ring at the origin
    report = solve_sketch(s)
    assert report.ok and report.dof == 2  # the start is fixed at the origin: only the end is free
    s.set_point("L1.start", 3.0, 4.0)  # moved off by hand: the solve puts it back on the origin
    assert solve_sketch(s).ok and s.point("L1.start") == pytest.approx((0.0, 0.0), abs=1e-9)
    with pytest.raises(SketchError, match="The sketch origin does not move"):
        s.set_point("origin", 1.0, 0.0)
    again = Sketch.from_params(s.to_params())  # validated on load: the reference is a known point
    assert [c.refs for c in again.constraints.values()] == [["origin", "L1.start"]]
    s.remove_constraint(next(iter(s.constraints)))  # the right-click Delete Coincident: free again
    assert solve_sketch(s).dof == 4 and s.free_endpoints() == ["L1.start", "L1.end"]


def test_a_drag_cannot_pull_a_point_off_the_origin_and_the_rest_still_moves():
    s = joined_line()
    solve_sketch(s)
    drag = DragSession(s, "L1.start", (0.0, 0.0))
    assert not drag.move_to((10.0, 5.0))
    assert s.point("L1.start") == pytest.approx((0.0, 0.0), abs=1e-9)
    drag = DragSession(s, "L1.end", (30.0, 20.0))
    assert drag.move_to((40.0, 10.0))
    assert s.point("L1.end") == pytest.approx((40.0, 10.0), abs=1e-6) and s.point("L1.start") == pytest.approx((0.0, 0.0), abs=1e-9)


def test_the_origin_is_a_point_snap_that_yields_to_a_point_of_the_geometry_on_it():
    empty = build_context(Sketch())
    snap = find(empty, SnapQuery((0.6, -0.4), SCALE))  # 1.4 px from the origin
    assert snap.kind == "endpoint" and snap.ref == "origin" and snap.point == (0.0, 0.0)
    assert snap_constraints(snap, "L1.start", "L1") == [("coincident", ["origin", "L1.start"])]
    assert find(empty, SnapQuery((0.6, -0.4), SCALE, ctrl=True)) is None  # Ctrl: no snap (2.3)
    assert find(empty, SnapQuery((4.5, 0.0), SCALE)) is None  # 9 px away: out of reach
    # a line's end on the origin is taken before the origin (departure 38): a tangent arc starts
    # from it and a chain closes on it; with the end held by solver residue a hair off, the same
    s = Sketch()
    s.add_line((0.0, 0.0), (20.0, 0.0))
    s.add_arc((5.0, 0.0), 5.0, 3.141592653589793, 1.5707963267948966)  # starts at (0, 0)
    for query in ((0.6, -0.4), (0.0, 0.0)):
        assert find(build_context(s), SnapQuery(query, SCALE)).ref in ("L1.start", "A1.start")
    s.set_point("L1.start", 7e-15, -3e-15)
    assert find(build_context(s), SnapQuery((0.0, 0.0), 1e-6 / 8.0)).ref in ("L1.start", "A1.start")  # a typed 0,0 (EXACT_MM)


def test_a_conflict_with_the_origin_names_it_in_plain_english():
    s = Sketch()
    s.add_line((5.0, 5.0), (30.0, 20.0))
    s.add_constraint("fix", ["L1.start"])
    s.add_constraint("coincident", ["origin", "L1.start"], badge=False)
    report = solve_sketch(s)
    assert report.status == "failed" and "joining the line's start to the sketch origin" in report.message, report.message
