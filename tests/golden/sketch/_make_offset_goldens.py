"""Writes the offset golden files (Phase 2 chunk 5 item 5; the ROADMAP's Phase 2 golden test):
``offset_bracket.json`` (the bracket at +3, -3, +0.5 and +4 mm), ``offset_card_holder.json`` (the card holder
at the same four) and ``offset_self_intersecting.json`` (the dumbbell inward by 1.5, the card holder inward by
8, the 20 x 10 rectangle inward by 4: results Clipper2's union cleans). Each entry holds the source entities,
the copies with every coordinate rounded to 1e-6 mm, the copies' joints, the link's params and the dimension's
value. ``test_offset_goldens.py`` makes the same offsets and compares; changing a golden is a deliberate commit
that says so. Run from the repo root inside .venv: ``python tests/golden/sketch/_make_offset_goldens.py``."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))

from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.offset import offset_entities  # noqa: E402
from tests.golden.sketch.offset_shapes import bracket, card_holder, dumbbell, rectangle  # noqa: E402

CASES = {
    "offset_bracket.json": [("bracket", bracket, d, 1 if d > 0 else -1) for d in (3.0, -3.0, 0.5, 4.0)],
    "offset_card_holder.json": [("card_holder", card_holder, d, 1 if d > 0 else -1) for d in (3.0, -3.0, 0.5, 4.0)],
    "offset_self_intersecting.json": [("dumbbell", dumbbell, -1.5, -1), ("card_holder", card_holder, -8.0, -1), ("rectangle_20x10", rectangle, -4.0, -1)],
}


def _rounded(value):
    if isinstance(value, float):
        return round(value, 6) + 0.0  # no -0.0
    if isinstance(value, list):
        return [_rounded(v) for v in value]
    if isinstance(value, dict):
        return {k: _rounded(v) for k, v in value.items()}
    return value


def make_entry(name: str, builder, distance: float, side: int) -> dict:
    sketch = Sketch()
    ids = builder(sketch)
    result = offset_entities(sketch, ids[0], abs(distance), side)
    link = sketch.constraints[result.constraint_id]
    joints = sorted(sorted(c.refs) for c in sketch.constraints.values() if c.type == "coincident" and all(r.partition(".")[0] in result.copies for r in c.refs))
    return {
        "name": name, "distance": abs(distance), "side": side,
        "source": _rounded([sketch.entities[i].to_dict() for i in ids]),
        "copies": _rounded([sketch.entities[i].to_dict() for i in result.copies]),
        "joints": joints,
        "params": _rounded(dict(link.params)),
        "dimension": _rounded(sketch.dimensions[result.dimension_id].value),
    }


def main() -> None:
    for filename, cases in CASES.items():
        entries = [make_entry(*case) for case in cases]
        (HERE / filename).write_text(json.dumps(entries, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {filename}: " + "; ".join(f"{e['name']} {e['side'] * e['distance']:+g} mm, {len(e['copies'])} copies" for e in entries))


if __name__ == "__main__":
    main()
