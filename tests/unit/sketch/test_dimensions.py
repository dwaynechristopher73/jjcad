"""Dimensions in the sketch model and the editor (Phase 2 chunk 3 item 4):
measured values for every type, the angle quadrants, driven dimensions
measured in core (never loaded into the solver), the editor's
``add_dimension`` with the driven downgrade, ``set_dimension_expression``
with values, units, names and expressions and its refusals,
``toggle_driven`` both ways, deletion, and the timed parameter change on
the dimensioned chains with the spike's limits."""

from __future__ import annotations

import math
import os
import time
from pathlib import Path

import pytest

from jjcad.core.commands import AddFeature, SetParameterExpression, UndoStack
from jjcad.core.document import Document
from jjcad.core.expressions import ExpressionError
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.dimensions import check_value, display_angle, measure, quadrant_for, raw_angle, solver_angle
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import Dimension, SketchError
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.test_selection import FakeSession

OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"
# The chunk 3 spike: a parameter change on the 50-segment chain costs 5.4 to 6.4 ms on this PC
# (the value-only path), 1.15 to 1.38 s at 400. Two tiers as the benchmark has them; a headless
# test has no renderer, so the tier is the shared runner (CI) against a developer PC.
SOFTWARE_TIER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
CHANGE_LIMITS_S = {50: (0.050, 0.200), 400: (10.0, 30.0)}


# -- measurement ---------------------------------------------------------------------


def shapes() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (30, 40))  # L1
    s.add_line((0, 0), (40, 0))  # L2
    s.add_line((10, 20), (50, 20))  # L3 parallel to L2
    s.add_circle((20, 15), 5)  # C1
    s.add_circle((60, 15), 8)  # C2
    s.add_arc((100, 15), 5, 0.0, math.pi)  # A1
    s.add_point((10, 7))  # P1
    return s


@pytest.mark.parametrize(
    "type_, refs, expected",
    [
        ("distance", ["L1.start", "L1.end"], 50.0),
        ("distance_x", ["L1.start", "L1.end"], 30.0),
        ("distance_y", ["L1.start", "L1.end"], 40.0),
        ("distance_x", ["L1.end", "L1.start"], -30.0),
        ("distance", ["P1", "L2"], 7.0),
        ("distance", ["L3", "L2"], 20.0),
        ("distance", ["C1.center", "L2"], 15.0),
        ("distance", ["P1", "C1.center"], math.hypot(10, 8)),
        ("distance", ["C1", "L2"], 10.0),
        ("distance", ["P1", "C1"], math.hypot(10, 8) - 5),
        ("distance", ["C1", "C2"], 40.0 - 5 - 8),
        ("distance", ["A1", "L2"], 10.0),
        ("distance", ["L2.start", "A1"], math.hypot(100, 15) - 5),
        ("radius", ["C1"], 5.0),
        ("diameter", ["C2"], 16.0),
        ("radius", ["A1"], 5.0),
        ("angle", ["L2", "L1"], math.degrees(math.atan2(40, 30))),
    ],
)
def test_measure_reads_every_dimension_type_off_the_geometry(type_, refs, expected):
    assert measure(shapes(), Dimension("d1", type_, refs, 0.0)) == pytest.approx(expected)


def test_measure_refuses_a_distance_between_two_circles_centres_without_the_point_refs():
    with pytest.raises(SketchError, match="a radius needs a circle or arc"):
        measure(shapes(), Dimension("d1", "radius", ["L1"], 0.0))
    with pytest.raises(SketchError, match="a distance_x needs two points"):
        measure(shapes(), Dimension("d1", "distance_x", ["C1", "L1"], 0.0))


