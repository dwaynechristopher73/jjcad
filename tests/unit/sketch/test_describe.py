"""Chunk 3 item 5: constraints named in plain English (chunk 2 finding 5).
``core.sketch.describe`` turns constraint IDs into words relative to the
picked entities; every refusal, status message and loaded-sketch report
goes through it, and no message names a constraint by its ID (``K`` and
digits). Dimensions keep their d-names with the value ("d1 (40 mm)")."""

from __future__ import annotations

import math
import re
from pathlib import Path

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.constraints import spec_by_type
from jjcad.core.sketch.describe import describe_constraints, describe_entities, describe_ref
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.solve import solve_sketch
from jjcad.core.units import Unit, format_length
from tests.unit.sketch.test_selection import FakeSession

ID_PATTERN = re.compile(r"\bK\d+\b")
DATA = Path(__file__).resolve().parents[2] / "data"


def no_ids(message: str) -> bool:
    return ID_PATTERN.search(message) is None


def make(sketch: Sketch):
    from jjcad.plugins.sketch.feature import SketchFeature

    solve_sketch(sketch)
    session = FakeSession()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    session.mode = "sketch"
    return editor, session


def line_circle_sketch() -> Sketch:
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 5))  # L1, slightly slanted
    sketch.add_line((50, 10), (80, 10))  # L2
    sketch.add_circle((100, 0), 6)  # C1
    return sketch


def test_the_build_order_examples_word_for_word():
    sketch = line_circle_sketch()
    sketch.add_constraint("fix", ["L1.start"])  # K1
    sketch.add_constraint("fix", ["L1.end"])  # K2
    sketch.add_constraint("horizontal", ["L2"])  # K3
    sketch.add_constraint("coincident", ["L1.end", "C1"])  # K4
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0)  # d1
    assert describe_constraints(sketch, ["K1", "K2"], picked=["L1"]) == "the Fix constraints on this line's two ends"
    assert describe_constraints(sketch, ["K3"], picked=["L1"]) == "the Horizontal constraint on the other line"
    assert describe_constraints(sketch, ["K4"], picked=["L1"]) == "the Coincident constraint joining this line's end to the circle"
    assert describe_constraints(sketch, ["d1"], picked=["L1"]) == "d1 (40 mm)"  # the stored value, not the measured length
    # two picked lines are the first and the second; several culprits read as a list
    assert describe_constraints(sketch, ["K1", "K3"], picked=["L1.start", "L2.end"]) == "the Fix constraint on the first line's start and the Horizontal constraint on the second line"
    assert describe_constraints(sketch, ["K1", "K2", "d1"], picked=["L1"]) == "the Fix constraints on this line's two ends and d1 (40 mm)"
    # nothing picked (a loaded sketch): the entities are counted in sketch order
    assert describe_constraints(sketch, ["K3"]) == "the Horizontal constraint on the second line"
    assert describe_constraints(sketch, ["K4"]) == "the Coincident constraint joining the first line's end to the circle"
    assert describe_entities(sketch, ["L1"], picked=["L1"]) == "this line"
    assert describe_entities(sketch, ["L1", "C1"]) == "the first line and the circle"
    assert describe_ref(sketch, "C1.center", picked=["L1"]) == "the circle's centre"
    # the value follows the document unit when a formatter is given
    inch = lambda mm: format_length(mm, Unit.INCH)  # noqa: E731
    assert describe_constraints(sketch, ["d1"], picked=["L1"], format_length=inch) == "d1 (1.5748 in)"


