"""Snap finders (``core.sketch.snaps``, Phase 2 chunk 4 item 5; reference
2.3, 9.3, 14.7; API 1.9 ``register_snap``).

Measured on Dwayne's PC before the limits were written, on spike D's random
mixes (``test_regions_curves.mixed_sketch``) seen at 2 px per mm: the
per-commit context (points, midpoints, polylines, the intersection cache)
2.0 ms at 50 entities and 29 ms at 400 (worst of five 52 ms; 1123
intersections, the count spike D found); a cursor move through every
finder 0.016 ms median at 50, 0.049 ms median and 0.238 ms worst at 400.
Limits from spike D, two tiers (PC, runner): a move at 400 entities 2 ms
and 8 ms, the context at 400 entities 100 ms and 400 ms.
"""

from __future__ import annotations

import math
import os
import random
import time

import pytest

from jjcad.api import Plugin, PluginContext
from jjcad.core.registry import Registry
from jjcad.core.registry import registry as global_registry
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Ellipse
from jjcad.core.sketch.snaps import BUILTIN_FINDERS, Snap, SnapQuery, build_context, find, find_all, finders, snap_constraints
from jjcad.core.sketch.solve import solve_sketch
from tests.unit.sketch.test_regions_curves import mixed_sketch

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))
LIMIT_MOVE_S = 0.008 if RUNNER else 0.002
LIMIT_CONTEXT_S = 0.400 if RUNNER else 0.100
SCALE = 0.5  # mm per pixel: 2 px per mm, as spike D


def q(point, **kw) -> SnapQuery:
    return SnapQuery(point, kw.pop("mm_per_px", SCALE), **kw)


def two_lines() -> Sketch:
    s = Sketch()
    s.add_line((0, 0), (40, 0))  # L1
    s.add_line((20, -10), (20, 30))  # L2, crossing L1 at (20, 0)
    return s


def test_endpoint_within_eight_pixels_at_any_scale_and_never_an_excluded_point():
    s = two_lines()
    ctx = build_context(s)
    snap = find(ctx, q((41.0, 1.0)))  # 2.8 px away at 2 px per mm
    assert snap.kind == "endpoint" and snap.ref == "L1.end" and snap.point == (40, 0) and snap.pixels == pytest.approx(math.hypot(1, 1) / SCALE)
    assert find(ctx, q((44.5, 0.0))) is None  # 9 px past the end: nothing within reach
    assert find(ctx, q((40.7, 0.0), mm_per_px=0.1)).kind == "endpoint"  # 7 px at 10 px per mm
    assert find(ctx, q((40.9, 0.0), mm_per_px=0.1)) is None  # 9 px: nothing within reach
    assert find(ctx, q((41.0, 1.0), exclude=frozenset({"L1.end"}))) is None or find(ctx, q((41.0, 1.0), exclude=frozenset({"L1.end"}))).ref != "L1.end"


def test_ctrl_suppresses_every_snap():
    ctx = build_context(two_lines())
    assert find(ctx, q((40.5, 0.5), ctrl=True)) is None
    assert find_all(ctx, q((20.2, 0.2), ctrl=True, grid=5.0)) == []


def test_points_come_before_curves_and_objects_before_tracking_and_the_grid():
    s = two_lines()
    ctx = build_context(s)
    snap = find(ctx, q((20.5, 0.5), grid=5.0, inference_points=(("L2.end", (20, 30)),)))
    assert snap.kind == "intersection" and set(snap.refs) == {"L1", "L2"} and snap.point == pytest.approx((20, 0))
    kinds = [c.kind for c in find_all(ctx, q((20.5, 0.5), grid=5.0, inference_points=(("L2.end", (20, 30)),)))]
    assert kinds.index("intersection") < kinds.index("on_curve") < kinds.index("vertical") < kinds.index("grid")
    assert find(ctx, q((7.3, 12.6), grid=5.0)).kind == "grid" and find(ctx, q((7.3, 12.6), grid=5.0)).point == (5.0, 15.0)


def test_centre_and_concentric():
    s = Sketch()
    s.add_circle((10, 10), 5)  # C1
    s._add(Ellipse(s.new_id("ellipse"), "normal", center=(50, 10), major=8, minor=4))
    ctx = build_context(s)
    assert find(ctx, q((10.8, 10.6))).kind == "center" and find(ctx, q((10.8, 10.6))).ref == "C1.center"
    snap = find(ctx, q((10.8, 10.6), placing="center"))
    assert snap.kind == "concentric" and snap.ref == "C1"
    assert snap_constraints(snap, "C2.center", "C2") == [("concentric", ["C1", "C2"])]
    ellipse_centre = find(ctx, q((50.5, 10.5), placing="center"))
    assert ellipse_centre.kind == "center" and ellipse_centre.ref == "E1.center"  # Concentric takes circles and arcs (9.2)


