"""Item E14: a pattern's copies placed from their solved seed (``core.sketch.solve._placing``; decision 19: a pattern adds
no freedom). The seed is solved and diagnosed without its copies and each copy is placed from it after, taking its
colour, wherever nothing but the pattern names the copies. Held to the full form (every copy solved with its ties,
``PLACE_COPIES`` off) on every pattern case: the shapes of solver cases 167 to 177 and constrained seeds, picked
direction lines and centres, a driven dimension on a copy and a copy something else holds; then the 10 x 10 pattern of
a four-line rectangle timed against its tier and coloured truly (decision 38's cost, A22)."""

from __future__ import annotations

import math
import os
import time
from pathlib import Path

import pytest

from jjcad.core.sketch import Sketch
from jjcad.core.sketch import solve as solve_module
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.pattern import default_params, members, pattern_entities
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.cases._make_chunk5_mirror_cases import slot
from tests.unit.sketch.conftest import rectangle

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
MAX_PATTERN_S = 1.0 if RUNNER else 0.250  # the 10 x 10 circle's tiers (test_pattern.py): the rectangle's 2.3 s before E14
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_pattern.txt"


def rect(q1=3, q2=2, d1=20.0, d2=15.0, distance_type="spacing", line1=None, line2=None, sym1=False):
    p = default_params("rectangular")
    p["distance_type"] = distance_type
    p["direction1"].update(quantity=q1, distance=d1, line=line1, symmetric=sym1)
    p["direction2"].update(quantity=q2, distance=d2, line=line2)
    return p


def circ(q=6, spacing="full", angle=math.radians(90.0), center="origin"):
    p = default_params("circular")
    p.update(quantity=q, spacing=spacing, angle=angle, center=center)
    return p


def patterned(build, kind: str, params: dict, after=None) -> Sketch:
    s = Sketch()
    ids = build(s)
    pattern_entities(s, kind, ids, params)
    if after is not None:
        after(s)
    return s


def fixed(s: Sketch, *ids: str) -> None:
    for eid in ids:
        s.add_constraint("fix", [eid])


def constrained_rectangle(s: Sketch) -> list[str]:
    """A 2-Point Rectangle 10 x 6 on the origin, both sides dimensioned: fully constrained."""
    a, b, c, d = rectangle(s, 0.0, 0.0, 10.0, 6.0)
    s.add_constraint("coincident", [f"{a.id}.start", "origin"])
    s.add_dimension("distance", [f"{a.id}.start", f"{a.id}.end"], 10.0)
    s.add_dimension("distance", [f"{b.id}.start", f"{b.id}.end"], 6.0)
    return [a.id, b.id, c.id, d.id]


def with_free_line(s: Sketch) -> None:
    """A free line from the seed's far corner (L2.end): the piece keeps two freedoms beside a fully constrained seed."""
    line = s.add_line(s.point("L2.end"), (40.0, 30.0))
    s.add_constraint("coincident", ["L2.end", f"{line.id}.start"])


def horizontal_direction(s: Sketch) -> list[str]:
    """A fixed circle and a horizontal line free to slide (the pattern's Direction 1: its angle held, its place not)."""
    circle = s.add_circle((10.0, 5.0), 4.0)
    line = s.add_line((0.0, -10.0), (30.0, -10.0))
    s.add_constraint("horizontal", [line.id])
    fixed(s, circle.id)
    return [circle.id]


def join_instances(s: Sketch) -> None:
    """The corner where instance 1's right side meets instance 2's left side joined: a joint between copies of two
    instances, which holds the seed through both (``_placing``'s joints)."""
    _seeds, instances, _extras = members(next(c for c in s.constraints.values() if c.type == "pattern"))
    (_i, first), (_j, second) = instances[0], instances[1]
    s.add_constraint("coincident", [f"{first[1]}.start", f"{second[3]}.end"], badge=False)


def join_parted(s: Sketch) -> None:
    """Instance 1's copy of the seed's bottom-right corner joined to instance 2's copy of the same corner as the right
    side starts it: their seed points are one joint group, but the pattern parts them by a step, so the joint cannot
    hold (it is no joint within one instance that the seed's joints imply)."""
    _seeds, instances, _extras = members(next(c for c in s.constraints.values() if c.type == "pattern"))
    (_i, first), (_j, second) = instances[0], instances[1]
    s.add_constraint("coincident", [f"{first[0]}.end", f"{second[1]}.start"], badge=False)


