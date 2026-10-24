"""Chunk 5 spike F: the sketch Offset's geometry, measured before any test
expectation is written (docs/PHASE2-PLAN.md, chunk 5, (b) F).

Questions:

  1  the analytic offset of a line-and-arc chain (a bracket and a card
     holder outline, closed, counter-clockwise) against a hand-computed
     answer: lines shifted, arcs concentric, a tangent joint kept, a
     corner met by lengthening or shortening the neighbours (the
     intersection of the two offset curves as extended);
  2  Clipper2 through ``pyclipr`` (integer coordinates; the scale factor
     that keeps 1e-6 mm; arcs given to it as polylines): whether its
     result keeps the offset lines straight within 1e-6 mm, and how far
     its vertices lie from the true offset arcs for a given number of
     segments per arc;
  3  self-crossing results: a 20 x 10 rectangle offset inward by 4, 5 and
     7, a dumbbell (two 10 x 10 squares joined by a 10 x 2 bridge) inward
     by 1.5, which splits it in two, the bracket at -3.5 and the card
     holder at -8: the analytic raw offset is checked for crossings and
     reversed pieces and split at its crossings; a piece is kept by three
     rules compared (its midpoint at the offset distance from the
     original, a winding count, Clipper2's Positive-fill union);
  4  an ellipse's and a fit-point spline's equidistant curve sampled at
     48 and 96 points and fitted as a fit-point spline (OCCT's
     interpolation, as ``core.sketch.splines.interpolate``): the worst
     distance of the fit from the true equidistant curve;
  5  the time of the analytic offset, its crossing check and Clipper2's
     offset at 20, 200 and 2000 segments (median of 5).

Stop rule (the build order): no cp312 Windows wheel installs, or a
line-and-arc offset cannot be made exact to 1e-6 mm by either path: stop
and report.

Results (2026-10-24, this PC; STATUS.md, "Chunk 5 spikes", F):

  1  the analytic offset is within 7.1e-15 mm of the hand-computed answer
     for the bracket and the card holder at +3, -3, +0.5 and +4 mm (lines,
     arcs, tangent joints and the thumb cut-out's two corners);
  2  Clipper2 keeps the offset lines exact (0 to 7e-15 mm at scale 1e6 and
     1e8) but its arcs are polylines off the true offset arc by about the
     chord's sagitta: 1.45e-2 mm at 16 segments per arc, 9.0e-4 at 64,
     5.7e-5 at 256, 4.8e-6 (scale 1e6) or 3.5e-6 (1e8) at 1024; 1e-6 mm
     would need about 4,500 segments per turn on an R7 arc. So the
     analytic offset is the result and Clipper2 does not draw it;
  3  the 20 x 10 rectangle inward by 4 is 12 x 2; by 5 the raw offset has
     zero area and two reversed sides, by 7 area -24 mm2: nothing is left,
     and Clipper2 returns no path either. Survival of the pieces of a
     self-crossing raw offset (cut at its crossings): a piece kept when
     exactly one of its side points (1e-3 mm off its midpoint) is inside
     Clipper2's Positive-fill union of the raw offset (256 segments per
     arc), the same verdict as the distance test, gives the right answer
     in every case (the dumbbell's two 7 x 7 squares; the card holder at
     -8, its R5 corners reversed, the 74 x 39 rectangle less the R18
     thumb, 233.719693 mm), once two kept pieces that overlap on one line
     (the dumbbell's inner sides, 58 mm before) are merged. A winding
     count written here by hand was wrong on the reversed (negative
     radius) arcs, which Clipper2's union handles;
  4  an equidistant curve fitted as a fit-point spline through N samples:
     the ellipse 20 x 10 outward by 3 within 2.1e-3 / 2.2e-4 / 1.5e-5 mm
     (48, 96, 192 samples), inward by 3 within 2.7e-4 / 9.9e-5 / 9.1e-6,
     the S spline (point-symmetric, so both sides alike) by 2 within
     6.1e-4 / 3.2e-5 / 1.9e-6;
  5  time: the analytic offset 0.01, 0.12 and 1.4 ms at 20, 200 and 2000
     segments; the crossing check by a box sweep 0.02, 0.49 and 44 ms (all
     pairs 0.09 and 9.2 ms at 20 and 200, quadratic); Clipper2's union of
     the raw offset 0.8, 8.4 and 111 ms; Clipper2's own offset 0.07, 0.59
     and 16 ms.

The stop rule is not met: pyclipr 0.1.8's cp312 Windows wheel installs
(Clipper2 2.0.1; it needs numpy >= 1.21) and the analytic offset is exact.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_offset.py
"""

