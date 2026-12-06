"""Chunk 5 item 2: the modify tools' curve geometry (``core.sketch.geometry2d``,
headless): the crossings of the curves as extended for every type, the end
rule, the nearest crossings either side and the extension past an end, the
exact pieces of every type, the fillet with its refusals, and the timed
first hover of a curve at 400 entities (spike G's 9.4 ms, two tiers, the
figure printed and appended to ``test-output/sketch_crossings.txt``)."""

from __future__ import annotations

import math
import os
import random
import statistics
import time
from pathlib import Path

import pytest

from jjcad.core.sketch import geometry2d as g2
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.solve import solve_sketch

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_crossings.txt"


def off_curve(entity, xy) -> float:
    """How far ``xy`` lies from ``entity``'s curve as extended."""
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    projector = Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*xy), g2._Carrier(entity).geom())
    return projector.LowerDistance() if projector.NbPoints() else math.inf


def every_type() -> Sketch:
    s = Sketch()
    s.add_line((-50, 0), (50, 3))  # L1, the hovered line
    s.add_line((-30, -20), (-30, -8))  # L2: its extension crosses L1
    s.add_arc((0, 0), 12, math.radians(100), math.radians(178))  # A1: L1 crosses it near 174.5 degrees, and its circle near 9
    s.add_circle((25, 0), 6)
    s.add_ellipse((-15, 0), 6, 3, 0.3)
    s.add_ellipse_arc((40, 0), 7, 4, 0.0, 0.2, 2.0)  # EA1: L1 crosses its ellipse off the arc, near its far end
    make_spline(s, [(5, -15), (8, 0), (12, 15)])
    s.add_bspline([(-45, -10), (-42, 14), (-38, -10)], [0.0, 1.0], [3, 3], 2)  # peaks at y = 2, over the line
    s.add_text((60, -5), (80, 5), "JJ")  # text cuts nothing
    s.add_point((0, 2))  # nor does a point
    return s


def test_crossings_of_the_curves_as_extended_are_found_for_every_type_and_say_which_lie_on_the_other_as_drawn():
    s = every_type()
    found = g2.crossings(s, "L1")
    line = s.entities["L1"]
    by_other: dict[str, list] = {}
    for c in found:
        by_other.setdefault(c.other, []).append(c)
        assert off_curve(line, c.point) < 1e-9 and off_curve(s.entities[c.other], c.point) < 1e-9
        assert math.dist(g2.point_at(line, c.u), c.point) < 1e-9
    assert sorted(by_other) == ["A1", "B1", "C1", "E1", "EA1", "L2", "S1"]  # not the text, not the point
    assert [c.u for c in found] == sorted(c.u for c in found)
    assert [c.on_other for c in by_other["L2"]] == [False]  # only L2's extension reaches L1
    assert sorted(c.on_other for c in by_other["A1"]) == [False, True]  # one on the arc as drawn, one on its circle
    assert sorted(c.on_other for c in by_other["EA1"]) == [False, True]
    assert len(by_other["C1"]) == len(by_other["E1"]) == 2 and all(c.on_other for c in by_other["C1"] + by_other["E1"])
    assert len(by_other["S1"]) == 1 and len(by_other["B1"]) == 2


def test_a_crossing_within_a_millionth_of_a_millimetre_of_an_end_is_at_the_end():
    """Spike G: after a solve a joined end's crossing lies up to 7.8e-13 mm from the end."""
    s = Sketch()
    s.add_line((0, 0), (30, 0.3))
    s.add_line((30.2, 0.1), (31, 25))
    s.add_constraint("coincident", ["L1.end", "L2.start"], badge=False)
    s.add_constraint("horizontal", ["L1"])
    solve_sketch(s)
    (corner,) = g2.crossings(s, "L1")
    assert corner.u == 1.0 and corner.other == "L2"
    end = s.entities["L1"].end
    s.entities["L2"].start = (end[0] + 5e-7, end[1])  # 5e-7 mm past the end: at the end
    (past,) = g2.crossings(s, "L1")
    assert past.u == 1.0
    s.entities["L2"].start = (end[0] - 2e-6, end[1])  # 2e-6 mm short of it: a crossing of its own
    (short,) = g2.crossings(s, "L1")
    assert short.u < 1.0 and math.dist(short.point, (end[0] - 2e-6, end[1])) < 1e-9


