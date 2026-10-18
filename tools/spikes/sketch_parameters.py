"""Chunk 3 spike: the ROADMAP's 50 ms pass criterion on the two hands-on
sketches, and the cost of a parameter change at size.

  1  The bracket (an L profile with two holes, fully dimensioned) and a
     card-holder outline (a rounded rectangle with a thumb cut-out, fully
     dimensioned) as ``core.sketch`` models: solve plus diagnose plus the
     constrained probe (``solve_sketch``), and the feature's regeneration
     (``build_result``: edges, regions, faces), medians of 20 runs.
  2  A parameter change on a sketch of N dimensioned segments (N = 50 and
     400): every dimension takes a new value (what the evaluator does when
     ``width`` changes and every ``d`` depends on it), then the solve, the
     diagnosis, the probe and the regeneration, each stage timed.

Run from the repo root inside .venv::

    python tools/spikes/sketch_parameters.py
"""

from __future__ import annotations

import math
import os
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.profiles import build_result, origin_plane  # noqa: E402
from jjcad.core.sketch.solve import build_backend, solve_sketch, write_back  # noqa: E402

RUNS = 20


def bracket() -> Sketch:
    """An L bracket, 80 wide, 60 high, legs 15 thick, a 6 mm hole in each
    leg; fully dimensioned and fixed at the inside corner of the origin."""
    s = Sketch({"kind": "origin", "name": "XY"})
    pts = [(0, 0), (80, 0), (80, 15), (15, 15), (15, 60), (0, 60)]
    lines = [s.add_line(pts[i], pts[(i + 1) % 6]) for i in range(6)]
    for i in range(6):
        s.add_constraint("coincident", [f"{lines[i].id}.end", f"{lines[(i + 1) % 6].id}.start"], badge=False)
    for i in (0, 2, 4):
        s.add_constraint("horizontal", [lines[i].id])
    for i in (1, 3, 5):
        s.add_constraint("vertical", [lines[i].id])
    s.add_constraint("fix", [f"{lines[0].id}.start"])
    c1 = s.add_circle((50, 7.5), 3)
    c2 = s.add_circle((7.5, 40), 3)
    s.add_dimension("distance", [f"{lines[0].id}.start", f"{lines[0].id}.end"], 80.0)  # width
    s.add_dimension("distance", [f"{lines[5].id}.start", f"{lines[5].id}.end"], 60.0)  # height
    s.add_dimension("distance", [f"{lines[1].id}.start", f"{lines[1].id}.end"], 15.0)  # bottom leg thickness
    s.add_dimension("distance", [f"{lines[4].id}.start", f"{lines[4].id}.end"], 15.0)  # upright thickness
    s.add_dimension("diameter", [c1.id], 6.0)
    s.add_dimension("diameter", [c2.id], 6.0)
    s.add_dimension("distance", [f"{c1.id}.center", lines[0].id], 7.5)
    s.add_dimension("distance", [f"{c1.id}.center", lines[1].id], 30.0)
    s.add_dimension("distance", [f"{c2.id}.center", lines[5].id], 7.5)
    s.add_dimension("distance", [f"{c2.id}.center", lines[4].id], 20.0)
    return s


