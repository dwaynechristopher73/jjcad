"""Writes ``sketch_v4.jjcad``: the schema 3 sample's sketch (``make_sketch_v3.build_sketch``:
a rectangle whose first corner sits on the sketch origin, held there by a Fix,
a tangent arc, a circle, a point and four dimensions) with an ellipse and a
line drawn from the origin to (-20, 15), saved by the schema version 4 code.
Schema 5 (Phase 2 chunk 4 session 4g, fix 6) adds the sketch origin as a
point reference; a schema 4 file has none, so the migration test opens it
through ``migrate_v4_to_v5`` and checks that nothing changes: the points at
the origin stay as they were, joined to nothing new. Run from the repo root
inside .venv at a commit whose ``SCHEMA_VERSION`` is 4
(``python tests/data/make_sketch_v4.py``); it refuses to run at any other."""

from __future__ import annotations

import math
import sys
from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sample import sample_document
from jjcad.core.sketch.model import Sketch
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("sketch_v4.jjcad")


def build_sketch() -> Sketch:
    sys.path.insert(0, str(Path(__file__).parent))
    try:
        from make_sketch_v3 import build_sketch as build_v3
    finally:
        sys.path.remove(str(Path(__file__).parent))
    sketch = build_v3()
    sketch.add_ellipse((60.0, -20.0), 12.0, 6.0, math.radians(30.0))
    sketch.add_line((0.0, 0.0), (-20.0, 15.0))
    return sketch


def main() -> None:
    if fileformat.SCHEMA_VERSION != 4:
        raise SystemExit(f"This script writes a schema 4 file; the code is at schema {fileformat.SCHEMA_VERSION}")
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
