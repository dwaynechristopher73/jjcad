"""Chunk 6 item X1 spike: imported geometry solved and diagnosed per connected piece (decision 104).

The question: a large DXF is many pieces (an outline, its holes, text), and the diagnosis grows about cubically
with the equations (150 ms at 400 dimensioned segments). Solving and diagnosing each independent connected piece
(entities joined by a constraint or a dimension; the sketch origin and axes join nothing, every backend makes its
own fixed copy) on its own backend should keep an import responsive. Measured here before any limit is written:

  time   sketches of 400, 2,000 and 8,000 imported segments (lines and arcs joined end to end by badge-less
         coincidents, as X3 brings them in): one closed outline (one piece) or slots of four segments (many
         pieces); every piece fixed (as imported, DX2), every piece free (the user unfixed them all), or the
         first piece free and the rest fixed (the user unfixed one). Each case runs ``whole`` (one backend, the
         code as it was before X1), ``pieces`` (this file's prototype: a backend per piece, the probe's 50 ms
         budget shared) and ``after`` (``solve_sketch`` as built: the pieces, the probe skipped on a piece
         nothing anchors, the constants' refs indexed by entity); build, the setup inside the solve (holding the
         constants), the solve with its two diagnoses, the probe, the total, each case in its own process under
         a time limit;
  same   every solver case (``tests/unit/sketch/cases``) and the fixed-geometry sketches of the session 3d spike
         solved whole and per piece: status, dof, the conflicting, redundant and partially redundant sets and the
         constrained flags compared (lists as sets, their order printed apart).

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_import_pieces.py time --sizes 400 2000 8000 --limit 300
    python -u tools/spikes/sketch_import_pieces.py same
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from jjcad.core.sketch.entity_types import spec_of  # noqa: E402
from jjcad.core.sketch.model import Sketch, SketchError  # noqa: E402
from jjcad.core.sketch.dimensions import SETTING_DIMENSIONS, solver_value  # noqa: E402
from jjcad.solver.backend import AXES, DEFAULT_PROBE_BUDGET_S, ORIGIN, SolverError, create_backend  # noqa: E402


# -- the prototype: connected pieces ----------------------------------------------------------------
def group(entity_ids: list[str], links: list[list[str]]) -> list[list[str]]:
    """The connected pieces of ``entity_ids`` under ``links`` (each a list of entity IDs one constraint or dimension
    names), each piece in insertion order, the pieces in the order of their first entity."""
    parent = {e: e for e in entity_ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for owners in links:
        owners = [o for o in owners if o in parent]
        for other in owners[1:]:
            a, b = find(owners[0]), find(other)
            if a != b:
                parent[b] = a
    out: dict[str, list[str]] = {}
    for e in entity_ids:
        out.setdefault(find(e), []).append(e)
    return list(out.values())


def owners_of(refs: list[str], constraint_refs: dict[str, list[str]]) -> list[str]:
    out: list[str] = []
    for ref in refs:
        if ref == ORIGIN or ref in AXES:
            continue
        if ref in constraint_refs:  # an offset distance names its link
            out += owners_of(constraint_refs[ref], {})
            continue
        out.append(ref.split(".", 1)[0])
    return out


def sketch_pieces(sketch: Sketch) -> list[list[str]]:
    crefs = {c.id: c.refs for c in sketch.constraints.values()}
    links = [owners_of(c.refs, crefs) for c in sketch.constraints.values()]
    links += [owners_of(d.refs, crefs) for d in sketch.dimensions.values()]
    return group(list(sketch.entities), links)


def build_piece(sketch: Sketch, ids: list[str]):
    backend = create_backend()
    idset = set(ids)
    crefs = {c.id: c.refs for c in sketch.constraints.values()}
    for eid in ids:
        spec_of(sketch.entities[eid]).add_to_solver(backend, sketch.entities[eid])
    for c in sketch.constraints.values():
        if set(owners_of(c.refs, crefs)) & idset:
            backend.add_constraint(c.id, c.type, c.refs, params=c.params)
    for d in sketch.dimensions.values():
        if not d.driven and d.type not in SETTING_DIMENSIONS and set(owners_of(d.refs, crefs)) & idset:
            backend.add_constraint(d.id, d.type, d.refs, solver_value(d), driving=True)
    return backend


def build_whole(sketch: Sketch):
    return build_piece(sketch, list(sketch.entities))


def merge(results: list) -> dict:
    """Pieces' results as one: failed if any failed, degenerate if any degenerate; the flags only when all solved."""
    failed = [r for r in results if r.status == "failed"]
    degenerate = [r for r in results if r.status == "degenerate"]
    status = "failed" if failed else "degenerate" if degenerate else "ok"
    out = {
        "status": status,
        "dof": sum(r.dof for r in results),
        "conflicting": [c for r in results for c in r.conflicting],
        "redundant": [c for r in results for c in r.redundant],
        "partially_redundant": [c for r in results for c in r.partially_redundant],
        "constrained": {k: v for r in results for k, v in r.constrained.items()} if status == "ok" else {},
        "probe_complete": all(r.probe_complete for r in results),
    }
    return out


