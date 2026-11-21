"""A dimension edit never turns a sketch into its mirror solution (Phase 2.5 item E10).

The audit's flip hunt (``docs/research/phase-2-5-audit.md`` a.6) found accepted dimension edits that changed a side of
the sketch although the same edit made in steps kept every side. The five recipes here are its five families, each
picked where today's solve flips and 16 plain steps keep every side (this session's spike): a triangle taken there and
back, a tangent line whose circle's radius goes from 40 to 2, a slanted parallel line made ten times as long, a
symmetric pair made forty times as long and a six-line chain with one side cut to a seventh. A four-bar whose crank can
reach 340 degrees only as the mirror of where it stands is refused in words. An angle opened past 180 degrees and an
arc's sweep taken past a half turn are the edit's own crossings, never refused (S159). The guard's cost on the
8,000-segment import is timed against the same edit without it.
"""

from __future__ import annotations

import math
import os
import time
from pathlib import Path

import pytest

from jjcad.core.commands import SetParameterExpression
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.orientation import FLIP_WORDS, signature, sides, turned
from jjcad.core.sketch.solve import solve_sketch
from jjcad.plugins.sketch.feature import SketchFeature
from tests.unit.sketch.test_selection import FakeSession

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"


def editor_for(sketch: Sketch) -> tuple[SketchEditor, FakeSession]:
    """The sketch as a design's only feature, regenerated, and an editor open on it."""
    session = FakeSession()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    return editor, session


def places(sketch: Sketch) -> list[tuple[float, float]]:
    return [at for entity in sketch.entities.values() for at in entity.points().values()]


def flat(sketch: Sketch) -> list[float]:
    return [c for at in places(sketch) for c in at]


def chain_of_lines(sketch: Sketch, points: list[tuple[float, float]], closed: bool = True) -> None:
    """Lines through ``points`` joined end to end by coincidents (L1 from the first point)."""
    count = len(points) if closed else len(points) - 1
    first = len(sketch.entities) + 1
    for i in range(count):
        sketch.add_line(points[i], points[(i + 1) % len(points)])
    for i in range(count - (0 if closed else 1)):
        a, b = first + i, first + (i + 1) % count
        sketch.add_constraint("coincident", [f"L{a}.end", f"L{b}.start"])


# -- the five recipes ----------------------------------------------------------------------------------------------


def triangle(up: float = 0.0) -> Sketch:
    """A triangle on a fixed base 30 long from (0, ``up``), its other two sides dimensioned (d1 the side from the base's
    end). ``up`` 60 is the hands-on sample's (``tests/data/make_flip_recipes.py``), clear of the tangent line's circle."""
    s = Sketch()
    apex = (42.12642666666667, up + 8.623466605603312)  # 14.88 from the base's end and 43 from its start
    chain_of_lines(s, [(0.0, up), (30.0, up), apex])
    s.add_constraint("fix", ["L1"])
    s.add_dimension("distance", ["L2.start", "L2.end"], 14.88, dimension_id="d1")
    s.add_dimension("distance", ["L3.start", "L3.end"], 43.0, dimension_id="d2")
    return s


def tangent_line(first: int = 1) -> Sketch:
    """A line 40 long from the fixed point (-60, 0) tangent to a circle of radius 40 whose centre is fixed; its radius
    ``d<first>`` and its length the next d-number (the hands-on sample's d3 and d4: d-numbers are the design's)."""
    s = Sketch()
    s.add_circle((0.0, 0.0), 40.0)  # C1
    angle = math.asin(40.0 / 60.0)
    s.add_line((-60.0, 0.0), (-60.0 + 40.0 * math.cos(angle), 40.0 * math.sin(angle)))  # L1
    s.add_constraint("fix", ["C1.center"])
    s.add_constraint("fix", ["L1.start"])
    s.add_constraint("tangent", ["L1", "C1"])
    s.add_dimension("radius", ["C1"], 40.0, dimension_id=f"d{first}")
    s.add_dimension("distance", ["L1.start", "L1.end"], 40.0, dimension_id=f"d{first + 1}")
    return s


