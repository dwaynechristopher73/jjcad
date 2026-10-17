"""Writes ``unsolvable_sketch.jjcad``: a document whose one sketch cannot be
solved, for the chunk 2 feedback tests and the hands-on check (U8: red
geometry and the "Over-constrained" label are JJ CAD's, on an unsolvable
load only). Sketch1 on XY holds a 40 mm line with its start fixed and two
distance dimensions on it, 40 and 45, which conflict (solver case 29). Run
it to regenerate the fixture (``python tests/data/make_unsolvable_sketch.py``
from the repo root inside .venv)."""

from __future__ import annotations

from pathlib import Path

from jjcad.core.document import Document
from jjcad.core.fileformat import save
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sketch.model import Sketch
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("unsolvable_sketch.jjcad")


def build() -> Document:
    sketch = Sketch({"kind": "origin", "name": "XY"})
    sketch.add_line((0, 0), (40, 0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0)
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 45.0)
    document = Document()
    document.features.append(SketchFeature("Sketch1", sketch.to_params()))
    return document


def main() -> None:
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    document = build()
    document.regenerate()
    save(document, OUT)
    print(f"wrote {OUT}: {document.sketches['Sketch1'].report.label('Sketch1')}")


if __name__ == "__main__":
    main()
