"""Writes ``units_v9.jjcad``: a design in inches holding a user parameter in its own unit and a sketch whose dimension
reads it, saved by the schema version 9 code, whose ``display_unit`` was ``mm`` or ``in``. Schema 10 (chunk 6b item
N26) lets a design's unit be ``cm``, ``m`` or ``ft`` too, which a schema 9 reader refuses; the migration test opens
this file through ``migrate_v9_to_v10`` and checks that nothing in it changed. Run from the repo root inside .venv at
a commit whose ``SCHEMA_VERSION`` is 9 (``python tests/data/make_units_v9.py``); it refuses to run at any other."""

from __future__ import annotations

from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.document import Document
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sketch.model import Sketch
from jjcad.core.units import Unit
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("units_v9.jjcad")


def build_sketch() -> Sketch:
    sketch = Sketch()
    line = sketch.add_line((0.0, 0.0), (50.8, 0.0))
    sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 50.8, expr="width", dimension_id="d1")
    return sketch


def main() -> None:
    if fileformat.SCHEMA_VERSION != 9:
        raise SystemExit(f"This script writes a schema 9 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    import jjcad

    print(f"jjcad imported from {jjcad.__file__}")
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    document = Document()
    document.display_unit = Unit.INCH
    document.parameters["width"] = {"expr": "2 in", "value": 0.0, "unit": "in", "comment": "the plate"}
    document.parameters["gap"] = {"expr": "1 cm", "value": 0.0, "unit": "cm", "comment": ""}
    document.features.append(SketchFeature("Sketch1", build_sketch().to_params()))
    document.note_dimension_ids()
    document.regenerate()
    fileformat.save(document, OUT)
    print(f"wrote {OUT}: {[(n, r['expr'], r['value'], r['unit']) for n, r in document.parameters.items()]}, errors {document.parameter_errors}")
    print(f"the dimension: {[(m.name, m.expr, m.value) for m in document.model_parameters()]}")


if __name__ == "__main__":
    main()
