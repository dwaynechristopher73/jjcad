"""Chunk 4 spike D: snap and intersection finding at 50 and 400 entities.

What item 5's snap finders and item 4's curve regions cost, measured on
random mixed sketches (lines, arcs, circles, ellipses and fit-point splines
in a 400 x 300 mm field, seen at 2 px per mm) before any limit is written:

  1  the intersection cache, built once per commit: every pair against a
     uniform grid of bounding boxes; analytic line, arc and circle pairs
     against OCCT ``Geom2dAPI_InterCurveCurve`` for pairs with an ellipse
     or a spline; the count of intersections;
  2  the per-move cost of every finder at a cursor position (median and
     worst of 300 random positions): endpoint and centre, midpoint,
     on-curve (curves sampled into polylines once per commit and bucketed
     in a grid), intersection (a grid lookup in the cache), horizontal and
     vertical tracking against an inference set of 8 points, parallel and
     perpendicular against 4 curves; and all of them together;
  3  OCCT's curve-curve intersection per pair kind, which item 4's region
     split pays for every curve pair that the grid does not rule out.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_snaps.py
"""

from __future__ import annotations

import math
import os
import random
import statistics
import sys
import time
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from OCP.Geom2d import Geom2d_Circle, Geom2d_Ellipse, Geom2d_TrimmedCurve  # noqa: E402
from OCP.Geom2dAPI import Geom2dAPI_InterCurveCurve, Geom2dAPI_Interpolate  # noqa: E402
from OCP.GCE2d import GCE2d_MakeSegment  # noqa: E402
from OCP.gp import gp_Ax2d, gp_Ax22d, gp_Dir2d, gp_Pnt2d  # noqa: E402
from OCP.TColgp import TColgp_HArray1OfPnt2d  # noqa: E402

PX_PER_MM = 2.0
SNAP_PX = 8.0
CELL_MM = 20.0
SAMPLES = 48
MOVES = 300


# ---------------------------------------------------------------- random sketches


def random_sketch(n: int, seed: int = 4) -> list[dict]:
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        x, y = rnd.uniform(0, 400), rnd.uniform(0, 300)
        roll = rnd.random()
        if roll < 0.40:
            a = rnd.uniform(0, 2 * math.pi)
            length = rnd.uniform(10, 60)
            out.append({"kind": "line", "p0": (x, y), "p1": (x + length * math.cos(a), y + length * math.sin(a))})
        elif roll < 0.60:
            a0 = rnd.uniform(0, 2 * math.pi)
            out.append({"kind": "arc", "c": (x, y), "r": rnd.uniform(5, 30), "a0": a0, "a1": a0 + rnd.uniform(0.5, 4.0)})
        elif roll < 0.75:
            out.append({"kind": "circle", "c": (x, y), "r": rnd.uniform(3, 25)})
        elif roll < 0.90:
            a = rnd.uniform(5, 30)
            out.append({"kind": "ellipse", "c": (x, y), "a": a, "b": a * rnd.uniform(0.3, 0.9), "t": rnd.uniform(0, math.pi)})
        else:
            pts = [(x + 12 * k, y + rnd.uniform(-10, 10)) for k in range(5)]
            out.append({"kind": "spline", "pts": pts})
    return out


def occt_curve(e):
    kind = e["kind"]
    if kind == "line":
        return GCE2d_MakeSegment(gp_Pnt2d(*e["p0"]), gp_Pnt2d(*e["p1"])).Value()
    if kind in ("circle", "arc"):
        circle = Geom2d_Circle(gp_Ax2d(gp_Pnt2d(*e["c"]), gp_Dir2d(1, 0)), e["r"])
        return circle if kind == "circle" else Geom2d_TrimmedCurve(circle, e["a0"], e["a1"])
    if kind == "ellipse":
        return Geom2d_Ellipse(gp_Ax22d(gp_Pnt2d(*e["c"]), gp_Dir2d(math.cos(e["t"]), math.sin(e["t"])), gp_Dir2d(-math.sin(e["t"]), math.cos(e["t"]))), e["a"], e["b"])
    arr = TColgp_HArray1OfPnt2d(1, len(e["pts"]))
    for i, (px, py) in enumerate(e["pts"], 1):
        arr.SetValue(i, gp_Pnt2d(px, py))
    interp = Geom2dAPI_Interpolate(arr, False, 1e-9)
    interp.Perform()
    return interp.Curve()


