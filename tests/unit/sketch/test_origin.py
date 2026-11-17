"""Session 4g fix 6: the sketch origin, a point of every sketch (reference
2.3, 6.9; an Autodesk engineering director's forum answer: the origin is a
point in every sketch that cannot be deleted, drawn only when selected, and
a line started there is a separate end joined to it by a coincident; a line
drawn from it turns black at once, and its end cannot be dragged away until
that coincident is deleted). Headless: the model, the solver, the drag, the
snap table and the plain-English message; the click and the typed 0,0 on
the real window are in ``tests/ui/sketch/test_sketch_chunk4_command_line.py``."""

from __future__ import annotations

import math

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


def test_the_origin_is_picked_like_a_point_before_a_curve_and_after_a_point_of_the_geometry_on_it():
    """P20 (chunk 5 decision 22; reference 2.3): the origin is picked wherever a point is, selected, never deleted
    or dragged; a point of the geometry lying on it wins the tie (departure 38), a box never takes it."""
    from jjcad.core.sketch.constraints import kind_of
    from jjcad.core.sketch.hittest import box_select, pick, pick_kinds
    from tests.unit.sketch.test_constraints import make
    from tests.unit.sketch.test_selection import project

    s = Sketch()
    s.add_line((-20.0, 0.0), (20.0, 0.0))  # L1 through the origin
    at = (project(0.0, 0.0)[0] + 2.0, project(0.0, 0.0)[1] - 1.0)  # 2.2 px off the origin, on L1's pick band
    assert pick(s, at, project) == "origin"  # a point before the curve (U23)
    assert pick_kinds(s, at, project, ("point", "line")) == "origin"
    assert pick_kinds(s, at, project, ("line",)) == "L1"  # a pick that takes no point still gets the line
    assert kind_of(s, "origin") == "point"
    assert "origin" not in box_select(s, (450.0, 350.0, 550.0, 450.0), project, crossing=True)
    editor, _session = make(s)
    editor.set_selection(["origin"])
    assert editor.selection == ["origin"] and editor.kind_of("origin") == "point" and editor.describe_selection() == "1 Sketch Point selected"
    with pytest.raises(SketchError, match="The sketch origin is part of every sketch and cannot be deleted"):
        editor.delete_selection()
    with pytest.raises(SketchError, match="The sketch origin does not move"):
        editor.begin_drag("origin", (0.0, 0.0))
    from types import SimpleNamespace

    from jjcad.plugins.sketch.modify_tools import FilletTool
    from tests.unit.sketch.test_dimension_tool import make as make_headless  # sketch millimetres as pixels

    fillet_editor, fillet_session = make_headless(s.copy())
    assert FilletTool(fillet_session, fillet_editor)._curve_or_point(SimpleNamespace(xy=(1.0, 0.5))) == "L1"  # not a Fillet pick: the line there
    s.add_line((0.0, 0.0), (0.0, 20.0))  # L2 starts on the origin: its end is taken there
    assert pick(s, at, project) == "L2.start"


def test_a_dimension_from_the_origin_to_a_point_and_a_constraint_tool_take_the_origin(sketch_registry):
    """P20: the Dimension tool picks the origin and a point and measures between them, the value moving the point;
    the Coincident tool joins a point to the origin (the point moves, the origin stays); Fix refuses the origin."""
    from jjcad.core.sketch.constraints import spec_by_type
    from jjcad.core.sketch.hittest import pick_kinds
    from jjcad.plugins.sketch.constraint_tools import ConstraintTool
    from jjcad.plugins.sketch.dimension_tool import PICK_KINDS, DimensionTool
    from tests.unit.sketch.test_dimension_tool import make
    from tests.unit.sketch.test_selection import project

    s = Sketch()
    s.add_point((30.0, 40.0))  # P1, 50 mm from the origin
    s.add_point((-12.0, 7.0))  # P2
    editor, session = make(s, sketch_registry)  # a real session: the constraint tool's picks go through its command (item E5c)
    tool = DimensionTool(session, editor)
    picked = pick_kinds(editor.sketch, (project(0, 0)[0] + 1.0, project(0, 0)[1]), project, PICK_KINDS)
    assert picked == "origin"
    tool.picks = [picked, "P1"]
    kind, refs, quadrant = tool._resolve(None)
    assert (kind, refs) == ("distance", ["origin", "P1"])
    dimension = editor.add_dimension(kind, refs, quadrant)
    assert dimension is not None and not dimension.driven and dimension.value == pytest.approx(50.0)
    editor.set_dimension_expression(dimension.id, "65")
    assert math.dist(editor.sketch.point("P1"), (0.0, 0.0)) == pytest.approx(65.0, abs=1e-6)  # the free point moved to 65 from the origin
    editor.set_tool(None)
    coincident = ConstraintTool(session, editor, spec_by_type("coincident"))
    coincident.picks = ["P2", "origin"]
    coincident._apply()
    assert editor.sketch.point("P2") == pytest.approx((0.0, 0.0), abs=1e-9)
    assert any(c.type == "coincident" and sorted(c.refs) == ["P2", "origin"] for c in editor.sketch.constraints.values())
    fix = spec_by_type("fix")
    assert fix.refs_for(editor.sketch, ["origin"]) is None and fix.explain(editor.sketch, ["origin"]) == "The sketch origin is fixed already; it cannot be fixed or unfixed"


def test_a_conflict_with_the_origin_names_it_in_plain_english():
    s = Sketch()
    s.add_line((5.0, 5.0), (30.0, 20.0))
    s.add_constraint("fix", ["L1.start"])
    s.add_constraint("coincident", ["origin", "L1.start"], badge=False)
    report = solve_sketch(s)
    assert report.status == "failed" and "joining the line's start to the sketch origin" in report.message, report.message
