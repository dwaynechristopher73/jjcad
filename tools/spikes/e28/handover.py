"""PP79 (S356 (11)): what giving a large open sketch to the insert's worker costs the window's thread, step by step.

handover.py <characters>: a sketch holding that text; its params read off it (``plan``), written as the job's start message
(one ``json.dumps``, which holds Python's lock throughout, so whatever thread runs it the window stands), and the same
params pickled in the parts ``core.sketch.carry`` uses, the longest single part."""

import io
import json
import pickle
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
from jjcad.core.sketch import carry  # noqa: E402
from jjcad.core.sketch.imported import centred_map, drawing_box, place  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.svg import read_svg  # noqa: E402
from tests.unit.sketch.test_import_work_counted import glyph_text  # noqa: E402

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "page.svg"
    path.write_text(glyph_text(int(sys.argv[1]))[0], encoding="utf-8")
    drawing = read_svg(path)
sketch = Sketch({"kind": "origin", "name": "XY"})
place(sketch, drawing, centred_map(drawing_box(drawing)))


def timed(words, work):
    best, made = 1e9, None
    for _ in range(2):  # the faster of two (decision 168)
        began = time.perf_counter()
        made = work()
        best = min(best, time.perf_counter() - began)
    print(f"  {words:52s} {best * 1000:8.0f} ms", flush=True)
    return made


print(f"{sys.argv[1]} characters: {len(sketch.entities):,} curves, {len(sketch.constraints):,} constraints")
params = timed("its params read off it (to_params)", sketch.to_params)
text = timed("the start message (json.dumps)", lambda: json.dumps({"type": "start", "params": {"sketches": [{"into": params}]}}))
print(f"  the message: {len(text) / 1e6:.0f} MB")
timed("the message read by the worker (json.loads)", lambda: json.loads(text))
longest = total = 0.0
ops = carry._params_ops("p", params)
for op in ops:
    began = time.perf_counter()
    pickle.Pickler(io.BytesIO(), protocol=pickle.HIGHEST_PROTOCOL).dump(op)
    took = time.perf_counter() - began
    longest, total = max(longest, took), total + took
print(f"  the params in {len(ops):,} parts: {total * 1000:.0f} ms in all, the longest part {longest * 1000:.1f} ms")
