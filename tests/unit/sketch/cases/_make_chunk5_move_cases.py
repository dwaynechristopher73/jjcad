"""Writes solver cases 178 and 179 (Phase 2 chunk 5 item 9): what Move/Copy's Rotate leaves behind, each built by
``core.sketch.move.move_entities`` turning the selection 30 degrees about its centre (spike I's two cases, measured
2026-10-24): a straight slot whose Horizontal centreline is the one constraint the turn forbids, and a dimensioned
rectangle with a corner joined to a fixed outside line, which loses its two Horizontals, two Verticals and that
joint and keeps its corner joints and both dimensions. The expectation is the turned geometry solved as it stands
(nothing redundant, nothing conflicting, the spike's dof). Run from the repo root inside .venv
(``python tests/unit/sketch/cases/_make_chunk5_move_cases.py``); it prints each case's solved result next to the
expectation so a wrong expectation is caught by eye before the test runs.

Item M-R33 (decision 574 (b), S309): the module does no work at its import. ``tests/unit/sketch/test_move.py`` imports
its two builders while it is collected, and the Rotate the cases are made by ran then (``rotated`` reaching
``relocate.settle``), which marked those functions ``<import>`` in the gate's reach record. The cases are built when a
test or this script asks for them (``cases``), and every ``jjcad`` module is imported inside the function that needs
it, so importing this file imports no ``jjcad`` module and runs no ``jjcad`` function."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jjcad.core.sketch.model import Sketch

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
TURN = math.radians(30)


def straight_slot(s: Sketch, c1=(0.0, 0.0), c2=(40.0, 0.0), r: float = 5.0) -> list[str]:
    """A straight slot as the Slot tool draws it (spike I), lying along X from ``c1`` to ``c2``: two sides, two
    half-turn caps, badge-less joints, four tangents, equal caps, a construction centreline from centre to centre
    made Horizontal, its length and a cap's radius dimensioned (dof 3: the position and the direction less the
    Horizontal)."""
    top = s.add_line((c1[0], c1[1] + r), (c2[0], c2[1] + r))
    bottom = s.add_line((c2[0], c2[1] - r), (c1[0], c1[1] - r))
    a1 = s.add_arc(c1, r, math.pi / 2, 3 * math.pi / 2)
    a2 = s.add_arc(c2, r, -math.pi / 2, math.pi / 2)
    centre = s.add_line(c1, c2, linetype="construction")
    for a, b in ((f"{top.id}.end", f"{a2.id}.end"), (f"{a2.id}.start", f"{bottom.id}.start"), (f"{bottom.id}.end", f"{a1.id}.end"), (f"{a1.id}.start", f"{top.id}.start")):
        s.add_constraint("coincident", [a, b], badge=False)
    for line, arc in ((top, a2), (bottom, a2), (bottom, a1), (top, a1)):
        s.add_constraint("tangent", [line.id, arc.id])
    s.add_constraint("equal", [a1.id, a2.id])
    s.add_constraint("coincident", [f"{centre.id}.start", f"{a1.id}.center"], badge=False)
    s.add_constraint("coincident", [f"{centre.id}.end", f"{a2.id}.center"], badge=False)
    s.add_constraint("horizontal", [centre.id])
    s.add_dimension("distance", [f"{centre.id}.start", f"{centre.id}.end"], math.dist(c1, c2))
    s.add_dimension("radius", [a1.id], r)
    return [top.id, bottom.id, a1.id, a2.id, centre.id]


def dimensioned_rectangle(s: Sketch) -> list[str]:
    """Spike I's 40 x 20 rectangle as the 2-Point Rectangle draws it, its width and height dimensioned, one corner
    joined to the end of a fixed outside line (L5)."""
    pts = [(0.0, 0.0), (40.0, 0.0), (40.0, 20.0), (0.0, 20.0)]
    lines = [s.add_line(pts[i], pts[(i + 1) % 4]) for i in range(4)]
    for i in range(4):
        s.add_constraint("coincident", [f"{lines[i].id}.end", f"{lines[(i + 1) % 4].id}.start"], badge=False)
    s.add_constraint("horizontal", [lines[0].id])
    s.add_constraint("horizontal", [lines[2].id])
    s.add_constraint("vertical", [lines[1].id])
    s.add_constraint("vertical", [lines[3].id])
    s.add_dimension("distance", [f"{lines[0].id}.start", f"{lines[0].id}.end"], 40.0)
    s.add_dimension("distance", [f"{lines[1].id}.start", f"{lines[1].id}.end"], 20.0)
    outside = s.add_line((80.0, -30.0), (40.0, 0.0))
    s.add_constraint("coincident", [f"{outside.id}.end", f"{lines[1].id}.start"], badge=False)
    s.add_constraint("fix", [outside.id])
    return [line.id for line in lines]


def rotated(build) -> tuple[Sketch, list[str]]:
    from jjcad.core.sketch.model import Sketch
    from jjcad.core.sketch.move import MoveSpec, move_entities
    from jjcad.core.sketch.solve import solve_sketch

    s = Sketch()
    ids = build(s)
    solve_sketch(s)
    result = move_entities(s, ids, MoveSpec("rotate", angle=TURN))
    return s, result.removed


def points_of(s: Sketch, refs) -> dict[str, list[float]]:
    return {ref: [round(v, 9) for v in s.point(ref)] for ref in refs}


def record(name: str, sketch: Sketch, expect: dict) -> dict:
    """One solver case as the offset maker's ``case`` writes it (``_make_chunk5_offset_cases.py``), returned instead of
    collected: each constraint with its params, each dimension that drives with its solver value."""
    from jjcad.core.sketch.dimensions import solver_value

    constraints = []
    for c in sketch.constraints.values():
        entry = {"id": c.id, "type": c.type, "refs": list(c.refs)}
        if c.params:
            entry["params"] = dict(c.params)
        constraints.append(entry)
    constraints += [{"id": d.id, "type": d.type, "refs": list(d.refs), "value": solver_value(d)} for d in sketch.dimensions.values() if not d.driven]
    return {"name": name, "entities": [e.to_dict() for e in sketch.entities.values()], "constraints": constraints, "expect": expect}


def made() -> list[tuple[dict, list[str]]]:
    """Solver cases 178 and 179, each with the constraints its Rotate removed, built now."""
    # 178: the slot turned 30 degrees about its centre: the Horizontal on the centreline goes (the one constraint the
    # turn forbids), the joints, the four tangents, the Equal and both dimensions stay: dof 3, the turned ends exact
    slot, slot_removed = rotated(straight_slot)
    slot_case = record(
        "178_rotated_slot_keeps_everything_but_its_horizontal",
        slot,
        {"status": "ok", "dof": 3, "points": points_of(slot, ["L1.start", "L1.end", "L2.start", "L2.end", "A1.center", "A1.start", "L3.start", "L3.end"])},
    )
    # 179: the dimensioned rectangle turned 30 degrees about its centre with the outside line fixed: the two Horizontals,
    # the two Verticals and the joint to the fixed line go, the corner joints and both dimensions stay: dof 6 (spike I)
    rect, rect_removed = rotated(dimensioned_rectangle)
    rect_case = record(
        "179_rotated_dimensioned_rectangle_keeps_its_joints_and_dimensions",
        rect,
        {"status": "ok", "dof": 6, "points": points_of(rect, ["L1.start", "L1.end", "L2.end", "L3.end", "L5.start", "L5.end"])},
    )
    return [(slot_case, slot_removed), (rect_case, rect_removed)]


def cases() -> list[dict]:
    """Solver cases 178 and 179 as ``main`` writes them to ``cases/``, built when a test asks (item M-R33)."""
    return [case for case, _removed in made()]


def main() -> None:
    from jjcad.solver.backend import create_backend
    from tests.unit.sketch.test_solver_cases import load_case

    for c, removed in made():
        print(f"{c['name'][:3]} removed:", removed)
        backend = create_backend()
        load_case(backend, c)
        result = backend.solve()
        expect = c["expect"]
        flag = "" if (result.status, result.dof, result.redundant, result.conflicting) == (expect["status"], expect["dof"], expect.get("redundant", []), expect.get("conflicting", [])) else "   <-- MISMATCH"
        points = {ref: tuple(round(v, 9) for v in backend.point(ref)) for ref in expect.get("points", {})}
        print(f"{c['name']}: {result.status} dof {result.dof} (expected {expect['dof']}) redundant {result.redundant} conflicting {result.conflicting} {points} ({result.seconds * 1000:.2f} ms){flag}")
        (HERE / f"{c['name']}.json").write_text(json.dumps(c, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.path.insert(0, str(REPO))
    main()
