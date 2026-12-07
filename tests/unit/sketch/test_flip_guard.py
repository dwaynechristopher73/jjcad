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

import gc
import math
import os
import time
from pathlib import Path

import pytest

from jjcad.core.commands import SetModelParameterExpression, SetParameterExpression
from jjcad.core.expressions import ExpressionError
from jjcad.core.sketch.dimensions import solver_angle
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.orientation import FINEST_STEP, FLIP_WORDS, MOST_SOLVES, changing, follow, put_back, signature, sides, size_of, snapshot, turned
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
def test_each_recipe_keeps_every_side(recipe):
    """Each failed first on today's solve: the edit was taken and a side of the sketch changed (S159 names them). The
    stepped solve keeps every side of each, so each is taken, not refused (the review's note on round 1: a false
    refusal would have passed the first form of this test)."""
    build, edits = RECIPES[recipe]
    editor, _session = editor_for(build())
    before = sides(signature(editor.sketch))
    for dimension_id, value in edits:
        assert editor.set_dimension_expression(dimension_id, value), editor.message
        assert not turned(before, signature(editor.sketch)), (
            f"{recipe}: {dimension_id} = {value} turned the sketch over: {turned(before, signature(editor.sketch))}"
        )
        assert editor.sketch.dimensions[dimension_id].value == pytest.approx(float(value))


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
    with pytest.raises(ExpressionError) as refused:
        linked.push(SetParameterExpression(linked.document, "crank", "340"))
    assert str(refused.value) == "crank cannot be 340: the new value would flip Sketch1 over"
    assert getattr(refused.value, "code", "") == "sketch.dimension.flips"
    assert linked.document.parameters["crank"]["expr"] == "20"

    _row, table = editor_for(four_bar())  # the Parameters table's row for the dimension itself
    table.active_sketch = None
    with pytest.raises(ExpressionError) as refused:
        table.push(SetModelParameterExpression(table.document, "d1", "340"))
    assert str(refused.value) == "d1 cannot be 340: the new value would flip Sketch1 over"
    assert next(m for m in table.document.model_parameters() if m.name == "d1").value == 20.0
    assert not table.document.sketches["Sketch1"].report.flipped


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


@pytest.mark.timing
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
    # the runner's tier from the plain edit measured in the same run (CLAUDE.md's tests rule, as S172 for the stepped
    # edit): run 1272 read +1094 ms on a 94.7 ms plain edit, 11.5 times it, against a fixed +1000 ms, where the same code
    # passed in runs 1268 to 1271; this PC reads +130 to +164 ms on 20 ms, 7 to 8 times. 16 times the plain edit, never
    # under 1 s, leaves the runner room and still fails a guard twice as slow; this PC's tier stays +250 ms (S306)
    limit = max(1.0, 16 * plain) if RUNNER else 0.25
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


# -- the signature, read part by part (the mutation step's survivors, S160) ------------------------------------------


