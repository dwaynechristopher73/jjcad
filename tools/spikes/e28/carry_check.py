"""PP76: a built sketch written by ``core.sketch.carry`` and read back: the times, the longest wait another thread
had while it was read, and whether what came back is what went. ``python carry_check.py <characters>``."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path("C:/Users/dwayn/Documents/jjcad")
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("counted", ROOT / "tests/unit/sketch/test_import_work_counted.py")
counted = importlib.util.module_from_spec(spec)
sys.modules["counted"] = counted
spec.loader.exec_module(counted)

from jjcad.core.sketch import carry, imported, svg  # noqa: E402

for module in (imported, svg):
    for name in ("EXPANDED_MOST", "REACHED_MOST", "FOLLOWED_MOST"):
        if hasattr(module, name):
            setattr(module, name, 10**9)

from jjcad.core.sketch.imported import centred_map, drawing_box, place  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.profiles import build_result, origin_plane  # noqa: E402
from jjcad.core.sketch.solve import solve_sketch  # noqa: E402
from jjcad.kernel.topo import area  # noqa: E402

characters = int(sys.argv[1])
text, pieces = counted.glyph_text(characters)
folder = Path(tempfile.mkdtemp())
(folder / "page.svg").write_text(text, encoding="utf-8")
drawing = svg.read_svg(str(folder / "page.svg"))
sketch = Sketch({"kind": "origin", "name": "XY"})
place(sketch, drawing, centred_map(drawing_box(drawing)))
params = sketch.to_params()
solved = Sketch.from_params(params)
report = solve_sketch(solved, keep_sides=True)
t = time.perf_counter()
result = build_result("Sketch1", solved, origin_plane("XY"), report)
print(f"{characters:,} characters, {pieces:,} pieces; build_result {time.perf_counter() - t:.2f} s", flush=True)
t = time.perf_counter()
manifest = carry.write_result(result, params, folder / "out")
size = sum(p.stat().st_size for p in (folder / "out").iterdir())
print(f"  written to {folder / 'out'}")
print(
    f"  write_result {time.perf_counter() - t:.2f} s, {size / 2**20:.1f} MB, {len(manifest['shape_files'])} shape files, {len(manifest['curve_files'])} curve files, {len(manifest['parts'])} parts",
    flush=True,
)

got = {}
gaps = []


def read():
    t0 = time.perf_counter()
    got["result"], got["params"] = carry.read_result(folder / "out")
    got["seconds"] = time.perf_counter() - t0


import gc  # noqa: E402
import os  # noqa: E402

if os.environ.get("E28_GC") == "off":
    gc.disable()
elif os.environ.get("E28_GC") == "freeze":
    gc.collect()
    gc.freeze()
thread = threading.Thread(target=read)
thread.start()
last = time.perf_counter()
while thread.is_alive():
    time.sleep(0.001)
    now = time.perf_counter()
    gaps.append(now - last)
    last = now
thread.join()
back = got["result"]
print(
    f"  read_result {got['seconds']:.2f} s on a thread; the main thread's longest wait {max(gaps) * 1000:.0f} ms, 99th {sorted(gaps)[int(len(gaps) * 0.99)] * 1000:.0f} ms",
    flush=True,
)

# the same?
assert got["params"] == params
assert back.sketch.to_params() == result.sketch.to_params()
assert back.names.ids() == result.names.ids() and back.profile_names.ids() == result.profile_names.ids()
assert back.names.aliases() == result.names.aliases()
assert back.profile_ids == result.profile_ids and back.profile_loops == result.profile_loops
assert list(back.edges) == list(result.edges) and list(back.piece_shapes) == list(result.piece_shapes)
assert list(back.faces) == list(result.faces) and list(back.piece_vertices) == list(result.piece_vertices)
assert [round(area(f), 9) for f in back.profiles] == [round(area(f), 9) for f in result.profiles]
unnamed = 0
from OCP.TopAbs import TopAbs_EDGE  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402

for face in back.profiles:
    explorer = TopExp_Explorer(face, TopAbs_EDGE)
    while explorer.More():
        if back.profile_names.id_of(explorer.Current()) is None:
            unnamed += 1
        explorer.Next()
print("  every face's edge named:", unnamed == 0, unnamed)


def plain(edge):
    return (edge.entity_id, edge.kind, edge.start, edge.end, edge.center, edge.radius, edge.a0, edge.a1, edge.index, edge.u0, edge.u1)


assert [[plain(e) for e in c.edges] for c in back.cycles] == [[plain(e) for e in c.edges] for c in result.cycles]
assert [[plain(e) for e in r.boundary] for r in back.regions] == [[plain(e) for e in r.boundary] for r in result.regions]
curve_values = [(e.curve.Value(e.u0).X(), e.curve.Value(e.u1).Y()) for c in result.cycles for e in c.edges if e.kind == "curve"]
back_values = [(e.curve.Value(e.u0).X(), e.curve.Value(e.u1).Y()) for c in back.cycles for e in c.edges if e.kind == "curve"]
print("  curves the same:", curve_values == back_values, len(curve_values))
t = time.perf_counter()
again = build_result("Sketch1", Sketch.from_params(params), origin_plane("XY"), report, previous=back)
print(
    f"  a build after it, nothing changed: {time.perf_counter() - t:.2f} s, kept the shapes:", again.profiles[0] is back.profiles[0] if again.profiles else None
)
print("  all checks passed")
