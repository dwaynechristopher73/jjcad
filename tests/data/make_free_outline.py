"""Writes ``free_outline.jjcad``: item E14's free outline past the bound as a design, for ``p25c1`` step 16 (decisions
481 and 514, Mr. Hamilton's row 4 of S219 (2)). Sketch1 on XY is a free closed chain of 1,000 segments round a circle,
lines and outward semicircles in turn (``tests/unit/sketch/test_pieces.py`` ``outline``, chords of about 2 mm), and a
free line 85 mm long from the chain's first point, out and up to the right, joined to it: one piece whose diagnosis
work (6.5 billion) is past ``COUNT_LIMIT`` (3 billion; 800 segments is the first past it), so a new constraint on the
long line is checked in a worker in the window (about 13 s here). Run it to regenerate the sample
(``python tests/data/make_free_outline.py`` from the repo root inside .venv). With ``--long`` it writes
``free_outline_2000.jjcad`` instead, the same design at 2,000 segments, for ``p25c1`` step 17 (item E14d, S251): a Move
of its long line is checked in the worker about 16 s, long enough for the step's views, wheel, Ctrl+Z and Cancel; at
1,000 segments that check ended in about 3 s, before the step's Ctrl+Z, which then undid the move it had made. With
``--dimensioned`` it writes ``free_outline_2000_d1.jjcad``, the 2,000-segment outline alone with its first line's length
as the driving dimension d1, for ``p25c1`` step 18 (item E14e): a value typed for d1 in Change Parameters is checked in
the worker, about 17 s for a hundredth of a millimetre. It has no long line: with one joined at the chain's first
point, the first solve of d1's new value reads that joint's turn as changed and item E10's guard solves the piece again
in steps, 1,045.3 s in the worker for the same hundredth (session PP50, S260)."""

from __future__ import annotations

import sys
from pathlib import Path

from jjcad.core.document import Document
from jjcad.core.fileformat import save
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.solve import pieces_past_bound
from jjcad.plugins.sketch.feature import SketchFeature

OUT = Path(__file__).with_name("free_outline.jjcad")
SEGMENTS = 1000
LONG_OUT = Path(__file__).with_name("free_outline_2000.jjcad")  # p25c1 step 17's design (``--long``)
LONG_SEGMENTS = 2000
DIMENSIONED_OUT = Path(__file__).with_name("free_outline_2000_d1.jjcad")  # p25c1 step 18's design (``--dimensioned``)
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the repo root, for the tests' outline when run as a script
from tests.unit.sketch.test_pieces import outline  # noqa: E402


def sketch_of(segments: int = SEGMENTS) -> tuple[Sketch, str]:
    """The sketch and its long line's id."""
    sketch = Sketch()
    chain = outline(sketch, segments, fixed=False)
    x, y = sketch.entities[chain[0]].start
    line = sketch.add_line((x, y), (x + 80.0, y + 30.0))
    sketch.add_constraint("coincident", [f"{chain[0]}.start", f"{line.id}.start"], badge=False)
    return sketch, line.id


def build(segments: int = SEGMENTS, dimensioned: bool = False) -> Document:
    document = Document()
    if dimensioned:  # the outline alone, its first line's length driving
        sketch = Sketch()
        first = outline(sketch, segments, fixed=False)[0]
        start, end = sketch.entities[first].start, sketch.entities[first].end
        length = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
        sketch.add_dimension("distance", [f"{first}.start", f"{first}.end"], length, dimension_id="d1")
    else:
        sketch, _ = sketch_of(segments)
    sketch.plane = {"kind": "origin", "name": "XY"}
    document.features.append(SketchFeature("Sketch1", sketch.to_params()))
    return document


def main() -> None:
    segments, out = (LONG_SEGMENTS, LONG_OUT) if "--long" in sys.argv[1:] else (SEGMENTS, OUT)
    dimensioned = "--dimensioned" in sys.argv[1:]
    if dimensioned:
        segments, out = LONG_SEGMENTS, DIMENSIONED_OUT
    registry.clear()
    manager = PluginManager(registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    trial, line = sketch_of(segments)
    constraint = trial.add_constraint("horizontal", [line])
    assert pieces_past_bound(trial, (constraint.id,), seated=True) is not None, "the outline is not past the bound: a new constraint on it would be judged at once"
    document = build(segments, dimensioned)
    document.regenerate()
    save(document, out)
    sketch = document.sketches["Sketch1"]
    print(f"wrote {out}: {sketch.report.label('Sketch1')}; {len(sketch.sketch.entities)} entities, the long line {line}, uncounted {sketch.report.uncounted}")


if __name__ == "__main__":
    main()
