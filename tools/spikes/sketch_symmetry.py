"""Chunk 2 spike: which PlaneGCS formulations give Collinear and Symmetry
the right degrees of freedom with no false redundancy?

Collinear candidates for two lines L1, L2:
    pol2   point_on_line(L2.start, L1) + point_on_line(L2.end, L1)
    par1   parallel(L1, L2) + point_on_line(L2.start, L1)
Symmetry about a line (axis) for: two points, two lines (endpoints paired),
two circles (centres + equal radius), two arcs (three pairings tried), and
two points about a point.

Each system is diagnosed: dof, redundant and conflicting tags. Then the
redundancy checks the tools need: collinear twice, parallel on top of
collinear, horizontal on both collinear lines. Run from the repo root inside
.venv::

    python tools/spikes/sketch_symmetry.py
"""

from __future__ import annotations

import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from jjcad.solver.backend import create_backend  # noqa: E402


def report(title: str, backend, extra_tags: dict[str, list[int]]) -> None:
    sketch = backend._sketch
    for cid, tags in extra_tags.items():
        backend._record(cid, tags)
    result = backend.solve(probe=False)
    print(f"  {title}: status={result.status} dof={result.dof} redundant={result.redundant} partial={result.partially_redundant} conflicting={result.conflicting}")
    return result


def two_lines(collinear_now: bool = False):
    backend = create_backend()
    backend.add_line("L1", (0, 0), (40, 0))
    if collinear_now:
        backend.add_line("L2", (50, 0), (80, 0))
    else:
        backend.add_line("L2", (50, 7), (80, 12))
    return backend


def pid(backend, ref):
    return backend._point_id(ref)


def lid(backend, eid):
    return backend._curves[eid][1]


def collinear_pol2(backend, cid="K1", a="L1", b="L2"):
    s = backend._sketch
    return {cid: [s.point_on_line(pid(backend, f"{b}.start"), lid(backend, a)), s.point_on_line(pid(backend, f"{b}.end"), lid(backend, a))]}


def collinear_par1(backend, cid="K1"):
    s = backend._sketch
    return {cid: [s.parallel(lid(backend, "L1"), lid(backend, "L2")), s.point_on_line(pid(backend, "L2.start"), lid(backend, "L1"))]}