SETUP = [0.0]  # the time inside backend.solve outside its own figures (realising tangents, holding the constants)


def solve_pieces(backends: list, budget_s: float = DEFAULT_PROBE_BUDGET_S) -> tuple[list, float, float]:
    """Each piece solved with its two diagnoses, then probed while the shared budget lasts."""
    results, solve_s, probe_s = [], 0.0, 0.0
    deadline = time.perf_counter() + budget_s
    for backend in backends:
        left = max(0.0, deadline - time.perf_counter())
        t0 = time.perf_counter()
        result = backend.solve(probe=True, probe_budget_s=left)
        SETUP[0] += time.perf_counter() - t0 - result.seconds - result.probe_seconds
        results.append(result)
        solve_s += result.seconds
        probe_s += result.probe_seconds
    return results, solve_s, probe_s


# -- the imported sketches -------------------------------------------------------------------------------
def outline(sketch: Sketch, n: int) -> list[list[str]]:
    """One closed chain of ``n`` segments round a circle, lines and outward semicircles in turn, chords of about
    2 mm: one piece."""
    radius = max(20.0, n * 2.0 / (2 * math.pi))
    vertices = [(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n)) for i in range(n)]
    ids = []
    for i in range(n):
        a, b = vertices[i], vertices[(i + 1) % n]
        if i % 2 == 0:
            ids.append(sketch.add_line(a, b).id)
        else:
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            r = math.dist(a, b) / 2
            start = math.atan2(a[1] - c[1], a[0] - c[0])
            ids.append(sketch.add_arc(c, r, start, start + math.pi).id)
    for i in range(n):
        sketch.add_constraint("coincident", [f"{ids[i]}.end", f"{ids[(i + 1) % n]}.start"], badge=False)
    return [ids]


