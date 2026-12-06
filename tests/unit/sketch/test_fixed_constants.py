"""Fixed geometry held as solver constants (Phase 2 chunk 4, session 3d
step 0(b); the session 3c known issue: exploded text was slow to solve).

A fixed entity that nothing else refers to (no other constraint, no
dimension, no drag) goes to PlaneGCS as constants instead of free
parameters plus Fix equations, so it is not solved (FreeCAD holds blocked
geometry the same way). Taking out such a block, fully determined and
consistent, changes no degree of freedom, redundancy or conflict, so every
report is the one the Fix equations gave; a fixed entity that something
refers to keeps its equations, so a conflict against it still names its
Fix. Measured before the limit (spike ``tools/spikes/sketch_fixed_constants.py``,
STATUS.md): "JJ CAD 42" exploded solved with the diagnosis in 351 ms.
"""

from __future__ import annotations

import math
import os
import statistics
import time
from pathlib import Path

import pytest

from jjcad.core.sketch.curve_types import explode_text
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.solve import build_backend, solve_sketch
from jjcad.solver.planegcs_backend import PlaneGCSBackend

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
MAX_SOLVE_S = 0.250 if RUNNER else 0.050  # the ROADMAP's 50 ms on this PC; the shared runner's tier as the solver cases'
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"


def exploded() -> Sketch:
    sketch = Sketch()
    text = sketch.add_text((0.0, 0.0), (90.0, 15.0), "JJ CAD 42", {"height": 10.0, "font": "Arial"})
    explode_text(sketch, text.id)
    return sketch


def first_line(sketch: Sketch):
    return next(e for e in sketch.entities.values() if e.type == "line")


def outcome(sketch: Sketch) -> dict:
    """What a solve reports; the constrained flags from a probe given all
    the time it needs: this compares answers, the speed has its own test
    below. Held as constants, the exploded text and a free line probe in
    1.6 ms; with every Fix as equations the probe takes 1.9 s on this PC
    and 9 to 11 s on the shared runner, where a 10 s budget left it
    unfinished (run 183); the app's 50 ms budget leaves 60 fixed pieces
    reading undetermined there."""
    report = solve_sketch(sketch, write=False)
    flags = build_backend(sketch).solve(probe_budget_s=math.inf)
    assert flags.probe_complete
    return {"status": report.status, "dof": report.dof, "conflicting": report.conflicting, "redundant": report.redundant,
            "partially_redundant": report.partially_redundant, "message": report.message, "constrained": flags.constrained}


def without_constants(monkeypatch, sketch: Sketch) -> dict:
    """The outcome with every Fix sent as equations, as before the change."""
    with monkeypatch.context() as m:
        m.setattr(PlaneGCSBackend, "_constant_entities", lambda self: [])
        return outcome(sketch)


def sketches() -> dict[str, Sketch]:
    out: dict[str, Sketch] = {"exploded": exploded()}
    s = exploded()
    free = s.add_line((-20.0, -20.0), (-5.0, -8.0))
    s.add_constraint("coincident", [f"{free.id}.end", f"{first_line(s).id}.start"])
    out["a free line on a letter's end"] = s
    s = exploded()
    piece = first_line(s)
    s.add_dimension("distance", [f"{piece.id}.start", f"{piece.id}.end"], 5.0, dimension_id="d1")
    out["a conflicting distance on a piece"] = s
    s = exploded()
    piece = first_line(s)
    length = ((piece.end[0] - piece.start[0]) ** 2 + (piece.end[1] - piece.start[1]) ** 2) ** 0.5
    s.add_dimension("distance", [f"{piece.id}.start", f"{piece.id}.end"], length, dimension_id="d1")
    out["a redundant distance on a piece"] = s
    s = Sketch()
    line = s.add_line((0.0, 0.0), (40.0, 3.0))
    s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 40.0, dimension_id="d1")
    s.add_constraint("fix", [line.id])
    out["a Fix after a dimension"] = s
    s = Sketch()
    a, b = s.add_line((0.0, 0.0), (40.0, 0.0)), s.add_line((0.0, 10.0), (40.0, 12.0))
    s.add_constraint("fix", [a.id])
    s.add_constraint("fix", [b.id])
    s.add_constraint("parallel", [a.id, b.id])
    out["two fixed lines made parallel"] = s
    s = Sketch()
    arc = s.add_arc((0.0, 0.0), 10.0, 0.0, 1.5)
    circle = s.add_circle((40.0, 0.0), 5.0)
    point = s.add_point((5.0, 30.0))
    free = s.add_line((20.0, 20.0), (30.0, 25.0))
    for entity in (arc, circle, point):
        s.add_constraint("fix", [entity.id])
    s.add_constraint("coincident", [f"{free.id}.start", f"{arc.id}.end"])
    out["a fixed arc, circle and point beside a free line"] = s
    return out