def test_every_constraint_type_reads_as_words():
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))  # L1
    sketch.add_line((0, 10), (40, 12))  # L2
    sketch.add_line((60, 0), (60, 30))  # L3
    sketch.add_circle((100, 0), 6)  # C1
    sketch.add_arc((140, 0), 5, 0.0, math.pi)  # A1
    sketch.add_point((20, 20))  # P1
    ids = {
        "vertical": sketch.add_constraint("vertical", ["L3"]).id,
        "hv_points": sketch.add_constraint("horizontal", ["L1.start", "L2.start"]).id,
        "tangent": sketch.add_constraint("tangent", ["L1", "C1"]).id,
        "equal": sketch.add_constraint("equal", ["L1", "L2"]).id,
        "parallel": sketch.add_constraint("parallel", ["L1", "L2"]).id,
        "perpendicular": sketch.add_constraint("perpendicular", ["L1", "L3"]).id,
        "midpoint": sketch.add_constraint("midpoint", ["P1", "L1"]).id,
        "concentric": sketch.add_constraint("concentric", ["C1", "A1"]).id,
        "collinear": sketch.add_constraint("collinear", ["L1", "L2"]).id,
        "symmetric": sketch.add_constraint("symmetric", ["L1.start", "L2.start", "L3"]).id,
        "coincident_point": sketch.add_constraint("coincident", ["L1.end", "L2.end"]).id,
        "fix_entity": sketch.add_constraint("fix", ["C1"]).id,
    }
    words = {key: describe_constraints(sketch, [cid], picked=["L1"]) for key, cid in ids.items()}
    assert words["vertical"] == "the Vertical constraint on the third line"
    assert words["hv_points"] == "the Horizontal constraint between this line's start and the second line's start"
    assert words["tangent"] == "the Tangent constraint between this line and the circle"
    assert words["equal"] == "the Equal constraint between this line and the second line"
    assert words["parallel"] == "the Parallel constraint between this line and the second line"
    assert words["perpendicular"] == "the Perpendicular constraint between this line and the third line"
    assert words["midpoint"] == "the Midpoint constraint putting the point at the middle of this line"
    assert words["concentric"] == "the Concentric constraint between the circle and the arc"
    assert words["collinear"] == "the Collinear constraint between this line and the second line"
    assert words["symmetric"] == "the Symmetry constraint mirroring this line's start and the second line's start about the third line"
    assert words["coincident_point"] == "the Coincident constraint joining this line's end to the second line's end"
    assert words["fix_entity"] == "the Fix constraint on the circle"
    # several of one type that are not one entity's two ends list their places
    assert describe_constraints(sketch, [ids["parallel"], ids["perpendicular"]], picked=["L1"]) == "the Parallel constraint between this line and the second line and the Perpendicular constraint between this line and the third line"
    assert all(no_ids(w) for w in words.values())
    # an angle keeps its unit
    sketch.add_dimension("angle", ["L1", "L3"], 90.0)
    assert describe_constraints(sketch, ["d1"]) == "d1 (90 deg)"


def test_constraint_refusals_name_the_culprits_in_words_never_by_id():
    editor, session = make(line_circle_sketch())
    fix = spec_by_type("fix")
    assert editor.add_constraint(fix, ["L1.start"]) and editor.add_constraint(fix, ["L1.end"])
    # Horizontal/Vertical on the two fixed ends of one line conflicts with both Fix constraints
    assert editor.add_constraint(spec_by_type("horizontal_vertical"), ["L1.start", "L1.end"]) is False
    assert editor.message == "Horizontal cannot be added: it conflicts with the Fix constraints on this line's two ends", editor.message
    # a conflict between two lines' constraints: the picked lines are the first and the second
    assert editor.add_constraint(fix, ["L2.end"])
    assert editor.add_constraint(spec_by_type("horizontal_vertical"), ["L1.start", "L2.end"]) is False
    assert no_ids(editor.message) and editor.message.startswith("Horizontal cannot be added: it conflicts with the Fix constraint"), editor.message
    assert "the first line" in editor.message and "the second line" in editor.message, editor.message
    # a collapse (parallel plus perpendicular) names the geometry that would collapse
    editor2, _ = make(line_circle_sketch())
    assert editor2.add_constraint(spec_by_type("parallel"), ["L1", "L2"])
    assert editor2.add_constraint(spec_by_type("perpendicular"), ["L1", "L2"]) is False
    assert no_ids(editor2.message) and "L1" not in editor2.message and "L2" not in editor2.message, editor2.message
    assert editor2.message.startswith("Perpendicular cannot be added"), editor2.message
    # Fix refused on a point whose constraints already pin it elsewhere
    editor3, _ = make(line_circle_sketch())
    editor3.add_constraint(fix, ["L1.start"])
    editor3.add_constraint(spec_by_type("horizontal_vertical"), ["L1"])
    editor3.sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0, dimension_id="d1")
    editor3.commit("Add d1")
    editor3.sketch.set_point("L1.end", 45.0, 3.0)  # pull the end off its determined place, then try to pin it there
    assert editor3.add_constraint(fix, ["L1.end"]) is False
    assert no_ids(editor3.message) and editor3.message.startswith("Fix cannot be added: it conflicts with "), editor3.message
    assert "constraint" in editor3.message or "d1 (40 mm)" in editor3.message, editor3.message