def test_angle_quadrants_round_trip_and_never_show_the_reflex_angle():
    for raw in (30.0, 150.0, -30.0, -150.0, 90.0, 179.0):
        for quadrant in range(4):
            shown = display_angle(raw, quadrant)
            assert 0.0 <= shown <= 180.0
            # the two codes whose sense matches the geometry constrain the geometry as it is
            sign = -1.0 if quadrant % 2 else 1.0
            flip = 180.0 if quadrant >= 2 else 0.0
            if sign * (raw - flip) % 360.0 <= 180.0:
                assert solver_angle(shown, quadrant) == pytest.approx(((raw + 180) % 360) - 180, abs=1e-9)
    assert display_angle(30.0, 0) == 30.0
    assert display_angle(30.0, 2) == 150.0  # to the second line reversed
    assert display_angle(-30.0, 1) == 30.0
    assert solver_angle(30.0, 1) == -30.0
    assert solver_angle(150.0, 2) == pytest.approx(-30.0)


def test_the_text_position_picks_the_quadrant():
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1 along +X
    s.add_line((0, 0), (30 * math.cos(math.radians(60)), 30 * math.sin(math.radians(60))))  # L2 at 60 degrees
    assert raw_angle(s, "L1", "L2") == pytest.approx(60.0)
    inside = (10 * math.cos(math.radians(30)), 10 * math.sin(math.radians(30)))  # between the two directions
    assert quadrant_for(s, "L1", "L2", inside) == 0
    assert measure(s, Dimension("d", "angle", ["L1", "L2"], 0.0, quadrant=0)) == pytest.approx(60.0)
    outside = (10 * math.cos(math.radians(120)), 10 * math.sin(math.radians(120)))  # between +X and L2 reversed
    quadrant = quadrant_for(s, "L1", "L2", outside)
    assert quadrant >= 2
    assert measure(s, Dimension("d", "angle", ["L1", "L2"], 0.0, quadrant=quadrant)) == pytest.approx(120.0)
    opposite = (-inside[0], -inside[1])  # the vertical angle is the same measure
    assert quadrant_for(s, "L1", "L2", opposite) == 0


def test_check_value_rules():
    check_value("distance", 0.001)
    check_value("angle", 0.0)
    check_value("angle", 360.0)
    for type_, value, message in (("distance", 0.0, "A distance must be greater than zero"), ("distance", -5.0, "A distance must be greater than zero"), ("radius", 0.0, "A radius must be greater than zero"), ("diameter", -1.0, "A diameter must be greater than zero"), ("angle", -1.0, "An angle cannot be negative"), ("angle", 361.0, "more than 360")):
        with pytest.raises(SketchError, match=message):
            check_value(type_, value)


# -- driven dimensions stay out of the solver ---------------------------------------------------


def test_a_driven_dimension_with_a_stale_value_does_not_move_the_geometry():
    # the chunk 3 spike: loaded as a free solver parameter a stale driven value pulled the geometry
    s = Sketch()
    s.add_line((0, 0), (30, 40))
    s.add_constraint("fix", ["L1.start"])
    s.add_dimension("distance", ["L1.start", "L1.end"], 50.0, driven=True)
    s.dimensions["d1"].value = 80.0  # stale
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 2
    assert s.entities["L1"].end == pytest.approx((30, 40))
    assert s.dimensions["d1"].value == pytest.approx(50.0)  # measured, not solved
    s.add_constraint("horizontal", ["L1"])
    solve_sketch(s)
    assert s.entities["L1"].end == pytest.approx((30, 0))
    assert s.dimensions["d1"].value == pytest.approx(30.0)


def test_angles_are_stored_in_degrees_and_solved_in_radians():
    s = Sketch()
    s.add_line((0, 0), (40, 0))
    s.add_line((0, 0), (30, 0.5))
    s.add_constraint("fix", ["L1"])
    s.add_constraint("fix", ["L2.start"])
    s.add_dimension("angle", ["L1", "L2"], 30.0)
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 1
    assert raw_angle(s, "L1", "L2") == pytest.approx(30.0)
    s.dimensions["d1"].quadrant = 1  # the same 30 degrees, clockwise
    solve_sketch(s)
    assert raw_angle(s, "L1", "L2") == pytest.approx(-30.0)
    assert measure(s, s.dimensions["d1"]) == pytest.approx(30.0)