def moved_to_origin(s: Sketch, role: str) -> None:
    """The seed's ``role`` point joined to the origin from where it was drawn: the solve moves the seed there."""
    seed = next(iter(s.entities))
    s.add_constraint("coincident", [f"{seed}.{role}", "origin"])


def moved_beside(s: Sketch, role: str) -> None:
    """The seed's ``role`` point joined to a fixed point 3.6 mm from where it was drawn: the solve moves the seed there
    (a circular pattern's seed joined to its centre, the origin, puts every copy's centre on one place, a start where
    the full form's ties are singular and its solve fails)."""
    seed = next(iter(s.entities))
    x, y = s.point(f"{seed}.{role}")
    point = s.add_point((x - 2.0, y + 3.0))
    s.add_constraint("fix", [point.id])
    s.add_constraint("coincident", [f"{seed}.{role}", point.id])


CASES = {
    # the shapes of solver cases 167 to 177 (``cases/_make_chunk5_pattern_cases.py``)
    "167 a free circle 3 x 2": lambda: patterned(lambda s: [s.add_circle((10.0, 5.0), 4.0).id], "rectangular", rect()),
    "168 a free circle, six about the origin": lambda: patterned(lambda s: [s.add_circle((30.0, 0.0), 5.0).id], "circular", circ()),
    "169 a joined rectangle 2 x 2": lambda: patterned(lambda s: [e.id for e in rectangle(s, 0.0, 0.0, 8.0, 6.0)], "rectangular", rect(2, 2)),
    "170 a slot, symmetric extent": lambda: patterned(slot, "rectangular", rect(3, 1, 40.0, 0.0, "extent", sym1=True)),
    "171 along a picked free line": lambda: patterned(
        lambda s: [s.add_circle((10.0, 5.0), 4.0).id, s.add_line((0.0, -10.0), (30.0, 5.0)).id][:1], "rectangular", rect(3, 2, line1="L1")
    ),
    "172 a spoke joined at the centre": lambda: patterned(
        lambda s: [s.add_line((0.0, 0.0), (20.0, 0.0)).id, s.add_constraint("coincident", ["L1.start", "origin"], badge=False).id][:1], "circular", circ(4)
    ),
    "173 three over a total angle": lambda: patterned(lambda s: [s.add_circle((30.0, 0.0), 5.0).id], "circular", circ(3, "angle")),
    "174 an arc, an elliptical arc and a text about a point": lambda: patterned(
        lambda s: [
            s.add_arc((30.0, 0.0), 5.0, 0.3, 2.0).id,
            s.add_ellipse_arc((30.0, 20.0), 6.0, 3.0, 0.2, 0.1, 2.0).id,
            s.add_text((40.0, 0.0), (50.0, 4.0), "JJ").id,
            s.add_point((2.0, 1.0)).id,
        ][:3],
        "circular",
        circ(3, center="P1"),
    ),
    "175 an ellipse, a B-spline and a point 2 x 2": lambda: patterned(
        lambda s: [
            s.add_ellipse((30.0, 20.0), 6.0, 3.0, 0.2).id,
            s.add_bspline([(20.0, 0.0), (23.0, 4.0), (28.0, 1.0)], [0.0, 1.0], [3, 3], 2).id,
            s.add_point((2.0, 1.0)).id,
        ],
        "rectangular",
        rect(2, 2),
    ),
    "176 a negative distance": lambda: patterned(lambda s: [s.add_circle((10.0, 5.0), 4.0).id], "rectangular", rect(3, 1, -20.0, 0.0)),
    "177 a spline, three about the origin": lambda: patterned(
        lambda s: [make_spline(s, [(50.0, 10.0), (55.0, 14.0), (60.0, 9.0), (66.0, 13.0)]).id], "circular", circ(3)
    ),
    # constrained seeds, directions and centres
    "a constrained rectangle 3 x 3": lambda: patterned(constrained_rectangle, "rectangular", rect(3, 3)),
    "a constrained rectangle 3 x 3 beside a free line": lambda: patterned(constrained_rectangle, "rectangular", rect(3, 3), with_free_line),
    "a rectangle with a free height": lambda: patterned(
        lambda s: [e.id for e in rectangle(s, 0.0, 0.0, 10.0, 6.0)],
        "rectangular",
        rect(2, 2),
        lambda s: (s.add_constraint("coincident", ["L1.start", "origin"]), s.add_dimension("distance", ["L1.start", "L1.end"], 10.0)),
    ),
    "a fixed circle about a free point": lambda: patterned(
        lambda s: [s.add_circle((30.0, 0.0), 5.0).id, s.add_point((2.0, 1.0)).id][:1], "circular", circ(4, center="P1"), lambda s: fixed(s, "C1")
    ),
    "a fixed circle about a fixed point": lambda: patterned(
        lambda s: [s.add_circle((30.0, 0.0), 5.0).id, s.add_point((2.0, 1.0)).id][:1], "circular", circ(4, center="P1"), lambda s: fixed(s, "C1", "P1")
    ),
    "a fixed arc about the origin": lambda: patterned(lambda s: [s.add_arc((30.0, 0.0), 5.0, 2.5, 4.0).id], "circular", circ(5), lambda s: fixed(s, "A1")),
    "a fixed circle along a horizontal free line": lambda: patterned(horizontal_direction, "rectangular", rect(3, 2, line1="L1")),
    "a fixed circle along a free line": lambda: patterned(
        lambda s: [s.add_circle((10.0, 5.0), 4.0).id, s.add_line((0.0, -10.0), (30.0, 5.0)).id][:1],
        "rectangular",
        rect(3, 2, line1="L1"),
        lambda s: fixed(s, "C1"),
    ),
    "a fixed circle along two free lines": lambda: patterned(
        lambda s: [s.add_circle((10.0, 5.0), 4.0).id, s.add_line((0.0, -10.0), (30.0, 5.0)).id, s.add_line((0.0, -10.0), (-5.0, 20.0)).id][:1],
        "rectangular",
        rect(3, 2, line1="L1", line2="L2"),
        lambda s: (fixed(s, "C1"), s.add_constraint("horizontal", ["L1"])),
    ),
    "a driven dimension on a copy": lambda: patterned(
        constrained_rectangle, "rectangular", rect(2, 2), lambda s: s.add_dimension("distance", ["L5.start", "L5.end"], 10.0, driven=True)
    ),
    "a copy held by a constraint": lambda: patterned(
        lambda s: [s.add_circle((10.0, 5.0), 4.0).id], "rectangular", rect(3, 1), lambda s: s.add_constraint("fix", ["C3"])
    ),
    # session PP38's review, majors 5 to 7: a direction line fixed; a joint between copies of two instances; seeds of
    # every patternable kind the solve moves, so each copy is placed where its kind's fields say (``_GEOMETRY``)
    "a fixed circle along a fixed line": lambda: patterned(
        lambda s: [s.add_circle((10.0, 5.0), 4.0).id, s.add_line((0.0, -10.0), (30.0, 5.0)).id][:1],
        "rectangular",
        rect(3, 2, line1="L1"),
        lambda s: fixed(s, "C1", "L1"),
    ),
    "a joint between copies of two instances": lambda: patterned(
        lambda s: [e.id for e in rectangle(s, 0.0, 0.0, 8.0, 6.0)], "rectangular", rect(4, 1, 8.0, 0.0), join_instances
    ),
    "a point the solve moves to the origin": lambda: patterned(
        lambda s: [s.add_point((2.0, 1.0)).id], "rectangular", rect(3, 1), lambda s: s.add_constraint("coincident", ["P1", "origin"])
    ),
    "an ellipse whose centre the solve moves": lambda: patterned(
        lambda s: [s.add_ellipse((30.0, 20.0), 6.0, 3.0, 0.2).id], "rectangular", rect(2, 2), lambda s: s.add_constraint("coincident", ["E1.center", "origin"])
    ),
    "an elliptical arc whose centre the solve moves": lambda: patterned(
        lambda s: [s.add_ellipse_arc((30.0, 20.0), 6.0, 3.0, 0.2, 0.1, 2.0).id], "circular", circ(3), lambda s: moved_beside(s, "center")
    ),
    "a spline whose first fit point the solve moves": lambda: patterned(
        lambda s: [make_spline(s, [(50.0, 10.0), (55.0, 14.0), (60.0, 9.0)]).id], "rectangular", rect(2, 1), lambda s: moved_to_origin(s, "p0")
    ),
    "a B-spline whose start the solve moves": lambda: patterned(
        lambda s: [s.add_bspline([(20.0, 0.0), (23.0, 4.0), (28.0, 1.0)], [0.0, 1.0], [3, 3], 2).id], "rectangular", rect(2, 1),
        lambda s: moved_to_origin(s, "start"),
    ),
    "a text whose corner the solve moves": lambda: patterned(
        lambda s: [s.add_text((40.0, 0.0), (50.0, 4.0), "JJ").id], "circular", circ(3), lambda s: moved_beside(s, "corner")
    ),
    "an arc whose centre the solve moves": lambda: patterned(
        lambda s: [s.add_arc((30.0, 0.0), 5.0, 0.3, 2.0).id], "circular", circ(3), lambda s: moved_beside(s, "center")
    ),
    # a seed that collapses or closes: its placed copies named with it, where the full form names them (``gone``, ``shut``)
    "a line whose two ends are joined (it collapses)": lambda: patterned(
        lambda s: [s.add_line((0.0, 0.0), (10.0, 0.0)).id], "rectangular", rect(3, 1), lambda s: s.add_constraint("coincident", ["L1.start", "L1.end"])
    ),
    "an arc whose two ends are joined (it closes)": lambda: patterned(
        lambda s: [s.add_arc((30.0, 0.0), 5.0, 0.3, 0.3 + 2 * math.pi - 0.4).id], "circular", circ(3),
        lambda s: s.add_constraint("coincident", ["A1.start", "A1.end"]),
    ),
    "a joint across two instances that the pattern parts": lambda: patterned(
        lambda s: [e.id for e in rectangle(s, 0.0, 0.0, 8.0, 6.0)], "rectangular", rect(4, 1, 8.0, 0.0), join_parted
    ),
    "a copy joined to its seed": lambda: patterned(
        lambda s: [s.add_line((0.0, 0.0), (10.0, 0.0)).id],
        "rectangular",
        rect(3, 1, 10.0, 0.0),
        lambda s: s.add_constraint("coincident", ["L1.end", "L2.start"]),
    ),
}

