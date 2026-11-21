"""Phase 2.5 item E5c: the twelve constraints, the Dimension tool's kinds, a dimension's value, its driven state and its
text place are typed operations, and ``sketch.constraints.apply`` applies a proposed set of constraints as one undo
step (the AutoConstrain seam, P39). Each test runs one the typed way (``Session.execute``) with keyword parameters on a
session with no window and the six built-in plugins, and asserts what it writes as its tool wrote it; the window's
own tests and the replay-parity check compare the two."""

from __future__ import annotations

import pytest

from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry
from jjcad.core.session import Session

# the typed refusal naming what sets the measure (item E9): a width equal to the line's length is a double root at the
# solution, so the length alone sets it by the degrees of freedom there (KB A3)
OVER_CONSTRAINED_BY = (
    "The dimension would over-constrain the sketch: that measure is already set by d1 (40 mm), so it was not made. Make it driven, or delete or change "
    "one of them first."
)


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
    """A refusal with ``code`` that leaves the sketch, its working copy's words and the undo list as they were."""
    editor = session.active_sketch
    before, depth, words = editor.feature.params, session.undo.depth, editor.message
    result = session.execute(command, params)
    assert not result.ok and result.error.code == code, result.error
    assert editor.sketch.to_params() == before == editor.feature.params and session.undo.depth == depth
    assert editor.message == words, "a refused operation leaves the sketch's words as they were"
    return result.error


def line(session, a, b):
    (made,) = run(session, "sketch.line", {"points": [{"at": list(a)}, {"at": list(b)}]})["added"]
    return made


def sketch_of(session):
    return session.active_sketch.sketch


def kinds(sketch):
    return sorted((c.type, tuple(c.refs)) for c in sketch.constraints.values())


def test_each_of_the_twelve_constraints_is_a_typed_operation(session, registry):
    """One per constraint, each with the picks its tool takes; Horizontal/Vertical picks the nearer axis."""
    commands = sorted(c.id for c in registry.commands() if c.id.startswith("sketch.constraint."))
    assert len(commands) == 12 and all(registry.command(c).execute is not None for c in commands), commands
    a, b = line(session, (0, 0), (40, 2)), line(session, (0, 20), (38, 25))
    value = run(session, "sketch.constraint.horizontal_vertical", {"refs": [a]})
    assert value["sketch"] == "Sketch1" and len(value["added"]) == 1 and value["removed"] == []
    run(session, "sketch.constraint.parallel", {"refs": [a, b]})
    run(session, "sketch.constraint.equal", {"refs": [a, b]})
    run(session, "sketch.constraint.coincident", {"refs": [f"{a}.start", "origin"]})
    sketch = sketch_of(session)
    assert ("horizontal", (a,)) in kinds(sketch) and ("parallel", (a, b)) in kinds(sketch) and ("equal", (a, b)) in kinds(sketch)
    assert sketch.entities[b].length == pytest.approx(sketch.entities[a].length) and sketch.entities[a].start == pytest.approx((0.0, 0.0))
    c, d = line(session, (0, -20), (10, -30)), line(session, (20, -20), (30, -32))
    run(session, "sketch.constraint.perpendicular", {"refs": [c, d]})
    run(session, "sketch.constraint.midpoint", {"refs": [f"{c}.end", d]})
    e = line(session, (60, 0), (80, 0))
    f = line(session, (90, 3), (110, 3))
    run(session, "sketch.constraint.collinear", {"refs": [e, f]})
    p, q = line(session, (60, 20), (70, 30)), line(session, (90, 20), (80, 30))
    axis = line(session, (75, 10), (75, 40))
    run(session, "sketch.constraint.symmetric", {"refs": [p, q, axis]})
    circles = [run(session, "sketch.circle", {"points": [{"at": [0, 60]}, {"at": [5, 60]}]})["added"][0],
               run(session, "sketch.circle", {"points": [{"at": [1, 61]}, {"at": [9, 61]}]})["added"][0]]  # fmt: skip
    run(session, "sketch.constraint.concentric", {"refs": circles})
    sketch = sketch_of(session)
    assert sketch.entities[circles[0]].center == pytest.approx(sketch.entities[circles[1]].center)
    arc = run(session, "sketch.arc.tangent", {"points": [{"joins": f"{e}.end"}, {"at": [85.0, 10.0]}]})["added"][0]
    sketch = sketch_of(session)
    assert any(con.type == "tangent" for con in sketch.constraints.values() if arc in [r.split(".")[0] for r in con.refs])
    g = line(session, (0, 80), (20, 80))
    h = run(session, "sketch.arc", {"points": [{"joins": f"{g}.end"}, {"at": [40.0, 80.0]}, {"at": [30.0, 88.0]}]})["added"][0]
    run(session, "sketch.constraint.tangent", {"refs": [g, h]})
    spline = run(session, "sketch.spline", {"points": [{"joins": f"{g}.start"}, {"at": [-10.0, 90.0]}, {"at": [-20.0, 85.0]}]})["added"][0]
    run(session, "sketch.constraint.curvature", {"refs": [spline, g]})
    fixed = run(session, "sketch.constraint.fix", {"refs": [f"{d}.start"]})
    assert [sketch_of(session).constraints[i].type for i in fixed["added"]] == ["fix"]
    types = {con.type for con in sketch_of(session).constraints.values()}
    assert {
        "horizontal",
        "parallel",
        "equal",
        "coincident",
        "perpendicular",
        "midpoint",
        "collinear",
        "symmetric",
        "concentric",
        "tangent",
        "curvature",
        "fix",
    } <= types


