"""Phase 2.5 item E5b: Line, the rectangles, circles, arcs, ellipse, polygons, slots, spline, point and text are typed
operations. Each test here runs one the typed way (``Session.execute``) with keyword parameters on a session with no
window and the six built-in plugins, and asserts the entities, joints, constraints and dimensions it makes as the
canvas tool made them; the window's own tests (``tests/ui/sketch``) and the replay-parity check compare the two."""

from __future__ import annotations

import math
from types import SimpleNamespace

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session
from jjcad.solver.backend import DEGENERATE_LENGTH


@pytest.fixture(scope="module")
def registry():
    registry = Registry()
    manager = PluginManager(registry)
    assert len(manager.discover_builtin()) == 7  # the MCP add-on the seventh (item E8)
    yield registry
    manager.unload_all()


@pytest.fixture
def session(registry):
    session = Session(registry)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    return session


def run(session, command, params):
    """One operation: its result's value, the one undo step it made checked."""
    depth = session.undo.depth
    result = session.execute(command, params)
    assert result.ok, result.error
    assert session.undo.depth == depth + 1, f"{command} made {session.undo.depth - depth} undo steps"
    return result.value


def refused(session, command, params, code):
    """A refusal with ``code`` that leaves the sketch and the undo list as they were."""
    before, depth = session.active_sketch.sketch.to_params(), session.undo.depth
    result = session.execute(command, params)
    assert not result.ok and result.error.code == code, result.error
    assert session.active_sketch.sketch.to_params() == before and session.undo.depth == depth
    return result.error


def at(x, y):
    return {"at": [float(x), float(y)]}


def sketch_of(session):
    return session.active_sketch.sketch


def constraints(sketch, *ids):
    """The constraints that name any of ``ids`` (or every one), as (type, refs, badge), sorted."""
    found = [c for c in sketch.constraints.values() if not ids or any(r.split(".")[0] in ids for r in c.refs)]
    return sorted((c.type, tuple(c.refs), c.badge) for c in found)


def dimensions(sketch):
    return sorted((d.type, tuple(d.refs), d.expr) for d in sketch.dimensions.values())


def test_line_its_joint_its_snap_and_its_typed_values(session):
    first = run(session, "sketch.line", {"points": [at(0, 0), at(40, 0)], "values": {"length": "40"}})
    assert first["sketch"] == "Sketch1" and len(first["added"]) == 1
    sketch = sketch_of(session)
    (a,) = first["added"]
    line = sketch.entities[a]
    assert (line.type, line.linetype) == ("line", "normal")
    assert line.start == pytest.approx((0.0, 0.0)) and line.end == pytest.approx((40.0, 0.0))
    assert dimensions(sketch) == [("distance", (f"{a}.start", f"{a}.end"), "40")]
    # the chain's next line: joined to the first's end (no badge), vertical on itself where it aligns with its own start
    second = run(session, "sketch.line", {
        "points": [{"joins": f"{a}.end"}, {"at": [40.0, 30.0], "snap": "vertical", "refs": [f"{a}.end"], "group": "tracking"}],
        "linetype": "construction",
    })  # fmt: skip
    (b,) = second["added"]
    sketch = sketch_of(session)
    assert sketch.entities[b].linetype == "construction"
    assert constraints(sketch, b) == [("coincident", (f"{a}.end", f"{b}.start"), False), ("vertical", (b,), True)]
    # a typed Length the sketch cannot meet (both ends on the 40 mm line's ends): not made, its d-number not taken
    counter = session.document.dimension_counter
    error = refused(session, "sketch.line", {"points": [{"joins": f"{a}.start"}, {"joins": f"{a}.end"}], "values": {"length": "10"}}, "sketch.edit.unsolved")
    assert error.message and session.document.dimension_counter == counter


