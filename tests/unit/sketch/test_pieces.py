"""Each independent connected piece of a sketch solved and diagnosed on its own (Phase 2 chunk 6 item X1,
decision 104).

A large DXF is many pieces (an outline, its holes, text), and the diagnosis grows about cubically with the
equations, so ``solve_sketch`` gives each piece (entities joined by a constraint or a dimension) its own backend:
the dof is the pieces' sum and their conflicts and redundancies are the sketch's, while each diagnosis runs on a
piece's few equations. A piece nothing anchors (no Fix, constant, pin, origin or axis) is free everywhere, so its
constrained probe is skipped. Measured before the limits (spike ``tools/spikes/sketch_import_pieces.py``; the
figures and the limits in S115, ``docs/status/phase-2-chunk-6-decisions.md``).
"""

from __future__ import annotations

import math
import os
import time
from pathlib import Path

import pytest

from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.offset import offset_entities
from jjcad.core.sketch.solve import build_backend, pieces, solve_sketch

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"


def faster_of_two(sketch: Sketch, times: list[float] | None = None, write: bool = False):
    """``solve_sketch`` run twice and the faster run's report: its probe's 50 ms budget is wall-clock, so a report is
    judged on the faster of two runs, never one (decision 168); each run's seconds go to ``times`` when given."""
    runs = []
    for _ in range(2):
        t0 = time.perf_counter()
        report = solve_sketch(sketch, write=write)
        runs.append((time.perf_counter() - t0, report))
    if times is not None:
        times.extend(t for t, _report in runs)
    return min(runs, key=lambda run: run[0])[1]


