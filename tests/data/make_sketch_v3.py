"""Writes ``sketch_v3.jjcad``: the Phase 0 sample part with a user parameter
``width`` and a sketch on XY holding a rectangle (chained, horizontal and
vertical sides), a tangent arc off its top-right corner, a circle and a
point, dimensioned by a value, an expression of ``width``, an angle with its
quadrant and a diameter, saved by the schema version 3 code. The migration
test opens it through ``migrate_v3_to_v4`` and checks that it regenerates
the same sketch (schema 4, Phase 2 chunk 4 item 3, adds entity types,
composite constraints, the sweep dimension and dimension names; nothing in
a schema 3 file changes). Run from the repo root inside .venv at a commit
whose ``SCHEMA_VERSION`` is 3 (``python tests/data/make_sketch_v3.py``); it
refuses to run at any other."""

from __future__ import annotations

import math
from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sample import sample_document
from jjcad.core.sketch.model import Sketch
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("sketch_v3.jjcad")


def build_sketch() -> Sketch:
    sketch = Sketch({"kind": "origin", "name": "XY"})
    corners = [(0.0, 0.0), (40.0, 0.0), (40.0, 25.0), (0.0, 25.0)]
    for i in range(4):
        sketch.add_line(corners[i], corners[(i + 1) % 4])
    for i in range(4):
        sketch.add_constraint("coincident", [f"L{i + 1}.end", f"L{(i + 1) % 4 + 1}.start"], badge=False)
    sketch.add_constraint("horizontal", ["L1"])
    sketch.add_constraint("horizontal", ["L3"])
    sketch.add_constraint("vertical", ["L2"])
    sketch.add_constraint("vertical", ["L4"])
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_arc((50.0, 25.0), 10.0, math.pi, math.pi / 2)  # leaves the corner (40, 25) going up and over
    sketch.add_constraint("coincident", ["L2.end", "A1.start"], badge=False)
    sketch.add_constraint("tangent", ["L2", "A1"])
    sketch.add_circle((20.0, 12.5), 4.0)
    sketch.add_point((-10.0, -10.0))
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0, expr="width", dimension_id="d1")
    sketch.add_dimension("distance", ["L2.start", "L2.end"], 25.0, dimension_id="d2")
    sketch.add_dimension("diameter", ["C1"], 8.0, dimension_id="d3")
    sketch.add_dimension("angle", ["L1", "L4"], 90.0, driven=True, dimension_id="d4", quadrant=1)
    return sketch


def main() -> None:
    if fileformat.SCHEMA_VERSION != 3:
        raise SystemExit(f"This script writes a schema 3 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    document = sample_document(registry)
    document.parameters["width"] = {"expr": "40", "value": 40.0, "unit": "mm", "comment": "the plate"}
    document.features.append(SketchFeature("Sketch1", build_sketch().to_params()))
    document.note_dimension_ids()
    document.regenerate()
    fileformat.save(document, OUT)
    print(f"wrote {OUT}: {document.sketches['Sketch1'].report.label('Sketch1')}, parameters {list(document.parameters)}")


if __name__ == "__main__":
    main()