def main() -> int:
    print("Collinear (two free lines: 8 dof, collinear should leave 6)")
    b = two_lines(); report("pol2, lines apart", b, collinear_pol2(b))
    b = two_lines(True); report("pol2, lines already collinear", b, collinear_pol2(b))
    b = two_lines(); report("par1, lines apart", b, collinear_par1(b))
    b = two_lines(True); report("par1, lines already collinear", b, collinear_par1(b))
    print("Redundancy the tools must detect")
    b = two_lines(); tags = collinear_pol2(b); tags.update(collinear_pol2(b, "K2", "L2", "L1")); report("pol2 twice (second reversed)", b, tags)
    b = two_lines(); tags = collinear_pol2(b); tags["K2"] = [b._sketch.parallel(lid(b, "L1"), lid(b, "L2"))]; report("pol2 + parallel", b, tags)
    b = two_lines(); tags = collinear_pol2(b); b.add_constraint("K2", "horizontal", ["L1"]); b.add_constraint("K3", "horizontal", ["L2"]); report("pol2 + horizontal both", b, tags)
    b = two_lines(); tags = collinear_par1(b); tags.update(collinear_par1(b, "K2")); report("par1 twice", b, tags)
    b = two_lines(); tags = collinear_pol2(b); b.add_constraint("K2", "equal", ["L1", "L2"]); b.add_constraint("d1", "distance", ["L1.start", "L1.end"], 40.0); b.add_constraint("K3", "fix", ["L1.start"]); b.add_constraint("K4", "horizontal", ["L1"]); b.add_constraint("d2", "distance", ["L1.end", "L2.start"], 10.0); report("pol2 fully constrained (expect dof 0)", b, tags)

    print("Symmetry about a line (axis L0 free: 4 dof)")
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_point("P1", 10, 20); b.add_point("P2", -12, 23)
    s = b._sketch
    report("two points: symmetric_line (expect 8 - 2 = 6)", b, {"K1": [s.symmetric_line(pid(b, "P1"), pid(b, "P2"), lid(b, "L0"))]})
    print("   P1", b.point("P1"), "P2", b.point("P2"), "(mirror of P1 about x=0 is (-10, 20))")
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_line("L1", (5, 5), (20, 30)); b.add_line("L2", (-6, 4), (-21, 33))
    s = b._sketch
    report("two lines, start-start and end-end (expect 12 - 4 = 8)", b, {"K1": [s.symmetric_line(pid(b, "L1.start"), pid(b, "L2.start"), lid(b, "L0")), s.symmetric_line(pid(b, "L1.end"), pid(b, "L2.end"), lid(b, "L0"))]})
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_circle("C1", (15, 20), 5); b.add_circle("C2", (-14, 22), 6)
    s = b._sketch
    report("two circles, centres + equal radius (expect 10 - 3 = 7)", b, {"K1": [s.symmetric_line(pid(b, "C1.center"), pid(b, "C2.center"), lid(b, "L0")), s.equal_radius_cc(lid(b, "C1"), lid(b, "C2"))]})
    for label, pairs, radius in (
        ("centres + start<->end + end<->start (6 eq, expect one redundant)", [("A1.center", "A2.center"), ("A1.start", "A2.end"), ("A1.end", "A2.start")], False),
        ("centres + equal radius + start<->end (5 eq, expect 14 - 5 = 9)", [("A1.center", "A2.center"), ("A1.start", "A2.end")], True),
        ("start<->end + end<->start + equal radius (5 eq, expect 9)", [("A1.start", "A2.end"), ("A1.end", "A2.start")], True),
    ):
        b = create_backend(); b.add_line("L0", (0, 0), (0, 50))
        b.add_arc("A1", (15, 20), 8, 0.2, 2.0); b.add_arc("A2", (-14, 21), 7, math.pi - 2.1, math.pi - 0.3)
        s = b._sketch
        tags = [s.symmetric_line(pid(b, p), pid(b, q), lid(b, "L0")) for p, q in pairs]
        if radius:
            tags.append(s.equal_radius_aa(lid(b, "A1"), lid(b, "A2")))
        report(f"two arcs, {label}", b, {"K1": tags})
    b = create_backend(); b.add_point("P0", 0, 0); b.add_point("P1", 10, 20); b.add_point("P2", -8, -23)
    s = b._sketch
    report("two points about a point: symmetric_point (expect 6 - 2 = 4)", b, {"K1": [s.symmetric_point(pid(b, "P1"), pid(b, "P2"), pid(b, "P0"))]})
    print("   P1", b.point("P1"), "P2", b.point("P2"))
    print("Symmetry redundancy")
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_point("P1", 10, 20); b.add_point("P2", -12, 23)
    s = b._sketch
    report("two points symmetric twice", b, {"K1": [s.symmetric_line(pid(b, "P1"), pid(b, "P2"), lid(b, "L0"))], "K2": [s.symmetric_line(pid(b, "P1"), pid(b, "P2"), lid(b, "L0"))]})
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_point("P1", 10, 20); b.add_point("P2", -12, 23)
    b.add_constraint("K2", "fix", ["P1"]); b.add_constraint("K3", "fix", ["P2"]); b.add_constraint("K4", "fix", ["L0"])
    s = b._sketch
    report("two fixed points symmetric about a fixed line (expect conflicting)", b, {"K1": [s.symmetric_line(pid(b, "P1"), pid(b, "P2"), lid(b, "L0"))]})
    return 0




# -- second round: the axis held still, and redundancy diagnosed after the solve -------------

def report2(title: str, backend, extra_tags: dict[str, list[int]]) -> None:
    for cid, tags in extra_tags.items():
        backend._record(cid, tags)
    before = backend.diagnose()
    solved = backend.solve(probe=False)
    after = backend.diagnose()
    print(f"  {title}: pre-solve dof={before.dof} redundant={before.redundant} | solve={solved.status} | post-solve dof={after.dof} redundant={after.redundant} partial={after.partially_redundant} conflicting={after.conflicting}")