def card_holder() -> Sketch:
    """A card-holder outline: 100 x 65 with 5 mm corner fillets and a 12 mm
    thumb cut-out on the top edge; fully dimensioned."""
    s = Sketch({"kind": "origin", "name": "XY"})
    w, h, r, tr = 100.0, 65.0, 5.0, 12.0
    # straight sides between the fillets; the top edge is split by the thumb arc
    bottom = s.add_line((r, 0), (w - r, 0))
    right = s.add_line((w, r), (w, h - r))
    top_r = s.add_line((w - r, h), (w / 2 + tr, h))
    top_l = s.add_line((w / 2 - tr, h), (r, h))
    left = s.add_line((0, h - r), (0, r))
    # corner fillets, counter-clockwise around the outline
    f1 = s.add_arc((w - r, r), r, -math.pi / 2, 0.0)
    f2 = s.add_arc((w - r, h - r), r, 0.0, math.pi / 2)
    f3 = s.add_arc((r, h - r), r, math.pi / 2, math.pi)
    f4 = s.add_arc((r, r), r, math.pi, 3 * math.pi / 2)
    thumb = s.add_arc((w / 2, h), tr, math.pi, 2 * math.pi)  # the lower half, dipping into the holder
    joins = [
        (bottom, "end", f1, "start"), (f1, "end", right, "start"), (right, "end", f2, "start"), (f2, "end", top_r, "start"),
        (top_r, "end", thumb, "end"), (thumb, "start", top_l, "start"), (top_l, "end", f3, "start"), (f3, "end", left, "start"),
        (left, "end", f4, "start"), (f4, "end", bottom, "start"),
    ]
    for a, ra, b, rb in joins:
        s.add_constraint("coincident", [f"{a.id}.{ra}", f"{b.id}.{rb}"], badge=False)
    for line, arc in ((bottom, f1), (right, f1), (right, f2), (top_r, f2), (top_l, f3), (left, f3), (left, f4), (bottom, f4)):
        s.add_constraint("tangent", [line.id, arc.id])
    # the thumb cut-out is a half circle centred on the top edge (it meets the edge square, not tangent)
    s.add_constraint("coincident", [f"{thumb.id}.center", top_r.id])
    s.add_constraint("horizontal", [bottom.id])
    s.add_constraint("horizontal", [top_r.id])
    s.add_constraint("collinear", [top_r.id, top_l.id])
    s.add_constraint("vertical", [right.id])
    s.add_constraint("vertical", [left.id])
    s.add_constraint("fix", [f"{f4.id}.center"])
    for arc in (f2, f3, f4):
        s.add_constraint("equal", [f1.id, arc.id])
    s.add_dimension("radius", [f1.id], r)
    s.add_dimension("radius", [thumb.id], tr)
    s.add_dimension("distance", [f"{left.id}.end", right.id], w)  # overall width (left side to right side)
    s.add_dimension("distance", [f"{bottom.id}.start", top_l.id], h)  # overall height
    s.add_dimension("distance", [f"{thumb.id}.center", left.id], w / 2)  # thumb centred
    return s


def chain(n: int, horizontal: bool = False) -> Sketch:
    """n segments joined end to end, first point fixed, each with its own
    length dimension (what a parameter drives at size); with ``horizontal``
    every segment is also horizontal, so the chain is fully constrained."""
    s = Sketch({"kind": "origin", "name": "XY"})
    x = 0.0
    prev = None
    for i in range(n):
        y = 0.0 if (i % 2 == 0 or horizontal) else 3.0
        line = s.add_line((x, y), (x + 10.0, y))
        if horizontal:
            s.add_constraint("horizontal", [line.id])
        if prev is not None:
            s.add_constraint("coincident", [f"{prev.id}.end", f"{line.id}.start"], badge=False)
        else:
            s.add_constraint("fix", [f"{line.id}.start"])
        s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 10.0)
        prev = line
        x += 10.0
    return s


def timed(fn, runs: int = RUNS) -> tuple[float, float]:
    ts = []
    for _ in range(runs):
        t = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t)
    return statistics.median(ts) * 1000, max(ts) * 1000


def report_sketch(name: str, sketch: Sketch) -> None:
    plane = origin_plane("XY")
    report = solve_sketch(sketch.copy())
    print(f"  {name}: {len(sketch.entities)} entities, {len(sketch.constraints)} constraints, {len(sketch.dimensions)} dimensions; status={report.status} dof={report.dof} redundant={report.redundant} conflicting={report.conflicting} probe_complete={report.probe_complete}")
    print(f"      all curves constrained: {all(report.constrained.values())}")
    med, worst = timed(lambda: solve_sketch(sketch.copy()))
    print(f"      solve_sketch (build + solve + diagnose x2 + probe): median {med:.2f} ms, worst {worst:.2f} ms  (solver {report.seconds * 1000:.2f} ms, probe {report.probe_seconds * 1000:.2f} ms in the first run)")
    med, worst = timed(lambda: build_result("Sketch1", sketch.copy(), plane, report))
    print(f"      build_result (edges, regions, faces): median {med:.2f} ms, worst {worst:.2f} ms")
    med, worst = timed(lambda: build_result("Sketch1", solved := sketch.copy(), plane, solve_sketch(solved)))
    print(f"      feature execute (both): median {med:.2f} ms, worst {worst:.2f} ms")