def test_midpoint_near_and_forced_by_shift():
    s = two_lines()
    ctx = build_context(s)
    assert find(ctx, q((10.5, -1.0))).kind == "on_curve"
    s2 = Sketch()
    s2.add_line((0, 0), (40, 0))
    ctx2 = build_context(s2)
    assert find(ctx2, q((20.8, 1.0))).kind == "midpoint" and find(ctx2, q((20.8, 1.0))).point == (20, 0)
    forced = find(ctx2, q((5.0, 1.0), shift=True))  # far from the middle, on the line
    assert forced.kind == "midpoint" and forced.ref == "L1" and forced.point == (20, 0)
    assert snap_constraints(forced, "L2.start") == [("midpoint", ["L2.start", "L1"])]


def test_an_arcs_midpoint_near_and_forced_by_shift_whichever_way_it_turns():
    """Chunk 6b item N19 (9.2: Midpoint takes a line or an arc): near an arc's middle the midpoint snap wins over the
    curve, and Shift anywhere on it forces the middle, half way round its sweep for an arc turning left or right."""
    middle = (20 * math.cos(math.pi / 4), 20 * math.sin(math.pi / 4))
    low = (20 * math.cos(0.4), 20 * math.sin(0.4))  # on the arc, 16 px from its end and 15 px from its middle
    for start, end in ((0.0, math.pi / 2), (math.pi / 2, 0.0)):
        s = Sketch()
        s.add_arc((0, 0), 20, start, end)  # A1
        ctx = build_context(s)
        near = find(ctx, q((middle[0] + 0.8, middle[1] + 0.6)))
        assert near.kind == "midpoint" and near.ref == "A1" and near.point == pytest.approx(middle), (start, near)
        assert find(ctx, q(low)).kind == "on_curve"  # without Shift, far from the middle: the curve
        forced = find(ctx, q(low, shift=True))
        assert forced.kind == "midpoint" and forced.ref == "A1" and forced.point == pytest.approx(middle), (start, forced)
        assert snap_constraints(forced, "L1.start") == [("midpoint", ["L1.start", "A1"])]


def test_shift_in_line_yields_an_arcs_midpoint_only_to_a_tangent_it_offers():
    """N19's review, major 1: once Line has its start, Shift over an arc is Line's tangent (2.3, 11) only where a tangent is
    offered; from inside the arc's circle (a line from its centre) Shift forces the arc's middle, and Shift over a curve
    with no tangent (an ellipse) leaves a line's midpoint beside it."""
    s = Sketch()
    s.add_arc((0, 0), 20, 0.0, math.pi / 2)  # A1
    ctx = build_context(s)
    low = (20 * math.cos(0.4), 20 * math.sin(0.4))
    from_centre = find(ctx, q(low, shift=True, tangent_to_circles=True, anchor=(0.0, 0.0)))
    assert from_centre.kind == "midpoint" and from_centre.ref == "A1", from_centre
    assert from_centre.point == pytest.approx((20 * math.cos(math.pi / 4), 20 * math.sin(math.pi / 4)))
    assert find(ctx, q(low, shift=True, tangent_to_circles=True, anchor=(60.0, 0.0))).kind == "tangent"  # from outside: the tangent
    s2 = Sketch()
    s2.add_line((0, 0), (40, 0))  # L1, its middle at (20, 0)
    s2._add(Ellipse(s2.new_id("ellipse"), "normal", center=(20, 3), major=8, minor=2))  # its lowest point (20, 1), over the middle
    beside = find(build_context(s2), q((20.0, 1.2), shift=True, tangent_to_circles=True, anchor=(-30.0, 0.0)))
    assert beside.kind == "midpoint" and beside.ref == "L1" and beside.point == (20, 0), beside