def main2() -> int:
    print("\nCollinear redundancy, diagnosed before and after the solve")
    b = two_lines(); tags = collinear_pol2(b); tags.update(collinear_pol2(b, "K2", "L2", "L1")); report2("pol2 twice (second reversed)", b, tags)
    b = two_lines(); tags = collinear_pol2(b); tags["K2"] = [b._sketch.parallel(lid(b, "L1"), lid(b, "L2"))]; report2("pol2 + parallel", b, tags)
    b = two_lines(); tags = collinear_par1(b); tags.update(collinear_pol2(b, "K2")); report2("par1 then pol2", b, tags)
    b = two_lines(); tags = collinear_par1(b); tags["K2"] = [b._sketch.point_on_line(pid(b, "L2.end"), lid(b, "L1"))]; report2("par1 + the other endpoint on the line", b, tags)
    b = two_lines(); tags = collinear_par1(b); b.add_constraint("K2", "perpendicular", ["L1", "L2"]); report2("par1 + perpendicular (expect conflicting)", b, tags)
    b = two_lines(); tags = collinear_par1(b); b.add_constraint("K2", "horizontal", ["L1"]); b.add_constraint("K3", "horizontal", ["L2"]); report2("par1 + horizontal both (expect K3 redundant)", b, tags)
    b = two_lines(); tags = collinear_par1(b); b.add_constraint("K2", "equal", ["L1", "L2"]); b.add_constraint("d1", "distance", ["L1.start", "L1.end"], 40.0); b.add_constraint("K3", "fix", ["L1.start"]); b.add_constraint("K4", "horizontal", ["L1"]); b.add_constraint("d2", "distance", ["L1.end", "L2.start"], 10.0); report2("par1 fully constrained (expect dof 0)", b, tags)
    print("Symmetry with the axis fixed (geometry check)")
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_constraint("K0", "fix", ["L0"]); b.add_point("P1", 10, 20); b.add_point("P2", -12, 23)
    s = b._sketch
    report2("two points about a fixed axis (expect 4 - 2 = 2)", b, {"K1": [s.symmetric_line(pid(b, "P1"), pid(b, "P2"), lid(b, "L0"))]})
    p1, p2 = b.point("P1"), b.point("P2"); print("   P1", tuple(round(v, 6) for v in p1), "P2", tuple(round(v, 6) for v in p2), "mirror ok:", abs(p1[0] + p2[0]) < 1e-9 and abs(p1[1] - p2[1]) < 1e-9)
    b = create_backend(); b.add_point("P0", 0, 0); b.add_constraint("K0", "fix", ["P0"]); b.add_point("P1", 10, 20); b.add_point("P2", -8, -23)
    s = b._sketch
    report2("two points about a fixed point (expect 4 - 2 = 2)", b, {"K1": [s.symmetric_point(pid(b, "P1"), pid(b, "P2"), pid(b, "P0"))]})
    p1, p2 = b.point("P1"), b.point("P2"); print("   P1", tuple(round(v, 6) for v in p1), "P2", tuple(round(v, 6) for v in p2), "mirror ok:", abs(p1[0] + p2[0]) < 1e-9 and abs(p1[1] + p2[1]) < 1e-9)
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_constraint("K0", "fix", ["L0"]); b.add_line("L1", (5, 5), (20, 30)); b.add_line("L2", (-6, 4), (-21, 33))
    s = b._sketch
    report2("two lines about a fixed axis (expect 8 - 4 = 4)", b, {"K1": [s.symmetric_line(pid(b, "L1.start"), pid(b, "L2.start"), lid(b, "L0")), s.symmetric_line(pid(b, "L1.end"), pid(b, "L2.end"), lid(b, "L0"))]})
    print("   L1", b.point("L1.start"), b.point("L1.end"), "L2", b.point("L2.start"), b.point("L2.end"))
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_constraint("K0", "fix", ["L0"])
    b.add_arc("A1", (15, 20), 8, 0.2, 2.0); b.add_arc("A2", (-14, 21), 7, math.pi - 2.1, math.pi - 0.3)
    s = b._sketch
    report2("two arcs: centres + equal radius + start<->end about a fixed axis (expect 10 - 5 = 5)", b, {"K1": [s.symmetric_line(pid(b, "A1.center"), pid(b, "A2.center"), lid(b, "L0")), s.equal_radius_aa(lid(b, "A1"), lid(b, "A2")), s.symmetric_line(pid(b, "A1.start"), pid(b, "A2.end"), lid(b, "L0"))]})
    a1, a2 = b.arc("A1"), b.arc("A2"); print("   A1", tuple(round(v, 4) for v in a1), "A2", tuple(round(v, 4) for v in a2), "ends mirror:", round(math.dist(b.point("A1.end"), (-b.point("A2.start")[0], b.point("A2.start")[1])), 6))
    b = create_backend(); b.add_line("L0", (0, 0), (0, 50)); b.add_constraint("K0", "fix", ["L0"])
    b.add_arc("A1", (15, 20), 8, 0.2, 2.0); b.add_arc("A2", (-14, 21), 7, math.pi - 2.1, math.pi - 0.3)
    s = b._sketch
    report2("two arcs: centres + start<->end + end<->start (6 eq; redundancy after the solve?)", b, {"K1": [s.symmetric_line(pid(b, "A1.center"), pid(b, "A2.center"), lid(b, "L0")), s.symmetric_line(pid(b, "A1.start"), pid(b, "A2.end"), lid(b, "L0")), s.symmetric_line(pid(b, "A1.end"), pid(b, "A2.start"), lid(b, "L0"))]})
    return 0


if __name__ == "__main__":
    main()
    sys.exit(main2())