def test_fix_on_several_fixes_them_all_in_one_step_and_again_unfixes_them(session):
    a, b = line(session, (0, 0), (10, 0)), line(session, (0, 10), (10, 10))
    fixed = run(session, "sketch.constraint.fix", {"refs": [a, b]})
    assert len(fixed["added"]) == 2 and kinds(sketch_of(session)) == [("fix", (a,)), ("fix", (b,))]
    unfixed = run(session, "sketch.constraint.fix", {"refs": [a, b]})
    assert unfixed["added"] == [] and sorted(unfixed["removed"]) == sorted(fixed["added"]) and kinds(sketch_of(session)) == []


def test_a_constraint_refused_carries_its_code_and_changes_nothing(session):
    a, b = line(session, (0, 0), (40, 0)), line(session, (0, 20), (40, 21))
    run(session, "sketch.constraint.horizontal_vertical", {"refs": [a]})
    run(session, "sketch.constraint.parallel", {"refs": [a, b]})
    error = refused(session, "sketch.constraint.horizontal_vertical", {"refs": [b]}, "sketch.constraint.redundant")
    print(f"\nthe typed redundant refusal: {error.message!r}, ids {error.ids}")
    assert error.message.startswith("Already satisfied by the existing constraints (") and list(error.ids) == ["K1", "K2"], (error.message, error.ids)  # item E9
    error = refused(session, "sketch.constraint.perpendicular", {"refs": [a, b]}, "sketch.constraint.conflict")
    assert error.message.startswith("Perpendicular cannot be added")  # here it would collapse a line (the editor's words)
    assert "does not apply" in refused(session, "sketch.constraint.parallel", {"refs": [a, f"{b}.end"]}, "command.params.invalid").message
    assert refused(session, "sketch.constraint.parallel", {"refs": [a, "L99"]}, "handle.gone").ids == ("L99",)


def test_apply_takes_a_proposed_set_as_one_step_and_reports_each_refusal(session):
    """The SPEC's test: three constraints, the third conflicting; with all_or_nothing the sketch is unchanged, without
    it two are applied as one undo step and the third's code is reported."""
    a, b = line(session, (0, 0), (40, 3)), line(session, (0, 20), (40, 26))
    proposals = [
        {"type": "horizontal_vertical", "refs": [a]},
        {"type": "parallel", "refs": [a, b]},
        {"type": "perpendicular", "refs": [a, b]},  # conflicts with the two before it
    ]
    editor = session.active_sketch
    before, depth = editor.feature.params, session.undo.depth
    editor.message = "Words shown before"
    whole = session.execute("sketch.constraints.apply", {"constraints": proposals, "all_or_nothing": True})
    assert editor.message == "Words shown before", "taken back whole, the sketch's words are as they were"
    assert not whole.ok and whole.error.code == "sketch.constraint.conflict" and "Constraint 3 of 3 (perpendicular)" in whole.error.message
    assert editor.feature.params == before == editor.sketch.to_params() and session.undo.depth == depth
    value = run(session, "sketch.constraints.apply", {"constraints": proposals})
    assert [t["index"] for t in value["taken"]] == [0, 1] and [r["index"] for r in value["refused"]] == [2]
    assert value["refused"][0]["error"]["code"] == "sketch.constraint.conflict"
    assert kinds(sketch_of(session)) == [("horizontal", (a,)), ("parallel", (a, b))]
    assert session.undo.last.label == "Apply Constraints"
    session.do_undo()
    assert kinds(sketch_of(session)) == [], "one undo takes both back"
    unknown = session.execute("sketch.constraints.apply", {"constraints": [{"type": "nonesuch", "refs": [a]}]})
    assert unknown.ok and unknown.value["refused"][0]["error"]["code"] == "command.params.invalid"


