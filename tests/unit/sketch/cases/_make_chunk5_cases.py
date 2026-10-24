"""Writes solver cases 141 to 150 (Phase 2 chunk 5 item 2): the shapes Break,
Trim and Extend leave, each built with ``Sketch.split_entity``,
``trim_entity`` or ``extend_entity`` (``core.sketch.modify``) and written as
the backend sees it, with the expectation worked out from the counts in the
comment beside it (a trimmed rectangle keeps its horizontal and vertical
constraints; a broken circle's arcs stay concentric and equal; the pieces of
an arc, a spline and an ellipse solve in place; a tangent and a point on the
curve follow their piece). Run from the repo root inside .venv
(``python tests/unit/sketch/cases/_make_chunk5_cases.py``); it prints each
case's solved result next to the expectation so a wrong expectation is
caught by eye before the test runs."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))

from jjcad.core.sketch.curve_types import make_spline  # noqa: E402
from jjcad.core.sketch.dimensions import solver_value  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.solver.backend import create_backend  # noqa: E402
from tests.unit.sketch.test_solver_cases import load_case  # noqa: E402

CASES: list[dict] = []


def case(name: str, sketch: Sketch, expect: dict) -> None:
    constraints = [{"id": c.id, "type": c.type, "refs": list(c.refs)} for c in sketch.constraints.values()]
    constraints += [{"id": d.id, "type": d.type, "refs": list(d.refs), "value": solver_value(d)} for d in sketch.dimensions.values() if not d.driven]
    CASES.append({"name": name, "entities": [e.to_dict() for e in sketch.entities.values()], "constraints": constraints, "expect": expect})


def rectangle(s: Sketch, w: float = 40.0, h: float = 20.0) -> None:
    """L1 to L4 joined end to end, horizontal and vertical: 16 parameters, 8 + 4 equations, dof 4."""
    corners = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    for i in range(4):
        s.add_line(corners[i], corners[(i + 1) % 4])
    for i in range(4):
        s.add_constraint("coincident", [f"L{i + 1}.end", f"L{(i + 1) % 4 + 1}.start"], badge=False)
    for line_id, kind in (("L1", "horizontal"), ("L2", "vertical"), ("L3", "horizontal"), ("L4", "vertical")):
        s.add_constraint(kind, [line_id])


# 141: the rectangle's bottom broken in two: +4 parameters, -2 the joint, -1 the second Horizontal: dof 4 + 1 = 5
s = Sketch()
rectangle(s)
s.split_entity("L1", [(25.0, 0.0)])
case("141_broken_rectangle_side_keeps_horizontal_on_both_halves", s, {"status": "ok", "dof": 5})

# 142: a fixed vertical line at x = 30 and the bottom trimmed from it to the corner: the corner joint goes with the
# piece, the cut end joined to the fixed line (decision 6 of 2026-10-24); 20 parameters - 4 (Fix) - 6 (three
# corners) - 4 (H, H, V, V) - 1 (the cut end on the line): dof 5, every H and V kept
s = Sketch()
rectangle(s)
s.add_line((30.0, -10.0), (30.0, 30.0))
s.add_constraint("fix", ["L5"])
s.trim_entity("L1", (30.0, 0.0), None)
case("142_trimmed_rectangle_keeps_its_horizontal_and_vertical_constraints", s, {"status": "ok", "dof": 5, "points": {"L1.end": [30.0, 0.0]}})

# 143: a circle with its centre fixed and a 20 mm diameter (dof 0) broken at 60 and 240 degrees: two arcs, 10
# parameters - 4 (two joints) - 2 (the Fix on the first's centre) - 1 (the diameter on the first): dof 3; nothing moves
s = Sketch()
s.add_circle((0.0, 0.0), 10.0)
s.add_constraint("fix", ["C1.center"])
s.add_dimension("diameter", ["C1"], 20.0)
cuts = [(10 * math.cos(a), 10 * math.sin(a)) for a in (math.radians(60), math.radians(240))]
s.split_entity("C1", cuts)
case("143_broken_circle_arcs_stay_concentric_and_equal", s, {"status": "ok", "dof": 3, "points": {"A2.center": [0.0, 0.0], "A1.center": [0.0, 0.0]}, "radius": {"A1": 10.0, "A2": 10.0}})

# 144: an arc broken at its middle: 5 + 5 - 2 (the joint): dof 8
s = Sketch()
s.add_arc((0.0, 0.0), 20.0, 0.2, 2.5)
s.split_entity("A1", [(20 * math.cos(1.35), 20 * math.sin(1.35))])
case("144_broken_arc_halves_joined", s, {"status": "ok", "dof": 8})

# 145: a point on a line at x = 30, the line broken at x = 20: the point goes with the far half; 4 + 4 + 2 - 2 - 1: dof 7
s = Sketch()
s.add_line((0.0, 0.0), (40.0, 0.0))
s.add_point((30.0, 0.0))
s.add_constraint("coincident", ["P1", "L1"])
s.split_entity("L1", [(20.0, 0.0)])
case("145_broken_line_point_on_the_far_half", s, {"status": "ok", "dof": 7, "points": {"P1": [30.0, 0.0]}})

# 146: an arc tangent at a line's end, the line broken at its middle: the tangent goes with the half that keeps the
# end; 4 + 4 + 5 - 2 (the arc's joint) - 2 (the halves' joint) - 1 (the tangent): dof 8
s = Sketch()
s.add_line((0.0, 0.0), (40.0, 0.0))
s.add_arc((40.0, 10.0), 10.0, -math.pi / 2, 0.0)
s.add_constraint("coincident", ["L1.end", "A1.start"], badge=False)
s.add_constraint("tangent", ["L1", "A1"])
s.split_entity("L1", [(20.0, 0.0)])
case("146_broken_line_tangent_goes_with_the_half_keeping_the_end", s, {"status": "ok", "dof": 8})

# 147: a fit-point spline broken inside a span: each piece keeps its own segment's poles (2 per pole), - 2 the joint
s = Sketch()
sp = make_spline(s, [(0.0, 0.0), (10.0, 8.0), (20.0, 0.0), (30.0, -8.0), (40.0, 0.0)])
from jjcad.core.sketch import geometry2d as g2  # noqa: E402

cut = g2.point_at(sp, sp.params[1] + 0.4 * (sp.params[2] - sp.params[1]))
pieces = s.split_entity("S1", [cut]).pieces
poles = sum(len(s.entities[p].poles) for p in pieces)
case("147_broken_spline_pieces_solve_in_place", s, {"status": "ok", "dof": 2 * poles - 2, "points": {f"{pieces[1]}.p0": list(cut)}})

# 148: an ellipse with its half-axis lines (dof 5) broken at its minor and major axis ends: two elliptical arcs, the
# axes held on the first; 7 + 7 + 8 - 4 (centre joints) - 4 (axis ends) - 4 (two joints): dof 10
s = Sketch()
e = s.add_ellipse((0.0, 0.0), 30.0, 15.0, math.radians(30))
ux, uy = math.cos(e.angle), math.sin(e.angle)
major = s.add_line(e.center, (30 * ux, 30 * uy), "construction")
minor = s.add_line(e.center, (-15 * uy, 15 * ux), "construction")
s.add_constraint("coincident", [f"{major.id}.start", "E1.center"], badge=False)
s.add_constraint("coincident", [f"{minor.id}.start", "E1.center"], badge=False)
s.add_constraint("ellipse_major", ["E1", f"{major.id}.end"])
s.add_constraint("ellipse_minor", ["E1", f"{minor.id}.end"])
s.split_entity("E1", [(-15 * uy, 15 * ux), (30 * ux, 30 * uy)])
case("148_broken_ellipse_arcs_with_their_axes", s, {"status": "ok", "dof": 10})

# 149: a circle concentric with a fixed circle, the quarter from 0 to 90 degrees trimmed: one arc, still concentric;
# 5 - 2: dof 3
s = Sketch()
s.add_circle((0.0, 0.0), 10.0)
s.add_circle((0.0, 0.0), 20.0)
s.add_constraint("fix", ["C2"])
s.add_constraint("concentric", ["C1", "C2"])
s.trim_entity("C1", (10.0, 0.0), (0.0, 10.0))
case("149_trimmed_circle_leaves_one_arc_still_concentric", s, {"status": "ok", "dof": 3, "points": {"A2.center": [0.0, 0.0]}})

# 150: a horizontal line from a fixed start extended to a fixed vertical line at x = 50, its end joined to that line
# (decision 6 of 2026-10-24): 4 - 2 (Fix) - 1 (H) - 1 (the end on the line): dof 0, and the end stays where Extend put it
s = Sketch()
s.add_line((0.0, 0.0), (30.0, 0.0))
s.add_constraint("horizontal", ["L1"])
s.add_constraint("fix", ["L1.start"])
s.add_line((50.0, -10.0), (50.0, 10.0))
s.add_constraint("fix", ["L2"])
s.extend_entity("L1", "end", (50.0, 0.0))
case("150_extended_line_keeps_its_horizontal", s, {"status": "ok", "dof": 0, "points": {"L1.end": [50.0, 0.0]}})


def main() -> None:
    for c in CASES:
        backend = create_backend()
        load_case(backend, c)
        result = backend.solve()
        expect = c["expect"]
        flag = "" if (result.status, result.dof, result.redundant, result.conflicting) == (expect["status"], expect["dof"], expect.get("redundant", []), expect.get("conflicting", [])) else "   <-- MISMATCH"
        print(f"{c['name']}: {result.status} dof {result.dof} (expected {expect['dof']}) redundant {result.redundant} conflicting {result.conflicting} ({result.seconds * 1000:.2f} ms){flag}")
        (HERE / f"{c['name']}.json").write_text(json.dumps(c, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