def slots(sketch: Sketch, n: int) -> list[list[str]]:
    """``n // 4`` straight slots of four segments (two caps, two sides) on a grid: many pieces."""
    pieces = []
    per_row = max(1, int(math.sqrt(n // 4)))
    length, w = 6.0, 1.5
    for k in range(n // 4):
        cx, cy = (k % per_row) * 12.0, (k // per_row) * 6.0
        left = sketch.add_arc((cx - length / 2, cy), w, math.pi / 2, 3 * math.pi / 2)
        bottom = sketch.add_line((cx - length / 2, cy - w), (cx + length / 2, cy - w))
        right = sketch.add_arc((cx + length / 2, cy), w, -math.pi / 2, math.pi / 2)
        top = sketch.add_line((cx + length / 2, cy + w), (cx - length / 2, cy + w))
        ids = [left.id, bottom.id, right.id, top.id]
        for i in range(4):
            sketch.add_constraint("coincident", [f"{ids[i]}.end", f"{ids[(i + 1) % 4]}.start"], badge=False)
        pieces.append(ids)
    return pieces


def imported(size: int, layout: str, state: str) -> Sketch:
    sketch = Sketch()
    pieces = outline(sketch, size) if layout == "one" else slots(sketch, size)
    for k, ids in enumerate(pieces):
        if state == "fixed" or (state == "one_free" and k > 0):
            for eid in ids:
                sketch.add_constraint("fix", [eid])
    return sketch


def _hold_entity_before(self, entity_id: str) -> None:
    """``PlaneGCSBackend._hold_entity`` as it was before X1 (each entity's refs found by prefix among every ref)."""
    solver = self._sketch.solver
    params = set(self._params.get(entity_id, ()))
    for ref, pair in [*self._point_params.items(), *self._handle_params.items()]:
        if ref == entity_id or ref.startswith(f"{entity_id}."):
            params.update(pair)
    spline = self._splines.get(entity_id)
    if spline is not None:
        for pid in (spline["start"], spline["end"]):
            params.update(solver.get_point_param_ids(pid))
    for param in params:
        solver.set_param_fixed(param, True)
    self._constant_params.update(params)
    internal = self._entity_tags.pop(entity_id, [])
    for tag in internal:
        self._sketch.clear_by_tag(tag)
        self._tag_owner.pop(int(tag), None)
    self._internal_tags = [t for t in self._internal_tags if t not in internal]
    self.constant_entities.append(entity_id)


def after(sketch: Sketch) -> dict:
    """The built path: ``solve_sketch`` as the app runs it (the pieces, the shortcut, the constants' index)."""
    from jjcad.core.sketch.solve import pieces, solve_sketch

    t0 = time.perf_counter()
    report = solve_sketch(sketch, write=False)
    total = time.perf_counter() - t0
    return {
        "build": total - report.seconds - report.probe_seconds,
        "partition": 0.0,
        "setup": 0.0,
        "solve": report.seconds,
        "probe": report.probe_seconds,
        "total": total,
        "pieces": len(pieces(sketch)),
        "status": report.status,
        "dof": report.dof,
        "probe_complete": report.probe_complete,
        "constrained": sum(1 for v in report.constrained.values() if v),
    }


def one(size: int, layout: str, state: str, method: str) -> dict:
    from jjcad.solver.planegcs_backend import PlaneGCSBackend

    if method != "after":  # today's probe: no shortcut for a piece nothing anchors
        PlaneGCSBackend._anchored = lambda self: True  # type: ignore[method-assign]
    if method == "whole":  # and today's constants
        PlaneGCSBackend._hold_entity = _hold_entity_before  # type: ignore[method-assign]
    sketch = imported(size, layout, state)
    runs = 3 if size <= 400 else 1
    rows = []
    for _ in range(runs):
        if method == "after":
            rows.append(after(sketch))
            continue
        t0 = time.perf_counter()
        if method == "whole":
            backends, n_pieces, part_s = [build_whole(sketch)], len(sketch_pieces(sketch)), 0.0
        else:
            tp = time.perf_counter()
            pieces = sketch_pieces(sketch)
            part_s = time.perf_counter() - tp
            backends, n_pieces = [build_piece(sketch, ids) for ids in pieces], len(pieces)
        t1 = time.perf_counter()
        SETUP[0] = 0.0
        results, solve_s, probe_s = solve_pieces(backends)
        total = time.perf_counter() - t0
        merged = merge(results)
        rows.append(
            {
                "build": t1 - t0,
                "partition": part_s,
                "setup": SETUP[0],
                "solve": solve_s,
                "probe": probe_s,
                "total": total,
                "pieces": n_pieces,
                "status": merged["status"],
                "dof": merged["dof"],
                "probe_complete": merged["probe_complete"],
                "constrained": sum(1 for k, v in merged["constrained"].items() if v and "." not in k),
            }
        )
    best = min(rows, key=lambda r: r["total"])
    best["runs"] = runs
    best["entities"] = len(sketch.entities)
    best["median_total"] = statistics.median(r["total"] for r in rows)
    return best


def time_all(sizes: list[int], limit: float, methods: list[str]) -> None:
    # one free piece of 8,000 segments: two diagnoses of about 32,000 equations; 2,000 took 47 s (2026-10-31), the
    # cost cubic, so about 64 times that: not run, and the same for the many-pieces sketch on one backend
    slow = "one free piece of 8,000 segments: about 64 x 47 s (2,000's figure, the diagnosis cubic)"
    skip = {(8000, "one", "free", m): slow for m in ("whole", "pieces", "after")}
    skip[(8000, "many", "free", "whole")] = "8,000 free segments on one backend: as the one piece's"
    print(f"time: imported segments solved and diagnosed whole and per piece; each case in its own process, limit {limit:.0f} s")
    print("size  layout  state     method  pieces  build ms  setup ms  solve ms  probe ms  total ms  dof  status  probe")
    for size in sizes:
        for layout in ("one", "many"):
            for state in ("fixed", "free", "one_free"):
                if layout == "one" and state == "one_free":
                    continue
                for method in methods:
                    if (size, layout, state, method) in skip:
                        print(f"{size:>5} {layout:>6}  {state:<8}  {method:<6}  not run: {skip[(size, layout, state, method)]}")
                        continue
                    cmd = [sys.executable, "-u", os.path.abspath(__file__), "one", str(size), layout, state, method]
                    t0 = time.perf_counter()
                    try:
                        done = subprocess.run(cmd, capture_output=True, text=True, timeout=limit, cwd=REPO)
                    except subprocess.TimeoutExpired:
                        print(f"{size:>5} {layout:>6}  {state:<8}  {method:<6}  over the {limit:.0f} s limit (stopped)")
                        continue
                    line = done.stdout.strip().splitlines()[-1] if done.stdout.strip() else ""
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        print(f"{size:>5} {layout:>6}  {state:<8}  {method:<6}  failed after {time.perf_counter() - t0:.1f} s: {done.stderr.strip()[-300:]}")
                        continue
                    ms = lambda v: f"{v * 1000:9.1f}"  # noqa: E731
                    print(
                        f"{size:>5} {layout:>6}  {state:<8}  {method:<6}  {r['pieces']:>6} {ms(r['build'])} {ms(r['setup'])} {ms(r['solve'])} {ms(r['probe'])} "
                        f"{ms(r['total'])} {r['dof']:>5}  {r['status']:<6}  {'complete' if r['probe_complete'] else 'partial'} "
                        f"({r['constrained']} of {r['entities']} constrained)"
                    )


# -- same: whole against per piece -----------------------------------------------------------------------
def _case_pieces(case: dict) -> list[dict]:
    ids = [e["id"] for e in case["entities"]]
    crefs = {c["id"]: c["refs"] for c in case["constraints"]}
    links = [owners_of(c["refs"], crefs) for c in case["constraints"]]
    out = []
    for piece in group(ids, links):
        idset = set(piece)
        out.append(
            {
                "entities": [e for e in case["entities"] if e["id"] in idset],
                "constraints": [c for c in case["constraints"] if set(owners_of(c["refs"], crefs)) & idset],
            }
        )
    return out


def _norm(o: dict) -> dict:
    return {
        **o,
        "conflicting": sorted(o["conflicting"]),
        "redundant": sorted(o["redundant"]),
        "partially_redundant": sorted(o["partially_redundant"]),
        "constrained": dict(sorted(o["constrained"].items())),
    }


def _as_dict(r) -> dict:
    return {
        "status": r.status,
        "dof": r.dof,
        "conflicting": list(r.conflicting),
        "redundant": list(r.redundant),
        "partially_redundant": list(r.partially_redundant),
        "constrained": dict(r.constrained),
        "probe_complete": r.probe_complete,
    }


def same() -> None:
    from pathlib import Path

    from tests.unit.sketch.test_solver_cases import load_case
    from tools.spikes.sketch_fixed_constants import fixed_sketches

    compared = differ = order = multi = 0
    for case_file in sorted((Path(REPO) / "tests" / "unit" / "sketch" / "cases").glob("*.json")):
        case = json.loads(case_file.read_text(encoding="utf-8"))
        try:
            whole = create_backend()
            load_case(whole, case)
            w = _as_dict(whole.solve(probe=True, probe_budget_s=5.0))
            parts = []
            for sub in _case_pieces(case):
                b = create_backend()
                load_case(b, sub)
                parts.append(b)
            p = merge(solve_pieces(parts, budget_s=5.0)[0])
        except (SolverError, SketchError) as exc:
            print(f"   {case_file.stem}: refused ({exc})")
            continue
        compared += 1
        multi += len(parts) > 1
        w.pop("probe_complete"), p.pop("probe_complete")
        if _norm(w) != _norm(p):
            differ += 1
            print(f"   {case_file.stem} ({len(parts)} pieces) differs:\n     whole  {_norm(w)}\n     pieces {_norm(p)}")
        elif w != p:
            order += 1
            print(
                f"   {case_file.stem} ({len(parts)} pieces): the same sets, another order: whole {w['redundant']} {w['conflicting']}, "
                f"pieces {p['redundant']} {p['conflicting']}"
            )
    for name, sketch in fixed_sketches().items():
        whole = build_whole(sketch)
        w = _as_dict(whole.solve(probe=True, probe_budget_s=5.0))
        pieces = sketch_pieces(sketch)
        p = merge(solve_pieces([build_piece(sketch, ids) for ids in pieces], budget_s=5.0)[0])
        compared += 1
        multi += len(pieces) > 1
        w.pop("probe_complete"), p.pop("probe_complete")
        if _norm(w) != _norm(p):
            differ += 1
            print(f"   sketch:{name} ({len(pieces)} pieces) differs:\n     whole  {_norm(w)}\n     pieces {_norm(p)}")
    print(f"same: {compared} compared ({multi} of them more than one piece), {differ} differ, {order} the same sets in another order")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="mode", required=True)
    t = sub.add_parser("time")
    t.add_argument("--sizes", type=int, nargs="+", default=[400, 2000, 8000])
    t.add_argument("--limit", type=float, default=300.0)
    t.add_argument("--methods", nargs="+", default=["whole", "pieces", "after"], choices=("whole", "pieces", "after"))
    o = sub.add_parser("one")
    o.add_argument("size", type=int)
    o.add_argument("layout", choices=("one", "many"))
    o.add_argument("state", choices=("fixed", "free", "one_free"))
    o.add_argument("method", choices=("whole", "pieces", "after"))
    sub.add_parser("same")
    args = parser.parse_args()
    if args.mode == "time":
        time_all(args.sizes, args.limit, args.methods)
    elif args.mode == "one":
        print(json.dumps(one(args.size, args.layout, args.state, args.method)))
    else:
        same()
