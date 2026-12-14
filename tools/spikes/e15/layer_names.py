"""Spike (item E15b, session PP73; decision 617, Mr. Hamilton's J1 and J2): what a long layer name costs the DXF read
and Insert DXF, and how nested references with no cycle are refused.

Run: ``.venv\\Scripts\\python.exe tools/spikes/e15/layer_names.py <a scratch folder>``; its output is kept beside it as
``layer_names.out`` (the run before E15b's fix) and ``layer_names-after.out`` (after it).

1. A MINSERT of 198 places of a 100-line block on layer 0, its own layer a 200,000-character U+00C9 name: the read's
   time, whether every line is on that layer, and whether the layer strings of the copies are one object.
2. The same drawing's Insert filters (``place``'s and ``drawing_box``'s ``layer in wanted``) given the layer as a fresh
   string, as the dialog's list gives it back from Qt: the time of one pass over the entities.
3. Blocks nested 40 deep, each one MINSERT of 32,767 by 32,767 of the next, no cycle: the refusal's words.
"""

import sys
import time
from pathlib import Path

import ezdxf

from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import ImportFileError, drawing_box

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
NAME = "É" * 200_000


def timed(work):
    t = time.perf_counter()
    result = work()
    return time.perf_counter() - t, result


# 1. the read
doc = ezdxf.new("R2010")
block = doc.blocks.new("B")
for i in range(100):
    block.add_line((i, 0), (i, 1))
ref = doc.modelspace().add_blockref("B", (0, 0), dxfattribs={"layer": NAME})
ref.dxf.row_count, ref.dxf.column_count, ref.dxf.row_spacing, ref.dxf.column_spacing = 198, 1, 2, 1
long_path = out / "long_layer.dxf"
doc.saveas(long_path)
print(f"1. {long_path.name}: {long_path.stat().st_size:,} bytes")
took, drawing = timed(lambda: read_dxf(long_path))
on_it = sum(1 for layer in drawing.layers if layer == NAME)
objects = len({id(layer) for layer in drawing.layers})
print(f"   read in {took:.2f} s: {len(drawing.entities):,} entities, {on_it:,} on the long layer, its string {objects} object(s)")

# 2. the Insert filters, given the layer as a fresh string (the dialog's list gives back a new one from Qt)
fresh = "".join(["É"] * 200_000)
assert fresh == NAME and fresh is not NAME
took, _ = timed(lambda: sum(1 for layer in drawing.layers if layer in {fresh}))
print(f"2. place's filter, the layer ticked as a fresh string: {took:.2f} s for {len(drawing.layers):,} entities")
took, _ = timed(lambda: drawing_box(drawing, [fresh]))
print(f"   drawing_box on the layer ticked as a fresh string: {took:.2f} s")
took, _ = timed(lambda: sum(1 for layer in drawing.layers if layer in {NAME}))
print(f"   the same filter with the drawing's own string: {took:.3f} s")

# 3. nested references with no cycle
doc = ezdxf.new("R2010")
doc.blocks.new("N0").add_line((0, 0), (1, 0))
for depth in range(1, 41):
    inner = doc.blocks.new(f"N{depth}").add_blockref(f"N{depth - 1}", (0, 0))
    inner.dxf.row_count, inner.dxf.column_count, inner.dxf.row_spacing, inner.dxf.column_spacing = 32767, 32767, 1, 1
doc.modelspace().add_blockref("N40", (0, 0))
nested_path = out / "nested_40.dxf"
doc.saveas(nested_path)
try:
    took, drawing = timed(lambda: read_dxf(nested_path))
    print(f"3. {nested_path.name}: read, {len(drawing.entities):,} entities")
except ImportFileError as exc:
    print(f"3. {nested_path.name}: refused: {exc}")