def every_side(m: float = 1.0) -> Sketch:
    """One sketch with each kind of side the signature reads, mirrored left for right with ``m`` -1."""
    s = Sketch()

    def p(x: float, y: float) -> tuple[float, float]:
        return (m * x, y)

    chain_of_lines(s, [p(0, 0), p(40, 0), p(40, 30)])  # L1 to L3: three turns and a loop
    s.add_arc(p(80, 0), 10.0, 0.0 if m > 0 else math.pi, 2 * math.pi / 3 if m > 0 else math.pi / 3)  # A1: its sweep and bulge
    s.add_point(p(10, 20))  # P1
    s.add_dimension("distance", ["P1", "L1"], 20.0, dimension_id="d1")  # a point's side of a line
    s.add_line(p(0, 50), p(40, -10))  # L4, across L1: its end on the other side from its start (the review's round 1)
    s.add_dimension("distance", ["L1", "L4"], 50.0, dimension_id="d2")  # a line's side of a line, read at its start
    s.add_circle(p(20, -40), 5.0)  # C1
    s.add_point(p(20, -60))  # P2
    s.add_dimension("distance", ["C1", "P2"], 15.0, dimension_id="d3")  # a point outside a circle's edge, the circle named first
    s.add_dimension("distance", ["L1", "C1"], 35.0, dimension_id="d4")  # a circle's centre's side of a line, and its edge
    s.add_circle(p(100, 40), 10.0)  # C2
    s.add_circle(p(130, 40), 5.0)  # C3
    s.add_dimension("distance", ["C2", "C3"], 15.0, dimension_id="d5")  # two circles' edges apart
    s.add_line(p(60, -30), p(100, -30))  # L5
    s.add_circle(p(80, -20), 10.0)  # C4
    s.add_constraint("tangent", ["L5", "C4"])  # a tangent circle's side of its line
    s.add_circle(p(140, 0), 10.0)  # C5
    s.add_circle(p(155, 0), 5.0)  # C6
    s.add_constraint("tangent", ["C5", "C6"])  # two tangent circles, outside each other
    s.add_point(p(150, 30))  # P3
    s.add_point(p(150, 40))  # P4
    s.add_point(p(150, 35))  # P5
    s.add_constraint("symmetric", ["P3", "P4", "P5"])  # about a point: no side, and the next one still read
    s.add_line(p(120, -50), p(120, 50), linetype="construction")  # L6, a vertical axis
    s.add_point(p(110, 10))  # P6
    s.add_point(p(130, 10))  # P7
    s.add_constraint("symmetric", ["P6", "P7", "L6"])  # each point's side of the axis
    s.add_point(p(60, 60))  # P8, held by distances from both ends of L1 (the review's round 1)
    s.add_dimension("distance", ["P8", "L1.start"], 84.85, dimension_id="d6")
    s.add_dimension("distance", ["P8", "L1.end"], 63.25, dimension_id="d7")
    s.add_circle(p(200, -40), 10.0)  # C7
    s.add_line(p(170, -40), p(195, -40 + 10 * math.sin(2 * math.pi / 3)))  # L7, from a point to the circle (the same)
    s.add_constraint("coincident", ["C7", "L7.end"])  # the circle named first: both orders are read
    s.add_line(p(110, -20), p(115, -30))  # L8
    s.add_line(p(130, -20), p(125, -30))  # L9, its mirror about L6: each line's points read
    s.add_constraint("symmetric", ["L8", "L9", "L6"])
    return s


TURNED_BY_A_MIRROR = {
    "turn:L1.end~L2.start": 1, "turn:L2.end~L3.start": 1, "turn:L3.end~L1.start": 1, "loop:L1": 1,
    "sweep:A1": 1, "bulge:A1": 1,
    "side:d1": 1, "side:d2": 1, "side:d4": -1,
    "tangent:K4": 1, "symmetric:K7:P6": 1, "symmetric:K7:P7": -1,
    "between:P8": 1, "on:K8": 1,
    "symmetric:K9:L8.start": 1, "symmetric:K9:L8.end": 1, "symmetric:K9:L9.start": -1, "symmetric:K9:L9.end": -1,
}  # fmt: skip
KEPT_BY_A_MIRROR = {"edge:d3": 1, "edge:d4": 1, "edge:d5": 1, "tangent:K5": 1}  # inside or outside


def test_the_signature_reads_every_side_and_a_mirror_turns_each_but_inside_and_outside():
    """Each kind of side the signature reads, on one sketch and on its mirror image: a mirror turns every turn, sweep,
    bulge, side and loop and keeps every inside or outside (a point off a circle's edge, two tangent circles). Seen
    failing with each part's key misnamed or its branch skipped (the mutation step's survivors, S160)."""
    ids = {c.id: c.type for c in every_side().constraints.values()}
    assert [ids[k] for k in ("K4", "K5", "K6", "K7", "K8", "K9")] == ["tangent", "tangent", "symmetric", "symmetric", "coincident", "symmetric"], ids
    assert FLIP_WORDS == "the new value would flip the sketch over"  # the SPEC's words (decision 101 c)
    plain, mirrored = sides(signature(every_side())), sides(signature(every_side(-1.0)))
    assert plain == {**TURNED_BY_A_MIRROR, **KEPT_BY_A_MIRROR}, plain
    assert mirrored == {**{k: -v for k, v in TURNED_BY_A_MIRROR.items()}, **KEPT_BY_A_MIRROR}, mirrored
    assert size_of(Sketch()) == 1.0 and signature(Sketch()) == {}