from __future__ import annotations

import math
import os
import statistics
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

import numpy as np  # noqa: E402
import pyclipr  # noqa: E402

from jjcad.core.sketch.model import Arc, Line  # noqa: E402
from jjcad.core.sketch.regions import intersections  # noqa: E402
from jjcad.core.sketch.splines import curve2d, interpolate  # noqa: E402

TAU = 2 * math.pi
RUNS = 5


# -- pieces: a line from a to b, or an arc about c of radius r from angle t0 to t1 (t1 < t0: clockwise) --------


def line(a, b):
    return {"kind": "line", "a": (float(a[0]), float(a[1])), "b": (float(b[0]), float(b[1]))}


def arc(c, r, t0, t1):
    return {"kind": "arc", "c": (float(c[0]), float(c[1])), "r": float(r), "t0": float(t0), "t1": float(t1)}


def start(p):
    if p["kind"] == "line":
        return p["a"]
    return (p["c"][0] + p["r"] * math.cos(p["t0"]), p["c"][1] + p["r"] * math.sin(p["t0"]))


def end(p):
    if p["kind"] == "line":
        return p["b"]
    return (p["c"][0] + p["r"] * math.cos(p["t1"]), p["c"][1] + p["r"] * math.sin(p["t1"]))


def direction(p, at_end: bool):
    if p["kind"] == "line":
        dx, dy = p["b"][0] - p["a"][0], p["b"][1] - p["a"][1]
        n = math.hypot(dx, dy)
        return (dx / n, dy / n)
    t = p["t1"] if at_end else p["t0"]
    s = 1.0 if p["t1"] > p["t0"] else -1.0
    return (-s * math.sin(t), s * math.cos(t))


def point_at(p, u: float):
    if p["kind"] == "line":
        return (p["a"][0] + u * (p["b"][0] - p["a"][0]), p["a"][1] + u * (p["b"][1] - p["a"][1]))
    t = p["t0"] + u * (p["t1"] - p["t0"])
    return (p["c"][0] + p["r"] * math.cos(t), p["c"][1] + p["r"] * math.sin(t))


def offset_piece(p, d: float):
    """The piece moved ``d`` to the right of its travel (outward for a counter-clockwise loop)."""
    if p["kind"] == "line":
        ux, uy = direction(p, False)
        nx, ny = uy, -ux
        return line((p["a"][0] + d * nx, p["a"][1] + d * ny), (p["b"][0] + d * nx, p["b"][1] + d * ny))
    ccw = p["t1"] > p["t0"]
    return arc(p["c"], p["r"] + (d if ccw else -d), p["t0"], p["t1"])


def _line_line_ext(a0, a1, b0, b1):
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = a0, a1, b0, b1
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1e-15:
        return []
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    return [(x1 + t * (x2 - x1), y1 + t * (y2 - y1))]


def _line_circle_ext(a0, a1, c, r):
    (x1, y1), (x2, y2) = a0, a1
    dx, dy = x2 - x1, y2 - y1
    qa = dx * dx + dy * dy
    foot = ((c[0] - x1) * dx + (c[1] - y1) * dy) / qa
    fx, fy = x1 + foot * dx, y1 + foot * dy
    h2 = r * r - ((fx - c[0]) ** 2 + (fy - c[1]) ** 2)
    if h2 < -1e-18:
        return []
    h = math.sqrt(max(h2, 0.0)) / math.sqrt(qa)
    return [(fx - h * dx, fy - h * dy), (fx + h * dx, fy + h * dy)]


def _circle_circle_ext(c0, r0, c1, r1):
    d = math.dist(c0, c1)
    if d < 1e-15 or d > r0 + r1 + 1e-12 or d < abs(r0 - r1) - 1e-12:
        return []
    k = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - k * k, 0.0))
    mx, my = c0[0] + k * (c1[0] - c0[0]) / d, c0[1] + k * (c1[1] - c0[1]) / d
    return [(mx + h * (c1[1] - c0[1]) / d, my - h * (c1[0] - c0[0]) / d), (mx - h * (c1[1] - c0[1]) / d, my + h * (c1[0] - c0[0]) / d)]


