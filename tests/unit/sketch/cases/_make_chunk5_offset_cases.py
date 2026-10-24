"""Writes solver cases 151 to 156 (Phase 2 chunk 5 item 5): the offset link as the backend sees it, each built
with ``core.sketch.offset.offset_entities`` and written with the link's ``params``, the expectation worked out
from the counts in the comment beside it (a closed loop's copy adds the shared distance alone, which the offset
dimension fixes; an open chain's ends are held on the normals through the source's ends; a tangent chain's
joints are held on the normals through the source joints, nothing redundant). Run from the repo root inside
.venv (``python tests/unit/sketch/cases/_make_chunk5_offset_cases.py``); it prints each case's solved result next
to the expectation so a wrong expectation is caught by eye before the test runs."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))

from jjcad.core.sketch.dimensions import solver_value  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.offset import offset_entities  # noqa: E402
from jjcad.solver.backend import create_backend  # noqa: E402
from tests.golden.sketch.offset_shapes import bracket  # noqa: E402
from tests.unit.sketch.cases._make_chunk5_cases import rectangle  # noqa: E402
from tests.unit.sketch.test_solver_cases import load_case  # noqa: E402

CASES: list[dict] = []


def case(name: str, sketch: Sketch, expect: dict) -> None:
    constraints = []
    for c in sketch.constraints.values():
        entry = {"id": c.id, "type": c.type, "refs": list(c.refs)}
        if c.params:
            entry["params"] = dict(c.params)
        constraints.append(entry)
    constraints += [{"id": d.id, "type": d.type, "refs": list(d.refs), "value": solver_value(d)} for d in sketch.dimensions.values() if not d.driven]
    CASES.append({"name": name, "entities": [e.to_dict() for e in sketch.entities.values()], "constraints": constraints, "expect": expect})


# 151: the rectangle (dof 4) offset outward by 5 with its dimension: 4 copy lines (16) + the distance (1) against
# 4 x (parallel + distance) + 4 corners x 2 = 16 and the dimension: dof 4 + 0; the copy's corners exact
s = Sketch()
rectangle(s)
offset_entities(s, "L1", 5.0, 1)
case("151_rectangle_offset_outward_with_its_dimension", s, {"status": "ok", "dof": 4, "points": {"L5.start": [-5.0, -5.0], "L5.end": [45.0, -5.0], "L7.start": [45.0, 25.0], "L7.end": [-5.0, 25.0]}})

# 152: the same without the dimension: the distance is free: dof 5
s = Sketch()
rectangle(s)
offset_entities(s, "L1", 5.0, 1, dimension=False)
case("152_rectangle_offset_without_its_dimension_frees_the_distance", s, {"status": "ok", "dof": 5})

# 153: an open L of two lines (8 - 2 = dof 6) offset by 4: 2 copies (8) + 1 against 2 x 2 + a corner (2) + two open
# ends (2) = 8, and the dimension: dof 6; the copy's ends on the normals through the source's ends
s = Sketch()
s.add_line((0.0, 0.0), (40.0, 0.0))
s.add_line((40.0, 0.0), (40.0, 30.0))
s.add_constraint("coincident", ["L1.end", "L2.start"], badge=False)
offset_entities(s, "L1", 4.0, 1)
case("153_open_chain_offset_holds_its_ends_on_the_source_ends_normals", s, {"status": "ok", "dof": 6, "points": {"L3.start": [0.0, -4.0], "L3.end": [44.0, -4.0], "L4.start": [44.0, -4.0], "L4.end": [44.0, 30.0]}})

# 154: a fixed circle R10 offset outward by 3: the copy (3) + 1 against concentric (2) + the radius (1) and the
# dimension: dof 0, the copy's centre on the source's
s = Sketch()
s.add_circle((0.0, 0.0), 10.0)
s.add_constraint("fix", ["C1"])
offset_entities(s, "C1", 3.0, 1)
case("154_fixed_circle_offset_outward_is_fully_determined", s, {"status": "ok", "dof": 0, "points": {"C2.center": [0.0, 0.0]}})

# 155: the bracket with Tangents at its four line-arc joints (dof 12) offset outward by 3: nothing redundant at the
# tangent joints (held on the radius through the source joint), dof 12; the first copy's corners exact
s = Sketch()
bracket(s, tangents=True)
offset_entities(s, "L1", 3.0, 1)
case("155_tangent_bracket_offset_keeps_its_dof_with_nothing_redundant", s, {"status": "ok", "dof": 12, "points": {"L6.start": [-3.0, -3.0], "L6.end": [63.0, -3.0]}})

# 156: the rectangle offset on both sides (Two Sides): two links, two dimensions: dof 4
s = Sketch()
rectangle(s)
offset_entities(s, "L1", 5.0, 1)
offset_entities(s, "L1", 5.0, -1)
case("156_rectangle_offset_on_both_sides", s, {"status": "ok", "dof": 4, "points": {"L9.start": [5.0, 5.0], "L9.end": [35.0, 5.0]}})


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
