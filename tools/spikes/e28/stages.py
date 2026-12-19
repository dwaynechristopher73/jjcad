"""E28's first measurement: each stage of a headless Insert SVG of a glyph-by-glyph text, one after another, with the
readers' most lifted for the run. ``python stages.py <characters> [profile]``."""

from __future__ import annotations

import cProfile
import importlib.util
import pstats
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path("C:/Users/dwayn/Documents/jjcad")
spec = importlib.util.spec_from_file_location("counted", ROOT / "tests/unit/sketch/test_import_work_counted.py")
assert spec and spec.loader
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests/unit/sketch"))
counted = importlib.util.module_from_spec(spec)
sys.modules["counted"] = counted
spec.loader.exec_module(counted)

from jjcad.core.sketch import imported, svg  # noqa: E402

for module in (imported, svg):
    for name in ("EXPANDED_MOST", "REACHED_MOST", "FOLLOWED_MOST"):
        if hasattr(module, name):
            setattr(module, name, 10**9)

from jjcad.core.sketch import profiles, regions  # noqa: E402
from jjcad.core.sketch.imported import centred_map, drawing_box, place  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.solve import solve_sketch  # noqa: E402

characters = int(sys.argv[1])
profile = len(sys.argv) > 2
text, pieces = counted.glyph_text(characters)
path = Path(tempfile.mkdtemp()) / "page.svg"
path.write_text(text, encoding="utf-8")
print(f"{characters:,} characters, {pieces:,} pieces")


def stage(name, work):
    prof = cProfile.Profile() if profile else None
    t = time.perf_counter()
    if prof:
        prof.enable()
    out = work()
    if prof:
        prof.disable()
    print(f"  {name:28s} {time.perf_counter() - t:9.3f} s", flush=True)
    if prof:
        pstats.Stats(prof).sort_stats("tottime").print_stats(8)
    return out


drawing = stage("read_svg", lambda: svg.read_svg(str(path)))
box = stage("drawing_box", lambda: drawing_box(drawing))
sketch = Sketch({"kind": "origin", "name": "XY"})
stage("place", lambda: place(sketch, drawing, centred_map(box)))
params = stage("to_params", sketch.to_params)
again = stage("from_params", lambda: Sketch.from_params(params))
report = stage("solve_sketch", lambda: solve_sketch(again, keep_sides=True))
print("   ", report.status, len(again.entities), len(again.constraints))
plane = profiles.origin_plane("XY")
curves = stage("_profile_curves", lambda: regions._profile_curves(again))
stage("_cut_all", lambda: regions._cut_all(curves))
found = stage("cycles (all of it)", lambda: regions.cycles(again))
done = stage("assemble", lambda: regions.assemble(found))
print("    regions", len(done), "cycles", len(found))
stage("profile_keys", lambda: regions.profile_keys(done))
if characters <= 1000:
    stage("find_loops", lambda: profiles.find_loops(again))
    result = stage("build_result (all of it)", lambda: profiles.build_result("Sketch1", again, plane, report))
    print("    profiles", len(result.profiles), "open wires", len(result.open_wires))