def parallel_line() -> Sketch:
    """A line parallel to a fixed line slanted at 30 degrees, 10 from it, from a point on a fixed vertical line; 61 long."""
    s = Sketch()
    dx, dy = math.cos(math.radians(30.0)), math.sin(math.radians(30.0))
    start = (0.0, 10.0 / dx)
    s.add_line((0.0, 0.0), (100 * dx, 100 * dy))  # L1, slanted
    s.add_line((0.0, -300.0), (0.0, 300.0), linetype="construction")  # L2, vertical
    s.add_point(start)  # P1
    s.add_line(start, (start[0] + 61.0 * dx, start[1] + 61.0 * dy))  # L3, the parallel line
    s.add_constraint("fix", ["L1"])
    s.add_constraint("fix", ["L2"])
    s.add_constraint("coincident", ["P1", "L2"])
    s.add_constraint("coincident", ["P1", "L3.start"])
    s.add_constraint("parallel", ["L1", "L3"])
    s.add_dimension("distance", ["P1", "L1"], 10.0, dimension_id="d1")
    s.add_dimension("distance", ["L3.start", "L3.end"], 61.0, dimension_id="d2")
    return s


def symmetric_pair() -> Sketch:
    """Two lines symmetric about a fixed vertical construction line, one from a fixed point at 45 degrees, 20 long."""
    s = Sketch()
    s.add_line((0.0, -50.0), (0.0, 50.0), linetype="construction")  # L1, the axis
    end = (5.0 + 20.0 * math.cos(math.radians(45.0)), 20.0 * math.sin(math.radians(45.0)))
    s.add_line((5.0, 0.0), end)  # L2
    s.add_line((-5.0, 0.0), (-end[0], end[1]))  # L3, its mirror
    s.add_constraint("fix", ["L1"])
    s.add_constraint("symmetric", ["L2", "L3", "L1"])
    s.add_constraint("fix", ["L2.start"])
    s.add_dimension("distance", ["L2.start", "L2.end"], 20.0, dimension_id="d1")
    return s


HEXAGON = [(30.0, 0.0), (15.0, 26.0), (-15.0, 26.0), (-30.0, 0.0), (-15.0, -26.0), (15.0, -26.0)]


def six_line_chain() -> Sketch:
    """A closed chain of six lines, the first fixed and the other five dimensioned (d1 to d5)."""
    s = Sketch()
    chain_of_lines(s, HEXAGON)
    s.add_constraint("fix", ["L1"])
    for i in range(1, 6):
        s.add_dimension("distance", [f"L{i + 1}.start", f"L{i + 1}.end"], math.dist(HEXAGON[i], HEXAGON[(i + 1) % 6]), dimension_id=f"d{i}")
    return s


RECIPES = {
    "a triangle, one side from 14.88 to 72.70 and back": (triangle, [("d1", "72.70"), ("d1", "14.88")]),
    "a tangent line, the radius from 40 to 2": (tangent_line, [("d1", "2")]),
    "a slanted parallel line, its length from 61 to 610": (parallel_line, [("d2", "610")]),
    "a symmetric pair, one length from 20 to 800": (symmetric_pair, [("d1", "800")]),
    "a six-line chain, one length cut to a seventh": (six_line_chain, [("d3", str(math.dist(HEXAGON[3], HEXAGON[4]) / 7))]),
}


@pytest.mark.parametrize("recipe", list(RECIPES))
def test_each_recipe_keeps_every_side_or_is_refused_in_words(recipe):
    """Each failed first on today's solve: the edit was taken and a side of the sketch changed (S159 names them)."""
    build, edits = RECIPES[recipe]
    editor, _session = editor_for(build())
    before = sides(signature(editor.sketch))
    for dimension_id, value in edits:
        start = editor.sketch.to_params()
        if editor.set_dimension_expression(dimension_id, value):
            assert not turned(before, signature(editor.sketch)), (
                f"{recipe}: {dimension_id} = {value} turned the sketch over: {turned(before, signature(editor.sketch))}"
            )
            assert editor.sketch.dimensions[dimension_id].value == pytest.approx(float(value))
        else:
            assert str(editor.message) == f"{dimension_id} cannot be {value}: {FLIP_WORDS}", editor.message
            assert editor.sketch.to_params() == start


def test_the_triangle_there_and_back_comes_back_as_it_started():
    """The audit's plainest recipe: one side from 14.88 to 72.70 keeps its sides; taken back to 14.88 the triangle came
    back mirrored with no message. Failed first on today's solve (the apex came back 17.2 mm away, below the base)."""
    editor, _session = editor_for(triangle())
    start = places(editor.sketch)
    assert editor.set_dimension_expression("d1", "72.70")
    assert editor.set_dimension_expression("d1", "14.88"), editor.message
    moved = max(math.dist(a, b) for a, b in zip(start, places(editor.sketch)))
    assert moved < 1e-6, f"the triangle came back {moved:.3f} mm from where it started"


# -- the refusal ---------------------------------------------------------------------------------------------------


