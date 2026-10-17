"""Chunk 2 spike (docs/PHASE2-PLAN.md, chunk 2 scope): how should direct drag
drive PlaneGCS so that the dragged point stays under the cursor?

Three strategies are measured on the same sketches and the same drag path:

    plain   set the point's coordinates, solve (the chunk 1 spike's set-and-solve)
    fixed   mark the point's two parameters fixed for the drag, set them, solve, unfix
    target  a fixed target point joined to the dragged point by a temporary
            coincident constraint (FreeCAD's move constraint), moved each step

For each: where the point lands (distance from the cursor), whether the
constraints still hold, whether the rest of the geometry stretched or
translated, the solve status, and the time per move. Run from the repo
root inside .venv::

    python tools/spikes/sketch_drag.py

The outcome decides the drag code and sets the chunk 2 drag timing limits
(reported in STATUS.md before the tests are written).
"""

from __future__ import annotations

import math
import os
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from jjcad.solver.backend import create_backend  # noqa: E402

STEPS = 20


def rectangle(backend) -> None:
    backend.add_line("L1", (0, 0), (40, 0))
    backend.add_line("L2", (40, 0), (40, 25))
    backend.add_line("L3", (40, 25), (0, 25))
    backend.add_line("L4", (0, 25), (0, 0))
    for i, (a, b) in enumerate([("L1.end", "L2.start"), ("L2.end", "L3.start"), ("L3.end", "L4.start"), ("L4.end", "L1.start")]):
        backend.add_constraint(f"K{i + 1}", "coincident", [a, b])
    backend.add_constraint("K5", "horizontal", ["L1"])
    backend.add_constraint("K6", "horizontal", ["L3"])
    backend.add_constraint("K7", "vertical", ["L2"])
    backend.add_constraint("K8", "vertical", ["L4"])


def rectangle_fixed_corner(backend) -> None:
    rectangle(backend)
    backend.add_constraint("K9", "fix", ["L1.start"])


def horizontal_fixed_start(backend) -> None:
    backend.add_line("L1", (0, 0), (40, 0))
    backend.add_constraint("K1", "fix", ["L1.start"])
    backend.add_constraint("K2", "horizontal", ["L1"])


def tangent_chain(backend) -> None:
    backend.add_line("L1", (-20, 0), (0, 0))
    backend.add_arc("A1", (0, 10), 10, -math.pi / 2, 0)
    backend.add_constraint("K1", "coincident", ["L1.end", "A1.start"])
    backend.add_constraint("K2", "tangent", ["L1", "A1"])
    backend.add_constraint("K3", "fix", ["L1.start"])


def fully_fixed_line(backend) -> None:
    backend.add_line("L1", (0, 0), (40, 0))
    backend.add_constraint("K1", "fix", ["L1"])


def circle_free(backend) -> None:
    backend.add_circle("C1", (10, 10), 5)


SCENARIOS = [
    # name, builder, dragged point ref, drag end (sketch mm), what to watch
    ("rectangle corner, nothing fixed", rectangle, "L1.end", (55, 8), ("L1.start", "L3.start", "L3.end")),
    ("rectangle corner, opposite corner fixed", rectangle_fixed_corner, "L2.end", (55, 40), ("L1.start", "L3.end")),
    ("free end of a horizontal line with a fixed start (slides)", horizontal_fixed_start, "L1.end", (30, 10), ("L1.start",)),
    ("arc end of a line-arc tangent chain", tangent_chain, "A1.end", (18, 14), ("L1.start", "L1.end")),
    ("fully fixed line (must not move)", fully_fixed_line, "L1.end", (50, 10), ("L1.start",)),
    ("circle centre", circle_free, "C1.center", (30, -5), ()),
]


def constraint_errors(backend) -> float:
    sketch = backend._sketch
    worst = 0.0
    for tags in backend._tags.values():
        for tag in tags:
            try:
                worst = max(worst, abs(float(sketch.constraint_error(tag))))
            except Exception:  # noqa: BLE001 - not every binding exposes it per tag
                return float("nan")
    return worst


def run(strategy: str, builder, ref: str, end: tuple[float, float], watch: tuple[str, ...]) -> dict:
    backend = create_backend()
    builder(backend)
    backend.solve(probe=False)  # the stored state is a solution
    start = backend.point(ref)
    watched_before = {w: backend.point(w) for w in watch}
    sketch = backend._sketch
    params = backend._point_params[ref]
    target_point = None
    temp_tag = None
    if strategy == "fixed":
        for p in params:
            sketch.solver.set_param_fixed(p, True)
    elif strategy == "target":
        target_point = sketch.add_fixed_point(*start)
        temp_tag = sketch.coincident(backend._point_id(ref), target_point)
    times = []
    statuses = []
    off = []
    for i in range(1, STEPS + 1):
        t = i / STEPS
        goal = (start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t)
        t0 = time.perf_counter()
        if strategy == "target":
            px, py = sketch.get_point_param_ids(target_point)
            sketch.set_param(px, goal[0])
            sketch.set_param(py, goal[1])
        else:
            backend.set_point(ref, *goal)
        result = backend.solve(probe=False)
        times.append((time.perf_counter() - t0) * 1000)
        statuses.append(result.status)
        off.append(math.dist(backend.point(ref), goal))
    if strategy == "fixed":
        for p in params:
            sketch.solver.set_param_fixed(p, False)
    elif strategy == "target":
        sketch.clear_by_tag(temp_tag)
    final = backend.solve(probe=False)
    moved = {w: round(math.dist(watched_before[w], backend.point(w)), 3) for w in watch}
    return {
        "status": sorted(set(statuses)),
        "final": final.status,
        "off_cursor_last": round(off[-1], 4),
        "off_cursor_max": round(max(off), 4),
        "ms_median": round(statistics.median(times), 3),
        "ms_max": round(max(times), 3),
        "landed": tuple(round(v, 3) for v in backend.point(ref)),
        "goal": end,
        "watched_moved_mm": moved,
        "worst_constraint_error": constraint_errors(backend),
        "dof": final.dof,
        "conflicting": final.conflicting,
    }


