"""Writes ``flip_recipes.jjcad``: two of item E10's flip recipes as a design, for ``p25c1`` step 13. Sketch1 on XY is
the triangle on a fixed base 30 long from (0, 60), its side d1 14.88 and d2 43 (taken to 72.70 and back to 14.88, the
triangle came back mirrored below its base before E10); Sketch2 on XY is the line 40 long from the fixed point
(-60, 0) tangent to the circle of radius 40 centred on the origin, its radius d3 and its length d4 (the radius taken to
2, the circle's centre crossed to the line's other side before E10). The recipes are the tests'
(``tests/unit/sketch/test_flip_guard.py``). Run it to regenerate the sample (``python tests/data/make_flip_recipes.py``
from the repo root inside .venv)."""

from __future__ import annotations

import sys
from pathlib import Path

from jjcad.core.document import Document
from jjcad.core.fileformat import save
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("flip_recipes.jjcad")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the repo root, for the tests' recipes when run as a script
from tests.unit.sketch.test_flip_guard import tangent_line, triangle  # noqa: E402


def build() -> Document:
    document = Document()
    for name, sketch in (("Sketch1", triangle(up=60.0)), ("Sketch2", tangent_line(first=3))):
        sketch.plane = {"kind": "origin", "name": "XY"}
        document.features.append(SketchFeature(name, sketch.to_params()))
    return document


def main() -> None:
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    document = build()
    document.regenerate()
    save(document, OUT)
    print(f"wrote {OUT}: " + "; ".join(document.sketches[name].report.label(name) for name in ("Sketch1", "Sketch2")))


if __name__ == "__main__":
    main()
