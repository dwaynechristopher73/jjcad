"""The chains the offset golden files and the solver cases are made of (Phase 2 chunk 5 item 5; spike F's
shapes, ``tools/spikes/sketch_offset.py``): the L bracket, the card holder, the dumbbell and a plain rectangle,
each drawn as joined sketch entities in travel order, counter-clockwise."""

from __future__ import annotations

import math

from jjcad.core.sketch.model import Sketch

TAU = 2 * math.pi


def _line(a, b):
    return ("line", a, b)


def _arc(c, r, t0, t1):
    return ("arc", c, r, t0, t1)  # travel from t0 to t1; t1 < t0 is clockwise (a concave corner)


def bracket_pieces():
    """An L bracket, counter-clockwise: a concave inner fillet R6 and a convex round end R4."""
    return [
        _line((0, 0), (60, 0)), _line((60, 0), (60, 8)), _line((60, 8), (14, 8)), _arc((14, 14), 6, -math.pi / 2, -math.pi),
        _line((8, 14), (8, 50)), _arc((4, 50), 4, 0.0, math.pi), _line((0, 50), (0, 0)),
    ]


def card_holder_pieces():
    """A 90 x 55 card holder with R5 corners and an R10 thumb cut-out centred on the top edge."""
    h = math.pi / 2
    return [
        _line((5, 0), (85, 0)), _arc((85, 5), 5, -h, 0.0), _line((90, 5), (90, 50)), _arc((85, 50), 5, 0.0, h),
        _line((85, 55), (55, 55)), _arc((45, 55), 10, 0.0, -math.pi), _line((35, 55), (5, 55)), _arc((5, 50), 5, h, math.pi),
        _line((0, 50), (0, 5)), _arc((5, 5), 5, math.pi, 3 * h),
    ]


def dumbbell_pieces():
    """Two 10 x 10 squares joined by a 10 x 2 bridge: an inward offset of 1.5 splits it in two."""
    pts = [(0, 0), (10, 0), (10, 4), (20, 4), (20, 0), (30, 0), (30, 10), (20, 10), (20, 6), (10, 6), (10, 10), (0, 10)]
    return [_line(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]


def rectangle_pieces(w: float = 20.0, h: float = 10.0):
    return [_line((0, 0), (w, 0)), _line((w, 0), (w, h)), _line((w, h), (0, h)), _line((0, h), (0, 0))]


def _start(p):
    if p[0] == "line":
        return p[1]
    _k, c, r, t0, _t1 = p
    return (c[0] + r * math.cos(t0), c[1] + r * math.sin(t0))


def _end(p):
    if p[0] == "line":
        return p[2]
    _k, c, r, _t0, t1 = p
    return (c[0] + r * math.cos(t1), c[1] + r * math.sin(t1))


def draw(sketch: Sketch, pieces, closed: bool = True, tangents: bool = False, linetype: str = "normal") -> list[str]:
    """The pieces as sketch entities joined end to end by badge-less coincidents (an arc stored counter-clockwise,
    a clockwise piece reversed); ``tangents`` adds a Tangent at every line-arc joint. Returns the IDs."""
    ids = []
    for p in pieces:
        if p[0] == "line":
            ids.append(sketch.add_line(p[1], p[2], linetype).id)
        else:
            _k, c, r, t0, t1 = p
            lo, hi = (t0, t1) if t1 > t0 else (t1, t0)
            ids.append(sketch.add_arc(c, r, lo, hi, linetype).id)
    n = len(pieces)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        end_a = min((f"{ids[i]}.{r}" for r in ("start", "end")), key=lambda ref: math.dist(sketch.point(ref), _end(pieces[i])))
        start_b = min((f"{ids[j]}.{r}" for r in ("start", "end")), key=lambda ref: math.dist(sketch.point(ref), _start(pieces[j])))
        sketch.add_constraint("coincident", [end_a, start_b], badge=False)
        if tangents and {pieces[i][0], pieces[j][0]} == {"line", "arc"}:
            sketch.add_constraint("tangent", [ids[i], ids[j]])
    return ids


def bracket(sketch: Sketch, tangents: bool = False) -> list[str]:
    return draw(sketch, bracket_pieces(), tangents=tangents)


def card_holder(sketch: Sketch, tangents: bool = False) -> list[str]:
    return draw(sketch, card_holder_pieces(), tangents=tangents)


def dumbbell(sketch: Sketch) -> list[str]:
    return draw(sketch, dumbbell_pieces())


def rectangle(sketch: Sketch, w: float = 20.0, h: float = 10.0) -> list[str]:
    return draw(sketch, rectangle_pieces(w, h))


def bracket_expected(d: float):
    """By hand (spike F): the lines move d out, the R6 fillet becomes R(6 - d), the R4 end R(4 + d); the corners
    meet at (-d, -d), (60 + d, -d) and (60 + d, 8 + d)."""
    return [
        _line((-d, -d), (60 + d, -d)), _line((60 + d, -d), (60 + d, 8 + d)), _line((60 + d, 8 + d), (14, 8 + d)),
        _arc((14, 14), 6 - d, -math.pi / 2, -math.pi), _line((8 + d, 14), (8 + d, 50)), _arc((4, 50), 4 + d, 0.0, math.pi),
        _line((-d, 50), (-d, -d)),
    ]


def card_holder_expected(d: float):
    """By hand (spike F): corners R(5 + d), the thumb R(10 - d); the top lines at y = 55 + d meet the thumb circle
    at x = 45 +- sqrt((10 - d)^2 - d^2)."""
    h = math.pi / 2
    w = math.sqrt((10 - d) ** 2 - d**2)
    t = math.atan2(d, w)
    return [
        _line((5, -d), (85, -d)), _arc((85, 5), 5 + d, -h, 0.0), _line((90 + d, 5), (90 + d, 50)), _arc((85, 50), 5 + d, 0.0, h),
        _line((85, 55 + d), (45 + w, 55 + d)), _arc((45, 55), 10 - d, t, -math.pi - t), _line((45 - w, 55 + d), (5, 55 + d)),
        _arc((5, 50), 5 + d, h, math.pi), _line((-d, 50), (-d, 5)), _arc((5, 5), 5 + d, math.pi, 3 * h),
    ]


def worst_error(entity, want) -> float:
    """How far a copy entity lies from a hand-computed piece (its ends, and an arc's centre and radius)."""
    if want[0] == "line":
        if entity.type != "line":
            return float("inf")
        a, b = entity.start, entity.end
        if math.dist(a, want[1]) > math.dist(b, want[1]):
            a, b = b, a
        return max(math.dist(a, want[1]), math.dist(b, want[2]))
    if entity.type not in ("arc", "circle"):
        return float("inf")
    _k, c, r, _t0, _t1 = want
    worst = max(math.dist(entity.center, c), abs(entity.radius - r))
    if entity.type == "arc":
        ends = (entity.start, entity.end)
        wants = (_start(want), _end(want))
        worst = max(worst, max(min(math.dist(e, w) for w in wants) for e in ends))
    return worst


def total_length(sketch: Sketch, ids) -> float:
    out = 0.0
    for eid in ids:
        e = sketch.entities[eid]
        if e.type == "line":
            out += e.length
        elif e.type == "arc":
            out += e.radius * abs(e.sweep)
        elif e.type == "circle":
            out += TAU * e.radius
    return out