def test_on_curve_lands_exactly_on_circles_ellipses_and_splines():
    from OCP.Geom2dAPI import Geom2dAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt2d

    from jjcad.core.sketch.entity_types import spec_of

    s = Sketch()
    s.add_circle((0, 0), 10)
    s._add(Ellipse(s.new_id("ellipse"), "normal", center=(40, 0), major=12, minor=5, angle=0.3))
    make_spline(s, [(70, 0), (80, 8), (90, 0), (100, 6)])
    ctx = build_context(s)
    on_circle = find(ctx, q((7.3, 7.0)))
    assert on_circle.kind == "on_curve" and on_circle.ref == "C1" and math.dist(on_circle.point, (0, 0)) == pytest.approx(10)
    for ref, near in (("E1", (40 + 12 * math.cos(0.3) + 0.5, 12 * math.sin(0.3))), ("S1", (85.0, 5.6))):
        snap = find(ctx, q(near))
        assert snap.kind == "on_curve" and snap.ref == ref, (ref, snap)
        curve = spec_of(s.entities[ref]).curve2d(s.entities[ref])
        assert Geom2dAPI_ProjectPointOnCurve(gp_Pnt2d(*snap.point), curve).LowerDistance() < 1e-7
    assert snap_constraints(on_circle, "L9.end") == [("coincident", ["L9.end", "C1"])]


def test_an_intersection_with_an_ellipse_is_on_both_and_writes_two_coincidents():
    s = Sketch()
    s._add(Ellipse(s.new_id("ellipse"), "normal", center=(0, 0), major=20, minor=10))
    s.add_line((-30, 5), (30, 5))  # L1 crosses at x = +-20 sqrt(3)/2
    ctx = build_context(s)
    x = 20 * math.sqrt(1 - 0.25)
    snap = find(ctx, q((x + 1.0, 6.0)))
    assert snap.kind == "intersection" and snap.point == pytest.approx((x, 5.0), abs=1e-7)
    assert snap_constraints(snap, "P1") == [("coincident", ["P1", "E1"]), ("coincident", ["P1", "L1"])] or snap_constraints(snap, "P1") == [("coincident", ["P1", "L1"]), ("coincident", ["P1", "E1"])]
    point = s.add_point(snap.point)  # the tool places the point where the snap says; the constraints then hold it there
    for kind, refs in snap_constraints(snap, point.id):
        s.add_constraint(kind, refs)
    assert solve_sketch(s).status == "ok" and s.point(point.id) == pytest.approx((x, 5.0), abs=1e-6)


def test_horizontal_and_vertical_tracking_from_the_inference_points():
    s = two_lines()
    ctx = build_context(s)
    snap = find(ctx, q((60.0, 1.5), inference_points=(("L1.end", (40, 0)),)))
    assert snap.kind == "horizontal" and snap.point == (60.0, 0) and snap.refs == ("L1.end",) and snap.lines == (((40, 0), (60.0, 0)),)
    assert snap_constraints(snap, "L3.end", "L3") == [("horizontal", ["L1.end", "L3.end"])]
    both = find(ctx, q((61.5, 31.0), inference_points=(("L1.end", (40, 0)), ("P", (60, 50)), ("L2.end", (20, 30)))))
    assert both.kind == "tracking" and both.point == (60, 30) and both.refs == ("L2.end", "P") and len(both.lines) == 2
    # aligned with the line's own start: the line itself is made horizontal (chunk 1's inference)
    own = find(ctx, q((80.0, 61.2), anchor=(60.0, 60.0), anchor_ref="L3.start"))
    assert own.kind == "horizontal" and snap_constraints(own, "L3.end", "L3", line_anchor_ref="L3.start") == [("horizontal", ["L3"])]


def test_parallel_and_perpendicular_to_the_inference_curves():
    s = Sketch()
    s.add_line((0, 0), (30, 10))  # L1, the hovered line
    ctx = build_context(s)
    anchor = (0.0, 40.0)
    along = (anchor[0] + 30 * 2, anchor[1] + 10 * 2 + 1.0)  # 1 mm off the parallel ray: 2 px
    snap = find(ctx, q(along, anchor=anchor, inference_curves=("L1",)))
    assert snap.kind == "parallel" and snap.refs == ("L1",)
    dx, dy = snap.point[0] - anchor[0], snap.point[1] - anchor[1]
    assert dx * 10 - dy * 30 == pytest.approx(0, abs=1e-9)
    assert snap_constraints(snap, "L2.end", "L2") == [("parallel", ["L2", "L1"])]
    across = (anchor[0] - 10 * 2 + 0.8, anchor[1] + 30 * 2)
    perp = find(ctx, q(across, anchor=anchor, inference_curves=("L1",)))
    assert perp.kind == "perpendicular" and (perp.point[0] - anchor[0]) * 30 + (perp.point[1] - anchor[1]) * 10 == pytest.approx(0, abs=1e-9)
    assert find(ctx, q(along, anchor=anchor)) is None or find(ctx, q(along, anchor=anchor)).kind != "parallel"  # not hovered: no hint