def test_an_angle_to_the_sketch_x_axis_fixes_a_lines_direction_without_a_second_line():
    """``axis:x`` and ``axis:y`` are directions through the origin an angle can be
    measured from (chunk 3 item 9, a line's typed angle): no entity, no degrees
    of freedom, drawn at the line's start."""
    s = Sketch()
    s.add_line((10, 10), (10 + 30 * math.cos(math.radians(45)), 10 + 30 * math.sin(math.radians(45))))
    assert s.is_axis("axis:x") and s.is_axis("axis:y") and not s.is_axis("L1")
    free = solve_sketch(s)
    assert free.dof == 4
    assert measure(s, Dimension("new", "angle", ["axis:x", "L1"], 0.0)) == pytest.approx(45.0)
    assert measure(s, Dimension("new", "angle", ["axis:y", "L1"], 0.0)) == pytest.approx(45.0)
    d = s.add_dimension("angle", ["axis:x", "L1"], 60.0)
    report = solve_sketch(s)
    assert report.status == "ok" and report.dof == 3 and not report.redundant
    assert raw_angle(s, "axis:x", "L1") == pytest.approx(60.0)
    d.quadrant = 1  # the same 60 degrees below the axis (a typed 300)
    solve_sketch(s)
    assert raw_angle(s, "axis:x", "L1") == pytest.approx(-60.0) and measure(s, d) == pytest.approx(60.0)
    assert quadrant_for(s, "axis:x", "L1", (s.entities["L1"].start[0] + 5, s.entities["L1"].start[1] - 2)) == 1
    from jjcad.core.sketch.dimension_display import anchor_for, layout_dimension

    assert anchor_for("angle")(s, d) == pytest.approx(s.entities["L1"].start)  # the vertex is the line's start, not a far-off intersection
    layout = layout_dimension(s, d, lambda x, y: (x, -y))
    assert layout is not None and layout.arc is not None and len(layout.lines) == 2
    with pytest.raises(SketchError, match="refers to axis:z"):
        s.add_dimension("angle", ["axis:z", "L1"], 10.0)
    from jjcad.core.sketch.describe import describe_dimension, describe_ref

    assert describe_ref(s, "axis:x") == "the X axis" and describe_ref(s, "axis:y") == "the Y axis"
    assert describe_dimension(d) == "d1 (60 deg)"
    # saved and loaded like any dimension
    again = Sketch.from_params(s.to_params())
    assert again.dimensions["d1"].refs == ["axis:x", "L1"] and solve_sketch(again).dof == 3


# -- the editor ----------------------------------------------------------------------------------


def make_editor(build=None) -> tuple[SketchEditor, FakeSession]:
    from jjcad.plugins.sketch.feature import SketchFeature

    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))  # L1
    sketch.add_constraint("fix", ["L1.start"])
    if build is not None:
        build(sketch)
    session = FakeSession()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    return editor, session


def labels(session: FakeSession) -> list[str]:
    """The pushed commands' labels without the sketch name EditSketch appends."""
    return [c.label.replace(" (Sketch1)", "") for c in session.pushed]


def length(editor: SketchEditor, line_id: str = "L1") -> float:
    return round(editor.sketch.entities[line_id].length, 6)


def test_add_dimension_creates_a_driving_dimension_at_the_measured_value():
    editor, session = make_editor()
    assert editor.report.dof == 2
    dimension = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert dimension is not None and dimension.id == "d1"
    assert (dimension.value, dimension.driven, dimension.expr) == (40.0, False, "40")
    assert editor.report.dof == 1
    assert editor.message == ""
    assert labels(session) == ["Add d1"]
    assert session.document.features[0].params["dimensions"][0]["id"] == "d1"
    assert session.document.dimension_counter == 1