# -- the steps, driven by a stand-in solve ---------------------------------------------------------------------------


def point_off_a_line() -> Sketch:
    """A line from (0, 0) to (10, 0) and a point above it, its distance d1: the stand-in solves below put the point
    where a curve of d1's value says, so a step's side is known."""
    s = Sketch()
    s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_point((5.0, 1.0))
    s.add_dimension("distance", ["P1", "L1"], 1.0, dimension_id="d1")
    return s


def stepped(height, fails_from: float = 2.0) -> tuple[bool, list[float], Sketch]:
    """``follow`` from d1 0 to 1 with a stand-in step that puts P1 at (5, height(d1)) and fails from ``fails_from`` on:
    whether it reached the end, the values it tried, the sketch it left."""
    s = point_off_a_line()
    tried: list[float] = []

    def step(sketch: Sketch) -> bool:
        t = sketch.dimensions["d1"].value
        tried.append(t)
        if t >= fails_from:
            return False
        sketch.entities["P1"].at = (5.0, height(t))
        return True

    reached = follow(s, {"d1": (0.0, 1.0)}, sides(signature(s)), step, size_of(s))
    assert s.dimensions["d1"].value == 1.0  # the value set, whatever the steps did
    return reached, tried, s


def test_an_edit_that_keeps_every_side_takes_sixteen_steps():
    reached, tried, s = stepped(lambda t: 1.0 + t)
    assert reached and tried == [k / 16 for k in range(1, 17)] and s.entities["P1"].at == (5.0, 2.0)


def test_a_side_the_steps_take_through_nought_is_the_edits_own():
    reached, _tried, s = stepped(lambda t: 1.0 - 2.0 * t)
    assert reached and s.entities["P1"].at == (5.0, -1.0)


def test_a_side_that_jumps_is_a_flip_judged_at_the_finest_step():
    """The point jumps from 1 above the line to 1 below it at d1 0.5: refused once a step 1/8192 of the edit still
    jumps (seen failing with JUMP at 1.01 of the sketch's size, and with the finest step 2/8192)."""
    reached, tried, _s = stepped(lambda t: 1.0 if t < 0.5 else -1.0)
    assert not reached
    assert min(t for t in tried if t >= 0.5) - max(t for t in tried if t < 0.5) == FINEST_STEP == 1.0 / 8192


def test_a_step_that_will_not_solve_ends_the_steps():
    reached, tried, s = stepped(lambda t: 1.0 + t, fails_from=0.5)
    assert not reached and min(t for t in tried if t >= 0.5) - max(t for t in tried if t < 0.5) == FINEST_STEP
    assert s.entities["P1"].at[1] < 2.0  # left at the last step taken; the caller puts the start back


def test_steps_that_cross_and_cross_again_stop_at_the_most_solves():
    """About forty turns of the point round the line: each crossing is halved to the finest step, so the edit runs out
    of solves (MOST_SOLVES) and is refused rather than run on (seen failing with that refusal answering True). A whole
    number of turns lands every sixteenth on the same side, so the steps would see no crossing at all: 40.37."""
    reached, tried, _s = stepped(lambda t: math.cos(2 * math.pi * 40.37 * t))
    assert not reached and len(tried) == MOST_SOLVES == 400


# -- the editor's other solves from the stored geometry --------------------------------------------------------------


def triangle_moved_by_a_parameter(sketch_registry):
    """The triangle with d1 set to a parameter at 72.70 and its geometry kept there, then the parameter set to 14.88:
    the stored geometry no longer holds the value, as after a parameter's edit with the sketch open."""
    editor, session = editor_for(triangle())
    session.push(SetParameterExpression(session.document, "side", "72.70", unit="mm"))
    assert editor.set_dimension_expression("d1", "side")
    session.push(SetParameterExpression(session.document, "side", "14.88"))
    return editor, session


