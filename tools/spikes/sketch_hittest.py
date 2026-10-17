"""Chunk 2 spike (docs/PHASE2-PLAN.md 2.3, risk "Python hit testing on large
sketches"): how long do the pure-Python hit test, point snap and a box
test take on a 400-entity sketch?

Run from the repo root inside .venv::

    python tools/spikes/sketch_hittest.py

The figures go to STATUS.md and set the limits of the chunk 2 drag and
box-selection timing tests. No Qt: the projection is an affine map from
sketch millimetres to screen pixels, as the canvas gives on a top view.
"""

from __future__ import annotations

import math
import os
import random
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from jjcad.core.sketch.hittest import hit_test, snap_point  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402

SCALE = 4.0  # pixels per mm
OFFSET = (683.0, 384.0)
SAMPLES = 200


def project(x: float, y: float) -> tuple[float, float]:
    return (OFFSET[0] + x * SCALE, OFFSET[1] - y * SCALE)


def big_sketch(n: int, seed: int = 1) -> Sketch:
    rng = random.Random(seed)
    sketch = Sketch({"kind": "origin", "name": "XY"})
    for i in range(n):
        kind = i % 4
        x, y = rng.uniform(-150, 150), rng.uniform(-90, 90)
        if kind in (0, 1):
            sketch.add_line((x, y), (x + rng.uniform(-30, 30), y + rng.uniform(-30, 30)))
        elif kind == 2:
            sketch.add_circle((x, y), rng.uniform(2, 15))
        else:
            a0 = rng.uniform(0, 2 * math.pi)
            sketch.add_arc((x, y), rng.uniform(2, 15), a0, a0 + rng.uniform(0.5, 5.0))
    return sketch


def box_test(sketch: Sketch, rect: tuple[float, float, float, float], crossing: bool) -> list[str]:
    """Entities fully inside ``rect`` (enclosing) or touching it (crossing),
    judged on their projected sample points: the spike's naive version."""
    x0, y0, x1, y1 = rect
    out = []
    for entity in sketch.entities.values():
        pts = []
        if entity.type == "line":
            pts = [project(*entity.start), project(*entity.end)]
        elif entity.type in ("circle", "arc"):
            if entity.type == "circle":
                a0, a1 = 0.0, 2 * math.pi
            else:
                a0, a1 = entity.start_angle, entity.end_angle
            steps = 32
            pts = [project(entity.center[0] + entity.radius * math.cos(a0 + (a1 - a0) * k / steps), entity.center[1] + entity.radius * math.sin(a0 + (a1 - a0) * k / steps)) for k in range(steps + 1)]
        else:
            pts = [project(*entity.at)]
        inside = [x0 <= px <= x1 and y0 <= py <= y1 for px, py in pts]
        if (crossing and any(inside)) or (not crossing and all(inside)):
            out.append(entity.id)
    return out


def timeit(fn, count: int) -> tuple[float, float]:
    times = []
    for _ in range(count):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000)
    return statistics.median(times), max(times)


def main() -> int:
    rng = random.Random(7)
    for n in (50, 400, 1000):
        sketch = big_sketch(n)
        points = [(rng.uniform(0, 1366), rng.uniform(0, 768)) for _ in range(SAMPLES)]
        it = iter(points * 10)
        hit_med, hit_max = timeit(lambda: hit_test(sketch, next(it), project), SAMPLES)
        it2 = iter(points * 10)
        snap_med, snap_max = timeit(lambda: snap_point(sketch, next(it2), project), SAMPLES)
        box_med, box_max = timeit(lambda: box_test(sketch, (200, 100, 900, 600), True), 50)
        box2_med, box2_max = timeit(lambda: box_test(sketch, (200, 100, 900, 600), False), 50)
        print(f"{n:5d} entities: hit_test median {hit_med:.2f} ms (max {hit_max:.2f}); snap_point median {snap_med:.2f} ms (max {snap_max:.2f}); "
              f"crossing box median {box_med:.2f} ms (max {box_max:.2f}); enclosing box median {box2_med:.2f} ms (max {box2_max:.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