def test_an_over_constraining_dimension_is_created_driven_with_a_warning():
    def build(sketch):
        sketch.add_constraint("horizontal", ["L1"])
        sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0, dimension_id="d1")

    editor, session = make_editor(build)
    session.document.note_dimension_ids()
    assert editor.report.dof == 0
    dimension = editor.add_dimension("distance_x", ["L1.start", "L1.end"])
    assert dimension is not None and dimension.id == "d2"
    assert dimension.driven is True and dimension.value == 40.0
    assert "created driven" in editor.message and "d2" in editor.message
    assert editor.report.dof == 0 and editor.report.status == "ok"
    assert labels(session) == ["Add d2"]
    # the vertical extent of a horizontal line is set (at 0) even though the line's length is free
    editor.set_selection(["d1"])
    editor.delete_selection()
    assert editor.report.dof == 1


def test_add_dimension_refuses_geometry_with_no_distance():
    editor, _session = make_editor()
    with pytest.raises(SketchError, match="no distance between the picked geometry"):
        editor.add_dimension("distance", ["L1.start", "L1.start"])


def test_set_dimension_expression_takes_values_units_names_and_expressions():
    editor, session = make_editor()
    session.document.parameters["width"] = 50.8
    editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert editor.set_dimension_expression("d1", "50") is True
    assert length(editor) == 50.0 and editor.sketch.dimensions["d1"].expr == "50"
    assert editor.set_dimension_expression("d1", "2 in") is True
    assert length(editor) == 50.8
    assert editor.set_dimension_expression("d1", "width / 2") is True
    assert length(editor) == 25.4 and editor.sketch.dimensions["d1"].expr == "width / 2"
    assert labels(session) == ["Add d1", "Set d1", "Set d1", "Set d1"]
    assert session.document.features[0].params["dimensions"][0]["expr"] == "width / 2"
    assert session.document.model_parameters()[0].value == pytest.approx(25.4)
    # a bare number follows the document unit
    from jjcad.core.units import Unit

    session.document.display_unit = Unit.INCH
    assert editor.set_dimension_expression("d1", "1") is True
    assert length(editor) == 25.4
    # another dimension by name
    editor.sketch.add_line((0, 10), (10, 10))
    editor.commit("Add line")
    editor.add_dimension("distance", ["L2.start", "L2.end"])
    assert editor.set_dimension_expression("d2", "d1 * 2") is True
    assert length(editor, "L2") == pytest.approx(50.8)


@pytest.mark.parametrize(
    "text, error, message",
    [
        ("-5", SketchError, "A distance must be greater than zero"),
        ("0", SketchError, "A distance must be greater than zero"),
        ("", SketchError, "Type a value or an expression"),
        ("foo", ExpressionError, "foo is not a parameter or dimension name"),
        ("d1 * 2", SketchError, "d1 cannot refer to itself"),
        ("2 +", ExpressionError, "ends too early"),
        ("30 deg", ExpressionError, "needs a length, but the expression gives an angle"),
    ],
)
def test_set_dimension_expression_refusals_change_nothing(text, error, message):
    editor, session = make_editor()
    editor.add_dimension("distance", ["L1.start", "L1.end"])
    with pytest.raises(error, match=message):
        editor.set_dimension_expression("d1", text)
    assert length(editor) == 40.0 and editor.sketch.dimensions["d1"].expr == "40"
    assert len(session.pushed) == 1


def test_a_cycle_through_a_user_parameter_is_refused():
    editor, session = make_editor()
    editor.add_dimension("distance", ["L1.start", "L1.end"])
    undo = UndoStack()
    undo.push(SetParameterExpression(session.document, "twice", "d1 * 2"))
    with pytest.raises(SketchError, match="d1 depends on itself through twice"):
        editor.set_dimension_expression("d1", "twice / 4")


def test_a_driven_dimension_cannot_be_set_and_a_value_the_sketch_cannot_take_is_refused():
    def build(sketch):
        sketch.add_constraint("fix", ["L1.end"])

    editor, session = make_editor(build)
    dimension = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert dimension.driven is True  # both ends fixed: the length is set already
    with pytest.raises(SketchError, match="d1 is a driven dimension"):
        editor.set_dimension_expression("d1", "50")
    editor2, session2 = make_editor(lambda s: s.add_constraint("horizontal", ["L1"]))
    editor2.add_dimension("distance", ["L1.start", "L1.end"])
    editor2.sketch.add_constraint("fix", ["L1.end"])
    editor2.commit("Fix")
    assert editor2.set_dimension_expression("d1", "80") is False
    assert "d1 cannot be 80" in editor2.message and "cannot be solved" in editor2.message
    assert length(editor2) == 40.0
    assert editor2.sketch.dimensions["d1"].value == 40.0 and editor2.sketch.dimensions["d1"].expr == "40"