# every copy tied (each copy's point joined to the seed's at the centre, decision 29); in "a copy held by a constraint"
# and "a copy joined to its seed" the named copy's instance keeps its ties and the other instances are placed
HELD = {"172 a spoke joined at the centre"}
# drawn away from a solution with free geometry: the full form's least-squares step spreads through the copies' ties and
# the placed one moves the free line alone, so the line lands at another solution of the same equations (S203 (2))
MOVES = {
    "a fixed circle along two free lines",
    # a free seed the solve moves (its radius, its other fit points, a text's free corner): the full form's step spreads
    # through the copies' ties and lands at another solution of the same equations; the report is the same and the
    # placed copies stand where the ties hold them (the check below), which is what ``_GEOMETRY`` is held to
    "a spline whose first fit point the solve moves",
    "an elliptical arc whose centre the solve moves",
    "a text whose corner the solve moves",
    "an arc whose centre the solve moves",
}


def report_of(report) -> tuple:
    return (
        report.status,
        report.dof,
        report.conflicting,
        sorted(report.redundant),
        sorted(report.partially_redundant),
        report.degenerate,
        report.closed,
        report.constrained,
    )


def geometry(sketch: Sketch) -> dict:
    out = {}
    for eid, entity in sketch.entities.items():
        for name, value in vars(entity).items():
            if name in ("id", "type", "linetype", "string"):
                continue
            out[f"{eid}.{name}"] = value
    return out