def report_value_only(n: int, horizontal: bool) -> None:
    """The path a parameter change can take: a value change leaves the
    dof, the redundancy and the constrained flags alone, so the solve runs
    without a diagnosis (one is needed only when it fails, to name the
    conflict) and without the probe; then the regeneration."""
    sketch = chain(n, horizontal)
    plane = origin_plane("XY")
    report = solve_sketch(sketch)
    stages: dict[str, list[float]] = {k: [] for k in ("build backend", "solve (no diagnose)", "write back", "build_result", "total")}
    for run in range(RUNS):
        value = 10.0 + 0.1 * (run % 5)
        for d in sketch.dimensions.values():
            d.value = value
        t0 = time.perf_counter()
        backend = build_backend(sketch)
        t1 = time.perf_counter()
        result = backend.solve(probe=False, diagnose=False)
        assert result.status == "ok", result.status
        t2 = time.perf_counter()
        write_back(sketch, backend)
        t3 = time.perf_counter()
        build_result("Sketch1", sketch, plane, report)
        t4 = time.perf_counter()
        stages["build backend"].append(t1 - t0)
        stages["solve (no diagnose)"].append(t2 - t1)
        stages["write back"].append(t3 - t2)
        stages["build_result"].append(t4 - t3)
        stages["total"].append(t4 - t0)
    print(f"  value-only change, chain of {n}{' fully constrained (horizontal on every segment)' if horizontal else ' (ends free to swing)'}:")
    for k, v in stages.items():
        print(f"      {k:20s} median {statistics.median(v) * 1000:8.2f} ms  worst {max(v) * 1000:8.2f} ms")


def report_change(n: int) -> None:
    sketch = chain(n)
    plane = origin_plane("XY")
    base = solve_sketch(sketch)
    print(f"  chain of {n}: dof={base.dof} status={base.status} probe_complete={base.probe_complete}")
    stages: dict[str, list[float]] = {k: [] for k in ("set values", "build backend", "solve", "diagnose", "probe", "build_result", "total")}
    for run in range(RUNS):
        value = 10.0 + 0.1 * (run % 5)
        t0 = time.perf_counter()
        for d in sketch.dimensions.values():
            d.value = value
        t1 = time.perf_counter()
        backend = build_backend(sketch)
        t2 = time.perf_counter()
        backend.solve(probe=False, diagnose=False)
        t3 = time.perf_counter()
        diag = backend.diagnose()
        t4 = time.perf_counter()
        constrained, complete = backend._probe_constrained(diag.dof)
        t5 = time.perf_counter()
        report = solve_sketch(sketch)  # the real path (writes back) for the regeneration
        t6 = time.perf_counter()
        build_result("Sketch1", sketch, plane, report)
        t7 = time.perf_counter()
        stages["set values"].append(t1 - t0)
        stages["build backend"].append(t2 - t1)
        stages["solve"].append(t3 - t2)
        stages["diagnose"].append(t4 - t3)
        stages["probe"].append(t5 - t4)
        stages["build_result"].append(t7 - t6)
        stages["total"].append((t5 - t0) + (t7 - t6))
    for k, v in stages.items():
        print(f"      {k:14s} median {statistics.median(v) * 1000:8.2f} ms  worst {max(v) * 1000:8.2f} ms")
    print(f"      (solve_sketch alone on the chain: {statistics.median([timed(lambda: solve_sketch(sketch), 5)[0]]):.2f} ms; probe complete {complete})")


def main() -> None:
    print("1. The hands-on sketches (ROADMAP: a fully constrained sketch solves in under 50 ms)")
    report_sketch("bracket", bracket())
    report_sketch("card holder", card_holder())
    print("2. A parameter change at size (every dimension of the chain takes a new value)")
    for n in (50, 400):
        report_change(n)
    print("3. The value-only path (no diagnosis, no probe) a parameter change can take")
    for n in (50, 400):
        for horizontal in (False, True):
            report_value_only(n, horizontal)


if __name__ == "__main__":
    main()
