"""Chunk 4 item 7: badges on the entity registry, and the glyph names the
snaps and the constraint tools show at the cursor (headless).

A badge on an ellipse or a spline sits on that curve (half way along its
spec's polyline, or at the point it shares), turned with the curve there;
an add-on's entity type registered through API 1.9 gets its badge the same
way; lines, circles and arcs keep chunk 2's places. Every glyph a built-in
snap finder returns and every constraint tool's pictogram is a name the
painter draws (``badges.BADGE_NAMES``)."""

from __future__ import annotations

import math

from jjcad.core.sketch import Sketch
from jjcad.core.sketch.badges import BADGE_NAMES, badge_anchors, tool_pictogram
from jjcad.core.sketch.constraints import BUILTIN_SPECS
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Ellipse
from jjcad.core.sketch.snaps import SnapQuery, build_context, find_all
from tests.unit.sketch.test_entity_types import Zigzag, zigzag_registered  # noqa: F401 - the fixture


def _distance_to_polyline(p, poly) -> float:
    best = math.inf
    for a, b in zip(poly, poly[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length2 = dx * dx + dy * dy
        t = 0.0 if length2 < 1e-24 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
        best = min(best, math.dist(p, (a[0] + t * dx, a[1] + t * dy)))
    return best


def test_a_tangent_badge_on_an_ellipse_and_a_point_on_a_spline_sit_on_those_curves():
    sketch = Sketch()
    ellipse = sketch._add(Ellipse(sketch.new_id("ellipse"), "normal", center=(0.0, 0.0), major=20.0, minor=10.0, angle=0.4))
    line = sketch.add_line((-30, 25), (30, 25))
    tangent = sketch.add_constraint("tangent", [line.id, ellipse.id])
    spline = make_spline(sketch, [(40, 0), (55, 12), (70, -6), (85, 4)])
    point = sketch.add_point((62.0, 3.0))
    on_spline = sketch.add_constraint("coincident", [point.id, spline.id])
    end_on_spline = sketch.add_constraint("coincident", ["L1.end", spline.id])
    from jjcad.core.sketch.entity_types import spec_of

    anchors = {(a.constraint_id, i): a for i, a in enumerate(badge_anchors(sketch))}
    by_id: dict[str, list] = {}
    for (cid, _i), anchor in anchors.items():
        by_id.setdefault(cid, []).append(anchor)
    ellipse_poly = spec_of(ellipse).sample(ellipse)
    on_ellipse = [a for a in by_id[tangent.id] if _distance_to_polyline(a.at, ellipse_poly) < 1e-6]
    assert len(by_id[tangent.id]) == 2 and len(on_ellipse) == 1, by_id[tangent.id]  # one beside the line, one on the ellipse
    a = on_ellipse[0]
    # turned with the ellipse there: the direction is along the polyline segment under the anchor
    step = (a.at[0] + a.direction[0] * 0.2, a.at[1] + a.direction[1] * 0.2)
    assert _distance_to_polyline(step, ellipse_poly) < 0.05, (a.at, a.direction)
    assert math.isclose(math.hypot(*a.direction), 1.0)
    # the point-on-curve coincident on the spline sits at the point, turned with the spline
    (badge,) = by_id[on_spline.id]
    assert badge.at == (62.0, 3.0) and badge.direction == (1.0, 0.0)  # a point entity: its own place, no turn
    (end_badge,) = by_id[end_on_spline.id]
    assert end_badge.at == (30, 25)
    line_dir = (1.0, 0.0)
    assert math.isclose(end_badge.direction[0], line_dir[0]) and math.isclose(end_badge.direction[1], line_dir[1])


def test_an_add_on_entity_type_gets_its_badge_half_way_along_its_polyline(zigzag_registered):
    sketch = Sketch()
    zig = sketch._add(Zigzag(sketch.new_id("zigzag"), pts=((0.0, 0.0), (10.0, 0.0), (10.0, 10.0))))
    other = sketch.add_line((0, 20), (10, 20))
    constraint = sketch.add_constraint("equal", [other.id, zig.id])
    anchors = [a for a in badge_anchors(sketch) if a.constraint_id == constraint.id]
    zig_anchor = [a for a in anchors if a.at != (5.0, 20.0)]
    assert len(anchors) == 2 and len(zig_anchor) == 1
    assert zig_anchor[0].at == (10.0, 0.0)  # half of its 20 mm polyline is the corner
    assert zig_anchor[0].direction in ((1.0, 0.0), (0.0, 1.0))
    on = sketch.add_constraint("coincident", [f"{zig.id}.p1", other.id])
    (point_badge,) = [a for a in badge_anchors(sketch) if a.constraint_id == on.id]
    assert point_badge.at == (10.0, 0.0) and point_badge.direction in ((1.0, 0.0), (0.0, 1.0))  # turned with the zigzag at its corner


def test_lines_circles_and_arcs_keep_their_chunk_2_places():
    sketch = Sketch()
    a = sketch.add_line((0, 0), (40, 0))
    c = sketch.add_circle((60, 10), 5)
    arc = sketch.add_arc((80, 10), 5, 0.0, math.pi)
    k = sketch.add_constraint("equal", [c.id, arc.id])
    h = sketch.add_constraint("horizontal", [a.id])
    anchors = {(x.constraint_id, x.at) for x in badge_anchors(sketch)}
    assert (h.id, (20.0, 0.0)) in anchors
    assert (k.id, (65.0, 10.0)) in anchors
    assert any(cid == k.id and math.isclose(at[0], 80.0, abs_tol=1e-9) and math.isclose(at[1], 15.0) for cid, at in anchors)


def test_every_snap_glyph_and_constraint_tool_pictogram_is_a_badge_the_painter_draws():
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_line((20, -20), (20, 20))
    sketch.add_circle((70, 0), 10)
    sketch.add_arc((70, 40), 10, 0.0, math.pi)
    ctx = build_context(sketch)
    glyphs = set()
    queries = [
        SnapQuery((0.5, 0.2), 0.5), SnapQuery((20.3, 0.2), 0.5), SnapQuery((10.0, 0.4), 0.5), SnapQuery((5.0, 0.3), 0.5, shift=True),
        SnapQuery((70.2, 0.3), 0.5, placing="center"), SnapQuery((80.2, 0.3), 0.5), SnapQuery((79.0, 5.0), 0.5, shift=True, tangent_to_circles=True, anchor=(100.0, 30.0)),
        SnapQuery((30.0, 60.1), 0.5, anchor=(0.0, 60.0)), SnapQuery((10.1, 80.0), 0.5, anchor=(10.0, 60.0)),
        SnapQuery((60.0, 50.0), 0.5, anchor=(50.0, 50.0), inference_curves=("L1", "L2")),
        SnapQuery((50.0, 61.0), 0.5, anchor=(50.0, 50.0), inference_curves=("L1",)),
        SnapQuery((60.0, 52.0), 0.5, anchor=(60.0, 40.0), continue_direction=(0.0, 1.0), continue_from="A1"),
    ]
    kinds = set()
    for query in queries:
        for snap in find_all(ctx, query):
            kinds.add(snap.kind)
            if snap.glyph:
                glyphs.add(snap.glyph)
    assert {"endpoint", "intersection", "midpoint", "concentric", "on_curve", "tangent", "horizontal", "vertical", "parallel", "perpendicular"} <= kinds, kinds
    assert glyphs and glyphs <= BADGE_NAMES, glyphs - BADGE_NAMES
    pictograms = {spec.type: tool_pictogram(spec.type) for spec in BUILTIN_SPECS}
    assert all(pictograms.values()) and set(pictograms.values()) <= BADGE_NAMES, pictograms
