"""Writes ``params_v8.jjcad``: a document in inches holding a length typed as a bare number, one typed with its unit, an
expression over the first, an angle and a plain number, and a sketch whose dimension reads the first, saved by the schema
version 8 code, whose user parameters were ``mm``, ``deg`` or ``""`` (so 25 in an inch design read 635 mm under Unit mm,
S175). Schema 9 (chunk 6b item N7) gives a parameter its own unit; the migration test opens this file through
``migrate_v8_to_v9`` and checks that each length took the document's unit with its expression and value unchanged. Run
from the repo root inside .venv at a commit whose ``SCHEMA_VERSION`` is 8 (``python tests/data/make_params_v8.py``); it
refuses to run at any other."""

from __future__ import annotations

from pathlib import Path

from jjcad.core import fileformat
from jjcad.core.document import Document
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sketch.model import Sketch
from jjcad.core.units import Unit
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("params_v8.jjcad")


def build_sketch() -> Sketch:
    sketch = Sketch()
    line = sketch.add_line((0.0, 0.0), (100.0, 0.0))
    sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 100.0, expr="width", dimension_id="d1")
    return sketch


def main() -> None:
    if fileformat.SCHEMA_VERSION != 8:
        raise SystemExit(f"This script writes a schema 8 file; the code is at schema {fileformat.SCHEMA_VERSION}")
    import jjcad

    print(f"jjcad imported from {jjcad.__file__}")
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    document = Document()
    document.display_unit = Unit.INCH
    document.parameters["width"] = {"expr": "25", "value": 0.0, "unit": "mm", "comment": "the plate"}
    document.parameters["gap"] = {"expr": "10 mm", "value": 0.0, "unit": "mm", "comment": ""}
    document.parameters["half"] = {"expr": "width / 2 + 1", "value": 0.0, "unit": "mm", "comment": ""}
    document.parameters["turn"] = {"expr": "30", "value": 0.0, "unit": "deg", "comment": ""}
    document.parameters["count"] = {"expr": "3", "value": 0.0, "unit": "", "comment": ""}
    document.features.append(SketchFeature("Sketch1", build_sketch().to_params()))
    document.note_dimension_ids()
    document.regenerate()
    fileformat.save(document, OUT)
    print(f"wrote {OUT}: {[(n, r['expr'], r['value'], r['unit']) for n, r in document.parameters.items()]}, errors {document.parameter_errors}")
    print(f"the dimension: {[(m.name, m.expr, m.value) for m in document.model_parameters()]}")


if __name__ == "__main__":
    main()
