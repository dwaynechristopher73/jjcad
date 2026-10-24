"""Writes ``sketch_v5.jjcad``: the schema 4 sample's sketch (``make_sketch_v4.build_sketch``:
a rectangle with a corner on the origin held by a Fix, a tangent arc, a circle, a
point, four dimensions, an ellipse and a line from the origin) with that line's
start joined to the sketch origin (schema 5), two arcs mirrored about a fixed
vertical construction line by a Symmetric constraint, and a fit-point spline,
saved by the schema version 5 code. Schema 6 (Phase 2 chunk 5 item 2) adds
``Constraint.params``, empty for every constraint type that exists; a schema 5
file has none, so the migration test opens it through ``migrate_v5_to_v6`` and
checks that it regenerates the same sketch with every constraint's ``params``
empty. Run from the repo root inside .venv at a commit whose ``SCHEMA_VERSION``
is 5 (``python tests/data/make_sketch_v5.py``); it refuses to run at any other."""

from __future__ import annotations

import math
import sys
from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sample import sample_document
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Sketch
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("sketch_v5.jjcad")


def build_sketch() -> Sketch:
    sys.path.insert(0, str(Path(__file__).parent))
    try:
        from make_sketch_v4 import build_sketch as build_v4
    finally:
        sys.path.remove(str(Path(__file__).parent))
    sketch = build_v4()
    sketch.add_constraint("coincident", ["origin", "L5.start"], badge=False)
    axis = sketch.add_line((-40.0, -30.0), (-40.0, 30.0), linetype="construction")
    sketch.add_constraint("fix", [axis.id])
    first = sketch.add_arc((-55.0, 5.0), 8.0, math.radians(20.0), math.radians(110.0))
    second = sketch.add_arc((-25.0, 5.0), 8.0, math.radians(70.0), math.radians(160.0))
    sketch.add_constraint("symmetric", [first.id, second.id, axis.id])
    make_spline(sketch, [(-60.0, -40.0), (-45.0, -32.0), (-30.0, -42.0), (-15.0, -35.0)])
    return sketch


def main() -> None:
    if fileformat.SCHEMA_VERSION != 5:
        raise SystemExit(f"This script writes a schema 5 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    import jjcad

    print(f"jjcad imported from {jjcad.__file__}")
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