def test_a_place_on_a_curve_and_a_handle_that_names_nothing(session):
    (a,) = run(session, "sketch.line", {"points": [at(0, 0), at(40, 0)]})["added"]
    (b,) = run(session, "sketch.line", {"points": [{"on": a, "at": [20.0, 0.0]}, at(20, 25)]})["added"]
    assert constraints(sketch_of(session), b) == [("coincident", (f"{b}.start", a), True)]
    error = refused(session, "sketch.line", {"points": [{"joins": "L99.end"}, at(5, 5)]}, "handle.gone")
    assert "L99.end" in error.message and error.params == ("points",)
    assert refused(session, "sketch.line", {"points": [{"on": "L99", "at": [1.0, 1.0]}, at(5, 5)]}, "handle.gone").ids == ("L99",)
    snapped = {"at": [1.0, 1.0], "snap": "intersection", "refs": [a, "L98"]}
    assert refused(session, "sketch.line", {"points": [snapped, at(5, 5)]}, "handle.gone").ids == ("L98",)
    refused(session, "sketch.line", {"points": [at(0, 0)]}, "command.params.invalid")
    error = refused(session, "sketch.line", {"points": [at(0, 0), at(10, 0)], "values": {"length": "nonsense"}}, "command.params.invalid")
    assert error.params == ("values",) and "Length" in error.message


def test_two_point_rectangle(session):
    value = run(session, "sketch.rectangle", {"points": [at(0, 0), at(30, 20)], "values": {"width": "30"}})
    sketch = sketch_of(session)
    a, b, c, d = value["added"]
    assert [sketch.entities[i].type for i in value["added"]] == ["line"] * 4
    kinds = [t for t, _refs, _badge in constraints(sketch, a, b, c, d)]
    assert kinds.count("coincident") == 4 and kinds.count("horizontal") == 2 and kinds.count("vertical") == 2
    assert dimensions(sketch) == [("distance_x", (f"{a}.start", f"{a}.end"), "30")]


def test_three_point_rectangle(session):
    value = run(session, "sketch.rectangle.3point", {"points": [at(0, 0), at(30, 0), at(10, 12)], "values": {"distance2": "20"}})
    sketch = sketch_of(session)
    a, b, c, d = value["added"]
    assert sketch.entities[c].start == pytest.approx((30.0, 20.0))  # the typed Distance 2 on the third place's side
    kinds = [t for t, _refs, _badge in constraints(sketch, a, b, c, d)]
    assert kinds.count("perpendicular") == 1 and kinds.count("parallel") == 2 and kinds.count("coincident") == 4
    assert dimensions(sketch) == [("distance", (f"{b}.start", f"{b}.end"), "20")]


def test_center_rectangle(session):
    value = run(session, "sketch.rectangle.center", {"points": [at(0, 0), at(15, 10)]})
    sketch = sketch_of(session)
    types = [(sketch.entities[i].type, sketch.entities[i].linetype) for i in value["added"]]
    assert types == [("line", "normal")] * 4 + [("line", "construction")] * 2 + [("point", "construction")]
    centre = sketch.entities[value["added"][-1]]
    assert centre.at == pytest.approx((0.0, 0.0))


def test_center_diameter_circle_of_a_typed_diameter_and_on_a_point(session):
    (a,) = run(session, "sketch.line", {"points": [at(0, 0), at(40, 0)]})["added"]
    value = run(session, "sketch.circle", {"points": [{"joins": f"{a}.end"}], "values": {"diameter": "20"}})
    sketch = sketch_of(session)
    (c,) = value["added"]
    assert sketch.entities[c].radius == pytest.approx(10.0) and sketch.entities[c].center == pytest.approx((40.0, 0.0))
    assert constraints(sketch, c) == [("coincident", (f"{a}.end", f"{c}.center"), False)]
    assert dimensions(sketch) == [("diameter", (c,), "20")]
    refused(session, "sketch.circle", {"points": [at(5, 5)]}, "command.params.invalid")  # no edge and no diameter


def test_two_point_and_three_point_circles(session):
    (c,) = run(session, "sketch.circle.2point", {"points": [at(0, 0), at(20, 0)]})["added"]
    circle = sketch_of(session).entities[c]
    assert circle.center == pytest.approx((10.0, 0.0)) and circle.radius == pytest.approx(10.0)
    (d,) = run(session, "sketch.circle.3point", {"points": [at(60, 0), at(50, 10), at(40, 0)]})["added"]
    circle = sketch_of(session).entities[d]
    assert circle.center == pytest.approx((50.0, 0.0)) and circle.radius == pytest.approx(10.0)
    error = refused(session, "sketch.circle.3point", {"points": [at(0, 30), at(10, 30), at(20, 30)]}, "command.params.invalid")
    assert "in a line" in error.message


