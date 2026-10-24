"""Writes ``sketch_v6.jjcad``: the schema 5 sample's sketch (``make_sketch_v5.build_sketch``)
plus an ellipse broken into two elliptical arcs (``ellipse_arc``, the entity type
schema 6 added in Phase 2 chunk 5 item 2), saved by the schema version 6 code.
Schema 7 (chunk 5 item 5) lets a dimension refer to an offset link (a constraint
ID) as the offset distance does; a schema 6 file has no such reference, so the
migration test opens it through ``migrate_v6_to_v7`` and checks that it
regenerates the same sketch. Run from the repo root inside .venv at a commit
whose ``SCHEMA_VERSION`` is 6 (``python tests/data/make_sketch_v6.py``); it
refuses to run at any other."""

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

OUT = Path(__file__).with_name("sketch_v6.jjcad")


def build_sketch() -> Sketch:
    sys.path.insert(0, str(Path(__file__).parent))
    try:
        from make_sketch_v5 import build_sketch as build_v5
    finally:
        sys.path.remove(str(Path(__file__).parent))
    sketch = build_v5()
    ellipse = sketch.add_ellipse((60.0, -40.0), 12.0, 6.0, math.radians(30.0))
    ux, uy = math.cos(math.radians(30.0)), math.sin(math.radians(30.0))
    sketch.split_entity(ellipse.id, [(60.0 + 12.0 * ux, -40.0 + 12.0 * uy), (60.0 - 12.0 * ux, -40.0 - 12.0 * uy)])
    return sketch


def main() -> None:
    if fileformat.SCHEMA_VERSION != 6:
        raise SystemExit(f"This script writes a schema 6 file; the code is at schema {fileformat.SCHEMA_VERSION}")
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