def four_bar(crank_deg: float = 20.0) -> Sketch:
    """A four-bar on a fixed ground 50 long: a crank 20 long at ``crank_deg`` from the ground, a coupler 40.5 and a
    rocker 10. The coupler and the rocker meet only while the crank is between about 10 and 80 degrees on one side of
    the ground or the other, so at 340 degrees (20 below) every solution is the mirror of one above."""
    ground, crank, coupler, rocker = 50.0, 20.0, 40.5, 10.0
    a, d = (0.0, 0.0), (ground, 0.0)
    b = (crank * math.cos(math.radians(crank_deg)), crank * math.sin(math.radians(crank_deg)))
    bd = math.dist(b, d)
    ex, ey = (d[0] - b[0]) / bd, (d[1] - b[1]) / bd
    along = (coupler**2 - rocker**2 + bd**2) / (2 * bd)
    up = math.sqrt(coupler**2 - along**2)
    c = (b[0] + along * ex - up * ey, b[1] + along * ey + up * ex)
    s = Sketch()
    s.add_line(a, d)  # L1, the ground
    s.add_line(a, b)  # L2, the crank
    s.add_line(b, c)  # L3, the coupler
    s.add_line(c, d)  # L4, the rocker
    s.add_constraint("fix", ["L1"])
    s.add_constraint("coincident", ["L1.start", "L2.start"])
    s.add_constraint("coincident", ["L2.end", "L3.start"])
    s.add_constraint("coincident", ["L3.end", "L4.start"])
    s.add_constraint("coincident", ["L4.end", "L1.end"])
    s.add_dimension("angle", ["L1", "L2"], crank_deg, dimension_id="d1")
    s.add_dimension("distance", ["L2.start", "L2.end"], crank, dimension_id="d2")
    s.add_dimension("distance", ["L3.start", "L3.end"], coupler, dimension_id="d3")
    s.add_dimension("distance", ["L4.start", "L4.end"], rocker, dimension_id="d4")
    return s


def test_an_edit_only_the_mirror_solves_is_refused_in_words_and_nothing_changes():
    """Seen failing with the guard stubbed out: the crank went to 340 degrees as the whole linkage's mirror image."""
    editor, session = editor_for(four_bar())
    start, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.set_dimension_expression("d1", "340")
    assert str(editor.message) == f"d1 cannot be 340: {FLIP_WORDS}"
    assert getattr(editor.message, "code", "") == "sketch.dimension.flips"
    assert editor.sketch.to_params() == start and len(session.pushed) == pushed
    assert editor.feature.params == start


@pytest.fixture(scope="module")
def operations():
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry

    registry = Registry()
    manager = PluginManager(registry)
    manager.discover_builtin()
    yield registry
    manager.unload_all()


def test_the_operation_refuses_the_mirror_with_its_own_code(operations):
    """``sketch.dimension.set`` (the value box's Enter, an MCP client's call) refuses with ``sketch.dimension.flips``,
    the sketch and the undo list as they were. Seen failing with the guard stubbed out."""
    from jjcad.core.session import Session

    session = Session(operations)
    assert session.execute("sketch.create", {"plane": "XY"}).ok
    editor = session.active_sketch
    editor.feature.params = {**four_bar().to_params(), "plane": editor.feature.params["plane"]}
    session.document.regenerate()
    editor.revert()
    before, depth = editor.sketch.to_params(), session.undo.depth
    result = session.execute("sketch.dimension.set", {"dimension": "d1", "value": "340"})
    assert not result.ok and result.error.code == "sketch.dimension.flips", result.error
    assert result.error.message == f"d1 cannot be 340: {FLIP_WORDS}" and result.error.ids == ("d1",)
    assert editor.sketch.to_params() == before and session.undo.depth == depth


def test_a_parameter_that_drives_a_dimension_keeps_the_sides_or_is_refused(sketch_registry):
    """The same guard on the parameter path (the regeneration solves the stored geometry with the new value), and a
    sketch opened afterwards shows what the regeneration made. Seen failing with the guard stubbed out."""
    editor, session = editor_for(triangle())
    document = session.document
    session.push(SetParameterExpression(document, "side", "72.70", unit="mm"))
    assert editor.set_dimension_expression("d1", "side")
    start = flat(editor.sketch)
    session.active_sketch = None
    session.push(SetParameterExpression(document, "side", "14.88"))
    solved = document.sketches["Sketch1"].sketch
    there = SketchEditor(session, editor.feature)
    assert not turned(sides(signature(Sketch.from_params(editor.feature.params))), signature(solved))
    assert flat(there.sketch) == pytest.approx(flat(solved), abs=1e-9), "the opened sketch differs from the design"
    session.push(SetParameterExpression(document, "side", "72.70"))
    assert flat(document.sketches["Sketch1"].sketch) == pytest.approx(start, abs=1e-6)

    linkage, linked = editor_for(four_bar())
    linked.push(SetParameterExpression(linked.document, "crank", "20", unit="deg"))
    assert linkage.set_dimension_expression("d1", "crank")
    linked.active_sketch = None
    with pytest.raises(Exception) as refused:
        linked.push(SetParameterExpression(linked.document, "crank", "340"))
    assert str(refused.value) == "crank cannot be 340: the new value would flip Sketch1 over"
    assert getattr(refused.value, "code", "") == "sketch.dimension.flips"
    assert linked.document.parameters["crank"]["expr"] == "20"


