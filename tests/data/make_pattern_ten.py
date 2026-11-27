"""Writes ``pattern_ten.jjcad``: item E14's 10 x 10 pattern as a design, for ``p25c1`` step 7. Sketch1 on XY is a
2-Point Rectangle 10 x 6 on the origin with both sides dimensioned (d1 10, d2 6: the seed fully constrained), its 10 x 10
rectangular pattern at 15 mm and 10 mm (396 copied lines), and a free line from the seed's far corner, so the piece keeps
two freedoms and the probe has work: the sketch ``tests/unit/sketch/test_pattern_placed.py`` times (``ten_by_ten``). Run
it to regenerate the sample (``python tests/data/make_pattern_ten.py`` from the repo root inside .venv)."""

from __future__ import annotations

import sys
from pathlib import Path

from jjcad.core.document import Document
from jjcad.core.fileformat import save
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("pattern_ten.jjcad")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the repo root, for the tests' sketch when run as a script
from tests.unit.sketch.test_pattern_placed import ten_by_ten  # noqa: E402


def build() -> Document:
    document = Document()
    sketch = ten_by_ten()
    sketch.plane = {"kind": "origin", "name": "XY"}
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
    sketch = document.sketches["Sketch1"]
    free = sorted(eid for eid, fixed in sketch.report.constrained.items() if not fixed)
    print(f"wrote {OUT}: {sketch.report.label('Sketch1')}; {len(sketch.sketch.entities)} entities, free: {free}; dimensions {sorted(sketch.sketch.dimensions)}")


if __name__ == "__main__":
    main()