def test_report_messages_and_the_over_constrained_label_are_words(sketch_registry):
    # the redundant report line after a commit ("K2, K3 are already satisfied...")
    sketch = line_circle_sketch()
    sketch.add_constraint("horizontal", ["L1"])
    sketch.add_constraint("horizontal", ["L1.start", "L1.end"])  # says the same thing again
    editor, _ = make(sketch)
    report = editor.report
    assert report.redundant and no_ids(report.message), report.message
    assert report.message.endswith(" is already satisfied by the other constraints."), report.message
    assert "the first line" in report.message, report.message  # nothing picked: a report counts the lines
    report = editor._word(editor.report, ["L1"])  # the same report relative to a pick
    assert report.message.startswith("The Horizontal constraint between this line's two ends"), report.message
    # a conflicting geometric constraint in a loaded sketch: the label and the message
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_constraint("fix", ["L1.end"])
    sketch.add_constraint("vertical", ["L1"])
    report = solve_sketch(sketch)
    assert report.status == "failed" and report.conflicting
    assert no_ids(report.message) and no_ids(report.label("Sketch1")), (report.message, report.label("Sketch1"))
    assert report.label("Sketch1").startswith("Sketch1: Over-constrained: the ")
    assert "Fix constraint" in report.label("Sketch1") and "the line" in report.label("Sketch1")
    # the unsolvable sample keeps its d-names, now with their values
    from jjcad.core.fileformat import load

    document = load(DATA / "unsolvable_sketch.jjcad")
    result = document.sketches["Sketch1"]
    assert result.report.label("Sketch1") == "Sketch1: Over-constrained: d2 (45 mm) conflicts with d1 (40 mm)"
    assert result.report.message == "The sketch cannot be solved: d2 (45 mm) conflicts with d1 (40 mm). Delete or change one of them."


def test_dimension_messages_describe_the_conflicting_constraint_in_words():
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_constraint("horizontal", ["L1"])
    editor, session = make(sketch)
    editor.add_dimension("distance", ["L1.start", "L1.end"])
    editor.sketch.add_constraint("fix", ["L1.end"])
    editor.commit("Fix")
    editor.sketch.add_constraint("fix", ["L1.start"])
    editor.commit("Fix")
    assert editor.set_dimension_expression("d1", "80") is False
    assert editor.message.startswith("d1 cannot be 80: The sketch cannot be solved: "), editor.message
    assert no_ids(editor.message) and "Fix constraint" in editor.message, editor.message
    # an inch document names the values in inches
    editor2, session2 = make(line_circle_sketch())
    session2.document.display_unit = Unit.INCH
    editor2.sketch.add_constraint("fix", ["L1.start"])
    editor2.sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0, dimension_id="d1")
    editor2.sketch.add_dimension("distance", ["L1.start", "L1.end"], 45.0, dimension_id="d2")
    editor2.solve()
    assert editor2.label() == "Sketch1: Over-constrained: d2 (1.7717 in) conflicts with d1 (1.5748 in)", editor2.label()
    assert editor2.report.message == "The sketch cannot be solved: d2 (1.7717 in) conflicts with d1 (1.5748 in). Delete or change one of them."