def test_a_circle_through_places_no_number_holds_is_refused_in_its_own_words(session):
    """The nightly fuzz of 2026-12-18 (the kept ask b848f1332c0c4fab): a place 1e308 mm out gives the circle through
    three places a centre and a radius that are no numbers. Until commit 04a4742 the design was kept from it by an
    accident: the region split's ``_prune`` raised on such a circle and the commit safety net refused the edit. The
    split no longer raises (item E28), so the tool refuses the circle itself, before anything is added. Two places as
    far apart as numbers go give the circle on them a radius past any number, refused the same way."""
    for far in (1e308, -1e308):
        for place in range(3):
            for axis in range(2):
                points = [[0.0, 0.0], [10.0, 0.0], [5.0, 5.0]]
                points[place][axis] = far
                error = refused(session, "sketch.circle.3point", {"points": [{"at": p} for p in points]}, "command.params.invalid")
                assert error.message == "3-Point Circle: those places are too far apart for a circle a sketch can hold; give nearer places", error.message
    error = refused(session, "sketch.circle.2point", {"points": [at(1e308, 0), at(-1e308, 0)]}, "command.params.invalid")
    assert error.message == "2-Point Circle: those places are too far apart for a circle a sketch can hold; give nearer places", error.message
    assert not sketch_of(session).entities


def test_tangent_circles_take_lines_only(session):
    (a,) = run(session, "sketch.line", {"points": [at(0, 0), at(50, 0)]})["added"]
    (b,) = run(session, "sketch.line", {"points": [{"joins": f"{a}.start"}, at(0, 50)]})["added"]
    (c,) = run(session, "sketch.circle.2tangent", {"points": [at(10, 10)], "lines": [a, b]})["added"]
    sketch = sketch_of(session)
    assert sketch.entities[c].radius == pytest.approx(10.0) and sketch.entities[c].center == pytest.approx((10.0, 10.0))
    assert constraints(sketch, c) == [("tangent", (a, c), True), ("tangent", (b, c), True)]
    error = refused(session, "sketch.circle.2tangent", {"points": [at(10, 10)], "lines": [a, c]}, "command.params.invalid")
    assert "takes lines only" in error.message
    (d,) = run(session, "sketch.line", {"points": [{"joins": f"{a}.end"}, {"joins": f"{b}.end"}]})["added"]
    (e,) = run(session, "sketch.circle.3tangent", {"points": [at(25, 0), at(0, 25), at(25, 25)], "lines": [a, b, d]})["added"]
    incircle = sketch_of(session).entities[e]
    assert incircle.radius == pytest.approx(50.0 / (2.0 + math.sqrt(2.0)))  # the right triangle's incircle


def test_three_point_arc_with_its_chord(session):
    value = run(session, "sketch.arc", {"points": [at(10, 0), at(-10, 0), at(0, 10)], "values": {"chord": "20"}})
    (a,) = value["added"]
    arc = sketch_of(session).entities[a]
    assert arc.center == pytest.approx((0.0, 0.0)) and arc.radius == pytest.approx(10.0)
    assert dimensions(sketch_of(session)) == [("distance", (f"{a}.start", f"{a}.end"), "20")]


def test_center_point_arc_follows_its_sweep_either_way(session):
    (a,) = run(session, "sketch.arc.center", {"points": [at(0, 0), at(10, 0)], "sweep": 90.0})["added"]
    arc = sketch_of(session).entities[a]
    assert (arc.start_angle, arc.end_angle) == pytest.approx((0.0, math.pi / 2))
    (b,) = run(session, "sketch.arc.center", {"points": [at(40, 0), at(50, 0)], "sweep": -90.0, "values": {"angle": "60"}})["added"]
    arc = sketch_of(session).entities[b]  # clockwise: stored with its ends swapped; the typed Angle on the cursor's side
    assert (arc.start_angle, arc.end_angle) == pytest.approx((-math.pi / 3, 0.0))
    assert ("sweep", (b,), "60") in dimensions(sketch_of(session))


def test_tangent_arc_leaves_the_end_of_a_line(session):
    (a,) = run(session, "sketch.line", {"points": [at(0, 0), at(20, 0)]})["added"]
    (b,) = run(session, "sketch.arc.tangent", {"points": [{"joins": f"{a}.end"}, at(30, 10)]})["added"]
    sketch = sketch_of(session)
    assert sketch.entities[b].type == "arc" and sketch.entities[b].start == pytest.approx((20.0, 0.0))
    assert constraints(sketch, b) == [("coincident", (f"{a}.end", f"{b}.start"), False), ("tangent", (a, b), True)]
    (c,) = run(session, "sketch.circle", {"points": [at(60, 0), at(65, 0)]})["added"]
    error = refused(session, "sketch.arc.tangent", {"points": [{"joins": f"{c}.center"}, at(70, 10)]}, "command.params.invalid")
    assert "end of a line or an arc" in error.message