def polyline(e, curve) -> list[tuple[float, float]]:
    if e["kind"] == "line":
        return [e["p0"], e["p1"]]
    u0, u1 = curve.FirstParameter(), curve.LastParameter()
    pts = []
    for i in range(SAMPLES + 1):
        p = curve.Value(u0 + (u1 - u0) * i / SAMPLES)
        pts.append((p.X(), p.Y()))
    return pts


def bbox(points) -> tuple[float, float, float, float]:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def cells_of(box, cell=CELL_MM):
    x0, y0, x1, y1 = box
    for i in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
        for j in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
            yield (i, j)


# ---------------------------------------------------------------- analytic intersections


def seg_seg(p, q, r, s):
    d = (q[0] - p[0]) * (s[1] - r[1]) - (q[1] - p[1]) * (s[0] - r[0])
    if abs(d) < 1e-12:
        return []
    t = ((r[0] - p[0]) * (s[1] - r[1]) - (r[1] - p[1]) * (s[0] - r[0])) / d
    u = ((r[0] - p[0]) * (q[1] - p[1]) - (r[1] - p[1]) * (q[0] - p[0])) / d
    return [(p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))] if 0 <= t <= 1 and 0 <= u <= 1 else []


def on_arc(e, pt) -> bool:
    if e["kind"] == "circle":
        return True
    a = math.atan2(pt[1] - e["c"][1], pt[0] - e["c"][0])
    a0 = e["a0"]
    return (a - a0) % (2 * math.pi) <= (e["a1"] - a0) + 1e-12


def seg_circ(p, q, e):
    cx, cy, r = e["c"][0], e["c"][1], e["r"]
    dx, dy = q[0] - p[0], q[1] - p[1]
    fx, fy = p[0] - cx, p[1] - cy
    a = dx * dx + dy * dy
    b = 2 * (fx * dx + fy * dy)
    c = fx * fx + fy * fy - r * r
    disc = b * b - 4 * a * c
    if disc < 0 or a == 0:
        return []
    out = []
    for t in ((-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)):
        if 0 <= t <= 1:
            pt = (p[0] + t * dx, p[1] + t * dy)
            if on_arc(e, pt):
                out.append(pt)
    return out


def circ_circ(e, f):
    (x0, y0), r0, (x1, y1), r1 = e["c"], e["r"], f["c"], f["r"]
    d = math.hypot(x1 - x0, y1 - y0)
    if d == 0 or d > r0 + r1 or d < abs(r0 - r1):
        return []
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - a * a, 0.0))
    mx, my = x0 + a * (x1 - x0) / d, y0 + a * (y1 - y0) / d
    pts = [(mx + h * (y1 - y0) / d, my - h * (x1 - x0) / d), (mx - h * (y1 - y0) / d, my + h * (x1 - x0) / d)]
    return [p for p in pts if on_arc(e, p) and on_arc(f, p)]


ANALYTIC = {"line", "arc", "circle"}


def intersect(e, f, ce, cf, stats):
    ke, kf = e["kind"], f["kind"]
    if ke in ANALYTIC and kf in ANALYTIC:
        stats["analytic"] += 1
        if ke == "line" and kf == "line":
            return seg_seg(e["p0"], e["p1"], f["p0"], f["p1"])
        if ke == "line":
            return seg_circ(e["p0"], e["p1"], f)
        if kf == "line":
            return seg_circ(f["p0"], f["p1"], e)
        return circ_circ(e, f)
    stats["occt"] += 1
    inter = Geom2dAPI_InterCurveCurve(ce, cf, 1e-7)
    return [(inter.Point(i).X(), inter.Point(i).Y()) for i in range(1, inter.NbPoints() + 1)]