def test_toggle_driven_both_ways_and_the_refusal():
    editor, session = make_editor()
    session.document.parameters["width"] = 60.0
    editor.add_dimension("distance", ["L1.start", "L1.end"])
    editor.set_dimension_expression("d1", "width")
    assert length(editor) == 60.0
    assert editor.toggle_driven("d1") is True
    d1 = editor.sketch.dimensions["d1"]
    assert d1.driven is True and d1.value == 60.0 and d1.expr == "60"  # flattened (reference 10.3)
    assert editor.report.dof == 2
    assert editor.toggle_driven("d1") is True
    d1 = editor.sketch.dimensions["d1"]
    assert d1.driven is False and d1.expr == "60" and editor.report.dof == 1
    assert labels(session)[-2:] == ["Toggle Driven d1", "Toggle Driving d1"]
    # a second length on the same line can never become driving while the first holds
    editor.sketch.add_constraint("horizontal", ["L1"])
    editor.commit("Horizontal")
    second = editor.add_dimension("distance_x", ["L1.start", "L1.end"])
    assert second.driven is True
    assert editor.toggle_driven("d2") is False
    assert "d2 cannot be made driving" in editor.message
    assert editor.sketch.dimensions["d2"].driven is True


def test_a_dimension_is_selectable_and_deletable():
    editor, session = make_editor()
    editor.add_dimension("distance", ["L1.start", "L1.end"])
    editor.set_selection(["d1"])
    assert editor.selection == ["d1"] and editor.kind_of("d1") == "dimension"
    assert editor.describe_selection() == "1 Sketch Dimension selected"
    assert editor.delete_selection() == ["d1"]
    assert "d1" not in editor.sketch.dimensions and editor.report.dof == 2
    assert labels(session)[-1] == "Delete"


def test_set_dimension_offset_is_one_undo_step():
    editor, session = make_editor()
    editor.add_dimension("distance", ["L1.start", "L1.end"])
    editor.set_dimension_offset("d1", (3, 12))
    assert editor.sketch.dimensions["d1"].text_offset == (3.0, 12.0)
    assert labels(session)[-1] == "Move d1 text"
    assert session.document.features[0].params["dimensions"][0]["text_offset"] == [3.0, 12.0]


def test_an_angle_dimension_through_the_editor():
    def build(sketch):
        sketch.add_constraint("fix", ["L1"])
        sketch.add_line((0, 0), (30, 0.6))
        sketch.add_constraint("fix", ["L2.start"])

    editor, _session = make_editor(build)
    quadrant = quadrant_for(editor.sketch, "L1", "L2", (10, 5))
    dimension = editor.add_dimension("angle", ["L1", "L2"], quadrant=quadrant)
    assert dimension.driven is False and dimension.value == pytest.approx(math.degrees(math.atan2(0.6, 30)))
    assert editor.set_dimension_expression("d1", "45") is True
    assert raw_angle(editor.sketch, "L1", "L2") == pytest.approx(45.0)
    assert editor.set_dimension_expression("d1", "PI / 6 rad") is True
    assert raw_angle(editor.sketch, "L1", "L2") == pytest.approx(30.0)
    with pytest.raises(ExpressionError, match="needs an angle, but the expression gives a length"):
        editor.set_dimension_expression("d1", "2 in")


# -- the value-only regeneration and its limits ----------------------------------------------------