def assert_close(a, b, where: str) -> None:
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        assert b == pytest.approx(a, abs=1e-7), where
    elif isinstance(a, (list, tuple)):
        assert len(a) == len(b), where
        for i, (x, y) in enumerate(zip(a, b)):
            assert_close(x, y, f"{where}[{i}]")
    elif isinstance(a, dict):
        assert a.keys() == b.keys(), where
        for k in a:
            assert_close(a[k], b[k], f"{where}.{k}")
    else:
        assert a == b, where


@pytest.mark.timing
@pytest.mark.parametrize("name", list(CASES))
def test_a_placed_pattern_reads_and_solves_as_its_full_form(name, monkeypatch):
    """The same report (status, dof, conflicts, redundancies, collapses, every entity's colour) as every copy solved
    with its ties, once from the drawn places and once again from the solved ones; the placed geometry is where the
    ties hold it (the full form solved from it moves nothing), and, from a drawn state that is a solution, the same.
    The full form's probe has all the time it needs, so its colours are the true ones: within its 50 ms a slow machine's
    probe of the ties gave up and coloured copies free (run 1099, the case beside a free line; 38 ms of 50 on this PC)."""
    params = CASES[name]().to_params()
    placed = Sketch.from_params(params)
    assert bool(solve_module._placing(placed).copies) is (name not in HELD), name
    first = solve_sketch(placed)
    again = solve_sketch(placed)
    monkeypatch.setattr(solve_module, "PLACE_COPIES", False)
    monkeypatch.setattr(solve_module, "DEFAULT_PROBE_BUDGET_S", 60.0)
    full = Sketch.from_params(params)
    full_first = solve_sketch(full)
    full_again = solve_sketch(full)
    assert full_first.probe_complete and full_again.probe_complete, name
    assert report_of(first) == report_of(full_first), name
    assert report_of(again) == report_of(full_again), name
    check = Sketch.from_params(placed.to_params())
    assert report_of(solve_sketch(check)) == report_of(full_again), name
    assert_close(geometry(placed), geometry(check), f"{name}: the full form moved the placed geometry")
    if name not in MOVES:
        assert_close(geometry(full), geometry(placed), name)