def slots(sketch: Sketch, count: int, fixed: bool = True) -> list[list[str]]:
    """``count`` straight slots of four segments (two caps, two sides) joined end to end by badge-less
    coincidents, as an imported DXF's holes arrive (X3: fixed, the joints at ends that meet)."""
    out = []
    per_row = max(1, int(math.sqrt(count)))
    length, w = 6.0, 1.5
    for k in range(count):
        cx, cy = (k % per_row) * 12.0, (k // per_row) * 6.0
        ids = [
            sketch.add_arc((cx - length / 2, cy), w, math.pi / 2, 3 * math.pi / 2).id,
            sketch.add_line((cx - length / 2, cy - w), (cx + length / 2, cy - w)).id,
            sketch.add_arc((cx + length / 2, cy), w, -math.pi / 2, math.pi / 2).id,
            sketch.add_line((cx + length / 2, cy + w), (cx - length / 2, cy + w)).id,
        ]
        for i in range(4):
            sketch.add_constraint("coincident", [f"{ids[i]}.end", f"{ids[(i + 1) % 4]}.start"], badge=False)
        if fixed:
            for eid in ids:
                sketch.add_constraint("fix", [eid])
        out.append(ids)
    return out


def outline(sketch: Sketch, count: int, fixed: bool = True) -> list[str]:
    """One closed chain of ``count`` segments round a circle, lines and outward semicircles in turn, chords of
    about 2 mm: one piece, as an imported outline arrives."""
    radius = max(20.0, count * 2.0 / (2 * math.pi))
    vertices = [(radius * math.cos(2 * math.pi * i / count), radius * math.sin(2 * math.pi * i / count)) for i in range(count)]
    ids = []
    for i in range(count):
        a, b = vertices[i], vertices[(i + 1) % count]
        if i % 2 == 0:
            ids.append(sketch.add_line(a, b).id)
        else:
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            start = math.atan2(a[1] - c[1], a[0] - c[0])
            ids.append(sketch.add_arc(c, math.dist(a, b) / 2, start, start + math.pi).id)
    for i in range(count):
        sketch.add_constraint("coincident", [f"{ids[i]}.end", f"{ids[(i + 1) % count]}.start"], badge=False)
    if fixed:
        for eid in ids:
            sketch.add_constraint("fix", [eid])
    return ids


def imported(segments: int, case: str) -> tuple[Sketch, int]:
    """An imported sketch of ``segments`` and how many of its entities a solve reports fully determined."""
    sketch = Sketch()
    if case == "one fixed outline":
        outline(sketch, segments)
        return sketch, segments
    held = slots(sketch, segments // 4, fixed=case != "free slots")
    if case == "one slot unfixed":
        for cid in [c.id for c in sketch.constraints.values() if c.type == "fix" and c.refs[0] in held[0]]:
            sketch.remove_constraint(cid)
        return sketch, segments - 4
    return sketch, 0 if case == "free slots" else segments


# The limits from the spike's figures (S115; solve_sketch on this PC, 2026-10-31): the PC tier about three times the
# figure, the shared runner's six times the PC's. Before X1 the same sketches took 52.7 s (2,000 free slots), 2.6 s
# (2,000 with one slot unfixed) and 16.6 s (8,000 fixed), each still over its runner limit (2.8 s, 2.2 s, 8.8 s). Run 681:
# four times the PC's was too tight for a slow runner: 400 segments, fixed slots, took 257.1 ms best of two (332.3 ms the
# slower; 12.1 times this PC's 21.2 ms) against 234 ms, a hundred small pieces each paying its own load and diagnosis.
RUNNER_TIER = 6
SPIKE_MS = {
    (400, "fixed slots"): 19.5,
    (400, "free slots"): 31.0,
    (400, "one slot unfixed"): 19.2,
    (400, "one fixed outline"): 19.0,
    (2000, "fixed slots"): 121.7,
    (2000, "free slots"): 153.4,
    (2000, "one slot unfixed"): 123.7,
    (2000, "one fixed outline"): 170.4,
    (8000, "fixed slots"): 487.3,
    (8000, "free slots"): 595.0,
    (8000, "one slot unfixed"): 490.0,
    (8000, "one fixed outline"): 1583.5,
}


def whole(sketch: Sketch) -> dict:
    """The sketch on one backend, as before X1, the probe given all the time it needs."""
    r = build_backend(sketch).solve(probe_budget_s=math.inf)
    return {
        "status": r.status,
        "dof": r.dof,
        "conflicting": sorted(r.conflicting),
        "redundant": sorted(r.redundant),
        "constrained": {e: r.constrained.get(e, False) for e in sketch.entities},
    }


def split(sketch: Sketch) -> dict:
    r = solve_sketch(sketch, write=False)
    return {"status": r.status, "dof": r.dof, "conflicting": sorted(r.conflicting), "redundant": sorted(r.redundant), "constrained": dict(r.constrained)}


def test_pieces_are_the_entities_a_constraint_or_dimension_joins_and_the_origin_joins_none():
    sketch = Sketch()
    a = sketch.add_line((0.0, 0.0), (10.0, 0.0))
    b = sketch.add_line((10.0, 0.0), (10.0, 5.0))
    circle = sketch.add_circle((30.0, 0.0), 2.0)
    c = sketch.add_line((0.0, 20.0), (10.0, 20.0))
    d = sketch.add_line((0.0, 30.0), (10.0, 30.0))
    lone = sketch.add_point((50.0, 50.0))
    sketch.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"])
    sketch.add_constraint("coincident", [f"{a.id}.start", "origin"])  # the origin joins nothing
    sketch.add_constraint("coincident", [f"{c.id}.start", "origin"])
    sketch.add_constraint("horizontal", [c.id])
    sketch.add_dimension("distance", [f"{d.id}.start", f"{circle.id}.center"], 31.0)  # a dimension joins
    sketch.add_dimension("angle", ["axis:x", c.id], 0.0)  # and an axis joins nothing
    assert pieces(sketch) == [[a.id, b.id], [circle.id, d.id], [c.id], [lone.id]]


@pytest.mark.timing
@pytest.mark.parametrize("name", ["free", "one_unfixed", "conflict", "redundant"])
def test_the_pieces_report_what_the_whole_sketch_reports(name):
    sketch = Sketch()
    held = slots(sketch, 6, fixed=name != "free")
    if name == "one_unfixed":
        for cid in [c.id for c in sketch.constraints.values() if c.type == "fix" and c.refs[0] in held[2]]:
            sketch.remove_constraint(cid)
    elif name == "conflict":
        side = held[3][1]
        sketch.add_dimension("distance", [f"{side}.start", f"{side}.end"], 9.0)  # 6 mm long and fixed
    elif name == "redundant":
        side = held[1][1]
        sketch.add_constraint("horizontal", [side])  # already horizontal, its piece fixed
    free = sketch.add_line((100.0, 100.0), (120.0, 104.0))
    sketch.add_dimension("distance", [f"{free.id}.start", f"{free.id}.end"], 20.0)
    assert len(pieces(sketch)) == 7
    got, expected = split(sketch), whole(sketch)
    if name == "conflict":
        # a failed solve's dof is the pieces' sum, where PlaneGCS counts an over-determined piece below zero (-1
        # here) while one system nets it against the free line's 3 (S115); the conflict and its words are the same
        assert got["status"] == expected["status"] == "failed" and got["conflicting"] == expected["conflicting"]
        assert (got["dof"], expected["dof"]) == (2, 3)
    else:
        assert got == expected


def test_every_piece_is_written_back_and_an_offset_link_is_one_piece_with_its_copy_and_its_distance():
    sketch = Sketch()
    a = sketch.add_line((0.0, 0.0), (10.0, 0.0))
    sketch.add_dimension("distance", [f"{a.id}.start", f"{a.id}.end"], 12.0)
    b = sketch.add_line((0.0, 50.0), (10.0, 50.0))
    sketch.add_dimension("distance", [f"{b.id}.start", f"{b.id}.end"], 15.0)
    source = sketch.add_line((0.0, 80.0), (20.0, 80.0))
    made = offset_entities(sketch, source.id, 4.0, 1)
    assert pieces(sketch) == [[a.id], [b.id], [source.id, *made.copies]]
    sketch.dimensions[made.dimension_id].value = 6.0
    report = solve_sketch(sketch)
    assert report.status == "ok"
    assert math.dist(sketch.entities[a.id].start, sketch.entities[a.id].end) == pytest.approx(12.0, abs=1e-9)
    assert math.dist(sketch.entities[b.id].start, sketch.entities[b.id].end) == pytest.approx(15.0, abs=1e-9)
    copy = sketch.entities[made.copies[0]]
    assert abs(copy.start[1] - sketch.entities[source.id].start[1]) == pytest.approx(6.0, abs=1e-9)
    assert sketch.constraints[made.constraint_id].params["distance"] == pytest.approx(6.0, abs=1e-9)


def test_an_offset_links_distance_the_solver_sets_is_read_from_its_own_pieces_backend():
    """X1's review, finding 2: with no offset dimension the link's shared distance is the solver's, and
    ``after_solve`` reads it from the backend that holds the link, here the second piece's."""
    sketch = Sketch()
    first = sketch.add_line((0.0, 0.0), (10.0, 0.0))
    sketch.add_dimension("distance", [f"{first.id}.start", f"{first.id}.end"], 12.0)
    source = sketch.add_line((0.0, 80.0), (20.0, 80.0))
    sketch.add_constraint("fix", [source.id])
    made = offset_entities(sketch, source.id, 4.0, 1, dimension=False)
    copy = made.copies[0]
    sketch.add_dimension("distance", [f"{source.id}.start", f"{copy}.start"], 6.0)  # moves the copy: the solver sets the distance
    assert pieces(sketch) == [[first.id], [source.id, copy]]
    report = solve_sketch(sketch)
    assert report.status == "ok"
    assert abs(sketch.entities[copy].start[1] - 80.0) == pytest.approx(6.0, abs=1e-9)
    assert sketch.constraints[made.constraint_id].params["distance"] == pytest.approx(6.0, abs=1e-9)


@pytest.mark.timing
def test_a_piece_after_a_large_import_gets_the_whole_probe_budget():
    """X1's review, finding 1: the 50 ms the probe has is the probe's own time, never the earlier pieces' solves:
    a line drawn from the origin after 500 fixed slots is probed and coloured determined."""
    sketch = Sketch()
    slots(sketch, 500)
    line = sketch.add_line((0.0, -50.0), (30.0, -50.0))
    sketch.add_constraint("coincident", [f"{line.id}.start", "origin"])
    sketch.add_constraint("horizontal", [line.id])
    sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 30.0)
    free = sketch.add_line((30.0, 0.0), (45.0, 10.0))
    sketch.add_constraint("coincident", [f"{line.id}.end", f"{free.id}.start"])
    report = faster_of_two(sketch)  # the probe's budget is wall-clock: the faster solve's report is judged (decision 168)
    assert report.status == "ok" and report.probe_complete
    assert report.constrained[line.id] and not report.constrained[free.id]


@pytest.mark.timing
@pytest.mark.parametrize("segments, case", sorted(SPIKE_MS), ids=[f"{n}-{c.replace(' ', '_')}" for n, c in sorted(SPIKE_MS)])
def test_an_imported_sketch_solves_and_diagnoses_within_the_spike_limits(segments, case):
    sketch, determined = imported(segments, case)
    limit = 3 * SPIKE_MS[(segments, case)] / 1000 * (RUNNER_TIER if RUNNER else 1)
    times: list[float] = []
    report = faster_of_two(sketch, times, write=True)  # the better of two passes (B7), whose report is judged (decision 168)
    line = (
        f"imported {segments} segments, {case} ({len(pieces(sketch))} pieces): solve_sketch {min(times) * 1000:.1f} ms best of 2, "
        f"{max(times) * 1000:.1f} ms the slower ({'runner' if RUNNER else 'PC'} tier, limit {limit * 1000:.0f} ms; spike {SPIKE_MS[(segments, case)]} ms)"
    )
    print(line)
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    assert report.status == "ok" and report.probe_complete
    assert sum(report.constrained.values()) == determined
    assert min(times) <= limit, line


@pytest.mark.timing
def test_one_free_piece_still_costs_its_diagnosis():
    """The split cannot help one large free piece: its two diagnoses grow about cubically (the spike: 0.46 s at 400
    segments, 47 s at 2,000; an open known issue, S115). Timed so a change that makes it worse shows."""
    sketch = Sketch()
    outline(sketch, 400, fixed=False)
    times: list[float] = []
    report = faster_of_two(sketch, times)
    limit = 1.5 * (4 if RUNNER else 1)
    line = f"one free outline of 400 segments: solve_sketch {min(times) * 1000:.1f} ms best of 2, {max(times) * 1000:.1f} ms the slower ({'runner' if RUNNER else 'PC'} tier, limit {limit * 1000:.0f} ms; spike 466 ms)"
    print(line)
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    assert report.status == "ok" and report.dof == 1000 and report.probe_complete and not any(report.constrained.values())
    assert min(times) <= limit, line


@pytest.mark.timing
def test_a_free_imported_piece_is_free_everywhere_without_a_probe():
    sketch = Sketch()
    slots(sketch, 500, fixed=False)
    report = faster_of_two(sketch)  # the probe's budget is wall-clock: the faster solve's report is judged (decision 168)
    assert report.status == "ok" and report.dof == 500 * 10
    assert report.probe_complete and not any(report.constrained.values())  # before X1 the probe ran out of its budget here (spike)
