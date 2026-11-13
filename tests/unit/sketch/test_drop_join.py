"""Chunk 6b item F24 (decision 287): a point dragged and let go on another point is joined to it (headless).

Autodesk's API, ``SketchPoint.merge``: "Merges the input sketch point into this sketch point." and "This is the
equivalent of dragging a sketch point on top of another sketch point in the user interface." JJ CAD's form of the
merged point is the join a drawn chain's ends have: a point-to-point coincident with no badge (reference 14.9). The
drag and the join are one undo step; Ctrl joins nothing; a drop the sketch refuses goes back with its reason said.
What no Autodesk page settles is Confirm rows U111 to U115 (``docs/PHASE2-PLAN.md``).

The editor's half, by its own calls; the window's half (the marker, the glyph, the free-end dots, the status bar) is
``tests/ui/sketch/test_chunk6b_drop_join.py``'s.
"""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.conftest import rectangle
from tests.unit.sketch.test_spline_joined_ends import FIT, open_editor

SCALE = 0.25  # millimetres to a pixel: the point snap's 8 px reach is 2 mm


def two_lines() -> Sketch:
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (40.0, 0.0))
    sketch.add_line((42.0, 10.0), (60.0, 30.0))
    assert solve_sketch(sketch).status == "ok"
    return sketch


def undo_steps(session) -> list[str]:
    """The labels of the steps Ctrl+Z would take back."""
    return list(session.undo.labels()[0])


def joints(sketch: Sketch) -> list:
    return [c for c in sketch.constraints.values() if c.type == "coincident"]


def drag_onto(editor, item: str, near: tuple[float, float], ctrl: bool = False) -> None:
    """Press on ``item`` and move, in four moves, to ``near``."""
    start = editor.sketch.point(item)
    editor.begin_drag(item, start)
    for i in range(1, 5):
        editor.drag_to((start[0] + (near[0] - start[0]) * i / 4, start[1] + (near[1] - start[1]) * i / 4), SCALE, ctrl)


def test_a_line_end_let_go_on_another_lines_end_is_joined_to_it_in_one_undo_step():
    session, editor = open_editor(two_lines())
    steps, dof = len(undo_steps(session)), editor.report.dof
    drag_onto(editor, "L1.end", (41.0, 9.0))  # 1.4 mm short of L2's start: inside the snap's reach
    assert editor.drop is not None and editor.drop.ref == "L2.start" and editor.drop.kind == "endpoint" and editor.drop.glyph == "coincident"
    assert editor.drop.point == pytest.approx((42.0, 10.0)) and not editor.drop_refusal
    assert joints(editor.sketch) == [], "the join was written before the release"
    report = editor.end_drag()
    assert report is not None and report.ok and editor.drop is None
    sketch = editor.sketch
    (joint,) = joints(sketch)
    assert joint.refs == ["L2.start", "L1.end"] and joint.badge is False  # as a drawn chain's joint is written
    assert sketch.point("L1.end") == pytest.approx((42.0, 10.0), abs=1e-9), "the dragged point is not on the target"
    assert sketch.point("L2.start") == pytest.approx((42.0, 10.0), abs=1e-9) and sketch.point("L2.end") == pytest.approx((60.0, 30.0), abs=1e-9), (
        "the target moved"
    )
    assert editor.report.dof == dof - 2
    assert not {"L1.end", "L2.start"} & set(sketch.free_endpoints()), "a joined end is still a free end"
    assert len(undo_steps(session)) == steps + 1, undo_steps(session)

    # the corner moves as one
    editor.begin_drag("L2.start", (42.0, 10.0))
    editor.drag_to((45.0, 16.0), SCALE)
    assert editor.drop is None, "a point already joined to the dragged one is no target"
    editor.end_drag()
    assert editor.sketch.point("L1.end") == pytest.approx((45.0, 16.0), abs=1e-9) and editor.sketch.point("L2.start") == pytest.approx((45.0, 16.0), abs=1e-9)
    assert len(joints(editor.sketch)) == 1
    session.do_undo()

    # Delete Coincident frees them, as it frees a drawn chain's joint
    editor.delete_coincident("L1.end")
    assert joints(editor.sketch) == [] and {"L1.end", "L2.start"} <= set(editor.sketch.free_endpoints())
    session.do_undo()

    # one Ctrl+Z takes the join and the drag back together
    session.do_undo()
    assert len(undo_steps(session)) == steps
    assert joints(editor.sketch) == [] and editor.sketch.point("L1.end") == pytest.approx((40.0, 0.0), abs=1e-9)
    session.do_redo()
    assert len(joints(editor.sketch)) == 1 and editor.sketch.point("L1.end") == pytest.approx((42.0, 10.0), abs=1e-9)