def extended_crossings(p, q):
    if p["kind"] == "line" and q["kind"] == "line":
        return _line_line_ext(p["a"], p["b"], q["a"], q["b"])
    if p["kind"] == "line":
        return _line_circle_ext(p["a"], p["b"], q["c"], q["r"])
    if q["kind"] == "line":
        return _line_circle_ext(q["a"], q["b"], p["c"], p["r"])
    return _circle_circle_ext(p["c"], p["r"], q["c"], q["r"])


def _set_end(p, xy, at_end: bool):
    if p["kind"] == "line":
        p["b" if at_end else "a"] = xy
        return
    t = math.atan2(xy[1] - p["c"][1], xy[0] - p["c"][0])
    old = p["t1"] if at_end else p["t0"]
    t += TAU * round((old - t) / TAU)  # the angle nearest the old one: the sweep keeps its sense
    p["t1" if at_end else "t0"] = t


def offset_chain(chain, d: float, closed: bool = True):
    """The analytic offset: each piece moved, each joint met. A tangent joint
    stays met by construction; a corner is met at the crossing of the two
    offset curves as extended that lies nearest the joint."""
    out = [offset_piece(p, d) for p in chain]
    n = len(chain)
    joints = range(n) if closed else range(n - 1)
    for i in joints:
        j = (i + 1) % n
        a, b = out[i], out[j]
        if math.dist(end(a), start(b)) < 1e-12:
            continue  # tangent joint
        joint = end(chain[i])
        found = extended_crossings(a, b)
        if not found:
            raise ValueError(f"pieces {i} and {j} no longer meet")
        meet = min(found, key=lambda xy: math.dist(xy, joint))
        _set_end(a, meet, True)
        _set_end(b, meet, False)
    return out


def reversed_pieces(chain, offset):
    """Pieces whose travel turned round (a line now pointing back, an arc whose sweep changed sense or radius fell to zero)."""
    out = []
    for i, (p, q) in enumerate(zip(chain, offset)):
        if p["kind"] == "line":
            u, v = direction(p, False), (q["b"][0] - q["a"][0], q["b"][1] - q["a"][1])
            if u[0] * v[0] + u[1] * v[1] <= 1e-12:
                out.append(i)
        elif q["r"] <= 1e-12 or (q["t1"] - q["t0"]) * (p["t1"] - p["t0"]) <= 0:
            out.append(i)
    return out


def as_model(p):
    """A model Line or Arc for ``regions.intersections`` (an arc stored counter-clockwise)."""
    if p["kind"] == "line":
        return Line("L", start=p["a"], end=p["b"])
    t0, t1 = (p["t0"], p["t1"]) if p["t1"] > p["t0"] else (p["t1"], p["t0"])
    return Arc("A", center=p["c"], radius=p["r"], start_angle=t0, end_angle=t1)


def box(p):
    if p["kind"] == "line":
        (x0, y0), (x1, y1) = p["a"], p["b"]
        return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    (cx, cy), r = p["c"], p["r"]
    return (cx - r, cy - r, cx + r, cy + r)


def crossings(offset, closed: bool = True, sweep: bool = True):
    """(i, j, point) for every crossing of two pieces that are not neighbours in the chain (a touch at an end
    counts). ``sweep``: only pairs whose boxes overlap, found by a sweep over x (the region split's method);
    otherwise every pair."""
    n = len(offset)
    models = [as_model(p) for p in offset]
    boxes = [box(p) for p in offset]
    if sweep:
        order = sorted(range(n), key=lambda k: boxes[k][0])
        active: list[int] = []
        pairs = []
        for i in order:
            active = [j for j in active if boxes[j][2] + 1e-9 >= boxes[i][0]]
            pairs.extend((min(i, j), max(i, j)) for j in active if boxes[j][1] <= boxes[i][3] + 1e-9 and boxes[i][1] <= boxes[j][3] + 1e-9)
            active.append(i)
    else:
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    out = []
    for i, j in pairs:
        if j == i + 1 or (closed and i == 0 and j == n - 1):
            continue
        for xy in intersections(models[i], models[j]):
            out.append((i, j, xy))
    return out


