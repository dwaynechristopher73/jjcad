"""PP77: the insert job's stages, each with its time and the process's committed memory after it: worker_stages.py <chars> [gc off]"""

import ctypes
import gc
import sys
import time
import shutil
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")
here = Path("C:/Users/dwayn/Documents/jjcad/.gate/pp77-spikes")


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
    return c.pagefile / 1e6, c.peak_pagefile / 1e6


n = int(sys.argv[1])
if len(sys.argv) > 2:
    gc.disable()
from tests.unit.sketch.test_import_work_counted import glyph_text  # noqa: E402
from jjcad.core.sketch import carry, insert_job, shown, profiles  # noqa: E402
from jjcad.core.sketch.profiles import origin_plane  # noqa: E402

(here / "w.svg").write_text(glyph_text(n)[0], encoding="utf-8")
folder = here / "wmem"
shutil.rmtree(folder, ignore_errors=True)
folder.mkdir()
last = [time.perf_counter()]


def said(words):
    t = time.perf_counter()
    m, p = now()
    print(f"{words:44s} {t - last[0]:6.1f} s   {m:6.0f} MB (peak {p:6.0f})")
    last[0] = time.perf_counter()


def wrap(module, name):
    real = getattr(module, name)

    def inner(*a, **k):
        said(f"  up to {name}")
        out = real(*a, **k)
        said(f"{name}")
        return out

    setattr(module, name, inner)


for module, name in (
    (insert_job, "place"),
    (insert_job, "past_reach"),
    (insert_job, "solve_sketch"),
    (insert_job, "build_result"),
    (profiles, "cycles"),
    (profiles, "_region_faces"),
    (profiles, "_open_wires"),
    (shown, "mesh"),
    (carry, "write_result"),
):
    wrap(module, name)
params = {
    "reader": "svg",
    "file": str(here / "w.svg"),
    "values": {},
    "unit": "mm",
    "label": "x",
    "reach": [],
    "out_dir": str(folder),
    "sketches": [
        {"name": "Sketch1", "plane": {"kind": "origin", "name": "XY"}, "frame": insert_job.frame_of(origin_plane("XY")), "options": {}, "layers": None}
    ],
}
t = time.perf_counter()
insert_job.run(params, lambda *a: None)
said("the end")
print(f"all {time.perf_counter() - t:.1f} s; {sum(f.stat().st_size for f in folder.rglob('*') if f.is_file()) / 1e6:.0f} MB written")