def test_ctrl_joins_nothing_and_neither_does_a_release_out_of_reach():
    session, editor = open_editor(two_lines())
    drag_onto(editor, "L1.end", (41.0, 9.0), ctrl=True)
    assert editor.drop is None, "Ctrl held still finds a point to join"
    assert editor.end_drag(join=False).ok
    assert joints(editor.sketch) == [] and editor.sketch.point("L1.end") == pytest.approx((41.0, 9.0), abs=1e-9)  # the drag itself is kept
    session.do_undo()

    drag_onto(editor, "L1.end", (41.0, 9.0))  # found on the way, Ctrl pressed only for the release
    assert editor.drop is not None
    assert editor.end_drag(join=False).ok
    assert joints(editor.sketch) == [] and editor.drop is None
    session.do_undo()

    drag_onto(editor, "L1.end", (39.0, 8.0))  # 3.6 mm from L2's start: out of the 2 mm reach
    assert editor.drop is None
    assert editor.end_drag().ok and joints(editor.sketch) == []


def test_only_a_point_drag_joins_never_a_curve_dragged_by_its_body():
    session, editor = open_editor(two_lines())
    editor.begin_drag("L1", (39.0, 0.0))  # pressed on the line's body, 1 mm from its end
    editor.drag_to((41.0, 10.0), SCALE)  # the pointer 1 mm from L2's start, the line's end on it
    assert editor.sketch.point("L1.end") == pytest.approx((42.0, 10.0), abs=1e-9)
    assert editor.drop is None, "a curve dragged by its body found a point to join"
    assert editor.end_drag().ok and joints(editor.sketch) == []


def test_a_drop_on_a_fully_held_point_joins_and_the_held_point_stays():
    sketch = two_lines()
    sketch.add_constraint("fix", ["L2"])
    session, editor = open_editor(sketch)
    drag_onto(editor, "L1.end", (42.5, 10.5))
    assert editor.end_drag().ok
    assert len(joints(editor.sketch)) == 1
    assert editor.sketch.point("L1.end") == pytest.approx((42.0, 10.0), abs=1e-9) and editor.sketch.point("L2.start") == pytest.approx((42.0, 10.0), abs=1e-9)


def test_a_drop_onto_the_sketch_origin_joins_the_point_to_it():
    sketch = Sketch()
    sketch.add_line((1.5, 6.0), (40.0, 12.0))
    solve_sketch(sketch)
    session, editor = open_editor(sketch)
    drag_onto(editor, "L1.start", (0.6, 0.8))
    assert editor.drop is not None and editor.drop.ref == "origin"
    assert editor.end_drag().ok
    (joint,) = joints(editor.sketch)
    assert joint.refs == ["origin", "L1.start"] and joint.badge is False
    assert editor.sketch.point("L1.start") == pytest.approx((0.0, 0.0), abs=1e-9)