@pytest.mark.parametrize("name", list(sketches()))
def test_holding_fixed_geometry_as_constants_changes_no_dof_redundancy_or_conflict(monkeypatch, name):
    sketch = sketches()[name]
    assert outcome(sketch) == without_constants(monkeypatch, sketches()[name])


@pytest.mark.timing
def test_an_exploded_texts_pieces_are_held_as_constants_and_its_dof_is_unchanged(monkeypatch):
    sketch = exploded()
    backend = build_backend(sketch)
    result = backend.solve()
    assert len(backend.constant_entities) == len(sketch.entities) == 121  # every piece: fixed, and nothing else refers to it
    assert result.status == "ok" and result.dof == 0 and not result.redundant and all(result.constrained.values())
    assert without_constants(monkeypatch, sketch)["dof"] == 0


@pytest.mark.timing
def test_a_free_line_made_coincident_with_an_exploded_letters_end_solves_onto_it():
    sketch = exploded()
    letter = first_line(sketch)
    free = sketch.add_line((-20.0, -20.0), (-5.0, -8.0))
    before = solve_sketch(sketch)
    assert before.status == "ok" and before.dof == 4  # the free line's four
    sketch.add_constraint("coincident", [f"{free.id}.end", f"{letter.id}.start"])
    runs = []
    for _ in range(2):  # the probe's budget is wall-clock: the faster solve's report is judged (decision 168)
        t0 = time.perf_counter()
        report = solve_sketch(sketch)
        runs.append((time.perf_counter() - t0, report))
    after = min(runs, key=lambda run: run[0])[1]
    assert after.status == "ok" and after.dof == 2 and not after.redundant  # the end's two taken
    assert after.probe_complete and all(after.constrained[e] for e in sketch.entities if e != free.id) and not after.constrained[free.id]
    assert free.end == pytest.approx(letter.start, abs=1e-9)
    assert letter.start == pytest.approx(exploded().entities[letter.id].start, abs=1e-12)  # the letter did not move


def test_a_constraint_that_conflicts_with_a_fixed_piece_is_refused_and_named():
    sketch = exploded()
    piece = first_line(sketch)
    fix = next(c.id for c in sketch.constraints.values() if c.type == "fix" and c.refs == [piece.id])
    tilted = abs(piece.end[0] - piece.start[0]) > 1e-6 and abs(piece.end[1] - piece.start[1]) > 1e-6
    kind = "horizontal" if abs(piece.end[1] - piece.start[1]) > 1e-6 else "vertical"
    constraint = sketch.add_constraint(kind, [piece.id])
    report = solve_sketch(sketch)
    assert report.status == "failed" and set(report.conflicting) == {fix, constraint.id}, (tilted, report)
    assert "Over-constrained" in report.label("Sketch1") and "Fix" in report.conflict_words and "K" not in report.message.split()[0]


def test_a_joint_between_fixed_pieces_whose_ends_do_not_meet_is_solved_and_named():
    """Session 4d Fix C: a joint between two fixed entities is taken as
    satisfied by construction only where its points already meet; one that
    does not is solved, so the conflict names it with the Fixes."""
    sketch = Sketch()
    a, b = sketch.add_line((0.0, 0.0), (10.0, 0.0)), sketch.add_line((11.0, 0.0), (20.0, 5.0))
    fixes = {sketch.add_constraint("fix", [a.id]).id, sketch.add_constraint("fix", [b.id]).id}
    joint = sketch.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"], badge=False)
    report = solve_sketch(sketch)
    assert report.status == "failed" and joint.id in report.conflicting and set(report.conflicting) <= fixes | {joint.id}, report


@pytest.mark.timing
def test_an_exploded_text_solves_with_its_diagnosis_inside_the_limit():
    sketch = exploded()
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        report = solve_sketch(sketch)
        times.append(time.perf_counter() - t0)
    best, median = min(times), statistics.median(times)
    line = (f"exploded 'JJ CAD 42' (121 fixed pieces): solve_sketch {median * 1000:.2f} ms median, {best * 1000:.2f} ms best of 5, {max(times) * 1000:.2f} ms the slowest "
            f"({'runner' if RUNNER else 'PC'} tier, limit {MAX_SOLVE_S * 1000:.0f} ms; 351 ms before the pieces were held as constants)")
    print(line)
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    assert report.status == "ok" and report.dof == 0
    assert best <= MAX_SOLVE_S, line