@pytest.mark.parametrize(
    ("kind", "refs", "value"),
    [
        ("distance", ["L1.start", "L1.end"], 50.0),
        ("distance_x", ["L1"], 40.0),
        ("distance_y", ["L1.start", "L1.end"], 30.0),
        ("radius", ["A1"], 10.0),
        ("diameter", ["C1"], 16.0),
    ],
)
def test_the_dimension_tools_kinds_measure_their_references_with_the_text_where_it_was_placed(session, kind, refs, value):
    line(session, (0, 0), (40, 30))
    run(session, "sketch.circle", {"points": [{"at": [100, 0]}, {"at": [108, 0]}]})
    run(session, "sketch.arc.center", {"points": [{"at": [100, 50]}, {"at": [110, 50]}], "sweep": 90.0})
    made = run(session, "sketch.dimension", {"type": kind, "refs": refs, "text": [60.0, 70.0]})
    dimension = sketch_of(session).dimensions[made["dimension"]]
    assert made == {"sketch": "Sketch1", "dimension": "d1", "driven": False, "message": ""}
    assert dimension.type == kind and dimension.value == pytest.approx(value) and dimension.text_offset is not None
    from jjcad.core.sketch.dimension_display import anchor_for

    anchor = anchor_for(kind)(sketch_of(session), dimension)
    assert (anchor[0] + dimension.text_offset[0], anchor[1] + dimension.text_offset[1]) == pytest.approx((60.0, 70.0))


def test_an_angle_its_value_driven_and_diametral(session):
    a, b = line(session, (0, 0), (40, 0)), line(session, (0, 0), (30, 30))
    made = run(session, "sketch.dimension", {"type": "angle", "refs": [a, b], "quadrant": 0, "value": "30"})
    angle = sketch_of(session).dimensions[made["dimension"]]
    assert angle.expr == "30" and angle.value == pytest.approx(30.0) and sketch_of(session).entities[b].end[1] > 0
    driven = run(session, "sketch.dimension", {"type": "distance", "refs": [f"{b}.start", f"{b}.end"], "driven": True})
    assert driven["driven"] is True
    centre = line(session, (0, -20), (40, -20))
    session.active_sketch.sketch.entities[centre].linetype = "centerline"
    session.active_sketch.commit("Centreline")
    point = run(session, "sketch.point", {"points": [{"at": [10.0, -10.0]}]})["added"][0]
    diametral = run(session, "sketch.dimension", {"type": "distance", "refs": [point, centre], "diametral": True})
    assert sketch_of(session).dimensions[diametral["dimension"]].value == pytest.approx(20.0)


def test_a_dimension_that_would_over_constrain_is_made_driven_or_refused(session):
    a = line(session, (0, 0), (40, 0))
    run(session, "sketch.dimension", {"type": "distance", "refs": [f"{a}.start", f"{a}.end"]})
    run(session, "sketch.constraint.horizontal_vertical", {"refs": [a]})
    counter = session.document.dimension_counter
    error = refused(session, "sketch.dimension", {"type": "distance_x", "refs": [a], "over_constrained": "refuse"}, "sketch.dimension.over_constrained")
    assert "over-constrain" in error.message and session.document.dimension_counter == counter, "its d-number was never kept"
    print(f"\nthe typed refusal: {error.message!r}, ids {error.ids}")
    assert error.message == OVER_CONSTRAINED_BY and list(error.ids) == ["d1"], (error.message, error.ids)  # item E9 names what sets it
    made = run(session, "sketch.dimension", {"type": "distance_x", "refs": [a]})
    assert made["driven"] is True and made["dimension"] == f"d{counter + 1}" and "over-constrain" in made["message"]
    # a value given with one that comes out driven is refused, not dropped (the E5c review's note 1): nothing is made
    error = refused(session, "sketch.dimension", {"type": "distance", "refs": [f"{a}.start", f"{a}.end"], "value": "5"}, "sketch.dimension.driven")
    assert "driven" in error.message and session.document.dimension_counter == counter + 1