# -- the edit's own crossings (S159) ---------------------------------------------------------------------------------


def test_an_angle_opened_past_180_degrees_turns_its_corner_and_is_not_refused():
    """The angle's own corner turns the other way: a crossing the steps take through a straight line, never a flip."""
    s = Sketch()
    chain_of_lines(s, [(0.0, 0.0), (40.0, 0.0), (40.0 - 30.0 * math.cos(math.radians(10)), 30.0 * math.sin(math.radians(10)))], closed=False)
    s.add_constraint("fix", ["L1"])
    s.add_dimension("angle", ["L1", "L2"], 170.0, dimension_id="d1", quadrant=0)
    s.add_dimension("distance", ["L2.start", "L2.end"], 30.0, dimension_id="d2")
    editor, _session = editor_for(s)
    turn = "turn:L1.end~L2.start"
    assert sides(signature(editor.sketch))[turn] == 1
    assert editor.set_dimension_expression("d1", "190"), editor.message
    assert sides(signature(editor.sketch))[turn] == -1


def test_an_arc_swept_past_a_half_turn_moves_its_centre_across_its_chord_and_is_not_refused():
    s = Sketch()
    s.add_arc((0.0, 0.0), 20.0, 0.0, math.radians(170.0))  # A1
    s.add_constraint("fix", ["A1.start"])
    s.add_constraint("fix", ["A1.center"])
    s.add_dimension("sweep", ["A1"], 170.0, dimension_id="d1")
    editor, _session = editor_for(s)
    assert sides(signature(editor.sketch))["bulge:A1"] == 1
    assert editor.set_dimension_expression("d1", "190"), editor.message
    assert sides(signature(editor.sketch))["bulge:A1"] == -1


# -- the cost ------------------------------------------------------------------------------------------------------


def test_the_signature_on_the_8000_segment_import_adds_little_to_a_dimension_edit(monkeypatch):
    """The 8,000 segments end to end as an import arrives (fixed, joined), and a dimensioned line beside them: what the
    guard adds to the edit (the dimensions read, the start kept, the signature before and after) against the same edit
    without it, each the faster of two timings (decision 168). The solve itself is a stand-in that keeps the geometry:
    the value-only solve of this sketch takes about 15 s on this PC today, all of it the whole sketch's diagnosis
    (E14's costs), the same with and without the guard."""
    from jjcad.core.sketch import solve as solve_module
    from tests.unit.sketch.test_pieces import outline

    s = Sketch()
    outline(s, 8000)
    line = s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0, dimension_id="d1")
    kept_report = solve_module.SolveReport("ok", 0)
    monkeypatch.setattr(solve_module, "_solve", lambda sketch, write, probe, previous: kept_report)
    trial = Sketch.from_params(s.to_params())
    trial.dimensions["d1"].value = 11.0  # a value the geometry does not hold: the guard reads the sketch
    timings: dict[bool, list[float]] = {False: [], True: []}
    for _ in range(2):
        for keep in (False, True):
            t0 = time.perf_counter()
            report = solve_sketch(trial, previous=kept_report, keep_sides=keep)
            timings[keep].append(time.perf_counter() - t0)
            assert report is kept_report
    plain, kept = min(timings[False]), min(timings[True])
    added = kept - plain
    limit = 1.0 if RUNNER else 0.25
    words = (
        f"E10 guard on 8000 imported segments: it adds {added * 1000:.0f} ms to a dimension edit ({plain * 1000:.1f} ms "
        f"without it, {kept * 1000:.0f} ms with it), the faster of 2; the slower {max(timings[True]) * 1000:.0f} ms; "
        f"{'runner' if RUNNER else 'PC'} tier, limit +{limit * 1000:.0f} ms"
    )
    print(words)
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(words + "\n")
    assert added <= limit, words