def test_ellipse(session):
    value = run(session, "sketch.ellipse", {"points": [at(0, 0), at(20, 0), at(0, 10)], "values": {"major": "20"}})
    sketch = sketch_of(session)
    types = [(sketch.entities[i].type, sketch.entities[i].linetype) for i in value["added"]]
    assert types == [("ellipse", "normal"), ("line", "construction"), ("line", "construction")]
    ellipse = sketch.entities[value["added"][0]]
    assert (ellipse.major, ellipse.minor) == pytest.approx((20.0, 10.0))
    refused(session, "sketch.ellipse", {"points": [at(0, 40), at(20, 40), at(30, 40)]}, "command.params.invalid")  # on the first axis
    (a,) = run(session, "sketch.line", {"points": [at(60, 0), at(80, 0)]})["added"]
    centred = run(session, "sketch.ellipse", {"points": [{"joins": f"{a}.end"}, at(100, 0), at(80, 8)]})["added"][0]  # a staged tool's joined place
    assert ("coincident", (f"{a}.end", f"{centred}.center"), False) in constraints(sketch_of(session), centred)


@pytest.mark.parametrize(("command", "points", "sides"), [
    ("sketch.polygon", [at(0, 0), at(10, 0)], 6),
    ("sketch.polygon.inscribed", [at(0, 0), at(10, 0)], 4),
    ("sketch.polygon.edge", [at(0, 0), at(10, 0), at(5, 5)], 5),
])  # fmt: skip
def test_polygons(session, command, points, sides):
    value = run(session, command, {"points": points, "sides": sides})
    sketch = sketch_of(session)
    types = [sketch.entities[i].type for i in value["added"]]
    assert types == ["line"] * sides + ["point"]
    polygon = [c for c in sketch.constraints.values() if c.type == "polygon"]
    assert len(polygon) == 1 and polygon[0].refs == [value["added"][-1], *value["added"][:-1]]


@pytest.mark.parametrize(("command", "points", "extra", "made"), [
    ("sketch.slot", [at(0, 0), at(30, 0), at(30, 5)], {}, ["line", "line", "arc", "arc", "line"]),
    ("sketch.slot.overall", [at(0, 0), at(40, 0), at(30, 5)], {}, ["line", "line", "arc", "arc", "line"]),
    ("sketch.slot.center_point", [at(0, 0), at(15, 0), at(10, 5)], {}, ["line", "line", "arc", "arc", "line", "point"]),
    ("sketch.slot.3point_arc", [at(10, 0), at(-10, 0), at(0, 10), at(0, 12)], {}, ["arc", "arc", "arc", "arc", "arc"]),
    ("sketch.slot.center_point_arc", [at(0, 0), at(20, 0), at(0, 20), at(0, 23)], {"sweep": 90.0}, ["arc", "arc", "arc", "arc", "arc"]),
])  # fmt: skip
def test_slots(session, command, points, extra, made):
    value = run(session, command, {"points": points, "values": {"width": "6"}, **extra})
    sketch = sketch_of(session)
    assert [sketch.entities[i].type for i in value["added"]] == made
    assert any(d.expr == "6" for d in sketch.dimensions.values())


@pytest.mark.parametrize(("command", "points", "made", "degenerate"), [
    ("sketch.line", [at(0, 0), at(0.05, 0)], ["line"], [at(1, 1), at(1, 1)]),
    ("sketch.circle", [at(0, 0), at(0.05, 0)], ["circle"], [at(1, 1), at(1, 1)]),
    ("sketch.slot", [at(0, 0), at(0.15, 0), at(0.15, 0.02)], ["line", "line", "arc", "arc", "line"], [at(1, 1), at(1, 1), at(1, 2)]),
])  # fmt: skip
def test_with_no_scale_given_a_sub_millimetre_entity_is_made_and_only_a_degenerate_one_is_refused(session, command, points, made, degenerate):
    """Decision 327: a create operation run with no ``scale`` (a script, the AI server, a replay) refuses only an entity
    whose defining places stand closer than the model's own limit; a 0.05 mm line, a circle 0.1 mm across and a slot
    0.15 mm long are made. The 2-pixel rule is the window tool's: given the zoom it was drawn at, the operation still
    refuses what the window's stray click would make."""
    value = run(session, command, {"points": points})
    assert [sketch_of(session).entities[i].type for i in value["added"]] == made
    refused(session, command, {"points": degenerate}, "command.params.invalid")
    refused(session, command, {"points": points, "scale": 0.1}, "command.params.invalid")  # 2 pixels at 0.1 mm a pixel


