"""Writes ``pattern_copies.json`` (Phase 2 chunk 5 item 7): the copies three patterns make, as the model writes
them, so a change to the layout rules (decisions 20, 26, 27 and 31) is a deliberate commit. Run from the repo root
inside .venv (``python tests/golden/sketch/_make_pattern_goldens.py``); ``test_pattern_goldens.py`` remakes each case
and compares coordinate by coordinate to 1e-6 mm."""

from __future__ import annotations

import json
import math
from pathlib import Path

from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.pattern import default_params, members, pattern_entities

HERE = Path(__file__).resolve().parent
OUT = HERE / "pattern_copies.json"


def _rect(q1, q2, d1, d2, distance_type="spacing", line1=None, sym1=False, sym2=False):
    p = default_params("rectangular")
    p["distance_type"] = distance_type
    p["direction1"].update(quantity=q1, distance=d1, line=line1, symmetric=sym1)
    p["direction2"].update(quantity=q2, distance=d2, symmetric=sym2)
    return p


def _circ(q, spacing="full", angle=math.radians(90.0), center="origin"):
    p = default_params("circular")
    p.update(quantity=q, spacing=spacing, angle=angle, center=center)
    return p


def circle_and_line_3x2(s: Sketch) -> tuple[str, list[str], dict]:
    c = s.add_circle((10.0, 5.0), 4.0)
    line = s.add_line((0.0, 0.0), (8.0, 3.0))
    return "rectangular", [c.id, line.id], _rect(3, 2, 20.0, 15.0)


def arc_6_about_the_origin(s: Sketch) -> tuple[str, list[str], dict]:
    a = s.add_arc((30.0, 0.0), 5.0, 0.3, 2.0)
    return "circular", [a.id], _circ(6)


def spline_along_a_line_symmetric(s: Sketch) -> tuple[str, list[str], dict]:
    sp = make_spline(s, [(10.0, 10.0), (15.0, 14.0), (20.0, 9.0), (26.0, 13.0)])
    line = s.add_line((0.0, -10.0), (30.0, 5.0))
    return "rectangular", [sp.id], _rect(4, 3, 30.0, 20.0, "extent", line1=line.id, sym1=True, sym2=True)


def ellipse_symmetric_over_90(s: Sketch) -> tuple[str, list[str], dict]:
    e = s.add_ellipse((30.0, 20.0), 6.0, 3.0, 0.2)
    return "circular", [e.id], _circ(4, "symmetric", math.radians(-90.0))


CASES = {
    "circle_and_line_3x2_spacing": circle_and_line_3x2,
    "arc_6_full_about_the_origin": arc_6_about_the_origin,
    "spline_4x3_symmetric_extent_along_a_picked_line": spline_along_a_line_symmetric,
    "ellipse_4_symmetric_over_minus_90": ellipse_symmetric_over_90,
}


def make_entry(name: str) -> dict:
    s = Sketch()
    kind, ids, params = CASES[name](s)
    result = pattern_entities(s, kind, ids, params)
    seeds, instances, _extras = members(s.constraints[result.constraint_id])
    return {"seeds": seeds, "instances": [{"index": index, "copies": [s.entities[c].to_dict() for c in ids_made]} for index, ids_made in instances]}


def main() -> None:
    data = {name: make_entry(name) for name in CASES}
    OUT.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    for name, entry in data.items():
        print(f"{name}: {len(entry['instances'])} instances of {len(entry['seeds'])} seed(s)")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