def test_the_nearest_crossings_either_side_bound_the_piece_and_extend_finds_the_next_crossing_beyond_an_end():
    s = Sketch()
    s.add_line((0, 0), (100, 0))  # L1
    for x in (20, 50, 80):
        s.add_line((x, -10), (x, 10))
    s.add_line((130, -5), (130, 5))  # L5, beyond L1's end
    s.add_line((160, -5), (160, 5))  # L6, further on
    cache = g2.CrossingCache(s)
    u, below, above = cache.nearest("L1", (60, 0.4))
    assert u == pytest.approx(0.6) and (below.other, above.other) == ("L3", "L4")
    _u, below, above = cache.nearest("L1", (10, 0))
    assert below is None and above.other == "L2"  # the piece runs to the start
    found = cache.crossings("L1")
    assert cache.crossings("L1") is found  # kept until the sketch changes
    line = s.entities["L1"]
    assert g2.extension(line, found, "end").other == "L5" and g2.extension(line, found, "start") is None
    g2.extended_to(line, "end", g2.extension(line, found, "end").point)
    assert line.end == pytest.approx((130, 0))
    after = g2.crossings(s, "L1")
    assert g2.extension(line, after, "end").other == "L6"  # a second Extend goes on to the next one (U20)
    # a circle: the cyclic neighbours (every line above is extended, so these sit clear of them all)
    c = s.add_circle((300, 300), 10)
    cut = s.add_line((300, 280), (300, 320))
    _u, below, above = g2.CrossingCache(s).nearest(c.id, (310, 300))  # the circle's right-hand side
    assert (below.other, above.other) == (cut.id, cut.id) and below.point == pytest.approx((300, 290)) and above.point == pytest.approx((300, 310))
    touched = s.add_circle((500, 300), 10)
    tangent = s.add_line((490, 280), (490, 320))  # touches it at (490, 300): one crossing is both neighbours
    (only,) = g2.crossings(s, touched.id)
    assert only.other == tangent.id and g2.CrossingCache(s).nearest(touched.id, (510, 300))[1:] == (only, only)
    # an arc extends round its circle
    a = s.add_arc((200, 0), 10, 0.0, math.pi / 2)
    s.add_line((180, -20), (220, -20))  # crosses nothing: the circle is 10 from the centre, the line 20
    s.add_line((185, -5), (215, -5))  # crosses the arc's circle twice, below the arc
    found = g2.crossings(s, a.id)
    ahead = g2.extension(a, found, "end")
    behind = g2.extension(a, found, "start")
    assert ahead.point[0] < 200 and behind.point[0] > 200  # round from the top past the left / back from the right
    g2.extended_to(a, "end", ahead.point)
    assert a.end == pytest.approx(ahead.point) and a.start == pytest.approx((210, 0))


@pytest.mark.parametrize("kind", ["line", "arc", "circle", "ellipse", "ellipse_arc", "spline", "closed spline", "bspline"])
def test_every_type_splits_exactly_into_a_piece_on_the_original_curve(kind):
    """Spike G: every piece within 1.8e-14 mm of the original; a spline keeps its own poles and knots."""
    s = Sketch()
    if kind == "line":
        e = s.add_line((0, 0), (40, 10))
    elif kind == "arc":
        e = s.add_arc((0, 0), 20, 0.2, 2.5)
    elif kind == "circle":
        e = s.add_circle((5, 5), 12)
    elif kind == "ellipse":
        e = s.add_ellipse((0, 0), 20, 10, 0.4)
    elif kind == "ellipse_arc":
        e = s.add_ellipse_arc((0, 0), 20, 10, 0.4, -0.5, 2.9)
    elif kind == "spline":
        e = make_spline(s, [(0, 0), (10, 8), (20, 0), (30, -8), (40, 0)])
    elif kind == "closed spline":
        e = make_spline(s, [(0, 0), (20, -5), (30, 10), (10, 20)], closed=True)
    else:
        e = s.add_bspline([(0, 0), (10, 15), (20, -5), (30, 10)], [0.0, 0.5, 1.0], [3, 1, 3], 2)
    lo, hi = g2.drawn_range(e)
    u0, u1 = lo + 0.3 * (hi - lo), lo + 0.7 * (hi - lo)
    if kind == "closed spline":
        u0, u1 = lo + 0.8 * (hi - lo), lo + 1.2 * (hi - lo)  # across the seam
    p = g2.piece(e, u0, u1, "X1")
    curve = spec_of(p).curve2d(p)
    a, b = curve.FirstParameter(), curve.LastParameter()
    worst = max(off_curve(e, (curve.Value(a + (b - a) * k / 200).X(), curve.Value(a + (b - a) * k / 200).Y())) for k in range(201))
    assert worst < 1e-9
    first, last = curve.Value(a), curve.Value(b)
    assert math.dist((first.X(), first.Y()), g2.point_at(e, u0)) < 1e-9
    assert math.dist((last.X(), last.Y()), g2.point_at(e, u1 - (hi - lo) * (u1 > hi))) < 1e-9
    expected = {"circle": "arc", "ellipse": "ellipse_arc", "closed spline": "spline"}.get(kind, kind)
    assert p.type == expected
    if p.type == "spline":
        assert not p.closed and p.fit[0] == pytest.approx(g2.point_at(e, u0)) and len(p.params) == len(p.fit)
        piece_sketch = Sketch()
        piece_sketch._add(p)
        poles = list(p.poles)
        report = solve_sketch(piece_sketch)
        assert report.status == "ok" and report.dof == 2 * len(poles)
        assert max(math.dist(x, y) for x, y in zip(poles, p.poles)) < 1e-9  # solved free it stays put