def test_with_no_scale_given_the_degenerate_limit_is_the_solvers_own(session):
    """Decision 338: with no ``scale`` an entity is degenerate below the model's own limit, the solver's
    ``DEGENERATE_LENGTH`` (1e-7 mm), and is refused with the operation's own words; decision 327's 1e-9 mm let a line
    of 5e-8 mm through to the solve, which refused it as ``sketch.edit.unsolved``, saying nothing of its size. The line
    made is 2e-6 mm: the sketch's edge builder refuses a line under ``JOIN_TOLERANCE`` (1e-6 mm), so the decision's 2e-7
    mm passes this check and the solve and is refused when the sketch is rebuilt (S73, for the planner chat)."""
    error = refused(session, "sketch.line", {"points": [at(0, 0), at(5e-8, 0)]}, "command.params.invalid")
    assert "Line: its two ends are too close together" in error.message
    tiny_zoom = {"points": [at(0, 0), at(5e-8, 0)], "scale": 1e-9}  # 2 pixels at 1e-9 mm a pixel fall under the limit
    assert "too close together" in refused(session, "sketch.line", tiny_zoom, "command.params.invalid").message
    (line,) = run(session, "sketch.line", {"points": [at(0, 0), at(2e-6, 0)]})["added"]
    assert sketch_of(session).entities[line].type == "line"
    # the limit held from both sides by a circle (its edge builder takes any radius the solve takes; S73)
    error = refused(session, "sketch.circle", {"points": [at(0, 0), at(DEGENERATE_LENGTH / 2, 0)]}, "command.params.invalid")
    assert "give a place on the circle away from its centre" in error.message
    (circle,) = run(session, "sketch.circle", {"points": [at(0, 0), at(2 * DEGENERATE_LENGTH, 0)]})["added"]
    assert sketch_of(session).entities[circle].radius == pytest.approx(2 * DEGENERATE_LENGTH)


LIMIT_GAP = 1.5e-7  # two parallel lines this far apart hold tangent circles of radius 7.5e-8 mm, under the limit


@pytest.mark.parametrize(("command", "points", "more_lines", "words"), [
    ("sketch.rectangle", [at(0, 0), at(10, 5e-8)], None, "away from the first in both directions"),  # a side of 5e-8 mm
    ("sketch.rectangle.center", [at(0, 0), at(5, 2.5e-8)], None, "away from the centre in both directions"),  # a side of 5e-8 mm
    ("sketch.circle.2tangent", [at(5e-8, 5e-8)], [((0, 0), (0, 50))], None),  # a radius of 5e-8 mm
    ("sketch.circle.2tangent", [at(10, LIMIT_GAP / 2)], [((0, LIMIT_GAP), (20, LIMIT_GAP))], None),  # parallel: a radius of 7.5e-8 mm
    ("sketch.circle.3tangent", [at(5, 0), at(5, LIMIT_GAP), at(10, 2)], [((0, LIMIT_GAP), (20, LIMIT_GAP)), ((10, -5), (10, 5))], None),
    ("sketch.slot.3point_arc", [at(10, 0), at(-10, 0), at(0, 10), at(0, 10 + 5e-8)], None, "too narrow"),  # a half-width of 5e-8 mm
    ("sketch.slot.3point_arc", [at(10, 0), at(-10, 0), at(0, 10), at(0, 5e-8)], None, "wider than its arc's radius allows"),  # an inner radius of 5e-8 mm
    ("sketch.slot", [at(0, 0), at(1, 0), at(1, 7.5e-8)], None, None),  # a width of 1.5e-7 mm: end arcs of radius 7.5e-8 mm
    ("sketch.arc.tangent", [None, at(20, LIMIT_GAP)], None, "the arc is too small to make"),  # a half turn on a 1.5e-7 mm chord
])  # fmt: skip
def test_with_no_scale_a_side_or_radius_under_the_limit_is_refused_by_the_operation_not_the_solve(session, command, points, more_lines, words):
    """Decision 338 (review rounds 1 and 2 on `6c4771c` and `313ffa2`, a blocker each): every size a create operation
    checks with no ``scale`` reads the solver's ``DEGENERATE_LENGTH``; a rectangle's side, a tangent circle's radius
    (the two lines meeting or parallel, or three lines), a curved slot's half-width or inner radius, a straight slot's end
    arcs and a tangent arc's radius under it were passed to the solve, which refused them as ``sketch.edit.unsolved``,
    saying nothing of their size. ``words`` are the operation's own where they name the cause."""
    (a,) = run(session, "sketch.line", {"points": [at(0, 0), at(20, 0)]})["added"]
    params: dict = {"points": [{"joins": f"{a}.end"} if p is None else p for p in points]}
    if more_lines:
        params["lines"] = [a, *(run(session, "sketch.line", {"points": [at(*p0), at(*p1)]})["added"][0] for p0, p1 in more_lines)]
    error = refused(session, command, params, "command.params.invalid")
    assert error.message and (words is None or words in error.message), error