@pytest.mark.parametrize("path", ["the history read back", "a revert", "a refused edit"])
def test_every_editor_solve_from_the_stored_geometry_keeps_the_sides(sketch_registry, path):
    """Seen failing with each path's keep_sides turned off: the triangle came back below its base."""
    editor, _session = triangle_moved_by_a_parameter(sketch_registry)
    base = (editor.sketch.entities["L1"].start, editor.sketch.entities["L1"].end)
    if path == "the history read back":
        editor._on_session_event("history")
    elif path == "a revert":
        editor.revert()
    else:
        editor.sketch.add_constraint("horizontal", ["L2"])  # a triangle's side cannot also lie flat
        assert editor.commit("Horizontal").status in ("failed", "degenerate")
    apex = editor.sketch.entities["L2"].end
    cross = (base[1][0] - base[0][0]) * (apex[1] - base[0][1]) - (base[1][1] - base[0][1]) * (apex[0] - base[0][0])
    assert cross > 0 and editor.sketch.entities["L2"].length == pytest.approx(14.88), (path, apex)


def test_a_driven_dimension_listed_first_does_not_hide_the_edit():
    """The dimensions the geometry does not hold are read past a driven one (seen failing with the driven one ending
    the read: the triangle came back mirrored)."""
    s = triangle()
    driven = s.add_dimension("distance", ["L1.start", "L1.end"], 30.0, driven=True, dimension_id="d0")
    s.dimensions = {driven.id: driven, **{k: v for k, v in s.dimensions.items() if k != driven.id}}
    editor, _session = editor_for(s)
    start = places(editor.sketch)
    assert editor.set_dimension_expression("d1", "72.70") and editor.set_dimension_expression("d1", "14.88")
    assert max(math.dist(a, b) for a, b in zip(start, places(editor.sketch))) < 1e-6


def test_a_step_seats_offset_copies_and_refuses_one_collapsed():
    """A step solves an offset's copies as the plain solve does: a copy collapsed to nothing ends the steps; an
    ellipse's copy re-fitted after the solve is seated once more (seen failing with each line's mutant)."""
    from jjcad.core.sketch import solve as solve_module
    from jjcad.core.sketch.offset import offset_entities

    s = Sketch()
    s.add_circle((0.0, 0.0), 10.0)
    s.add_constraint("fix", ["C1"])
    made = offset_entities(s, "C1", 3.0, -1)
    s.dimensions[made.dimension_id].value = 12.0  # inside a circle of radius 10
    assert solve_module._step(s) is False

    s = Sketch()
    e = s.add_ellipse((0.0, 0.0), 20.0, 10.0, 0.0)
    offset_entities(s, e.id, 3.0, 1)
    s.entities[e.id].center = (5.0, 0.0)  # the source moved: its copy is re-fitted after the solve
    assert solve_module._step(s) is True
    copy = next(x for x in s.entities.values() if x.type == "spline")
    assert min(p[0] for p in copy.fit) == pytest.approx(5.0 - 23.0, abs=1e-3)


# -- the review's round 1 ------------------------------------------------------------------------------------------


def a_line_at_an_angle(s: Sketch, dimension_id: str = "d5") -> None:
    """A line 10 long from the fixed point (0, -30) at 20 degrees to a fixed line along X: the dimension that drives
    another, its own turn continuous (a line with no joint)."""
    ground = s.add_line((0.0, 0.0), (50.0, 0.0))
    arm = s.add_line((0.0, -30.0), (10.0 * math.cos(math.radians(20.0)), -30.0 + 10.0 * math.sin(math.radians(20.0))))
    s.add_constraint("fix", [ground.id])
    s.add_constraint("fix", [f"{arm.id}.start"])
    s.add_dimension("angle", [ground.id, arm.id], 20.0, dimension_id=dimension_id)
    s.add_dimension("distance", [f"{arm.id}.start", f"{arm.id}.end"], 10.0, dimension_id=f"d{int(dimension_id[1:]) + 1}")


