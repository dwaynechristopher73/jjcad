"""PP77: what a large insert's build weighs in the app, stage by stage. mem.py write|read <characters>"""

import ctypes
import gc
import sys
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
here = Path("C:/Users/dwayn/Documents/jjcad/.gate/pp77-spikes")
folder = here / "mem"


class COUNTERS(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (n, ctypes.c_size_t) for n in ("peak_ws", "ws", "a", "b", "c", "d", "pagefile", "peak_pagefile")
    ]


def now():
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = wintypes.HANDLE
    c = COUNTERS()
    c.cb = ctypes.sizeof(c)
    ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(k.GetCurrentProcess()), ctypes.byref(c), c.cb)
    return c.pagefile / 1e6


n = int(sys.argv[2])
from jjcad.core.sketch import carry, shown, insert_job  # noqa: E402
from jjcad.core.sketch.profiles import origin_plane  # noqa: E402

if sys.argv[1] == "write":
    import shutil

    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    from tests.unit.sketch.test_import_work_counted import glyph_text

    (here / "m.svg").write_text(glyph_text(n)[0], encoding="utf-8")
    params = {
        "reader": "svg",
        "file": str(here / "m.svg"),
        "values": {},
        "unit": "mm",
        "label": "x",
        "reach": [],
        "out_dir": str(folder),
        "sketches": [
            {"name": "Sketch1", "plane": {"kind": "origin", "name": "XY"}, "frame": insert_job.frame_of(origin_plane("XY")), "options": {}, "layers": None}
        ],
    }
    t = time.time()
    print(insert_job.run(params, lambda *a: None)["entities"], f"{time.time() - t:.1f} s")
    sys.exit()
from jjcad.core import state  # noqa: E402
from jjcad.core.sketch.hittest import Nearby  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.plugins.sketch.feature import SketchFeature  # noqa: E402
from jjcad.kernel import carry as kc  # noqa: E402
import json  # noqa: E402
import dataclasses  # noqa: E402

gc.disable()
last = now()
start = last


def stage(words):
    global last
    m = now()
    print(f"{words:46s} +{m - last:7.0f} MB   ({m - start:7.0f})")
    last = m


root = folder / "sketch0"
manifest = json.loads((root / carry.MANIFEST).read_text())
keep = [kc.read_shapes(root / e["file"]) for e in manifest["shape_files"]]
stage("(the shapes alone, read and dropped)")
del keep
last = now()
result, params = carry.read_result(root)
stage("the result whole")
names = [f.name for f in dataclasses.fields(result)]
result.shown = shown.arrays_of(result, meshed=True)
stage("the arrays to draw")
feature = SketchFeature("Sketch1", params)
stage("the feature")
state.prepare(feature)
stage("the members' texts (state.prepare)")
near = Nearby(Sketch.from_params(params))
stage("a working copy by place")
print(
    "curves",
    len(result.edges),
    "cycles",
    len(result.cycles),
    "polygon points",
    sum(len(c.polygon) for c in result.cycles),
    "pieces",
    sum(len(c.edges) for c in result.cycles),
    "members",
    sum(len(params[k]) for k in ("entities", "constraints", "dimensions")),
)


def drop(attr):
    before = now()
    v = getattr(result, attr)
    setattr(result, attr, None if not isinstance(v, (dict, list)) else type(v)())
    del v
    gc.collect()
    print(f"   without {attr:16s} {now() - before:7.0f} MB")


for attr in ("piece_shapes", "piece_vertices", "faces", "regions", "cycles", "profile_names", "names", "edges", "profiles", "compound", "sketch", "shown"):
    drop(attr)
