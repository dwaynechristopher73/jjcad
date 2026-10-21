"""Chunk 4 session 3d spike: fixed geometry held as solver constants.

The known issue (session 3c, item 12): a sketch holding exploded text is
slow to solve, because every fixed piece goes to PlaneGCS as free
parameters plus Fix equations. FreeCAD holds the parameters of blocked
geometry as constants instead, so they are not solved. Measured here,
before any limit is written:

  1  solve plus diagnose (and the constrained probe) of a sketch holding
     "JJ CAD 42" in Arial exploded (121 fixed pieces), median of 7, with
     the stages apart: building the backend, the solve with its two
     diagnoses, the probe;
  2  what PlaneGCS does with a constraint whose parameters are all fixed
     (``set_param_fixed``): satisfied and violated, in ``diagnose`` and in
     ``solve``; a free point made coincident with a fixed one;
  3  ``--dump FILE``: every solver case (``tests/unit/sketch/cases``) and a
     set of fixed-geometry sketches solved through the current code, the
     status, dof, conflicting, redundant and partially redundant lists and
     the constrained flags written to FILE; run once before the change and
     once after, then ``--diff A B`` lists every difference.

Results (2026-10-21, this PC; STATUS.md, session 3d): before, 351 ms to
solve and diagnose (build 3.3 ms, probe 0.09 ms); a constraint on
constants only is reported when other unknowns exist and skipped when none
do; holding every fixed entity as constants made 8 of 152 outcomes report
"ok" where a conflict or a redundancy was named, so only fixed entities
nothing else refers to are held; with that, 151 of 152 outcomes are
identical and the other differs only in constrained flags the old probe
never reached (its 50 ms budget ran out); after, 7 ms.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_fixed_constants.py
    python -u tools/spikes/sketch_fixed_constants.py --dump before.json
    python -u tools/spikes/sketch_fixed_constants.py --diff before.json after.json
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

import planegcs  # noqa: E402

from jjcad.core.sketch.curve_types import explode_text  # noqa: E402
from jjcad.core.sketch.model import Sketch, SketchError  # noqa: E402
from jjcad.core.sketch.solve import build_backend, solve_sketch  # noqa: E402
from jjcad.solver.backend import SolverError, create_backend  # noqa: E402

RUNS = 7


def exploded(string: str = "JJ CAD 42") -> Sketch:
    sketch = Sketch()
    text = sketch.add_text((0.0, 0.0), (90.0, 15.0), string, {"height": 10.0, "font": "Arial"})
    explode_text(sketch, text.id)
    return sketch


def part_1() -> None:
    print("1  exploded 'JJ CAD 42' in Arial (121 fixed pieces), median of", RUNS)
    sketch = exploded()
    builds, solves, probes, totals = [], [], [], []
    report = None
    for _ in range(RUNS):
        t0 = time.perf_counter()
        backend = build_backend(sketch)
        t1 = time.perf_counter()
        result = backend.solve(probe=True)
        t2 = time.perf_counter()
        builds.append(t1 - t0)
        solves.append(result.seconds)
        probes.append(result.probe_seconds)
        t3 = time.perf_counter()
        report = solve_sketch(sketch)
        totals.append(time.perf_counter() - t3)
    ms = lambda v: f"{statistics.median(v) * 1000:.2f} ms"  # noqa: E731
    print(f"   build_backend {ms(builds)}, solve with two diagnoses {ms(solves)}, probe {ms(probes)}")
    print(f"   solve_sketch (build, solve, diagnose, probe, write back) {ms(totals)}; status {report.status}, dof {report.dof}, "
          f"redundant {report.redundant}, conflicting {report.conflicting}, all constrained {all(report.constrained.values())}")
    print(f"   entities {len(sketch.entities)}, constraints {len(sketch.constraints)}")


def part_2() -> None:
    print("2  PlaneGCS with parameters held fixed (set_param_fixed)")

    def line(s, a, b, fixed):
        p1, p2 = s.add_point(*a), s.add_point(*b)
        if fixed:
            for p in (p1, p2):
                for param in s.solver.get_point_param_ids(p):
                    s.solver.set_param_fixed(param, True)
        return p1, p2, s.add_line(p1, p2)

    for label, end in (("satisfied", (10.0, 0.0)), ("violated", (10.0, 1.0))):
        s = planegcs.Sketch()
        _p1, _p2, l1 = line(s, (0.0, 0.0), end, True)
        tag = s.horizontal(l1)
        d = s.diagnose()
        status = s.solve()
        print(f"   a fixed line, Horizontal {label}: dof {d.dof}, conflicting {list(d.conflicting)}, redundant {list(d.redundant)}, "
              f"solve {status}, error {s.constraint_error(tag):.3g}")
    for label, end in (("satisfied", (10.0, 0.0)), ("violated", (10.0, 1.0))):
        s = planegcs.Sketch()
        _p1, _p2, l1 = line(s, (0.0, 0.0), end, True)
        _q1, _q2, l2 = line(s, (0.0, 5.0), (8.0, 9.0), False)
        t1 = s.horizontal(l2)
        tag = s.horizontal(l1)
        d = s.diagnose()
        print(f"   the same beside a free line with Horizontal (tag {t1}): dof {d.dof}, conflicting {list(d.conflicting)}, "
              f"redundant {list(d.redundant)}, the fixed line's Horizontal is tag {tag}")
    s = planegcs.Sketch()
    p1, _p2, _l1 = line(s, (0.0, 0.0), (10.0, 0.0), True)
    q1, _q2, _l2 = line(s, (3.0, 4.0), (8.0, 9.0), False)
    s.coincident(q1, p1)
    d = s.diagnose()
    s.solve()
    print(f"   a free line's start coincident with a fixed line's start: dof {d.dof} (4 - 2), start now {tuple(round(v, 9) for v in s.get_point(q1))}")
    s = planegcs.Sketch()
    p1, p2, _l1 = line(s, (0.0, 0.0), (10.0, 0.0), True)
    for value in (10.0, 12.0):
        s2 = planegcs.Sketch()
        a1, a2, _ = line(s2, (0.0, 0.0), (10.0, 0.0), True)
        tag = s2.p2p_distance(a1, a2, s2.add_param(value, fixed=True))
        d = s2.diagnose()
        print(f"   a distance {value} between a fixed line's ends (10 apart): dof {d.dof}, conflicting {list(d.conflicting)}, "
              f"redundant {list(d.redundant)}, error {s2.constraint_error(tag):.3g}")


# -- part 3: outcomes before and after ------------------------------------------------------------
def _load_case(backend, case: dict) -> None:
    from tests.unit.sketch.test_solver_cases import load_case

    load_case(backend, case)


def _outcome(result) -> dict:
    return {
        "status": result.status, "dof": result.dof, "conflicting": list(result.conflicting), "redundant": list(result.redundant),
        "partially_redundant": list(result.partially_redundant), "constrained": dict(sorted(result.constrained.items())),
    }


def fixed_sketches() -> dict[str, Sketch]:
    """Sketches with fixed geometry beyond the solver cases: exploded text and
    the conflicts and redundancies a user can make against fixed pieces."""
    out: dict[str, Sketch] = {}
    out["exploded"] = exploded()
    s = exploded()
    first = next(e for e in s.entities.values() if e.type == "line")
    free = s.add_line((-20.0, -20.0), (-5.0, -8.0))
    s.add_constraint("coincident", [f"{free.id}.end", f"{first.id}.start"])
    out["exploded_free_line_coincident"] = s
    s = exploded()
    first = next(e for e in s.entities.values() if e.type == "line")
    s.add_dimension("distance", [f"{first.id}.start", f"{first.id}.end"], 5.0, dimension_id="d1")
    out["exploded_conflicting_distance"] = s
    s = exploded()
    first = next(e for e in s.entities.values() if e.type == "line")
    length = ((first.end[0] - first.start[0]) ** 2 + (first.end[1] - first.start[1]) ** 2) ** 0.5
    s.add_dimension("distance", [f"{first.id}.start", f"{first.id}.end"], length, dimension_id="d1")
    out["exploded_redundant_distance"] = s
    s = Sketch()
    line = s.add_line((0.0, 0.0), (40.0, 3.0))
    s.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 40.0, dimension_id="d1")
    s.add_constraint("fix", [line.id])
    out["fix_after_a_dimension"] = s
    s = Sketch()
    line = s.add_line((0.0, 0.0), (40.0, 3.0))
    s.add_constraint("fix", [line.id])
    s.add_constraint("horizontal", [line.id])
    out["fixed_tilted_line_horizontal"] = s
    s = Sketch()
    a = s.add_line((0.0, 0.0), (40.0, 0.0))
    b = s.add_line((0.0, 10.0), (40.0, 10.0))
    s.add_constraint("fix", [a.id])
    s.add_constraint("fix", [b.id])
    s.add_constraint("parallel", [a.id, b.id])
    out["two_fixed_lines_parallel"] = s
    s = Sketch()
    a = s.add_line((0.0, 0.0), (40.0, 0.0))
    b = s.add_line((0.0, 10.0), (40.0, 12.0))
    s.add_constraint("fix", [a.id])
    s.add_constraint("fix", [b.id])
    s.add_constraint("parallel", [a.id, b.id])
    out["two_fixed_lines_not_parallel"] = s
    s = Sketch()
    a = s.add_line((0.0, 0.0), (40.0, 0.0))
    b = s.add_line((40.0, 0.0), (40.0, 30.0))
    c = s.add_line((40.0, 30.0), (0.0, 0.0))
    s.add_constraint("fix", [a.id])
    s.add_constraint("coincident", [f"{a.id}.end", f"{b.id}.start"])
    s.add_constraint("coincident", [f"{b.id}.end", f"{c.id}.start"])
    s.add_constraint("coincident", [f"{c.id}.end", f"{a.id}.start"])
    s.add_constraint("vertical", [b.id])
    s.add_dimension("distance", [f"{b.id}.start", f"{b.id}.end"], 30.0, dimension_id="d1")
    out["triangle_on_a_fixed_base"] = s
    s = Sketch()
    circle = s.add_circle((0.0, 0.0), 10.0)
    s.add_constraint("fix", [circle.id])
    s.add_dimension("radius", [circle.id], 12.0, dimension_id="d1")
    out["fixed_circle_conflicting_radius"] = s
    s = Sketch()
    arc = s.add_arc((0.0, 0.0), 10.0, 0.0, 1.5)
    free = s.add_line((20.0, 20.0), (30.0, 25.0))
    s.add_constraint("fix", [arc.id])
    s.add_constraint("coincident", [f"{free.id}.start", f"{arc.id}.end"])
    s.add_constraint("tangent", [free.id, arc.id])
    out["fixed_arc_tangent_line"] = s
    s = Sketch()
    point = s.add_point((5.0, 5.0))
    free = s.add_line((0.0, 0.0), (20.0, 3.0))
    s.add_constraint("fix", [point.id])
    s.add_constraint("coincident", [point.id, free.id])
    out["fixed_point_on_a_free_line"] = s
    return out


def dump(path: str) -> None:
    from pathlib import Path

    out: dict[str, dict] = {}
    for case_file in sorted((Path(REPO) / "tests" / "unit" / "sketch" / "cases").glob("*.json")):
        case = json.loads(case_file.read_text(encoding="utf-8"))
        backend = create_backend()
        try:
            _load_case(backend, case)
            out[case_file.stem] = _outcome(backend.solve(probe=True, probe_budget_s=5.0))
        except (SolverError, SketchError) as exc:
            out[case_file.stem] = {"refused": str(exc)}
    for name, sketch in fixed_sketches().items():
        try:
            report = solve_sketch(sketch, write=False)
            out[f"sketch:{name}"] = {
                "status": report.status, "dof": report.dof, "conflicting": report.conflicting, "redundant": report.redundant,
                "partially_redundant": report.partially_redundant, "constrained": dict(sorted(report.constrained.items())), "message": report.message,
            }
        except (SolverError, SketchError) as exc:
            out[f"sketch:{name}"] = {"refused": str(exc)}
    Path(path).write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print(f"3  {len(out)} outcomes written to {path}")
    for name in sorted(k for k in out if k.startswith("sketch:")):
        o = out[name]
        print(f"   {name}: {o.get('status')} dof {o.get('dof')} conflicting {o.get('conflicting')} redundant {o.get('redundant')} {o.get('refused', '')}")


def diff(a: str, b: str) -> None:
    from pathlib import Path

    before = json.loads(Path(a).read_text(encoding="utf-8"))
    after = json.loads(Path(b).read_text(encoding="utf-8"))
    changed = 0
    for name in sorted(set(before) | set(after)):
        if before.get(name) != after.get(name):
            changed += 1
            print(f"   {name}:\n     before {before.get(name)}\n     after  {after.get(name)}")
    print(f"3  {len(before)} outcomes compared, {changed} differ")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--dump":
        dump(sys.argv[2])
    elif len(sys.argv) >= 4 and sys.argv[1] == "--diff":
        diff(sys.argv[2], sys.argv[3])
    else:
        part_1()
        part_2()