def test_a_dimension_that_names_the_edited_one_moves_with_it_and_is_kept_by_the_guard():
    """The four-bar's crank angle d1 names d5 in the same sketch: d5 to 340 takes d1 to 340, which only the mirror
    solves, so the edit is refused in the sketch's own words, nothing changed (the review's round 1: the working copy
    took d5 alone and the regeneration failed the sketch after the edit was taken)."""
    s = four_bar()
    a_line_at_an_angle(s)
    s.dimensions["d1"].expr = "d5"
    editor, session = editor_for(s)
    start, pushed = editor.sketch.to_params(), len(session.pushed)
    assert not editor.set_dimension_expression("d5", "340")
    assert str(editor.message) == f"d5 cannot be 340: {FLIP_WORDS}" and getattr(editor.message, "code", "") == "sketch.dimension.flips"
    assert editor.sketch.to_params() == start and editor.feature.params == start and len(session.pushed) == pushed


def test_a_dimension_of_another_sketch_that_names_the_edited_one_refuses_the_edit():
    """Sketch2's crank angle names Sketch1's d5: d5 to 340 would leave Sketch2 failed, so the edit is refused in
    words naming Sketch2, both sketches as they were and nothing on the undo list (the review's round 1)."""
    from jjcad.plugins.sketch.feature import SketchFeature

    first = Sketch()
    a_line_at_an_angle(first)
    second = four_bar()
    second.dimensions["d1"].expr = "d5"
    session = FakeSession()
    session.document.features += [SketchFeature("Sketch1", first.to_params()), SketchFeature("Sketch2", second.to_params())]
    session.document.regenerate()
    feature1, feature2 = session.document.features
    editor = SketchEditor(session, feature1)
    session.active_sketch = editor
    before1, before2 = dict(feature1.params), dict(feature2.params)
    heard: list[str] = []
    editor.subscribe(lambda event: heard.append(str(editor.message)) if event == "message" else None)
    assert not editor.set_dimension_expression("d5", "340")
    assert str(editor.message) == "d5 cannot be 340: the new value would flip Sketch2 over", editor.message
    assert heard[-1] == str(editor.message), heard  # the listeners told the whole sentence last
    assert getattr(editor.message, "code", "") == "sketch.dimension.flips"
    assert feature1.params == before1 and feature2.params == before2 and session.pushed == []
    assert not session.document.sketches["Sketch2"].report.flipped
    editor.sketch.dimensions["d5"].expr, editor.sketch.dimensions["d5"].value = "340", 340.0  # the commit's own refusal
    refused = editor.commit("Set d5", structural=False)
    assert refused.status == "failed" and refused.flipped and refused.message == "the new value would flip Sketch2 over"
    assert feature1.params == before1 and feature2.params == before2 and session.pushed == []


def test_an_angle_reads_as_the_turn_nearest_its_value_across_the_seam():
    """An angle dimension at 0 whose line lies a hair below its other reads 0, not 360, so nothing is taken as
    changing; one at 350 set to 10 steps through 0, not round through 180 (the review's round 1)."""
    s = Sketch()
    s.add_line((0.0, 0.0), (10.0, 0.0))
    below = math.radians(-1e-9)
    s.add_line((0.0, 0.0), (10.0 * math.cos(below), 10.0 * math.sin(below)))
    s.add_dimension("angle", ["L1", "L2"], 0.0, dimension_id="d1")
    assert changing(s) == {}
    s.entities["L2"].end = (10.0 * math.cos(math.radians(350.0)), 10.0 * math.sin(math.radians(350.0)))
    s.dimensions["d1"].value = 10.0
    held, target = changing(s)["d1"]
    assert held == pytest.approx(-10.0) and target == 10.0


def test_a_kept_sketch_puts_back_its_offset_links_distance():
    """A solve writes an offset link's distance (``seat``, ``after_solve``): what is kept to put back holds it too (the
    review's note on round 1: a refusal left the last distance tried)."""
    from jjcad.core.sketch.offset import offset_entities

    s = Sketch()
    s.add_circle((0.0, 0.0), 10.0)
    made = offset_entities(s, "C1", 3.0, 1)
    kept = snapshot(s)
    s.constraints[made.constraint_id].params["distance"] = 7.0
    s.entities["C1"].radius = 4.0
    put_back(s, kept)
    assert s.constraints[made.constraint_id].params["distance"] == 3.0 and s.entities["C1"].radius == 10.0