@pytest.mark.parametrize("place", [True, False], ids=["placed", "the full form"])
def test_a_joint_across_two_instances_that_cannot_hold_is_named_in_either_form(place, monkeypatch):
    """Session PP38's review round 1, major 6, as round 2 left it open (``_placing``'s instance check survived): the
    backend cleared a joint between any two copy points whose seed points are joined, as if implied, though only a joint
    within one instance is (its own words, ``_clear_pattern_joints``), so a joint across two instances the pattern holds
    a step apart was dropped unsaid and the sketch read "ok", placed and in its full form alike. It is a conflict there,
    named with the pattern, and the seed and its copies stay as drawn."""
    monkeypatch.setattr(solve_module, "PLACE_COPIES", place)
    s = CASES["a joint across two instances that the pattern parts"]()
    joint = list(s.constraints)[-1]  # ``join_parted``'s, the last made
    assert s.constraints[joint].type == "coincident", s.constraints[joint]
    drawn = geometry(s)
    report = solve_sketch(s)
    assert report.status == "failed" and joint in report.conflicting, (report.status, report.conflicting, joint)
    assert_close(geometry(s), drawn, "a failed solve moved the sketch")


def test_an_uncounted_patterns_copies_are_never_coloured_fixed(monkeypatch):
    """Session PP38's review, major 5: a pattern of a constrained seed in a piece too large to count at each change (the
    bound set low) has no colours read, so no copy may take a fixed colour from a seed that has none."""
    monkeypatch.setattr(solve_module, "COUNT_LIMIT", 1)
    s = patterned(constrained_rectangle, "rectangular", rect(3, 3))
    report = solve_sketch(s)
    assert report.ok and report.uncounted and not any(report.constrained.values()), report.constrained


HELD_SOLVES = {
    "a rotation of the seed and its copies": (["C1", "C2", "C3"], ("rotate", 0.0, 0.0, math.radians(30.0))),
    "a free move with a turn of the seed and its copies": (["C1", "C2", "C3"], ("free", 5.0, -3.0, math.radians(20.0))),
    "a rotation of one copy alone": (["C2"], ("rotate", 0.0, 0.0, math.radians(45.0))),
    "a translation of the seed and its copies": (["C1", "C2", "C3"], ("translate", 7.0, 4.0, 0.0)),
}


@pytest.mark.parametrize("name", list(HELD_SOLVES))
def test_a_held_solve_that_holds_a_patterns_copies_is_its_full_form(name, monkeypatch):
    """Session PP38's review, blocker 3: Rotate (or a Free Move with a turn) holds the selection and solves the rest, and
    a placed copy is not loaded, so holding it held nothing: the solve read "ok" and ``write_back`` put the copies where
    the pattern's map takes the rotated seed, where the full form found the pattern's ties unmet and refused. A copy a
    held solve holds keeps its instance tied, as a copy something names does: the outcome, refused in the same words
    or moved to the same geometry, is the full form's (``PLACE_COPIES`` off)."""
    from jjcad.core.sketch.model import SketchError
    from jjcad.core.sketch.move import MoveSpec, move_entities

    ids, (kind, dx, dy, angle) = HELD_SOLVES[name]
    params = patterned(lambda s: [s.add_circle((10.0, 5.0), 4.0).id], "rectangular", rect(3, 1)).to_params()

    def outcome():
        s = Sketch.from_params(params)
        try:
            move_entities(s, ids, MoveSpec(kind, dx=dx, dy=dy, angle=angle))
        except SketchError as exc:
            return "refused", str(exc), {}
        return "moved", "", geometry(s)

    placed = outcome()
    monkeypatch.setattr(solve_module, "PLACE_COPIES", False)
    full = outcome()
    assert placed[:2] == full[:2], (name, placed[:2], full[:2])
    assert_close(full[2], placed[2], name)


