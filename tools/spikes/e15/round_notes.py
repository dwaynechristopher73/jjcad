"""Spike (item E15b, session PP73; item-check's round wf_995a1ee2-82a, the reviewer's note 9 and Mr. Hamilton's note 12):
two figures with no recorded run.

1. Insert DXF's filter on 19,800 lines on a layer of a million two-byte characters (U+0100), the ticked name a string
   of its own as the dialog hands it back: E15's filter (``set(layers)`` and ``layer in wanted`` at each entity, its
   code written out here) against today's ``ImportedDrawing.count`` and ``drawing_box``.
2. A model-space R12 POLYLINE (VERTEX entities) of 20,000 bulged vertices, its layer short and 200,000 characters
   long: the read's time now that a model-space polyline is copied before ezdxf explodes it (``_Reader._unnamed``).

Run: ``.venv\\Scripts\\python.exe tools/spikes/e15/round_notes.py <a scratch folder>``; its output beside it.
"""

import sys
import time
from pathlib import Path

import ezdxf

from jjcad.core.sketch.dxf import _Reader, read_dxf
from jjcad.core.sketch.imported import ImportedDrawing, drawing_box
from jjcad.core.sketch.model import Line

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def best(work, times=2):
    took = []
    for _ in range(times):
        began = time.perf_counter()
        result = work()
        took.append(time.perf_counter() - began)
    return min(took), result


name = "Ā" * 1_000_000
drawing = ImportedDrawing("long.dxf")
for i in range(19_800):
    drawing.add(Line("", start=(float(i), 0.0), end=(float(i), 1.0)), name)
ticked = ["".join(["Ā"] * 1_000_000)]


def e15_filter():
    wanted = set(ticked)
    return sum(1 for layer in drawing.layers if layer in wanted)


for title, work in (
    ("E15's filter, the ticked name a string of its own", e15_filter),
    ("today's count", lambda: drawing.count(ticked)),
    ("today's drawing_box", lambda: drawing_box(drawing, ticked) is not None and 19_800),
):
    took, n = best(work)
    print(f"1. {title}: {took:.3f} s ({n:,} entities)")

doc = ezdxf.new("R12")
doc.modelspace().add_polyline2d([(i, i % 2, 0, 0, 0.4) for i in range(20_000)], format="xyseb", dxfattribs={"layer": "LAYER"})
path = out / "r12.dxf"
doc.saveas(path)
took, read = best(lambda: read_dxf(path))
print(f"2. an R12 POLYLINE of 20,000 bulged vertices: read in {took * 1000:.0f} ms ({len(read.entities):,} entities, {path.stat().st_size:,} bytes)")
polyline = next(iter(ezdxf.readfile(path).modelspace()))
reader = _Reader("r12.dxf", polyline.doc)
took, _copy = best(lambda: reader._copied(polyline))
print(f"2. of it, the copy the read makes before ezdxf explodes it (_Reader._copied): {took * 1000:.0f} ms")
took, pieces = best(lambda: list(polyline.virtual_entities()))
print(f"2. and ezdxf's explode of the polyline itself: {took * 1000:.0f} ms ({len(pieces):,} pieces)")