@pytest.mark.timing
def test_a_stepped_edit_beside_the_8000_segment_import_steps_only_its_own_piece():
    """The triangle's there-and-back return, its stepped solve, beside the 8,000 segments end to end of an import: the
    steps solve and read the triangle's piece alone (decision 104), so the edit costs little more than the direct solve
    (the review's round 1: each step solved and read the whole sketch). The faster of two timings each (decision 168);
    the full solve's path, the value-only path's diagnosis of this sketch being E14's cost."""
    from tests.unit.sketch.test_pieces import outline

    s = Sketch()
    outline(s, 8000)
    up = 60.0  # the recipe as it flipped (S159), inside the outline: the two pieces share no equation
    a, b, c = s.add_line((0.0, up), (30.0, up)), s.add_line((30.0, up), (-42.2715, up + 7.881642453)), s.add_line((-42.2715, up + 7.881642453), (0.0, up))
    for x, y in ((a, b), (b, c), (c, a)):
        s.add_constraint("coincident", [f"{x.id}.end", f"{y.id}.start"])
    s.add_constraint("fix", [a.id])
    s.add_dimension("distance", [f"{b.id}.start", f"{b.id}.end"], 72.70, dimension_id="d1")
    s.add_dimension("distance", [f"{c.id}.start", f"{c.id}.end"], 43.0, dimension_id="d2")
    assert solve_sketch(s).ok
    params = s.to_params()
    timings: dict[bool, list[float]] = {False: [], True: []}
    for _ in range(2):
        for keep in (False, True):
            trial = Sketch.from_params(params)
            trial.dimensions["d1"].value = 14.88
            # timed with what stands before it set aside from the collector (``gc.freeze``): in the whole suite's
            # process a collection of its heap fell inside the guarded solve on every round and outside the direct one
            # (+508 and +513 ms in two quick gates of session PP49, +196 to +224 ms for the test alone on the same
            # tree). The collector stays on, so what the solve itself leaves to collect is still timed (item-check
            # round 1, row 9: with the collector off a change that only added garbage would not have shown)
            gc.collect()
            gc.freeze()
            try:
                t0 = time.perf_counter()
                report = solve_sketch(trial, keep_sides=keep)
                timings[keep].append(time.perf_counter() - t0)
            finally:
                gc.unfreeze()
            assert report.ok
            if keep:
                apex = trial.entities[b.id].end
                assert apex[1] > up, f"the apex {apex} came back below its base"
    plain, kept = min(timings[False]), min(timings[True])
    # the smaller of the two rounds' additions, each round's guarded solve against its own direct solve (decision 168:
    # the faster of two timings of the same work), so the two sides are never minima from different rounds
    added = min(guarded - direct for direct, guarded in zip(timings[False], timings[True]))
    # on this PC, half the direct solve measured in the same run, never under 500 ms (S172): the full gate's process
    # reads +532 to +544 ms where every other run reads +186 to +421, the regression guarded (each step solving the
    # whole sketch) adds seconds
    limit = 2.0 if RUNNER else max(0.5, 0.5 * plain)
    words = (
        f"E10 stepped edit beside 8000 imported segments: it adds {added * 1000:.0f} ms ({plain * 1000:.0f} ms without "
        f"the guard, {kept * 1000:.0f} ms with it), the smaller of 2 rounds' additions; the slower {max(timings[True]) * 1000:.0f} ms; "
        f"{'runner' if RUNNER else 'PC'} tier, limit +{limit * 1000:.0f} ms"
    )
    print(words)
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(words + "\n")
    assert added <= limit, words


# -- the mutation step's second run (S162) ---------------------------------------------------------------------------