def test_references_that_do_not_fit_the_type_are_the_callers_values_refused(session):
    """The E5c review's note 3: a Horizontal dimension on a circle's ends is refused as the values given."""
    run(session, "sketch.circle", {"points": [{"at": [0, 0]}, {"at": [5, 0]}]})
    refused(session, "sketch.dimension", {"type": "distance_x", "refs": ["C1"]}, "command.params.invalid")


def test_the_value_box_sets_a_value_and_refuses_a_driven_one_with_its_code(session):
    a = line(session, (0, 0), (40, 0))
    made = run(session, "sketch.dimension", {"type": "distance", "refs": [f"{a}.start", f"{a}.end"]})
    value = run(session, "sketch.dimension.set", {"dimension": made["dimension"], "value": "25"})
    assert value["dimension"] == "d1" and sketch_of(session).entities[a].length == pytest.approx(25.0)
    session.active_sketch.sketch.dimensions["d1"].name = "width"
    session.active_sketch.commit("Rename")
    run(session, "sketch.dimension.set", {"dimension": "width", "value": "30"})  # by its name
    assert sketch_of(session).entities[a].length == pytest.approx(30.0)
    refused(session, "sketch.dimension.set", {"dimension": "d1", "value": "nonsense_name"}, "expression.name.unknown")
    refused(session, "sketch.dimension.set", {"dimension": "d9", "value": "3"}, "handle.gone")
    run(session, "sketch.toggle_driven", {"dimension": "d1"})
    error = refused(session, "sketch.dimension.set", {"dimension": "d1", "value": "12"}, "sketch.dimension.driven")
    assert "driven" in error.message


def test_a_finished_sketchs_shown_dimension_is_set_by_naming_its_sketch(session):
    a = line(session, (0, 0), (40, 0))
    run(session, "sketch.dimension", {"type": "distance", "refs": [f"{a}.start", f"{a}.end"]})
    assert session.execute("sketch.finish", {}).ok and session.mode != "sketch"
    result = session.execute("sketch.dimension.set", {"sketch": "Sketch1", "dimension": "d1", "value": "15"})
    assert result.ok, result.error
    feature = next(f for f in session.document.features if f.name == "Sketch1")
    assert [d["expr"] for d in feature.params["dimensions"]] == ["15"]
    assert session.execute("sketch.dimension.set", {"dimension": "d1", "value": "15"}).error.code == "command.params.invalid"


def test_toggle_driven_both_ways_and_refused_when_driving_would_over_constrain(session):
    a = line(session, (0, 0), (40, 0))
    run(session, "sketch.dimension", {"type": "distance", "refs": [f"{a}.start", f"{a}.end"], "value": "40"})
    assert run(session, "sketch.toggle_driven", {"dimension": "d1"})["driven"] is True
    assert sketch_of(session).dimensions["d1"].expr == "40"
    assert run(session, "sketch.toggle_driven", {"dimension": "d1"})["driven"] is False
    run(session, "sketch.dimension", {"type": "distance_x", "refs": [a]})  # made driven: the Aligned one sets it
    run(session, "sketch.constraint.horizontal_vertical", {"refs": [a]})
    error = refused(session, "sketch.toggle_driven", {"dimension": "d2"}, "sketch.dimension.over_constrained")
    assert "cannot be made driving" in error.message and error.ids == ("d2",)


def test_a_dimensions_text_moved_is_one_step(session):
    a = line(session, (0, 0), (40, 0))
    run(session, "sketch.dimension", {"type": "distance", "refs": [f"{a}.start", f"{a}.end"]})
    value = run(session, "sketch.dimension.move", {"dimension": "d1", "offset": [3.0, 12.5]})
    assert value["dimension"] == "d1" and sketch_of(session).dimensions["d1"].text_offset == (3.0, 12.5)
    refused(session, "sketch.dimension.move", {"dimension": "d4", "offset": [0.0, 0.0]}, "handle.gone")