def test_a_drop_the_sketch_refuses_goes_back_with_its_reason_and_leaves_no_undo_step():
    sketch = two_lines()
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0)  # the end cannot leave its circle of 40 mm
    sketch.add_constraint("fix", ["L2"])  # and the target, 43.2 mm from L1's start, cannot come to it
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    steps, params = undo_steps(session), editor.feature.params
    messages = []
    editor.subscribe(lambda event: messages.append(editor.message) if event == "message" else None)
    drag_onto(editor, "L1.end", (41.5, 9.5))
    assert editor.drop is not None and editor.drop.ref == "L2.start"
    assert math.dist(editor.sketch.point("L1.end"), (40.0, 0.0)) > 5.0, "the drag did not move the end round its circle"
    report = editor.end_drag()
    assert report is not None and report.status == "failed"
    assert "was not joined and went back" in report.message and "d1" in report.message, report.message
    assert messages and messages[-1] == report.message, "the reason was not said"
    assert undo_steps(session) == steps and editor.feature.params == params
    assert joints(editor.sketch) == [] and editor.sketch.point("L1.end") == pytest.approx((40.0, 0.0), abs=1e-9), (
        "the geometry is not back where the drag began"
    )


def test_a_lines_end_on_its_own_start_is_refused_with_a_message():
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (6.0, 0.0))
    solve_sketch(sketch)
    session, editor = open_editor(sketch)
    steps = undo_steps(session)
    drag_onto(editor, "L1.end", (1.0, 0.5))
    assert editor.drop is not None and editor.drop.ref == "L1.start"
    assert "same curve" in editor.drop_refusal  # the painter shows no marker for it
    report = editor.end_drag()
    assert report is not None and report.status == "failed" and "two points of the same curve cannot be joined" in report.message, report.message
    assert undo_steps(session) == steps and joints(editor.sketch) == []
    assert editor.sketch.point("L1.end") == pytest.approx((6.0, 0.0), abs=1e-9)


def test_a_splines_end_on_its_own_other_end_makes_the_joined_spline():
    sketch = Sketch()
    make_spline(sketch, FIT)  # its ends (0, 0) and (5, -12)
    solve_sketch(sketch)
    session, editor = open_editor(sketch)
    assert len(editor.regions) == 0
    drag_onto(editor, "S1.p4", (0.8, -0.6))
    assert editor.drop is not None and editor.drop.ref == "S1.p0" and not editor.drop_refusal
    assert editor.end_drag().ok
    spline = editor.sketch.entities["S1"]
    (joint,) = joints(editor.sketch)
    assert set(joint.refs) == {"S1.p0", "S1.p4"}
    assert spline.fit[4] == pytest.approx((0.0, 0.0), abs=1e-9) and spline.fit[0] == pytest.approx((0.0, 0.0), abs=1e-9) and not spline.closed
    assert [spline.fit[i] for i in (1, 2, 3)] == [pytest.approx(FIT[i], abs=1e-9) for i in (1, 2, 3)], "the other fit points moved"
    assert len(editor.regions) == 1, "the joined spline bounds no profile"


def test_a_point_that_does_not_move_still_shows_and_takes_its_target():
    sketch = rectangle_and_line()
    session, editor = open_editor(sketch)
    events = []
    editor.subscribe(events.append)
    editor.begin_drag("L5.start", (41.0, 1.0))
    assert editor.drag_to((40.5, 0.5), SCALE) is False  # the line is fixed: nothing moves
    assert editor.drop is not None and editor.drop.ref in ("L1.end", "L2.start")
    assert events == ["preview"], events  # the marker is drawn though nothing moved
    report = editor.end_drag()
    assert report is not None and report.status == "failed" and "was not joined and went back" in report.message, report.message
    assert len(joints(editor.sketch)) == 4 and undo_steps(session) == [], "a refused drop wrote something"


def rectangle_and_line() -> Sketch:
    """A fixed rectangle and a fixed line whose start lies 1.4 mm from the rectangle's corner (40, 0)."""
    sketch = Sketch()
    lines = rectangle(sketch, 0, 0, 40, 25)
    for line in lines:
        sketch.add_constraint("fix", [line.id])
    extra = sketch.add_line((41.0, 1.0), (60.0, 5.0))
    sketch.add_constraint("fix", [extra.id])
    assert solve_sketch(sketch).status == "ok"
    return sketch


# -- F24's review (S179) --------------------------------------------------------------------------