def winding(xy, loop) -> int:
    """The winding number of a closed loop of pieces about ``xy`` (a ray to +x; an arc crossed where the ray meets its circle).
    Wrong for a reversed arc of negative radius (the card holder at -8): measured, not used."""
    w = 0
    x, y = xy
    for p in loop:
        if p["kind"] == "line":
            (x0, y0), (x1, y1) = p["a"], p["b"]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xc = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                if xc > x:
                    w += 1 if y1 > y0 else -1
            continue
        (cx, cy), r = p["c"], p["r"]
        h2 = r * r - (y - cy) ** 2
        if h2 <= 0:
            continue
        for xc in (cx - math.sqrt(h2), cx + math.sqrt(h2)):
            if xc <= x:
                continue
            t = math.atan2(y - cy, xc - cx)
            sweep_ = p["t1"] - p["t0"]
            turned = ((t - p["t0"]) if sweep_ > 0 else (p["t0"] - t)) % TAU
            if turned <= abs(sweep_):
                up = math.cos(t) * (1 if sweep_ > 0 else -1)  # dy/dt of the travel at t, by sign
                if abs(math.cos(t)) > 1e-12:
                    w += 1 if up > 0 else -1
    return w


def normal_left(p, u: float):
    if p["kind"] == "line":
        ux, uy = direction(p, False)
    else:
        t = p["t0"] + u * (p["t1"] - p["t0"])
        s = 1.0 if p["t1"] > p["t0"] else -1.0
        ux, uy = -s * math.sin(t), s * math.cos(t)
    return (-uy, ux)


def merge_overlaps(pieces):
    """Two kept lines on one supporting line whose ranges overlap become one (the dumbbell's inner sides)."""
    lines = [p for p in pieces if p["kind"] == "line"]
    others = [p for p in pieces if p["kind"] != "line"]
    merged = []
    used = [False] * len(lines)
    for i, p in enumerate(lines):
        if used[i]:
            continue
        ux, uy = direction(p, False)
        lo, hi = 0.0, math.dist(p["a"], p["b"])
        for j in range(i + 1, len(lines)):
            q = lines[j]
            if used[j]:
                continue
            vx, vy = direction(q, False)
            if abs(ux * vy - uy * vx) > 1e-12 or ux * vx + uy * vy < 0:
                continue
            off = (q["a"][0] - p["a"][0]) * -uy + (q["a"][1] - p["a"][1]) * ux
            if abs(off) > 1e-9:
                continue
            s0 = (q["a"][0] - p["a"][0]) * ux + (q["a"][1] - p["a"][1]) * uy
            s1 = s0 + math.dist(q["a"], q["b"])
            if s0 < hi - 1e-9 and s1 > lo + 1e-9:  # a real overlap, not two pieces end to end
                lo, hi = min(lo, s0), max(hi, s1)
                used[j] = True
        merged.append(line((p["a"][0] + lo * ux, p["a"][1] + lo * uy), (p["a"][0] + hi * ux, p["a"][1] + hi * uy)))
    return merged + others


def distance_to_piece(xy, p):
    if p["kind"] == "line":
        (x1, y1), (x2, y2) = p["a"], p["b"]
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((xy[0] - x1) * dx + (xy[1] - y1) * dy) / (dx * dx + dy * dy)))
        return math.hypot(xy[0] - x1 - t * dx, xy[1] - y1 - t * dy)
    lo, hi = min(p["t0"], p["t1"]), max(p["t0"], p["t1"])
    t = lo + (math.atan2(xy[1] - p["c"][1], xy[0] - p["c"][0]) - lo) % TAU
    if t <= hi + 1e-12 or t >= lo + TAU - 1e-12:
        return abs(math.dist(xy, p["c"]) - p["r"])
    return min(math.dist(xy, start(p)), math.dist(xy, end(p)))


def distance_to_chain(xy, chain):
    return min(distance_to_piece(xy, p) for p in chain)


def split_piece(p, points):
    """``p`` cut at ``points`` (on it), in travel order."""
    if p["kind"] == "line":
        dx, dy = p["b"][0] - p["a"][0], p["b"][1] - p["a"][1]
        us = sorted(((x - p["a"][0]) * dx + (y - p["a"][1]) * dy) / (dx * dx + dy * dy) for x, y in points)
        cuts = [0.0] + [u for u in us if 1e-12 < u < 1 - 1e-12] + [1.0]
        return [line(point_at(p, u0), point_at(p, u1)) for u0, u1 in zip(cuts, cuts[1:])]
    sweep = p["t1"] - p["t0"]
    us = []
    for x, y in points:
        t = math.atan2(y - p["c"][1], x - p["c"][0])
        turned = ((t - p["t0"]) if sweep > 0 else (p["t0"] - t)) % TAU  # how far along the travel
        us.append(turned / abs(sweep))
    cuts = [0.0] + sorted(u for u in us if 1e-12 < u < 1 - 1e-12) + [1.0]
    return [arc(p["c"], p["r"], p["t0"] + u0 * sweep, p["t0"] + u1 * sweep) for u0, u1 in zip(cuts, cuts[1:])]