def chain_document(sketch_registry, n: int) -> tuple[Document, UndoStack]:
    doc = Document()
    doc.parameters["seg"] = 10.0
    sketch = Sketch()
    x, prev = 0.0, None
    for _ in range(n):
        line = sketch.add_line((x, 0), (x + 10.0, 0))
        if prev is None:
            sketch.add_constraint("fix", [f"{line.id}.start"])
        else:
            sketch.add_constraint("coincident", [f"{prev.id}.end", f"{line.id}.start"], badge=False)
        sketch.add_constraint("horizontal", [line.id])
        sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, expr="seg", dimension_id=doc.allocate_dimension_id())
        prev, x = line, x + 10.0
    undo = UndoStack()
    undo.push(AddFeature(doc, sketch_registry.feature_type("Sketch")("Sketch1", sketch.to_params())))
    return doc, undo


@pytest.mark.timing
@pytest.mark.parametrize("n", [50, 400])
def test_a_parameter_change_takes_the_value_only_path_within_the_spike_limits(sketch_registry, n):
    doc, undo = chain_document(sketch_registry, n)
    feature = doc.features[0]
    assert feature.last_solve_was_value_only is False
    first = doc.sketches["Sketch1"].report
    assert first.status == "ok" and first.dof == 0 and all(first.constrained.values())
    timings = []
    for attempt in range(2):  # the same change timed twice (undone between), the faster judged (decision 168)
        t0 = time.perf_counter()
        undo.push(SetParameterExpression(doc, "seg", "10.1"))
        timings.append(time.perf_counter() - t0)
        assert feature.last_solve_was_value_only is True
        result = doc.sketches["Sketch1"]
        assert result.report.dof == 0 and all(result.report.constrained.values())
        assert result.sketch.entities[f"L{n}"].end == pytest.approx((n * 10.1, 0.0))
        if attempt == 0:
            undo.undo()
    elapsed = min(timings)
    tight, loose = CHANGE_LIMITS_S[n]
    limit = loose if SOFTWARE_TIER else tight
    line = f"parameter change on the {n}-segment chain: {elapsed * 1000:.1f} ms, the faster of 2 (the slower {max(timings) * 1000:.1f} ms; limit {limit * 1000:.0f} ms, {'software' if SOFTWARE_TIER else 'hardware'} tier)"
    print(line)
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    assert elapsed <= limit, line
    undo.undo()
    assert feature.last_solve_was_value_only is True
    assert doc.sketches["Sketch1"].sketch.entities[f"L{n}"].end == pytest.approx((n * 10.0, 0.0))


def test_a_structural_change_solves_in_full_again(sketch_registry):
    doc, undo = chain_document(sketch_registry, 5)
    feature = doc.features[0]
    params = dict(feature.params)
    params["constraints"] = params["constraints"][:-1]  # drop the last Horizontal
    from jjcad.core.commands import SetFeatureParams

    undo.push(SetFeatureParams(doc, feature, params))
    assert feature.last_solve_was_value_only is False
    assert doc.sketches["Sketch1"].report.dof == 1
    undo.push(SetParameterExpression(doc, "seg", "12"))
    assert feature.last_solve_was_value_only is True
    assert doc.sketches["Sketch1"].report.dof == 1


def test_a_full_solve_that_carries_every_piece_is_not_read_as_the_value_only_path(sketch_registry, monkeypatch):
    """The review's note (e) on item E14b (S232): ``last_solve_was_value_only`` read the report's probe time, zero on the
    value-only path, and zero too on a full solve that carries every piece from its proofs (item E14b), which loads
    and probes nothing. It is set from the path taken: the same params regenerated through the full path, every piece
    carried, read False. Fails first today: read True."""
    from jjcad.core.sketch import solve

    doc, _undo = chain_document(sketch_registry, 5)
    feature = doc.features[0]
    monkeypatch.setattr(solve, "_value_only", lambda *args, **kwargs: None)  # the value-only path steps aside
    loads: list[int] = []
    real = solve._load
    monkeypatch.setattr(solve, "_load", lambda *args, **kwargs: loads.append(1) or real(*args, **kwargs))
    doc.regenerate()
    assert doc.sketches["Sketch1"].report.status == "ok" and not loads, loads
    assert feature.last_solve_was_value_only is False