def test_a_centre_a_middle_fit_point_and_a_sketch_point_are_joined_by_a_drop_too():
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (40.0, 0.0))
    sketch.add_circle((20.0, 20.0), 5.0)
    make_spline(sketch, [(60.0, 0.0), (70.0, 10.0), (80.0, 0.0), (90.0, 10.0)])
    dot = sketch.add_point((10.0, 30.0))
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    for item, target, near in (("C1.center", "L1.start", (0.5, 0.5)), ("S1.p1", "L1.end", (40.5, 0.4)), (dot.id, "S1.p0", (60.4, 0.6))):
        place = editor.sketch.point(target)
        drag_onto(editor, item, near)
        assert editor.drop is not None and editor.drop.ref == target, (item, editor.drop)
        assert editor.end_drag().ok, item
        assert editor.sketch.point(item) == pytest.approx(place, abs=1e-9) and editor.sketch.point(target) == pytest.approx(place, abs=1e-9), item
        assert [target, item] in [c.refs for c in joints(editor.sketch)], item
    assert len(undo_steps(session)) == 3


def test_a_point_of_hidden_construction_geometry_is_no_target():
    sketch = two_lines()
    sketch.entities["L2"].linetype = "construction"
    sketch.options["show_construction"] = False
    session, editor = open_editor(sketch)
    drag_onto(editor, "L1.end", (41.0, 9.0))
    assert editor.drop is None, "a point the user cannot see is a target"
    assert editor.end_drag().ok and joints(editor.sketch) == []


def test_an_own_point_that_cannot_be_joined_does_not_stand_in_the_way_of_a_point_behind_it():
    sketch = Sketch()
    sketch.add_arc((10.0, 10.0), 3.0, 0.0, math.pi / 2)  # its end (10, 13), its centre (10, 10)
    sketch.add_line((11.0, 11.0), (30.0, 20.0))
    make_spline(sketch, [(50.0, 0.0), (51.0, 0.5), (52.0, 0.0), (60.0, 5.0)])
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    editor.begin_drag("A1.end", (10.0, 13.0))
    editor.drag_to((10.4, 10.4), SCALE)  # the arc's own centre 0.6 mm away, the line's start 0.8 mm
    assert editor.drop is not None and editor.drop.ref == "L1.start" and not editor.drop_refusal, (editor.drop, editor.drop_refusal)
    editor.cancel_drag()
    editor.begin_drag("S1.p1", (51.0, 0.5))
    editor.drag_to((50.4, 0.2), SCALE)  # the spline's own first fit point 0.4 mm away: not its other end
    assert editor.drop is None and not editor.drop_refusal, "a neighbouring fit point throws the drag away"
    editor.cancel_drag()


def test_a_join_takes_away_the_on_curve_coincident_it_makes_idle():
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (60.0, 0.0))
    sketch.add_line((60.0, -20.0), (60.0, 30.0))
    sketch.add_constraint("fix", ["L2"])
    sketch.add_constraint("coincident", ["L1.end", "L2"])  # L1's end held on L2
    assert solve_sketch(sketch).status == "ok"
    session, editor = open_editor(sketch)
    drag_onto(editor, "L1.end", (60.5, -19.2))  # along L2 to its start
    assert editor.drop is not None and editor.drop.ref == "L2.start"
    report = editor.end_drag()
    assert report.ok and "already satisfied" not in report.message, report.message
    assert [c.refs for c in joints(editor.sketch)] == [["L2.start", "L1.end"]], "the on-curve Coincident stayed, saying nothing more"
    assert editor.report.dof == 2 and not editor.report.redundant


def test_a_target_found_before_the_working_copy_was_replaced_is_dropped():
    session, editor = open_editor(two_lines())
    editor.begin_drag("L2.end", (60.0, 30.0))
    editor.drag_to((62.0, 33.0), SCALE)
    editor.end_drag()
    drag_onto(editor, "L1.end", (41.0, 9.0))
    assert editor.drop is not None
    session.do_undo()  # Ctrl+Z with the button still down: the working copy is read again
    assert editor.end_drag() is not None  # no error; the release writes nothing
    assert joints(editor.sketch) == [] and editor.sketch.point("L1.end") == pytest.approx((40.0, 0.0), abs=1e-9) and undo_steps(session) == []