def test_shift_over_a_circle_in_line_gives_the_tangent_point():
    s = Sketch()
    s.add_circle((0, 0), 10)
    ctx = build_context(s)
    anchor = (30.0, 0.0)
    snap = find(ctx, q((3.0, 9.6), shift=True, tangent_to_circles=True, anchor=anchor))
    assert snap.kind == "tangent" and snap.ref == "C1"
    radius = (snap.point[0], snap.point[1])
    chord = (snap.point[0] - anchor[0], snap.point[1] - anchor[1])
    assert radius[0] * chord[0] + radius[1] * chord[1] == pytest.approx(0, abs=1e-9) and snap.point[1] > 0  # the upper tangent, nearer the cursor
    assert snap_constraints(snap, "L1.end", "L1") == [("coincident", ["L1.end", "C1"]), ("tangent", ["L1", "C1"])]
    assert find(ctx, q((3.0, 9.6), tangent_to_circles=True, anchor=anchor)).kind == "on_curve"  # no Shift: plain on-curve


def test_an_arc_of_negative_sweep_snaps_only_where_it_is_drawn():
    """X11 (decision 170): an arc turning right keeps its negative sweep (the tangent-arc tools) and covers its end to
    its start; the intersection and tangent snaps read every arc counter-clockwise from its start to its end, so they
    offered the points of the circle's undrawn half and none of the drawn one."""
    s = Sketch()
    s.add_arc((0, 0), 10, math.pi, 0.0)  # A1: the upper half, from (-10, 0) over the top to (10, 0), clockwise
    s.add_line((-20, 8), (20, 8))  # L1 crosses it at (+-6, 8)
    s.add_line((-20, -8), (20, -8))  # L2 crosses only the circle's undrawn half
    ctx = build_context(s)
    snap = find(ctx, q((6.5, 8.5)))
    assert snap is not None and snap.kind == "intersection" and snap.point == pytest.approx((6.0, 8.0), abs=1e-7)
    below = find(ctx, q((6.5, -8.5)))
    assert below is None or below.kind != "intersection", below
    alone = Sketch()
    alone.add_arc((0, 0), 10, math.pi, 0.0)
    ctx = build_context(alone)
    anchor = (30.0, 0.0)
    snap = find(ctx, q((3.0, 9.6), shift=True, tangent_to_circles=True, anchor=anchor))
    assert snap is not None and snap.kind == "tangent" and snap.ref == "A1" and snap.point[1] > 0  # the upper tangent point, on the drawn half
    low = find(ctx, q((3.0, -9.6), shift=True, tangent_to_circles=True, anchor=anchor))
    assert low is None or low.kind != "tangent", low


def test_a_line_continuing_from_an_arc_snaps_to_its_tangent():
    s = Sketch()
    s.add_arc((0, 0), 10, 0, math.pi / 2)  # ends at (0, 10) going towards -x
    ctx = build_context(s)
    snap = find(ctx, q((-20.0, 11.5), anchor=(0.0, 10.0), anchor_ref="A1.end", continue_direction=(-1.0, 0.0), continue_from="A1"))
    assert snap.kind == "tangent" and snap.group == "tracking" and snap.point == pytest.approx((-20.0, 10.0))
    assert snap_constraints(snap, "L1.end", "L1", line_anchor_ref="A1.end") == [("tangent", ["A1", "L1"])]


class ExtraSnapPlugin(Plugin):
    name = "extra-snap"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_snap("origin", lambda context, query: Snap("origin", (0.0, 0.0), pixels=math.dist(query.point, (0, 0)) / query.mm_per_px) if math.dist(query.point, (0, 0)) < 20 * query.mm_per_px else None, "object", 5)


def test_an_add_on_finder_joins_its_group_and_leaves_with_its_plugin():
    s = Sketch()
    s.add_line((3, 0), (40, 0))
    ctx = PluginContext(global_registry, "extra-snap")
    ExtraSnapPlugin().activate(ctx)
    try:
        assert [f.id for f in finders()][:2] == ["origin", "endpoint"]
        snap = find(build_context(s), q((1.0, 0.5)))
        assert snap.kind == "origin" and snap.group == "object"  # 2.2 px from the origin, 4.1 px from L1.start
    finally:
        global_registry.unregister_owner("extra-snap")
    assert find(build_context(s), q((1.0, 0.5))).kind == "endpoint"
    with pytest.raises(ValueError, match="A snap group is one of object, tracking, grid, not 'magnet'"):
        PluginContext(Registry(), "addon").register_snap("x", lambda c, qq: None, "magnet")


def _addon_endpoint(context, query):
    """An add-on's point finder: every point the built-in finds, under its own reference."""
    found = BUILTIN_FINDERS[0].finder(context, query)
    return [Snap(s.kind, s.point, ref=f"addon:{s.ref}", pixels=s.pixels) for s in ([found] if isinstance(found, Snap) else found or [])]


