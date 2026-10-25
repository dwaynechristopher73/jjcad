"""Writes ``sketch_v7.jjcad``: the schema 6 sample's sketch (``make_sketch_v6.build_sketch``)
plus a rectangle offset outward by 3 mm with its offset dimension, the dimension that
refers to the offset link by its constraint ID (what schema 7, Phase 2 chunk 5 item 5,
added), saved by the schema version 7 code. Schema 8 (chunk 5 item 7, decision 30 of
2026-10-25) adds the ``pattern`` constraint type; a schema 7 file has none, so the
migration test opens it through ``migrate_v7_to_v8`` and checks that it regenerates
the same sketch. Run from the repo root inside .venv at a commit whose
``SCHEMA_VERSION`` is 7 (``python tests/data/make_sketch_v7.py``); it refuses to run
at any other."""

from __future__ import annotations

import sys
from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sample import sample_document
from jjcad.core.sketch.model import Sketch
from jjcad.core.sketch.offset import offset_entities
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("sketch_v7.jjcad")


def build_sketch() -> Sketch:
    sys.path.insert(0, str(Path(__file__).parent))
    try:
        from make_sketch_v6 import build_sketch as build_v6
    finally:
        sys.path.remove(str(Path(__file__).parent))
    sketch = build_v6()
    a = sketch.add_line((100.0, -40.0), (130.0, -40.0))
    b = sketch.add_line((130.0, -40.0), (130.0, -20.0))
    c = sketch.add_line((130.0, -20.0), (100.0, -20.0))
    d = sketch.add_line((100.0, -20.0), (100.0, -40.0))
    for p, q in ((a, b), (b, c), (c, d), (d, a)):
        sketch.add_constraint("coincident", [f"{p.id}.end", f"{q.id}.start"], badge=False)
    offset_entities(sketch, a.id, 3.0, 1, expr="3")  # the copies, the offset link and its dimension (schema 7)
    return sketch


def main() -> None:
    if fileformat.SCHEMA_VERSION != 7:
        raise SystemExit(f"This script writes a schema 7 file; the code is at schema {fileformat.SCHEMA_VERSION}")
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
    result = document.sketches["Sketch1"]
    links = [c.id for c in result.sketch.constraints.values() if c.type == "offset"]
    dimensions = [d.id for d in result.sketch.dimensions.values() if any(r in links for r in d.refs)]
    print(f"wrote {OUT}: {result.report.label('Sketch1')}, parameters {list(document.parameters)}, offset links {links}, their dimensions {dimensions}")


if __name__ == "__main__":
    main()