SIDE = 1e-3  # mm: the side points of a piece's midpoint for the winding and Clipper2 tests


def split_raw(raw):
    cuts: dict[int, list] = {}
    for i, j, xy in crossings(raw):
        cuts.setdefault(i, []).append(xy)
        cuts.setdefault(j, []).append(xy)
    return [piece for i, p in enumerate(raw) for piece in split_piece(p, cuts.get(i, []))]


def side_points(piece):
    (mx, my), (nx, ny) = point_at(piece, 0.5), normal_left(piece, 0.5)
    return (mx + SIDE * nx, my + SIDE * ny), (mx - SIDE * nx, my - SIDE * ny)


def survive_by_distance(pieces, chain, d):
    """A piece kept when its midpoint lies at |d| or more from the original (the trimmed raw offset)."""
    return [p for p in pieces if distance_to_chain(point_at(p, 0.5), chain) >= abs(d) - 1e-9]


def survive_by_winding(pieces, raw):
    """A piece kept when it bounds the raw offset's positive-winding region (Clipper2's Positive fill rule)."""
    out = []
    for p in pieces:
        left, right = side_points(p)
        if (winding(left, raw) > 0) != (winding(right, raw) > 0):
            out.append(p)
    return out


def _inside(xy, polygons) -> bool:
    inside = False
    for poly in polygons:
        n = len(poly)
        for k in range(n):
            (x0, y0), (x1, y1) = poly[k], poly[(k + 1) % n]
            if (y0 > xy[1]) != (y1 > xy[1]) and xy[0] < x0 + (xy[1] - y0) * (x1 - x0) / (y1 - y0):
                inside = not inside
    return inside


def survive_by_clipper(pieces, raw, per_arc: int = 256):
    """A piece kept when exactly one of its side points is inside Clipper2's Positive union of the raw offset."""
    c = pyclipr.Clipper()
    c.scaleFactor = 10**6
    c.addPath(polygon_of(raw, per_arc), pyclipr.Subject)
    polygons = [np.asarray(path, dtype=float) for path in c.execute(pyclipr.Union, pyclipr.FillRule.Positive)]
    out = []
    for p in pieces:
        left, right = side_points(p)
        if _inside(left, polygons) != _inside(right, polygons):
            out.append(p)
    return out, polygons


def length(pieces) -> float:
    return sum(math.dist(start(p), end(p)) if p["kind"] == "line" else p["r"] * abs(p["t1"] - p["t0"]) for p in pieces)


# -- the chains ---------------------------------------------------------------------------------------------------


def bracket():
    """An L bracket, counter-clockwise: a concave inner fillet R6 and a convex round end R4."""
    return [
        line((0, 0), (60, 0)),
        line((60, 0), (60, 8)),
        line((60, 8), (14, 8)),
        arc((14, 14), 6, -math.pi / 2, -math.pi),  # clockwise: concave
        line((8, 14), (8, 50)),
        arc((4, 50), 4, 0.0, math.pi),  # counter-clockwise: convex
        line((0, 50), (0, 0)),
    ]


def bracket_expected(d: float):
    """By hand: the lines move d out, the R6 fillet becomes R(6 - d), the R4 end R(4 + d); the corners meet at
    (-d, -d), (60 + d, -d) and (60 + d, 8 + d)."""
    return [
        line((-d, -d), (60 + d, -d)),
        line((60 + d, -d), (60 + d, 8 + d)),
        line((60 + d, 8 + d), (14, 8 + d)),
        arc((14, 14), 6 - d, -math.pi / 2, -math.pi),
        line((8 + d, 14), (8 + d, 50)),
        arc((4, 50), 4 + d, 0.0, math.pi),
        line((-d, 50), (-d, -d)),
    ]


def card_holder():
    """A 90 x 55 card holder with R5 corners and an R10 thumb cut-out centred on the top edge, counter-clockwise."""
    h = math.pi / 2
    return [
        line((5, 0), (85, 0)),
        arc((85, 5), 5, -h, 0.0),
        line((90, 5), (90, 50)),
        arc((85, 50), 5, 0.0, h),
        line((85, 55), (55, 55)),
        arc((45, 55), 10, 0.0, -math.pi),  # clockwise: the thumb cut-out, a corner with each top line
        line((35, 55), (5, 55)),
        arc((5, 50), 5, h, math.pi),
        line((0, 50), (0, 5)),
        arc((5, 5), 5, math.pi, 3 * h),
    ]