def main() -> int:
    for name, builder, ref, end, watch in SCENARIOS:
        print(f"\n== {name}: drag {ref} to {end}")
        for strategy in ("plain", "fixed", "target"):
            try:
                out = run(strategy, builder, ref, end, watch)
            except Exception as exc:  # noqa: BLE001 - the spike reports, it does not hide
                print(f"  {strategy:7s} raised {type(exc).__name__}: {exc}")
                continue
            print(f"  {strategy:7s} status={out['status']} final={out['final']} landed={out['landed']} off_cursor last={out['off_cursor_last']} max={out['off_cursor_max']} "
                  f"solve {out['ms_median']} ms (max {out['ms_max']}) moved={out['watched_moved_mm']} err={out['worst_constraint_error']} dof={out['dof']} conflicting={out['conflicting']}")
    return 0




# -- second round: the hybrid strategy and the per-move cost of a rebuilt backend --------------

def run_hybrid(builder, ref: str, end: tuple[float, float], watch: tuple[str, ...]) -> dict:
    """Pin the dragged point's parameters and solve; when that fails (the
    constraints forbid the move), unpin, set the point again and solve plain
    so it slides along what the constraints allow."""
    backend = create_backend()
    builder(backend)
    backend.solve(probe=False)
    start = backend.point(ref)
    watched_before = {w: backend.point(w) for w in watch}
    sketch = backend._sketch
    params = backend._point_params[ref]
    times, statuses, off, fallbacks = [], [], [], 0
    for i in range(1, STEPS + 1):
        t = i / STEPS
        goal = (start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t)
        t0 = time.perf_counter()
        for p in params:
            sketch.solver.set_param_fixed(p, True)
        backend.set_point(ref, *goal)
        result = backend.solve(probe=False)
        for p in params:
            sketch.solver.set_param_fixed(p, False)
        if result.status != "ok":
            fallbacks += 1
            backend.set_point(ref, *goal)
            result = backend.solve(probe=False)
        times.append((time.perf_counter() - t0) * 1000)
        statuses.append(result.status)
        off.append(math.dist(backend.point(ref), goal))
    final = backend.solve(probe=False)
    moved = {w: round(math.dist(watched_before[w], backend.point(w)), 3) for w in watch}
    return {"status": sorted(set(statuses)), "final": final.status, "landed": tuple(round(v, 3) for v in backend.point(ref)), "goal": end,
            "off_cursor_last": round(off[-1], 4), "ms_median": round(statistics.median(times), 3), "ms_max": round(max(times), 3),
            "fallbacks": fallbacks, "moved": moved, "err": constraint_errors(backend), "dof": final.dof}


def big_chain(n: int):
    """``n`` lines in a zigzag chain joined by coincidents, the first point fixed."""
    from jjcad.core.sketch.model import Sketch

    sketch = Sketch({"kind": "origin", "name": "XY"})
    previous = None
    for i in range(n):
        line = sketch.add_line((i * 2.0, (i % 2) * 10.0), ((i + 1) * 2.0, ((i + 1) % 2) * 10.0))
        if previous is not None:
            sketch.add_constraint("coincident", [f"{previous.id}.end", f"{line.id}.start"], badge=False)
        previous = line
    sketch.add_constraint("fix", ["L1.start"])
    return sketch


def rebuilt_backend_cost(n: int) -> None:
    from jjcad.core.sketch.solve import build_backend, solve_sketch

    sketch = big_chain(n)
    solve_sketch(sketch)
    build_times, solve_times, probe_times, full_times = [], [], [], []
    probed = build_backend(sketch).solve(probe=True)  # once: the probe is one diagnose per parameter
    probe_times.append(probed.probe_seconds * 1000)
    for i in range(10):
        t0 = time.perf_counter()
        backend = build_backend(sketch)
        t1 = time.perf_counter()
        backend.set_point(f"L{n // 2}.end", n + i * 0.5, 5.0 + i)
        result = backend.solve(probe=False)
        t2 = time.perf_counter()
        t3 = time.perf_counter()
        report = solve_sketch(sketch, probe=False)
        t4 = time.perf_counter()
        build_times.append((t1 - t0) * 1000)
        solve_times.append((t2 - t1) * 1000)
        full_times.append((t4 - t3) * 1000)
    print(f"  {n} lines: build backend {statistics.median(build_times):.2f} ms, set+solve+diagnose {statistics.median(solve_times):.2f} ms (status {result.status}, dof {result.dof}), "
          f"constrained probe (once) {probe_times[0]:.1f} ms, solve_sketch(probe=False) incl. write back {statistics.median(full_times):.2f} ms")


def main2() -> int:
    print("\n==== hybrid: pin the point, fall back to plain when the pinned solve fails")
    for name, builder, ref, end, watch in SCENARIOS:
        out = run_hybrid(builder, ref, end, watch)
        print(f"  {name}: status={out['status']} final={out['final']} landed={out['landed']} goal={out['goal']} off_cursor={out['off_cursor_last']} "
              f"fallbacks={out['fallbacks']}/{STEPS} solve {out['ms_median']} ms (max {out['ms_max']}) moved={out['moved']} err={out['err']} dof={out['dof']}")
    print("\n==== per-move cost with the backend rebuilt from the Sketch model each move")
    for n in (50, 400):
        rebuilt_backend_cost(n)
    return 0


if __name__ == "__main__":
    main()
    sys.exit(main2())
