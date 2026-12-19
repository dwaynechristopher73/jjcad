"""E28: what a built large sketch costs to send to the app's process, and who holds Python's lock meanwhile.
``python transfer.py <characters>``"""

from __future__ import annotations

import gc
import marshal
import pickle
import sys
import threading
import time

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad/.gate/pp75-spikes")
sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
import linear  # noqa: E402

linear.patch()
from jjcad.core.sketch import imported, svg  # noqa: E402

for module in (imported, svg):
    for name in ("EXPANDED_MOST", "REACHED_MOST", "FOLLOWED_MOST"):
        if hasattr(module, name):
            setattr(module, name, 10**9)
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

from jjcad.core.sketch import profiles  # noqa: E402
from jjcad.core.sketch.imported import centred_map, drawing_box, place  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.solve import solve_sketch  # noqa: E402
from tests.unit.sketch.test_import_work_counted import glyph_text  # noqa: E402

text, pieces = glyph_text(int(sys.argv[1]))
path = Path(tempfile.mkdtemp()) / "page.svg"
path.write_text(text, encoding="utf-8")
drawing = svg.read_svg(str(path))
sketch = Sketch({"kind": "origin", "name": "XY"})
place(sketch, drawing, centred_map(drawing_box(drawing)))
params = sketch.to_params()
report = solve_sketch(sketch, keep_sides=True)
t = time.perf_counter()
result = profiles.build_result("Sketch1", sketch, profiles.origin_plane("XY"), report)
print(f"{pieces:,} pieces; build_result {time.perf_counter() - t:.2f} s")


class Watch:
    """The longest the other thread (a window's) is kept from running while ``work`` runs on a thread of its own."""

    def __init__(self, name, work):
        out = []
        gap, done = [0.0], threading.Event()  # noqa: F841

        def run():
            t = time.perf_counter()
            try:
                out.append(work())
            finally:
                self.seconds = time.perf_counter() - t
                done.set()

        thread = threading.Thread(target=run)
        last = time.perf_counter()
        thread.start()
        gaps = []
        while not done.is_set():
            time.sleep(0.001)
            now = time.perf_counter()
            gaps.append(now - last)
            last = now
        thread.join()
        self.out = out[0]
        gaps.sort()
        print(
            f"  {name:46s} {self.seconds:7.2f} s; the other thread's longest wait {max(gaps) * 1000:8.1f} ms, 99th {gaps[int(len(gaps) * 0.99)] * 1000:6.1f} ms"
        )


def in_chunks(items, n):
    return [items[i : i + n] for i in range(0, len(items), n)]


from OCP.BinTools import BinTools  # noqa: E402
from OCP.BRep import BRep_Builder  # noqa: E402
from OCP.TopoDS import TopoDS_Compound, TopoDS_Shape  # noqa: E402


def compound(shapes):
    b, c = BRep_Builder(), TopoDS_Compound()
    b.MakeCompound(c)
    for s in shapes:
        b.Add(c, s)
    return c


COUNT = 0


def written(shape):
    global COUNT
    COUNT += 1
    name = f"{path.parent}/{COUNT}.bin"
    assert BinTools.Write_s(shape, name)
    return name


def read(data):
    shape = TopoDS_Shape()
    assert BinTools.Read_s(shape, data)
    return shape


if "nogc" in sys.argv:
    gc.collect()
    gc.disable()
    print("the collector off")
for name, dump, load in (("pickle params", lambda: pickle.dumps(params, 5), pickle.loads), ("marshal params", lambda: marshal.dumps(params), marshal.loads)):
    t = time.perf_counter()
    data = dump()
    print(f"  {name}: {len(data) / 2**20:.1f} MB in {time.perf_counter() - t:.2f} s")
    Watch(f"load of {name}", lambda: load(data))
parts = [marshal.dumps(chunk) for chunk in in_chunks(params["entities"], 2000) + in_chunks(params["constraints"], 4000)]
Watch("marshal in parts of 2,000", lambda: [marshal.loads(p) for p in parts])
Watch("Sketch.from_params", lambda: Sketch.from_params(params))
t = time.perf_counter()
edge_parts = [written(compound(chunk)) for chunk in in_chunks(list(result.edges.values()), 1000)]
print(f"  edges written: {sum(Path(p).stat().st_size for p in edge_parts) / 2**20:.1f} MB in {time.perf_counter() - t:.2f} s")
Watch("edges read in parts of 1,000", lambda: [read(p) for p in edge_parts])
t = time.perf_counter()
face_parts = [written(compound(chunk)) for chunk in in_chunks(result.profiles, 100)]
print(f"  faces written: {sum(Path(p).stat().st_size for p in face_parts) / 2**20:.1f} MB in {time.perf_counter() - t:.2f} s")
Watch("faces read in parts of 100", lambda: [read(p) for p in face_parts])
Watch("build_result again, on the thread", lambda: profiles.build_result("Sketch1", sketch, result.plane, report))
t = time.perf_counter()
gc.collect()
print(f"  a full collection {time.perf_counter() - t:.2f} s, {len(gc.get_objects()):,} objects")