def test_a_running_tools_own_placement_starts_no_command_and_a_run_with_values_does(session, monkeypatch):
    """S63 (f), held headless since item M-R9's mutation step found `session.py`'s two lines unjudged (both mutants
    survived the 20 headless tests that reach them, which run with no window): the window is told a command starts, so
    it clears a message shown until the next command (decision 57), for a run with values and no tool running, never for
    a running sketch tool handing its entity to its own command."""
    started: list[str] = []
    monkeypatch.setattr(session, "ui", SimpleNamespace(command_starting=started.append))
    session.invoke("sketch.line", {"points": [at(0, 0), at(10, 0)]})
    assert started == ["sketch.line"]
    monkeypatch.setattr(session.active_sketch, "tool", object(), raising=False)  # a tool running in the window
    session.invoke("sketch.line", {"points": [at(0, 10), at(10, 10)]})
    assert started == ["sketch.line"] and len(sketch_of(session).entities) == 2  # placed, and no command started


def test_spline_open_closed_and_leaving_a_line(session):
    (a,) = run(session, "sketch.spline", {"points": [at(0, 0), at(10, 10), at(20, 0)]})["added"]
    assert sketch_of(session).entities[a].type == "spline"
    (b,) = run(session, "sketch.spline", {"points": [at(40, 0), at(50, 10), at(60, 0)], "closed": True})["added"]
    assert sketch_of(session).entities[b].closed
    (c,) = run(session, "sketch.line", {"points": [at(0, 40), at(20, 40)]})["added"]
    (d,) = run(session, "sketch.spline", {"points": [{"joins": f"{c}.end"}, at(30, 50), at(40, 40)], "tangent_to": c})["added"]
    assert constraints(sketch_of(session), d) == [("coincident", (f"{c}.end", f"{d}.p0"), False), ("tangent", (c, d), True)]


def test_point_is_a_construction_point_and_never_on_a_point(session):
    (p,) = run(session, "sketch.point", {"points": [at(5, 5)]})["added"]
    point = sketch_of(session).entities[p]
    assert (point.type, point.linetype) == ("point", "construction") and point.at == pytest.approx((5.0, 5.0))
    refused(session, "sketch.point", {"points": [{"joins": p}]}, "command.params.invalid")
    refused(session, "sketch.point", {"points": [at(1, 1)], "linetype": "normal"}, "command.params.invalid")  # takes none


def test_text_in_its_frame_with_its_height_a_parameter(session):
    value = run(session, "sketch.text", {"points": [at(0, 0), at(30, 10)], "text": "JJ", "height": "5"})
    sketch = sketch_of(session)
    (t,) = value["added"]
    assert sketch.entities[t].type == "text" and sketch.entities[t].string == "JJ"
    assert dimensions(sketch) == [("text_height", (t,), "5")]
    refused(session, "sketch.text", {"points": [at(0, 20), at(30, 30)], "text": "  ", "height": "5"}, "sketch.text.invalid")


