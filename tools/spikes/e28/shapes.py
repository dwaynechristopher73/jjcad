"""E28: drawings of other shapes through the split and the build, each under a limit of its own.
``python shapes.py <pieces> [name]``"""

from __future__ import annotations

import gc
import math
import sys
import time

sys.path.insert(0, "C:/Users/dwayn/Documents/jjcad")

from jjcad.core.sketch import profiles, regions  # noqa: E402
from jjcad.core.sketch.imported import ImportedDrawing, place  # noqa: E402
from jjcad.core.sketch.model import Circle, Line, Sketch  # noqa: E402
from jjcad.core.sketch.solve import solve_sketch  # noqa: E402
from jjcad.core.sketch.transform import Similarity  # noqa: E402


def line(a, b):
    return Line("", start=a, end=b)


def circle(c, r):
    return Circle("", center=c, radius=r)


def separate(n):
    """Lines that touch nothing."""
    return [line((3 * (i % 200), 3 * (i // 200)), (3 * (i % 200) + 2, 3 * (i // 200) + 1)) for i in range(n)]


def open_polyline(n):
    """One open contour of n sides."""
    p = [(i * 0.5, 5 * math.sin(i * 0.05)) for i in range(n + 1)]
    return [line(a, b) for a, b in zip(p, p[1:])]


def closed_polyline(n):
    p = [((200 + 5 * math.sin(40 * t)) * math.cos(t), (200 + 5 * math.sin(40 * t)) * math.sin(t)) for t in (math.tau * i / n for i in range(n))]
    return [line(a, b) for a, b in zip(p, p[1:] + p[:1])]


def plate(n):
    """An outline of n/2 sides with n/2 round holes in it."""
    side = math.ceil(math.sqrt(n // 2))
    holes = [circle((3 * (i % side) - 1.5 * side, 3 * (i // side) - 1.5 * side), 1.0) for i in range(n // 2)]
    r = 3 * side
    p = [(r * math.cos(math.tau * i / (n // 2)), r * math.sin(math.tau * i / (n // 2))) for i in range(n // 2)]
    return [line(a, b) for a, b in zip(p, p[1:] + p[:1])] + holes


def hatch(n):
    """Upright parallel lines."""
    return [line((i * 0.5, 0.0), (i * 0.5, 100.0)) for i in range(n)]


def hatch_across(n):
    return [line((0.0, i * 0.5), (100.0, i * 0.5)) for i in range(n)]


def rings(n):
    """Circles one inside the next."""
    return [circle((0.0, 0.0), 1.0 + 0.1 * i) for i in range(n)]


def strips(n):
    """Long thin boxes side by side, a hole in each."""
    out = []
    for i in range(n // 5):
        x = 3.0 * i
        p = [(x, 0.0), (x + 2.0, 0.0), (x + 2.0, 1000.0), (x, 1000.0)]
        out += [line(a, b) for a, b in zip(p, p[1:] + p[:1])] + [circle((x + 1.0, 500.0), 0.5)]
    return out


def crossing(n):
    """Lines across lines: n of them, n * n / 4 crossings."""
    half = n // 2
    return [line((i * 1.0, -1.0), (i * 1.0, half * 1.0)) for i in range(half)] + [line((-1.0, i * 1.0), (half * 1.0, i * 1.0)) for i in range(half)]


def fan(n):
    """Spokes from one point to a rim."""
    p = [(100 * math.cos(math.tau * i / (n // 2)), 100 * math.sin(math.tau * i / (n // 2))) for i in range(n // 2)]
    return [line((0.0, 0.0), a) for a in p] + [line(a, b) for a, b in zip(p, p[1:] + p[:1])]


SHAPES = {f.__name__: f for f in (separate, open_polyline, closed_polyline, plate, hatch, hatch_across, rings, strips, crossing, fan)}

if __name__ == "__main__":
    gc.disable()
    n = int(sys.argv[1])
    for name, make in SHAPES.items():
        if len(sys.argv) > 2 and name not in sys.argv[2:]:
            continue
        count = min(n, 300) if name == "crossing" else n
        sketch = Sketch({"kind": "origin", "name": "XY"})
        drawing = ImportedDrawing(name)
        for entity in make(count):
            drawing.add(entity, "0")
        times = []

        def timed(work):
            t = time.perf_counter()
            out = work()
            times.append(time.perf_counter() - t)
            return out

        timed(lambda: place(sketch, drawing, Similarity()))
        report = timed(lambda: solve_sketch(sketch, keep_sides=True))
        found = timed(lambda: regions.cycles(sketch))
        done = timed(lambda: regions.assemble(found))
        timed(lambda: regions.profile_keys(done))
        timed(lambda: profiles.find_loops(sketch))
        result = timed(lambda: profiles.build_result("Sketch1", sketch, profiles.origin_plane("XY"), report))
        words = "place {:.2f}, solve {:.2f}, cycles {:.2f}, assemble {:.2f}, keys {:.2f}, loops {:.2f}, build {:.2f}".format(*times)
        print(f"{name:16s} {len(sketch.entities):7,} curves {len(done):6,} regions {sum(len(r.holes) for r in done):6,} holes: {words}", flush=True)
