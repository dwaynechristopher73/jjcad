"""Chunk 5 spike I: Move/Copy's Rotate, which drops the constraints that
would forbid the turn and keeps those among the selection (reference 6.7,
14.14), measured before any test expectation is written
(docs/PHASE2-PLAN.md, chunk 5, (b) I).

The method the build order names: turn the selection's points about the
pivot, pin them there and solve; on a failed or conflicting solve take the
diagnosis, drop the constraints it names that cross the selection's
boundary (one that refers to geometry outside the selection, the origin or
an axis, or that holds the selection to the sketch's frame: Horizontal,
Vertical, Fix, a horizontal or vertical distance), never one among the
selection, and solve again until it solves. Measured beside it: the same
loop judged by each constraint's residual after the pinned solve instead of
the diagnosis (PlaneGCS skips a constraint whose parameters are all pinned,
KB A5 and A6, so a diagnosis may not name it).

Cases: a 40 x 20 rectangle drawn as the 2-Point Rectangle draws it
(Horizontal top and bottom, Vertical sides, corner coincidents) with its
width and height dimensioned, one corner joined to the end of an outside
line that is fixed, turned 30 degrees about its centre (expected dropped:
the four Horizontal and Vertical constraints and the joint to the fixed
line; kept: the corner coincidents and both dimensions); the same with the
outside line free (the joint can follow: kept); a straight slot with a
Horizontal centreline and its length and width dimensioned (expected
dropped: the Horizontal only); and Translate of the free case, which
honours every constraint as a drag does and drops nothing.

Stop rule (the build order): a case where the loop does not end, or drops
a constraint among the selection: stop and report.

Results (2026-10-24, this PC; STATUS.md, "Chunk 5 spikes", I): the loop
ends in two rounds (one failed solve, one good) in every case, by the
diagnosis in 0.5 to 0.9 ms and by the residuals in 0.3 to 0.6 ms, and the
two judges drop the same constraints: the rectangle with a fixed outside
line loses its two Horizontals, two Verticals and the joint to the fixed
line (dof 6 after); with the outside line free the joint is kept, the line
follows (dof 8); the slot loses only its Horizontal (dof 3); the turned
points land on the turn within 4.4e-16 mm; nothing is redundant or
conflicting afterwards, and no constraint among the selection is dropped.
The boundary rule needed one correction while measuring: a constraint
that touches nothing selected (the outside line's own Fix, which the
diagnosis names) belongs to the rest and is never dropped; counted as
crossing, the diagnosis loop dropped it and freed the outside line.
Translate drops nothing: pinned, the free case moves exactly (dof 4); with
the outside line fixed the selection slides as a drag does, 15.8 mm short
of the move, every constraint kept. The stop rule is not met.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_move_rotate.py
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
from jjcad.core.sketch.solve import build_backend, solve_sketch, write_back  # noqa: E402
from jjcad.solver.backend import AXES, ORIGIN  # noqa: E402

FRAME_TYPES = ("horizontal", "vertical", "fix", "distance_x", "distance_y")
RESIDUAL = 1e-6
MAX_ROUNDS = 20
RUNS = 7


def items(sketch):
    return {**sketch.constraints, **sketch.dimensions}


def is_boundary(sketch, cid, selection) -> bool:
    """A constraint that touches the selection and either holds it to the frame or reaches outside it. One that
    touches nothing selected (the outside line's own Fix) belongs to the rest and is never dropped."""
    item = items(sketch)[cid]
    inside = [ref for ref in item.refs if ref != ORIGIN and ref not in AXES and sketch.entity_of(ref) in selection]
    if not inside:
        return False
    if item.type in FRAME_TYPES:
        return True
    return len(inside) < len(item.refs)


def selection_points(sketch, selection):
    return [ref for ref in sketch.point_refs() if sketch.entity_of(ref) in selection]


def turned(sketch, selection, pivot, angle):
    c, s = math.cos(angle), math.sin(angle)
    out = {}
    for ref in selection_points(sketch, selection):
        x, y = sketch.point(ref)
        dx, dy = x - pivot[0], y - pivot[1]
        out[ref] = (pivot[0] + c * dx - s * dy, pivot[1] + s * dx + c * dy)
    return out


def pinned_solve(sketch, targets, diagnose: bool):
    backend = build_backend(sketch)
    for ref, (x, y) in targets.items():
        backend.set_point(ref, x, y)
        backend.pin(ref)
    result = backend.solve(probe=False, diagnose=diagnose)
    return backend, result


def residuals(backend):
    """Constraint ID -> its worst equation error at the current parameters."""
    out = {}
    for cid, tags in backend._tags.items():
        out[cid] = max((abs(float(backend._sketch.constraint_error(t))) for t in tags), default=0.0)
    return out


def rotate(sketch, selection, pivot, angle, judge: str):
    """The loop: (dropped IDs, rounds, the backend that solved or None, a note)."""
    sketch = sketch.copy()
    targets = turned(sketch, selection, pivot, angle)
    dropped: list[str] = []
    for rounds in range(1, MAX_ROUNDS + 1):
        backend, result = pinned_solve(sketch, targets, diagnose=(judge == "diagnosis"))
        if judge == "diagnosis":
            if result.status == "ok":
                return dropped, rounds, sketch, backend, ""
            named = list(result.conflicting)
        else:
            res = residuals(backend)
            named = [cid for cid, r in res.items() if r > RESIDUAL]
            if result.status == "ok" and not named:
                return dropped, rounds, sketch, backend, ""
        boundary = [cid for cid in named if cid in items(sketch) and is_boundary(sketch, cid, selection)]
        if not boundary:
            inner = [cid for cid in named if cid in items(sketch)]
            return dropped, rounds, None, None, f"stuck: named {named}, none crossing the boundary (inner {inner})"
        for cid in boundary:
            sketch.remove_constraint(cid)
            dropped.append(cid)
    return dropped, MAX_ROUNDS, None, None, "the loop did not end"


def describe(sketch, cid):
    item = items(sketch)[cid]
    return f"{cid} {item.type} {item.refs}"


# -- the cases ---------------------------------------------------------------------------------------------------------


def rectangle(fixed_outside: bool):
    s = Sketch()
    pts = [(0, 0), (40, 0), (40, 20), (0, 20)]
    lines = [s.add_line(pts[i], pts[(i + 1) % 4]) for i in range(4)]
    for i in range(4):
        s.add_constraint("coincident", [f"{lines[i].id}.end", f"{lines[(i + 1) % 4].id}.start"], badge=False)
    s.add_constraint("horizontal", [lines[0].id])
    s.add_constraint("horizontal", [lines[2].id])
    s.add_constraint("vertical", [lines[1].id])
    s.add_constraint("vertical", [lines[3].id])
    s.add_dimension("distance", [f"{lines[0].id}.start", f"{lines[0].id}.end"], 40)
    s.add_dimension("distance", [f"{lines[1].id}.start", f"{lines[1].id}.end"], 20)
    outside = s.add_line((80, -30), (40, 0))
    s.add_constraint("coincident", [f"{outside.id}.end", f"{lines[1].id}.start"], badge=False)
    if fixed_outside:
        s.add_constraint("fix", [outside.id])
    solve_sketch(s)
    return s, {l.id for l in lines}, (20.0, 10.0)


def slot():
    """A straight slot as the tool draws it (slot_tools.py): two sides, two end arcs, badge-less joints, four
    tangents, equal arcs, a construction centreline from centre to centre, made Horizontal; length and width."""
    s = Sketch()
    c1, c2, r = (0.0, 0.0), (40.0, 0.0), 5.0
    top = s.add_line((0, r), (40, r))
    bottom = s.add_line((40, -r), (0, -r))
    a1 = s.add_arc(c1, r, math.pi / 2, 3 * math.pi / 2)
    a2 = s.add_arc(c2, r, -math.pi / 2, math.pi / 2)
    centre = s.add_line(c1, c2, linetype="construction")
    joints = [(f"{top.id}.end", f"{a2.id}.end"), (f"{a2.id}.start", f"{bottom.id}.start"),
              (f"{bottom.id}.end", f"{a1.id}.end"), (f"{a1.id}.start", f"{top.id}.start")]
    for a, b in joints:
        s.add_constraint("coincident", [a, b], badge=False)
    for line, arc in ((top, a2), (bottom, a2), (bottom, a1), (top, a1)):
        s.add_constraint("tangent", [line.id, arc.id])
    s.add_constraint("equal", [a1.id, a2.id])
    s.add_constraint("coincident", [f"{centre.id}.start", f"{a1.id}.center"], badge=False)
    s.add_constraint("coincident", [f"{centre.id}.end", f"{a2.id}.center"], badge=False)
    s.add_constraint("horizontal", [centre.id])
    s.add_dimension("distance", [f"{centre.id}.start", f"{centre.id}.end"], 40)
    s.add_dimension("radius", [a1.id], r)
    report = solve_sketch(s)
    return s, {top.id, bottom.id, a1.id, a2.id, centre.id}, (20.0, 0.0), report


def run_case(name, sketch, selection, pivot, angle, expect_dropped):
    print(f"  {name}:")
    for judge in ("diagnosis", "residuals"):
        times = []
        for _ in range(RUNS):
            t = time.perf_counter()
            dropped, rounds, solved, backend, note = rotate(sketch, selection, pivot, angle, judge)
            times.append(time.perf_counter() - t)
        inner_dropped = [cid for cid in dropped if not is_boundary(sketch, cid, selection)]  # never, by the loop's rule: checked
        kinds = sorted(items(sketch)[cid].type for cid in dropped)
        line = (f"    by the {judge:9s}: {rounds} round(s), {statistics.median(times) * 1000:6.2f} ms; dropped {kinds}"
                f"{' (' + note + ')' if note else ''}")
        if solved is not None:
            write_back(solved, backend)
            targets = turned(sketch, selection, pivot, angle)
            off = max(math.dist(solved.point(ref), xy) for ref, xy in targets.items())
            report = solve_sketch(solved)
            line += f"; the selection {off:.1e} mm off the turn; afterwards {report.status}, dof {report.dof}, nothing named: {not (report.conflicting or report.redundant)}"
        line += f"; as expected: {kinds == sorted(expect_dropped)}; an inner constraint dropped: {inner_dropped or 'none'}"
        print(line)


def translate(sketch, selection, delta):
    """Translate honours the constraints (a drag's pinned hybrid, KB A6): pin at the moved places and solve; if that
    fails, set the places and solve without pins (the selection slides)."""
    s = sketch.copy()
    targets = {ref: (x + delta[0], y + delta[1]) for ref in selection_points(s, selection) for x, y in [s.point(ref)]}
    backend, result = pinned_solve(s, targets, diagnose=False)
    how = "pinned"
    if result.status != "ok":
        backend = build_backend(s)
        for ref, (x, y) in targets.items():
            backend.set_point(ref, x, y)
        result = backend.solve(probe=False, diagnose=False)
        how = "slid"
    write_back(s, backend)
    off = max(math.dist(s.point(ref), xy) for ref, xy in targets.items())
    report = solve_sketch(s)
    kept = len(items(s)) == len(items(sketch))
    return how, result.status, off, report, kept


def main() -> None:
    print("== Rotate 30 degrees: the constraint-dropping loop ==")
    s, sel, pivot = rectangle(fixed_outside=True)
    run_case("40 x 20 rectangle, a corner joined to a fixed outside line", s, sel, pivot, math.radians(30),
             ["horizontal", "horizontal", "vertical", "vertical", "coincident"])
    s, sel, pivot = rectangle(fixed_outside=False)
    run_case("the same, the outside line free", s, sel, pivot, math.radians(30), ["horizontal", "horizontal", "vertical", "vertical"])
    s, sel, pivot, report = slot()
    print(f"  (the slot as drawn: {report.status}, dof {report.dof}, redundant {report.redundant})")
    run_case("straight slot, Horizontal centreline, length and radius dimensioned", s, sel, pivot, math.radians(30), ["horizontal"])
    print("== Translate (15, 5) of the rectangle, the outside line free: drops nothing ==")
    s, sel, _pivot = rectangle(fixed_outside=False)
    how, status, off, report, kept = translate(s, sel, (15.0, 5.0))
    print(f"  {how}: {status}; the selection {off:.1e} mm off the move; every constraint kept: {kept}; afterwards "
          f"{report.status}, dof {report.dof}")
    s, sel, _pivot = rectangle(fixed_outside=True)
    how, status, off, report, kept = translate(s, sel, (15.0, 5.0))
    print(f"  the outside line fixed: {how}: {status}; the selection {off:.1f} mm short of the move (held by the fixed "
          f"line's joint); every constraint kept: {kept}")


if __name__ == "__main__":
    main()
