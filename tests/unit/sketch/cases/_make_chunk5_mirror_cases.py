"""Writes solver cases 157 to 166 (Phase 2 chunk 5 item 6): Mirror's Symmetry pairs as the backend sees them, each
built with ``core.sketch.mirror.mirror_entities`` about a fixed construction line at x = 60, the expectation the
original's dof alone (the copy adds none of its own: every form gives exactly the copy's freedoms as equations;
decision 1's arc form at a half-turn, the copies' joints cleared while the Symmetries imply them). Run from the repo
root inside .venv (``python tests/unit/sketch/cases/_make_chunk5_mirror_cases.py``); it prints each case's solved
result next to the expectation so a wrong expectation is caught by eye before the test runs."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))

from jjcad.core.sketch.curve_types import make_spline  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.mirror import mirror_entities  # noqa: E402
from jjcad.solver.backend import create_backend  # noqa: E402
from tests.unit.sketch.cases._make_chunk5_offset_cases import CASES, case  # noqa: E402
from tests.unit.sketch.test_solver_cases import load_case  # noqa: E402

CASES.clear()  # the offset maker's cases are its own


def mirrored(build) -> Sketch:
    """A fixed vertical construction line at x = 60 (L1, dof 0), the objects ``build`` draws, mirrored about it."""
    s = Sketch()
    axis = s.add_line((60.0, -40.0), (60.0, 40.0), linetype="construction")
    s.add_constraint("fix", [axis.id])
    ids = build(s)
    mirror_entities(s, ids, axis.id)
    return s


def slot(s: Sketch) -> list[str]:
    """A straight slot of two lines and two half-turn caps, joined and tangent (dof 6)."""
    l1 = s.add_line((10.0, 0.0), (40.0, 0.0))
    a1 = s.add_arc((40.0, 5.0), 5.0, -math.pi / 2, math.pi / 2)
    l2 = s.add_line((40.0, 10.0), (10.0, 10.0))
    a2 = s.add_arc((10.0, 5.0), 5.0, math.pi / 2, 3 * math.pi / 2)
    for p, q in ((f"{l1.id}.end", f"{a1.id}.start"), (f"{a1.id}.end", f"{l2.id}.start"), (f"{l2.id}.end", f"{a2.id}.start"), (f"{a2.id}.end", f"{l1.id}.start")):
        s.add_constraint("coincident", [p, q], badge=False)
    for x, y in ((l1, a1), (a1, l2), (l2, a2), (a2, l1)):
        s.add_constraint("tangent", [x.id, y.id])
    return [l1.id, a1.id, l2.id, a2.id]


def triangle(s: Sketch) -> list[str]:
    a, b, c = s.add_line((10.0, 0.0), (40.0, 0.0)), s.add_line((40.0, 0.0), (40.0, 20.0)), s.add_line((40.0, 20.0), (10.0, 0.0))
    for p, q in ((f"{a.id}.end", f"{b.id}.start"), (f"{b.id}.end", f"{c.id}.start"), (f"{c.id}.end", f"{a.id}.start")):
        s.add_constraint("coincident", [p, q], badge=False)
    return [a.id, b.id, c.id]


# 157: a free line (4) mirrored: its copy's two ends each the mirror of one end: dof 4, the copy's start at x = 110
case("157_mirrored_line_adds_no_freedom", mirrored(lambda s: [s.add_line((10.0, 0.0), (40.0, 15.0)).id]),
     {"status": "ok", "dof": 4, "points": {"L3.start": [110.0, 0.0], "L3.end": [80.0, 15.0]}})
# 158: a circle (3): the centres mirrored and an equal radius: dof 3
case("158_mirrored_circle_adds_no_freedom", mirrored(lambda s: [s.add_circle((20.0, 5.0), 6.0).id]),
     {"status": "ok", "dof": 3, "points": {"C2.center": [100.0, 5.0]}})
# 159: a half-turn arc (5): decision 1's form (centres, one end pair, a shared sweep) is clean at 180 degrees: dof 5
case("159_mirrored_half_turn_arc_adds_no_freedom", mirrored(lambda s: [s.add_arc((20.0, 0.0), 10.0, -math.pi / 2, math.pi / 2).id]),
     {"status": "ok", "dof": 5, "points": {"A2.center": [100.0, 0.0], "A2.start": [100.0, 10.0], "A2.end": [100.0, -10.0]}})
# 160: a straight slot (6) mirrored with its four joints copied: the copy's joints cleared while the Symmetries imply
# them, nothing redundant at the half-turn caps: dof 6
case("160_mirrored_slot_with_its_joints_adds_no_freedom", mirrored(slot), {"status": "ok", "dof": 6})
# 161: a joined triangle (6) mirrored with its joints: dof 6
case("161_mirrored_joined_triangle_adds_no_freedom", mirrored(triangle), {"status": "ok", "dof": 6, "points": {"L5.start": [110.0, 0.0]}})
# 162: an ellipse (5): centre and focus mirrored, an equal minor radius: dof 5
case("162_mirrored_ellipse_adds_no_freedom", mirrored(lambda s: [s.add_ellipse((25.0, 5.0), 12.0, 6.0, 0.4).id]),
     {"status": "ok", "dof": 5, "points": {"E2.center": [95.0, 5.0]}})
# 163: an elliptical arc (7): centre, focus, one end pair and a shared sweep: dof 7
case("163_mirrored_elliptical_arc_adds_no_freedom", mirrored(lambda s: [s.add_ellipse_arc((25.0, 5.0), 12.0, 6.0, 0.4, 0.2, 2.5).id]),
     {"status": "ok", "dof": 7})
# 164: an open fit-point spline of four points (2 x 4 + 4 = 12) mirrored pole for pole: dof 12
case("164_mirrored_spline_pole_for_pole_adds_no_freedom", mirrored(lambda s: [make_spline(s, [(0.0, 0.0), (15.0, 12.0), (30.0, 4.0), (45.0, 10.0)]).id]),
     {"status": "ok", "dof": 12, "points": {"S2.p0": [120.0, 0.0], "S2.p3": [75.0, 10.0]}})
# 165: a text's frame (4) mirrored by its two corners: dof 4
case("165_mirrored_text_by_its_corners_adds_no_freedom", mirrored(lambda s: [s.add_text((10.0, 0.0), (40.0, 10.0), "JJ").id]),
     {"status": "ok", "dof": 4, "points": {"T2.corner": [110.0, 0.0], "T2.opposite": [80.0, 10.0]}})
# 166: a point (2): dof 2
case("166_mirrored_point_adds_no_freedom", mirrored(lambda s: [s.add_point((20.0, 7.0)).id]),
     {"status": "ok", "dof": 2, "points": {"P2": [100.0, 7.0]}})


def main() -> None:
    for c in CASES:
        backend = create_backend()
        load_case(backend, c)
        result = backend.solve()
        expect = c["expect"]
        flag = "" if (result.status, result.dof, result.redundant, result.conflicting) == (expect["status"], expect["dof"], expect.get("redundant", []), expect.get("conflicting", [])) else "   <-- MISMATCH"
        points = {ref: tuple(round(v, 9) for v in backend.point(ref)) for ref in expect.get("points", {})}
        print(f"{c['name']}: {result.status} dof {result.dof} (expected {expect['dof']}) redundant {result.redundant} conflicting {result.conflicting} {points} ({result.seconds * 1000:.2f} ms){flag}")
        (HERE / f"{c['name']}.json").write_text(json.dumps(c, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