def card_holder_expected(d: float):
    """By hand: corners R(5 + d), the thumb R(10 - d); the top lines at y = 55 + d meet the thumb circle at
    x = 45 +- sqrt((10 - d)^2 - d^2)."""
    h = math.pi / 2
    w = math.sqrt((10 - d) ** 2 - d ** 2)
    t = math.atan2(d, w)  # the meeting point's angle about the thumb centre
    return [
        line((5, -d), (85, -d)),
        arc((85, 5), 5 + d, -h, 0.0),
        line((90 + d, 5), (90 + d, 50)),
        arc((85, 50), 5 + d, 0.0, h),
        line((85, 55 + d), (45 + w, 55 + d)),
        arc((45, 55), 10 - d, t, -math.pi - t),
        line((45 - w, 55 + d), (5, 55 + d)),
        arc((5, 50), 5 + d, h, math.pi),
        line((-d, 50), (-d, 5)),
        arc((5, 5), 5 + d, math.pi, 3 * h),
    ]


def rectangle(w, h):
    return [line((0, 0), (w, 0)), line((w, 0), (w, h)), line((w, h), (0, h)), line((0, h), (0, 0))]


def dumbbell():
    """Two 10 x 10 squares joined by a 10 x 2 bridge, counter-clockwise."""
    pts = [(0, 0), (10, 0), (10, 4), (20, 4), (20, 0), (30, 0), (30, 10), (20, 10), (20, 6), (10, 6), (10, 10), (0, 10)]
    return [line(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]


def rounded_polygon(n_segments: int, radius: float = 50.0, fillet: float = 2.0):
    """A regular polygon whose corners are filleted: n_segments pieces, half lines and half arcs."""
    k = n_segments // 2
    pieces = []
    corners = [(radius * math.cos(TAU * i / k), radius * math.sin(TAU * i / k)) for i in range(k)]
    turn = TAU / k
    back = fillet * math.tan(turn / 2)
    for i in range(k):
        p0, p1, p2 = corners[i - 1], corners[i], corners[(i + 1) % k]
        u0 = ((p1[0] - p0[0]) / math.dist(p0, p1), (p1[1] - p0[1]) / math.dist(p0, p1))
        u1 = ((p2[0] - p1[0]) / math.dist(p1, p2), (p2[1] - p1[1]) / math.dist(p1, p2))
        a = (p1[0] - back * u0[0], p1[1] - back * u0[1])
        b = (p1[0] + back * u1[0], p1[1] + back * u1[1])
        c = (a[0] - fillet * u0[1], a[1] + fillet * u0[0])  # left of travel: inside
        t0, t1 = math.atan2(a[1] - c[1], a[0] - c[0]), math.atan2(b[1] - c[1], b[0] - c[0])
        if t1 < t0:
            t1 += TAU
        pieces.append(("arc", c, t0, t1, a, b))
    out = []
    for i in range(k):
        _k, c, t0, t1, a, b = pieces[i]
        out.append(arc(c, fillet, t0, t1))
        out.append(line(b, pieces[(i + 1) % k][4]))
    return out


# -- the measurements -----------------------------------------------------------------------------------------------


def piece_error(p, q) -> float:
    """The largest distance between two pieces of the same kind, ends and middle."""
    worst = 0.0
    for u in (0.0, 0.25, 0.5, 0.75, 1.0):
        worst = max(worst, math.dist(point_at(p, u), point_at(q, u)))
    if p["kind"] == "arc":
        worst = max(worst, math.dist(p["c"], q["c"]), abs(p["r"] - q["r"]))
    return worst


def q1_analytic():
    print("== 1 analytic offset against the hand-computed answer ==")
    worst_all = 0.0
    for name, chain, expected in (("bracket", bracket(), bracket_expected), ("card holder", card_holder(), card_holder_expected)):
        for d in (3.0, -3.0, 0.5, 4.0):
            got = offset_chain(chain, d)
            want = expected(d)
            worst = max(piece_error(p, q) for p, q in zip(got, want))
            worst_all = max(worst_all, worst)
            rev = reversed_pieces(chain, got)
            cross = crossings(got)
            print(f"  {name:12s} d={d:+5.1f}: worst {worst:.2e} mm over {len(got)} pieces; reversed {rev}; crossings {len(cross)}")
    print(f"  worst over all: {worst_all:.2e} mm")
    return worst_all


def polygon_of(chain, per_arc: int):
    pts = []
    for p in chain:
        n = 1 if p["kind"] == "line" else per_arc
        for k in range(n):
            pts.append(point_at(p, k / n))
    return np.array(pts, dtype=float)


def clipper_offset(chain, d: float, per_arc: int, scale: int = 10**6, join=pyclipr.JoinType.Miter):
    po = pyclipr.ClipperOffset()
    po.scaleFactor = scale
    po.miterLimit = 10.0
    po.addPath(polygon_of(chain, per_arc), join, pyclipr.EndType.Polygon)
    return [np.asarray(path, dtype=float) for path in po.execute(d)]


def q2_clipper():
    print("== 2 Clipper2 (pyclipr 0.1.8, Clipper2 %s) ==" % pyclipr.clipperVersion)
    print("  scaleFactor: the int64 grid is 1/scale mm; arcs as polylines of N segments; Miter joins")
    results = {}
    for name, chain, expected in (("bracket", bracket(), bracket_expected), ("card holder", card_holder(), card_holder_expected)):
        for per_arc in (16, 64, 256, 1024):
            for scale in (10**6, 10**8):
                d = 3.0
                paths = clipper_offset(chain, d, per_arc, scale)
                want = expected(d)
                on_line, on_arc = 0.0, 0.0
                n_vertices = sum(len(p) for p in paths)
                if not paths:
                    print(f"  {name}: no result")
                    continue
                for path in paths:
                    for x, y in path:
                        dists = [(distance_to_piece((x, y), q), q["kind"]) for q in want]
                        dist, kind = min(dists)
                        if kind == "line":
                            on_line = max(on_line, dist)
                        else:
                            on_arc = max(on_arc, dist)
                results[(name, per_arc, scale)] = (on_line, on_arc)
                print(f"  {name:12s} {per_arc:5d} per arc, scale 1e{int(math.log10(scale))}: {len(paths)} path(s), {n_vertices} vertices; "
                      f"worst off a line {on_line:.2e} mm, off an arc {on_arc:.2e} mm")
    # the chord between two result vertices on an arc is off the arc by its sagitta: what the polyline cannot avoid
    for r, n in ((7.0, 64), (7.0, 1024), (7.0, 4500)):
        print(f"  sagitta of an R{r:g} arc in {n} segments per turn: {r * (1 - math.cos(math.pi / n)):.2e} mm")
    return results


def q3_self_crossing():
    print("== 3 self-crossing results ==")
    for d in (-4.0, -5.0, -7.0):
        chain = rectangle(20, 10)
        raw = offset_chain(chain, d)
        rev = reversed_pieces(chain, raw)
        area = 0.0
        for p in raw:
            (x0, y0), (x1, y1) = p["a"], p["b"]
            area += x0 * y1 - x1 * y0
        paths = clipper_offset(chain, d, 1)
        sizes = [(round(float(np.ptp(p[:, 0])), 6), round(float(np.ptp(p[:, 1])), 6)) for p in paths]
        print(f"  20 x 10 rectangle d={d:+.0f}: raw offset area {area / 2:+.3f} mm2, reversed pieces {rev}; Clipper2: {len(paths)} path(s) {sizes}")
    for name, chain, d, want in (("dumbbell", dumbbell(), -1.5, 56.0), ("bracket", bracket(), -3.5, None), ("card holder", card_holder(), -8.0, None)):
        raw = offset_chain(chain, d)
        rev = reversed_pieces(chain, raw)
        cross = crossings(raw)
        pieces = split_raw(raw)
        by_distance = survive_by_distance(pieces, chain, d)
        by_winding = survive_by_winding(pieces, raw)
        by_clipper, polygons = survive_by_clipper(pieces, raw)
        merged = merge_overlaps(by_winding)
        direct = clipper_offset(chain, d, 256)
        same = sorted(map(id, by_winding)) == sorted(map(id, by_clipper))
        print(f"  {name} d={d:+}: raw {len(raw)} pieces, reversed {rev}, {len(cross)} crossings, {len(pieces)} pieces after the split")
        print(f"    kept by distance {len(by_distance)} ({length(by_distance):.6f} mm), by winding {len(by_winding)} ({length(by_winding):.6f} mm), "
              f"by Clipper2's union {len(by_clipper)} ({length(by_clipper):.6f} mm); winding and Clipper2 keep the same pieces: {same}")
        print(f"    overlaps merged: {len(merged)} pieces, {length(merged):.6f} mm" + (f" (want {want:g})" if want else "")
              + f"; Clipper2's own offset of the original: {len(direct)} path(s), its union of the raw offset {len(polygons)}")


def q4_equidistant():
    print("== 4 an ellipse's and a spline's equidistant curve as a fit-point spline ==")
    from OCP.Geom2d import Geom2d_Ellipse, Geom2d_OffsetCurve
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Ax22d, gp_Dir2d, gp_Pnt2d

    ellipse = Geom2d_Ellipse(gp_Ax22d(gp_Pnt2d(0, 0), gp_Dir2d(1, 0), gp_Dir2d(0, 1)), 20.0, 10.0)
    fit_spline = interpolate([(0, 0), (10, 8), (20, 0), (30, -8), (40, 0)])
    spline = curve2d(fit_spline.poles, fit_spline.knots, fit_spline.mults, fit_spline.degree, fit_spline.periodic)
    for name, curve, d, closed in (("ellipse 20 x 10", ellipse, 3.0, True), ("ellipse 20 x 10", ellipse, -3.0, True), ("S spline", spline, 2.0, False)):
        true = Geom2d_OffsetCurve(curve, d)  # OCCT's positive offset is to the right of the curve's travel, as d is (R10 by +3 is R13)
        u0, u1 = true.FirstParameter(), true.LastParameter()
        for n in (48, 96, 192):
            count = n if closed else n + 1
            pts = [true.Value(u0 + (u1 - u0) * k / n) for k in range(count)]
            fit = interpolate([(p.X(), p.Y()) for p in pts], closed=closed)
            fitted = curve2d(fit.poles, fit.knots, fit.mults, fit.degree, fit.periodic)
            f0, f1 = fitted.FirstParameter(), fitted.LastParameter()
            worst = 0.0
            for k in range(2001):
                q = fitted.Value(f0 + (f1 - f0) * k / 2000)
                proj = Geom2dAPI_ProjectPointOnCurve(q, true)
                if proj.NbPoints():
                    worst = max(worst, proj.LowerDistance())
            print(f"  {name} d={d:+.0f}: {n} samples, the fit's worst distance from the true equidistant curve {worst:.2e} mm")


def q5_timing():
    print("== 5 time (median of %d) ==" % RUNS)
    for n in (20, 200, 2000):
        chain = rounded_polygon(n)
        d = 1.0
        t_off, t_all, t_sweep, t_clip, t_union = [], [], [], [], []
        for _ in range(RUNS):
            t = time.perf_counter()
            raw = offset_chain(chain, d)
            t_off.append(time.perf_counter() - t)
            if n <= 200:
                t = time.perf_counter()
                crossings(raw, sweep=False)
                t_all.append(time.perf_counter() - t)
            t = time.perf_counter()
            found = crossings(raw)
            t_sweep.append(time.perf_counter() - t)
            t = time.perf_counter()
            clipper_offset(chain, d, 16)
            t_clip.append(time.perf_counter() - t)
            t = time.perf_counter()
            survive_by_clipper(raw[:0], raw)  # the union of the raw offset alone (256 per arc)
            t_union.append(time.perf_counter() - t)
        all_pairs = f"{statistics.median(t_all) * 1000:8.2f} ms" if t_all else "   (skipped: quadratic)"
        print(f"  {n:5d} segments: analytic offset {statistics.median(t_off) * 1000:7.2f} ms; crossing check all pairs {all_pairs}, "
              f"box sweep {statistics.median(t_sweep) * 1000:7.2f} ms ({len(found)} found); Clipper2 offset (16 per arc) "
              f"{statistics.median(t_clip) * 1000:7.2f} ms; Clipper2 union of the raw offset (256 per arc) {statistics.median(t_union) * 1000:7.2f} ms")


def main() -> None:
    worst = q1_analytic()
    q2_clipper()
    q3_self_crossing()
    q4_equidistant()
    q5_timing()
    print("== stop rule ==")
    print(f"  pyclipr 0.1.8 imports from {pyclipr.__file__}")
    print(f"  the analytic line-and-arc offset is within {worst:.2e} mm of the hand-computed answer: "
          + ("exact to 1e-6 mm, the rule is not met" if worst <= 1e-6 else "NOT exact to 1e-6 mm: the rule is met, STOP"))


if __name__ == "__main__":
    main()