def build_cache(ents, curves, polys, use_grid=True):
    stats = defaultdict(int)
    t0 = time.perf_counter()
    if use_grid:
        grid = defaultdict(list)
        for idx, poly in enumerate(polys):
            for cell in cells_of(bbox(poly)):
                grid[cell].append(idx)
        pairs = set()
        for members in grid.values():
            for i in range(len(members)):
                for j in range(i + 1, len(members)):
                    pairs.add((members[i], members[j]))
    else:
        pairs = {(i, j) for i in range(len(ents)) for j in range(i + 1, len(ents))}
    boxes = [bbox(p) for p in polys]
    points = []
    for i, j in pairs:
        a, b = boxes[i], boxes[j]
        if a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]:
            continue
        stats["tested"] += 1
        points.extend(intersect(ents[i], ents[j], curves[i], curves[j], stats))
    return points, 1000 * (time.perf_counter() - t0), len(pairs), stats


# ---------------------------------------------------------------- per-move finders


def screen(p):
    return (p[0] * PX_PER_MM, -p[1] * PX_PER_MM)


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def make_finders(ents, polys, cache):
    points = []
    mids = []
    for e, poly in zip(ents, polys):
        if e["kind"] == "line":
            points += [e["p0"], e["p1"]]
            mids.append(((e["p0"][0] + e["p1"][0]) / 2, (e["p0"][1] + e["p1"][1]) / 2))
        elif e["kind"] == "arc":
            points += [poly[0], poly[-1], e["c"]]
            mids.append(poly[len(poly) // 2])
        elif e["kind"] in ("circle", "ellipse"):
            points.append(e["c"])
        else:
            points += list(e["pts"])
    seg_grid = defaultdict(list)
    for idx, poly in enumerate(polys):
        for a, b in zip(poly, poly[1:]):
            for cell in cells_of(bbox((a, b))):
                seg_grid[cell].append((idx, a, b))
    cache_grid = defaultdict(list)
    for p in cache:
        cache_grid[(int(math.floor(p[0] / CELL_MM)), int(math.floor(p[1] / CELL_MM)))].append(p)
    tol_mm = SNAP_PX / PX_PER_MM
    inference_points = points[:8]
    inference_dirs = [math.atan2(e["p1"][1] - e["p0"][1], e["p1"][0] - e["p0"][0]) for e in ents if e["kind"] == "line"][:4]

    def near_points(cur, pts):
        best = None
        for p in pts:
            d = math.hypot(p[0] - cur[0], p[1] - cur[1])
            if d <= tol_mm and (best is None or d < best[0]):
                best = (d, p)
        return best

    def endpoint(cur):
        return near_points(cur, points)

    def midpoint(cur):
        return near_points(cur, mids)

    def on_curve(cur):
        best = None
        cell = (int(math.floor(cur[0] / CELL_MM)), int(math.floor(cur[1] / CELL_MM)))
        for idx, a, b in seg_grid.get(cell, ()):
            d = seg_dist(cur, a, b)
            if d <= tol_mm and (best is None or d < best[0]):
                best = (d, idx)
        return best

    def intersection(cur):
        cell = (int(math.floor(cur[0] / CELL_MM)), int(math.floor(cur[1] / CELL_MM)))
        return near_points(cur, cache_grid.get(cell, ()))

    def tracking(cur):
        for p in inference_points:
            if abs(p[1] - cur[1]) <= tol_mm or abs(p[0] - cur[0]) <= tol_mm:
                return p
        return None

    def parallel(cur, start=(200.0, 150.0)):
        a = math.atan2(cur[1] - start[1], cur[0] - start[0])
        for d in inference_dirs:
            for target in (d, d + math.pi / 2):
                if abs(math.remainder(a - target, math.pi)) < math.radians(3):
                    return target
        return None

    return {"endpoint and centre": endpoint, "midpoint": midpoint, "on-curve": on_curve, "intersection": intersection, "tracking": tracking, "parallel and perpendicular": parallel}


def main() -> None:
    for n in (50, 400):
        ents = random_sketch(n)
        t0 = time.perf_counter()
        curves = [occt_curve(e) for e in ents]
        polys = [polyline(e, c) for e, c in zip(ents, curves)]
        prep = 1000 * (time.perf_counter() - t0)
        print(f"\n{n} entities ({', '.join(f'{k} {sum(1 for e in ents if e[chr(107) + chr(105) + chr(110) + chr(100)] == k)}' for k in ('line', 'arc', 'circle', 'ellipse', 'spline'))}): OCCT curves and polylines {prep:.1f} ms")
        cache, ms, pairs, stats = build_cache(ents, curves, polys, use_grid=True)
        print(f"   1. intersection cache, grid: {ms:.1f} ms, {pairs} candidate pairs, {stats['tested']} with overlapping boxes ({stats['analytic']} analytic, {stats['occt']} OCCT), {len(cache)} intersections")
        cache2, ms2, pairs2, stats2 = build_cache(ents, curves, polys, use_grid=False)
        print(f"      all pairs: {ms2:.1f} ms, {pairs2} pairs, {stats2['tested']} with overlapping boxes, {len(cache2)} intersections")
        t0 = time.perf_counter()
        finders = make_finders(ents, polys, cache)
        print(f"   2. finder tables (points, midpoints, segment grid, cache grid): {1000 * (time.perf_counter() - t0):.1f} ms")
        rnd = random.Random(9)
        cursors = [(rnd.uniform(0, 400), rnd.uniform(0, 300)) for _ in range(MOVES)]
        totals = []
        for name, fn in finders.items():
            times = []
            for cur in cursors:
                t0 = time.perf_counter()
                fn(cur)
                times.append(1000 * (time.perf_counter() - t0))
            totals.append(times)
            print(f"      {name:28s} median {statistics.median(times):.4f} ms, worst {max(times):.4f} ms")
        combined = [sum(col) for col in zip(*totals)]
        print(f"      all finders per move: median {statistics.median(combined):.3f} ms, worst {max(combined):.3f} ms")

    print("\n3. OCCT curve-curve intersection per pair kind (median of 50)")
    e1 = {"kind": "line", "p0": (-40.0, 1.0), "p1": (40.0, 3.0)}
    e2 = {"kind": "ellipse", "c": (0.0, 0.0), "a": 30.0, "b": 15.0, "t": 0.3}
    e3 = {"kind": "spline", "pts": [(-40.0, -5.0), (-20.0, 10.0), (0.0, -8.0), (20.0, 12.0), (40.0, 0.0)]}
    e4 = {"kind": "circle", "c": (5.0, 0.0), "r": 20.0}
    e5 = {"kind": "spline", "pts": [(-30.0, 15.0), (-10.0, -15.0), (10.0, 15.0), (30.0, -15.0)]}
    for (a, b), label in (((e1, e2), "line-ellipse"), ((e1, e3), "line-spline"), ((e2, e4), "ellipse-circle"), ((e2, e3), "ellipse-spline"), ((e3, e5), "spline-spline"), ((e1, e4), "line-circle (OCCT, for comparison)")):
        ca, cb = occt_curve(a), occt_curve(b)
        times = []
        n_pts = 0
        for _ in range(50):
            t0 = time.perf_counter()
            inter = Geom2dAPI_InterCurveCurve(ca, cb, 1e-7)
            n_pts = inter.NbPoints()
            times.append(1000 * (time.perf_counter() - t0))
        print(f"   {label:36s} {statistics.median(times):.3f} ms, {n_pts} points")


if __name__ == "__main__":
    main()