def test_the_fillet_is_tangent_to_both_curves_at_the_radius_and_refused_on_parallel_lines_and_a_line_through_a_circle():
    s = Sketch()
    a, b = s.add_line((0, 0), (120, 0)), s.add_line((120, 0), (120, 90))
    f = g2.fillet(a, (110, 0), b, (120, 10), 5.0)
    assert f.center == pytest.approx((115, 5), abs=1e-9) and f.touch1 == pytest.approx((115, 0), abs=1e-9)
    assert f.touch2 == pytest.approx((120, 5), abs=1e-9) and f.fits1 and f.fits2
    arc = s.add_arc((160, 0), 60, math.pi, math.pi + 1.2)  # a line-arc corner at (100, 0)
    line = s.add_line((0, 0), (100, 0))
    f = g2.fillet(line, (90, 0), arc, (102.7, -17.7), 5.0)
    for curve, touch in ((line, f.touch1), (arc, f.touch2)):
        assert off_curve(curve, touch) < 1e-9 and math.dist(touch, f.center) == pytest.approx(5.0, abs=1e-9)
    assert math.dist(f.center, arc.center) == pytest.approx(65.0, abs=1e-9)  # in the corner, outside the arc's circle
    big = g2.fillet(a, (110, 0), b, (120, 10), 200.0)
    assert not big.fits2  # the touch point lies on the second line's extension: the radius does not fit as drawn
    with pytest.raises(Exception, match="Two parallel lines cannot be filleted"):
        g2.fillet(a, (90, 0), s.add_line((0, 10), (100, 10)), (90, 10), 3.0)
    with pytest.raises(Exception, match="The line crosses the circle: trim it first"):
        g2.fillet(a, (40, 0), s.add_circle((50, 5), 20), (50, 25), 3.0)