@pytest.mark.timing
def test_a_10_x_10_pattern_with_one_copy_held_ties_that_instance_alone_and_solves_within_its_tier():
    """A Fix on one copy of the 10 x 10 pattern of a free rectangle holds the seed through that copy's ties: its
    instance keeps them and the other 98 are placed, so the solve stays near the seed's cost; with every copy tied as
    soon as one was named, it took the full form's 2.3 s. The faster of two timings (decision 168), printed."""
    s = patterned(lambda s: [e.id for e in rectangle(s, 0.0, 0.0, 10.0, 6.0)], "rectangular", rect(10, 10, 15.0, 10.0))
    held = members(next(c for c in s.constraints.values() if c.type == "pattern"))[1][55][1][0]
    s.add_constraint("fix", [held])
    params = s.to_params()
    placing = solve_module._placing(Sketch.from_params(params))
    assert len(placing.copies) == 98 * 4 and len(placing.kept) == 1, (len(placing.copies), len(placing.kept))
    times, reports = [], []
    for _ in range(2):
        trial = Sketch.from_params(params)
        t0 = time.perf_counter()
        reports.append(solve_sketch(trial))
        times.append(time.perf_counter() - t0)
    best = min(times)
    line = (f"10 x 10 pattern of a free rectangle with one copy fixed: {best * 1000:.2f} ms, the faster of 2 "
            f"(the slower {max(times) * 1000:.2f} ms; limit {MAX_PATTERN_S * 1000:.0f} ms)")
    record_line(line)
    # the fixed copy is a bottom side: the rectangle's place and width are held through its ties, its height is free
    report = reports[0]
    assert report.status == "ok" and report.dof == 1, (report.status, report.dof)
    assert report.constrained[held] and report.constrained["L1"] and not report.constrained["L2"]
    assert best <= MAX_PATTERN_S, line


def record_line(line: str) -> None:
    print(line)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def ten_by_ten() -> Sketch:
    return patterned(constrained_rectangle, "rectangular", rect(10, 10, 15.0, 10.0), with_free_line)


@pytest.mark.timing
def test_a_10_x_10_pattern_of_a_rectangle_beside_a_free_line_solves_within_its_tier_and_no_copy_reads_free():
    """The pattern of decision 38 (A22): 396 copied lines of a fully constrained seed, a free line from its corner so
    the probe has work. Its ties took 2.3 s to solve and diagnose and the probe gave up, every copy coloured free;
    placed, the seed's few equations are all the solve sees. The faster of two timings (decision 168), printed."""
    params = ten_by_ten().to_params()
    times, reports = [], []
    for _ in range(2):
        s = Sketch.from_params(params)
        t0 = time.perf_counter()
        reports.append(solve_sketch(s))
        times.append(time.perf_counter() - t0)
    report = reports[0]
    best = min(times)
    copies = [e for _i, ids in members(next(c for c in s.constraints.values() if c.type == "pattern"))[1] for e in ids]
    free = [e for e in copies if not report.constrained[e]]
    line = (
        f"10 x 10 pattern of a four-line rectangle beside a free line, solve plus diagnose plus probe: {best * 1000:.2f} ms, "
        f"the faster of 2 (the slower {max(times) * 1000:.2f} ms; limit {MAX_PATTERN_S * 1000:.0f} ms); {len(free)} of {len(copies)} copies free"
    )
    print(line)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    assert report.status == "ok" and report.dof == 2 and report.probe_complete, (report.status, report.dof, report.probe_complete)
    assert len(copies) == 396 and free == [], line
    assert report.constrained["L1"] and not report.constrained[f"L{len(s.entities)}"], "the seed reads constrained and the free line free"
    assert best <= MAX_PATTERN_S, line
