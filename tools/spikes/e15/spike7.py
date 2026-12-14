"""Spike 7 (PP72): a quarter circle's middle weight taken to extremes, and a bulged polyline at the most."""

import sys
import time
from pathlib import Path
import ezdxf
from jjcad.kernel.bspline2d import clamped
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import ImportFileError

for w in (0.7071, 1e3, 1e6, 1e12, 1e30, 1e100, 1e-6, 1e-30, 1e-100):
    t = time.perf_counter()
    try:
        made = clamped([(10.0, 0.0), (10.0, 10.0), (0.0, 10.0)], [0.0, 0.0, 0.0, 1.0, 1.0, 1.0], 2, [1.0, w, 1.0], 1e-6)
        print(f"weight {w:g}: {(time.perf_counter() - t) * 1000:.2f} ms, {len(made.poles)} poles, {len(made.knots)} knots, error {made.error:.3g}")
    except ValueError as exc:
        print(f"weight {w:g}: {(time.perf_counter() - t) * 1000:.2f} ms refused: {str(exc)[:90]}")
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def best(path):
    took = []
    for _ in range(3):
        t = time.perf_counter()
        try:
            made = read_dxf(path)
            what = f"{len(made.entities):,} entities"
        except ImportFileError as exc:
            what = str(exc)[:100]
        took.append(time.perf_counter() - t)
    return f"{min(took) * 1000:.0f} ms; {what}"


for name, scale in (("even", 1.0), ("uneven", 2.0)):
    doc = ezdxf.new("R2010")
    doc.blocks.new("B").add_lwpolyline([(i, i % 2, 0.4) for i in range(10)], format="xyb")
    r = doc.modelspace().add_blockref("B", (0, 0), dxfattribs={"xscale": scale})
    r.dxf.row_count, r.dxf.column_count, r.dxf.row_spacing, r.dxf.column_spacing = 1667, 1, 1, 1
    path = out / f"bulged_{name}.dxf"
    doc.saveas(path)
    print(f"a polyline of 9 bulged sides at 1,667 places, scaled {name}ly:", best(path))
