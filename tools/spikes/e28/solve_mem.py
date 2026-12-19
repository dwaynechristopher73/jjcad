"""PP77: what a fixed drawing's solve makes and keeps."""

import collections
import gc
import sys
import time
from pathlib import Path

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad/.gate/pp77-spikes")
from peaks import own
from tests.unit.sketch.test_import_work_counted import glyph_text
from jjcad.core.sketch import svg, solve
from jjcad.core.sketch.imported import centred_map, drawing_box, place
from jjcad.core.sketch.model import Sketch

gc.disable()
p = Path("C:/Users/dwayn/Documents/jjcad/.gate/pp77-spikes/s.svg")
p.write_text(glyph_text(int(sys.argv[1]))[0], encoding="utf-8")
d = svg.read_svg(str(p))
s = Sketch({"kind": "origin", "name": "XY"})
place(s, d, centred_map(drawing_box(d)))
s = Sketch.from_params(s.to_params())
gc.collect()
a = own()[0]
before = collections.Counter(type(o).__name__ for o in gc.get_objects())
proven = solve.ProvenPieces()
t = time.perf_counter()
r = solve.solve_sketch(s, previous=None, keep_sides=True, proven=proven, given=None)
took = time.perf_counter() - t
b = own()[0]
after = collections.Counter(type(o).__name__ for o in gc.get_objects())
print(f"solve {took:.2f} s, {b - a:.2f} GB more; pieces {len(solve.pieces(s)) if callable(solve.pieces) else '?'}; report {r.status} dof {r.dof}")
print((after - before).most_common(14))
t = time.perf_counter()
n = gc.collect()
print(f"collected {n} in {time.perf_counter() - t:.2f} s: {own()[0] - a:.2f} GB left")
left = collections.Counter(type(o).__name__ for o in gc.get_objects())
print((left - before).most_common(8))
del proven
gc.collect()
print(f"without proven {own()[0] - a:.2f} GB")
del r
gc.collect()
print(f"without the report {own()[0] - a:.2f} GB")