def test_a_fillet_whose_only_circle_would_enclose_the_arc_is_refused_in_words():
    """The random-order deep step's seed 187868 (item E20): a 1 mm arc and the line that leaves its end tangent to it,
    filleted at 8 mm. The one circle of that radius tangent to both encloses the arc's own circle and touches it on its
    far side, where no fillet is; the refinement took the arc's nearest point for the contact, its two normals lay
    along one line, and its step left for y = -2e8, where a projection found nothing: a TypeError, not a refusal."""
    s = Sketch()
    arc = s.add_arc((-54.0, 19.0), 1.0, math.pi / 2, math.pi)  # ends at (-55, 19), going down
    line = s.add_line((-55.0, 19.0), (-55.0, 5.0))  # leaves that end straight down: tangent to the arc
    with pytest.raises(SketchError, match="No fillet of radius 8 mm fits between these curves"):
        g2.fillet(arc, (-54.8, 19.2), line, (-55.0, 16.2), 8.0)
    with pytest.raises(SketchError, match="No fillet of radius 8 mm fits between these curves"):
        g2.fillet(line, (-55.0, 16.2), arc, (-54.8, 19.2), 8.0)  # and picked in the other order
    # the same corner with a 1000 mm arc in the line's place: a circle has a nearest point everywhere, so the step that
    # left went on, and what came back was a "fillet" centred 3.7e13 mm away, touching neither curve at its radius
    wide = s.add_arc((-1055.0, 19.0), 1000.0, -0.001, 0.0)  # ends at (-55, 19), tangent to the small arc there
    with pytest.raises(SketchError, match="No fillet of radius 8 mm fits between these curves"):
        g2.fillet(arc, (-54.8, 19.2), wide, (-55.0, 16.2), 8.0)
    with pytest.raises(SketchError, match="No fillet of radius 8 mm fits between these curves"):
        g2.fillet(wide, (-55.0, 16.2), arc, (-54.8, 19.2), 8.0)
    assert g2.FILLET_TOUCH == 1e-6  # a millionth of a millimetre, the sketch's own tolerance for a joint
    # a radius under the arc's own still fits, inside the corner the two make where the line is carried on upwards
    small = s.add_arc((-54.0, 19.0), 6.0, math.pi / 2, math.pi)  # a 6 mm arc ending at (-60, 19)
    side = s.add_line((-57.0, 30.0), (-57.0, 10.0))  # a line crossing it
    f = g2.fillet(small, (-58.0, 23.5), side, (-57.0, 26.0), 1.0)
    assert math.dist(f.center, small.center) in (pytest.approx(5.0, abs=1e-9), pytest.approx(7.0, abs=1e-9))
    assert math.dist(f.touch1, f.center) == pytest.approx(1.0, abs=1e-9) and math.dist(f.touch2, f.center) == pytest.approx(1.0, abs=1e-9)


def random_sketch(n: int, seed: int = 5) -> Sketch:
    """Spike G's sketch: n curves in a 200 mm square, half lines, then arcs, circles, ellipses and fit-point splines."""
    rng = random.Random(seed)
    s = Sketch()
    for i in range(n):
        x, y = rng.uniform(-100, 100), rng.uniform(-100, 100)
        kind = i % 10
        if kind < 5:
            s.add_line((x, y), (x + rng.uniform(-40, 40), y + rng.uniform(-40, 40)))
        elif kind < 7:
            a0 = rng.uniform(0, 2 * math.pi)
            s.add_arc((x, y), rng.uniform(5, 30), a0, a0 + rng.uniform(0.5, 4.0))
        elif kind < 8:
            s.add_circle((x, y), rng.uniform(3, 25))
        elif kind < 9:
            major = rng.uniform(8, 30)
            s.add_ellipse((x, y), major, major * rng.uniform(0.3, 0.9), rng.uniform(0, math.pi))
        else:
            make_spline(s, [(x + 10 * k, y + rng.uniform(-10, 10)) for k in range(5)])
    return s


# Spike G at 400 entities on this PC (RTX 3060 Ti, 2026-10-24): a line 1.4 ms, an ellipse 5.7, a spline 9.4 for the
# first hover after a commit. The PC tier allows about three times that; the runner's shared CPU about five times more.
MAX_FIRST_HOVER_S = 0.150 if RUNNER else 0.030


@pytest.mark.timing
def test_the_first_hover_after_a_commit_finds_a_curves_crossings_at_400_entities_in_time():
    s = random_sketch(400)
    picks = {"line": "L1", "ellipse": "E1", "spline": "S1"}
    lines = []
    for name, entity_id in picks.items():
        times = []
        for _ in range(2):  # the better of two passes (KB B7)
            cache = g2.CrossingCache(s)
            t0 = time.perf_counter()
            found = cache.crossings(entity_id)
            times.append(time.perf_counter() - t0)
        first = min(times)
        t0 = time.perf_counter()
        for k in range(100):
            cache.nearest(entity_id, g2.point_at(s.entities[entity_id], k / 99))
        later = (time.perf_counter() - t0) / 100
        line = (f"400 entities, a {name} hovered first after a commit: {first * 1000:.2f} ms, the better of 2 (the slower {max(times) * 1000:.2f} ms; {len(found)} crossings); "
                f"a later hover {later * 1e6:.1f} us ({'runner' if RUNNER else 'PC'} tier, limit {MAX_FIRST_HOVER_S * 1000:.0f} ms)")
        print(line)
        lines.append((name, first, line))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(f"# crossing search, {time.strftime('%Y-%m-%d %H:%M:%S')}\n" + "".join(line + "\n" for _n, _f, line in lines))
    for name, first, line in lines:
        assert first < MAX_FIRST_HOVER_S, line
    assert statistics.median(f for _n, f, _l in lines) > 0.0