def test_a_preview_and_a_failed_batch_leave_the_sketch_and_its_working_copy(session):
    """Taken back, the sketch is as it was, its id counters too (what was never kept leaves no mark, item E3a), and the
    open sketch's working copy reads it again: the commit that follows a preview names what the preview named (the
    E5b review's blocker), and the line after a failed batch is L1."""
    editor = session.active_sketch
    before = editor.sketch.to_params()
    editor.message, editor.tool_words = "Words shown before", "A tool's words"
    rectangle = {"points": [at(0, 0), at(30, 20)]}
    preview = session.execute("sketch.rectangle", rectangle, preview=True)
    assert preview.ok and preview.value["added"] == ["L1", "L2", "L3", "L4"]
    assert editor.feature.params == before == editor.sketch.to_params()
    assert (editor.message, editor.tool_words) == ("Words shown before", "A tool's words")  # the commit's words went with it
    refused_text = session.execute("sketch.text", {"points": [at(0, 0), at(30, 10)], "text": " ", "height": "5"}, preview=True)
    assert not refused_text.ok and (editor.message, editor.tool_words) == ("Words shown before", "A tool's words")  # place_text's refusal too
    assert run(session, "sketch.rectangle", rectangle)["added"] == preview.value["added"]
    session.execute("edit.undo").unwrap()
    failed = session.batch("Two", [("sketch.line", {"points": [at(0, 0), at(10, 0)]}), ("sketch.line", {"points": [{"joins": "L42.end"}, at(1, 1)]})])
    assert not failed.ok and failed.error.code == "handle.gone" and failed.error.ids == ("L42.end",)
    assert session.active_sketch is editor and not editor.sketch.entities and not editor.feature.params["entities"]
    assert run(session, "sketch.line", {"points": [at(0, 0), at(10, 0)]})["added"] == ["L5"]  # past the kept rectangle's ids (item E2)


def test_a_commit_refused_after_a_preview_leaves_the_counters_as_the_preview_found_them(session, monkeypatch):
    """The ids a refused commit puts back (S64) are the ones the design keeps after a preview was taken back, not the
    preview's: what was never kept leaves no mark (the E5b review's blocker)."""
    from jjcad.plugins.sketch.feature import SketchFeature

    (a,) = run(session, "sketch.line", {"points": [at(0, 0), at(40, 0)]})["added"]
    document, editor = session.document, session.active_sketch
    kept = document.counters()
    assert session.execute("sketch.line", {"points": [at(0, 10), at(40, 10)], "values": {"length": "40"}}, preview=True).ok
    assert document.counters() == kept
    real = SketchFeature.execute

    def execute(self, ctx):
        if self.params.get("dimensions"):
            raise RuntimeError("no result")
        return real(self, ctx)

    monkeypatch.setattr(SketchFeature, "execute", execute)
    editor.sketch.add_dimension("distance", [f"{a}.start", f"{a}.end"], 40.0, dimension_id=document.allocate_dimension_id())
    assert editor.commit("Add d1").status == "failed"
    assert document.counters() == kept


def test_a_sketch_commit_refused_outside_a_transaction_leaves_no_mark(session, monkeypatch):
    """What was never kept leaves no mark (item E3a's rule): a commit refused by the safety net outside any transaction
    (the Dimension tool's until item E5c) puts back the d-number its dimension took and the id marks the refused push
    raised, so the next edit names what a replay of the record names (S64, the replay-parity check that found it)."""
    from jjcad.plugins.sketch.feature import SketchFeature

    (a,) = run(session, "sketch.line", {"points": [at(0, 0), at(40, 0)]})["added"]
    document, editor = session.document, session.active_sketch
    counter, marks = document.dimension_counter, dict(document.id_marks.get(editor.name, {}))
    real = SketchFeature.execute

    def execute(self, ctx):
        if self.params.get("dimensions"):
            raise RuntimeError("no result")
        return real(self, ctx)

    monkeypatch.setattr(SketchFeature, "execute", execute)
    editor.sketch.add_dimension("distance", [f"{a}.start", f"{a}.end"], 40.0, dimension_id=document.allocate_dimension_id())
    report = editor.commit("Add d1")
    assert report.status == "failed" and "was not done" in editor.message
    assert (document.dimension_counter, dict(document.id_marks.get(editor.name, {}))) == (counter, marks)
    monkeypatch.setattr(SketchFeature, "execute", real)
    assert document.allocate_dimension_id() == f"d{counter + 1}"


def test_each_create_operation_needs_an_open_sketch(registry):
    session = Session(registry)
    result = session.execute("sketch.line", {"points": [at(0, 0), at(10, 0)]})
    assert not result.ok and result.error.code.startswith("needs.")