class EndpointPlugin(Plugin):
    name = "addon"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_snap("endpoint", _addon_endpoint, "object", 10)


def test_an_add_on_finder_replaces_a_built_in_with_the_sketch_plugin_loaded_whichever_loads_first():
    """The register_snap promise, as in the app, where the sketch plugin owns the built-in IDs (session 4b defect)."""
    from jjcad.core.plugins import PluginManager

    s = Sketch()
    s.add_line((3, 0), (40, 0))
    near_start = q((3.5, 0.5))
    global_registry.clear()
    try:
        for addon_first in (False, True):
            global_registry.clear()
            manager = PluginManager(global_registry)
            if addon_first:
                EndpointPlugin().activate(PluginContext(global_registry, "addon"))
                manager.load("jjcad.plugins.sketch", "builtin")
            else:
                manager.load("jjcad.plugins.sketch", "builtin")
                EndpointPlugin().activate(PluginContext(global_registry, "addon"))
            owners = {spec.id: spec.owner for spec in global_registry.snaps()}
            assert owners["endpoint"] == "addon" and owners["midpoint"] == "sketch"
            assert find(build_context(s), near_start).ref == "addon:L1.start"
            with pytest.raises(ValueError, match="Snap 'endpoint' already registered by 'addon'"):
                PluginContext(global_registry, "rival").register_snap("endpoint", _addon_endpoint)  # two add-ons: refused
            global_registry.unregister_owner("addon")
            assert {spec.id: spec.owner for spec in global_registry.snaps()}["endpoint"] == "sketch"  # the built-in is back
            assert find(build_context(s), near_start).ref == "L1.start"
            EndpointPlugin().activate(PluginContext(global_registry, "addon"))
            manager.unload_all()  # the sketch plugin leaves: the add-on's finder stays, the built-in table under it
            assert [spec.owner for spec in global_registry.snaps()] == ["addon"]
            global_registry.unregister_owner("addon")
            assert global_registry.snaps() == []
    finally:
        global_registry.clear()


def test_the_built_in_finders_are_registered_by_the_sketch_plugin():
    from jjcad.core.plugins import PluginManager

    reg = Registry()
    manager = PluginManager(reg)
    manager.load("jjcad.plugins.sketch", "builtin")
    assert {s.id for s in reg.snaps()} == {f.id for f in BUILTIN_FINDERS} and all(s.owner == "sketch" for s in reg.snaps())
    assert "quadrant" not in {s.id for s in reg.snaps()}  # answer 3, departure 4
    manager.unload_all()
    assert reg.snaps() == []


@pytest.mark.timing
@pytest.mark.parametrize("count", [50, 400])
def test_snap_timing_stays_within_the_spike_limits(count):
    sketch = mixed_sketch(count)
    build_context(sketch)
    best_context = math.inf
    for _ in range(3):
        start = time.perf_counter()
        ctx = build_context(sketch)
        best_context = min(best_context, time.perf_counter() - start)
    rng = random.Random(1)
    inference = tuple((ref, xy) for ref, _kind, xy in ctx.points[:8])
    curves = tuple(list(ctx.lines)[:4])
    queries = [q((rng.uniform(0, 400), rng.uniform(0, 300)), anchor=(200.0, 150.0), inference_points=inference, inference_curves=curves, grid=5.0 if i % 2 else None, shift=i % 7 == 0, tangent_to_circles=True) for i in range(300)]
    passes = []
    for _ in range(2):  # the same 300 queries twice: each query keeps its faster time (run 460, as run 160)
        fresh = build_context(sketch)  # each pass on a fresh context: its curves are made on demand (curve2d)
        times = []
        for query in queries:
            start = time.perf_counter()
            find(fresh, query)
            times.append(time.perf_counter() - start)
        passes.append(times)
    best = sorted(min(pair) for pair in zip(*passes))
    worst, raw = best[-1], max(max(p) for p in passes)
    line = (f"{count} entities: context {best_context * 1000:.1f} ms (limit {LIMIT_CONTEXT_S * 1000:.0f}), {len(ctx.intersections)} intersections; "
            f"a move {best[len(best) // 2] * 1000:.3f} ms median, {worst * 1000:.3f} ms worst of each query's faster pass, "
            f"{raw * 1000:.3f} ms slowest single query (limit {LIMIT_MOVE_S * 1000:.0f}), {'runner' if RUNNER else 'PC'} tier")
    print(line)
    assert best_context <= LIMIT_CONTEXT_S and worst <= LIMIT_MOVE_S, line