def test_each_closed_loop_is_read_once_with_its_area():
    """A D (a line and an arc, two curves), a square walked with one line backwards, the two loops' curves listed in
    turn, a point and a free line ahead of them and an open chain beside: each loop read once, with its area."""
    s = Sketch()
    s.add_point((-20.0, 0.0))  # P1: no ends, passed by
    s.add_line((-20.0, 50.0), (-10.0, 50.0))  # L1: free, passed by
    s.add_line((0.0, 10.0), (20.0, 10.0))  # L2: the D's chord
    s.add_line((40.0, 10.0), (60.0, 10.0))  # L3: the square's bottom
    s.add_arc((10.0, 10.0), 10.0, 0.0, math.pi)  # A1: the D's arc, over its chord
    s.add_line((60.0, 30.0), (60.0, 10.0))  # L4: the square's right side, drawn downwards
    s.add_line((60.0, 30.0), (40.0, 30.0))  # L5
    s.add_line((40.0, 30.0), (40.0, 10.0))  # L6
    for a, b in (
        ("L2.end", "A1.start"),
        ("A1.end", "L2.start"),
        ("L3.end", "L4.end"),
        ("L4.start", "L5.start"),
        ("L5.end", "L6.start"),
        ("L6.end", "L3.start"),
    ):
        s.add_constraint("coincident", [a, b])
    s.add_line((0.0, -20.0), (10.0, -20.0))  # L7: an open chain, L7 joined at both ends but going nowhere
    s.add_line((-10.0, -30.0), (0.0, -20.0))  # L8
    s.add_line((10.0, -20.0), (20.0, -30.0))  # L9
    s.add_line((20.0, -30.0), (30.0, -20.0))  # L10: the chain goes on one more curve before its free end
    s.add_constraint("coincident", ["L8.end", "L7.start"])
    s.add_constraint("coincident", ["L7.end", "L9.start"])
    s.add_constraint("coincident", ["L9.end", "L10.start"])
    loops = {k: v * size_of(s) ** 2 for k, v in signature(s).items() if k.startswith("loop:")}
    assert loops.keys() == {"loop:L2", "loop:L3"}, loops
    assert loops["loop:L2"] == pytest.approx(math.pi * 100.0 / 2.0) and loops["loop:L3"] == pytest.approx(400.0)


def test_a_measure_within_zero_has_no_side_and_the_size_spans_every_point():
    assert sides({"flat": 0.0, "nearly": 9e-7, "below": -2.0, "above": 3.0}) == {"flat": 0, "nearly": 0, "below": -1, "above": 1}
    s = Sketch()
    s.add_line((10.0, 20.0), (110.0, 20.0))
    s.add_circle((60.0, 0.0), 5.0)
    assert size_of(s) == pytest.approx(math.hypot(100.0, 25.0))  # the line's span in X; from the circle's foot to the line in Y


@pytest.mark.parametrize("quadrant", [0, 1, 2, 3])
def test_an_angle_in_each_quadrant_reads_the_value_its_geometry_holds(quadrant):
    s = Sketch()
    s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_line((0.0, 0.0), (10.0, 0.0))
    s.add_dimension("angle", ["L1", "L2"], 30.0, dimension_id="d1", quadrant=quadrant)
    raw = math.radians(solver_angle(30.0, quadrant))
    s.entities["L2"].end = (10.0 * math.cos(raw), 10.0 * math.sin(raw))
    assert changing(s) == {}, quadrant


def test_a_solve_not_asked_to_keep_the_sides_turns_the_triangle_over_as_before():
    """A structural edit's solve is not stepped (S159 (4)): asked without ``keep_sides``, the triangle's return is the
    plain solve's, mirrored as the audit found it."""
    s = triangle()
    report = solve_sketch(s)
    s.dimensions["d1"].value = 72.70
    report = solve_sketch(s, previous=report, keep_sides=True)
    start = sides(signature(s))
    s.dimensions["d1"].value = 14.88
    assert solve_sketch(s, previous=report).ok and turned(start, signature(s))


def test_the_refusal_keeps_the_last_reports_freedoms_and_flags():
    s = four_bar()
    report = solve_sketch(s)
    s.dimensions["d1"].value = 340.0
    refused = solve_sketch(s, previous=report, keep_sides=True)
    assert refused.flipped and refused.dof == report.dof == 0 and refused.constrained == report.constrained
