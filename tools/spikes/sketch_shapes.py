"""Chunk 4 spike C: the constraint sets of the new shapes, measured in PlaneGCS
before any solver case or test expectation is written.

Each set is built on JJ CAD's backend (``jjcad.solver``) where its forms
exist and on the raw PlaneGCS sketch where they do not (the ellipse, the
polygon's shared parameters, the sweep), then diagnosed: dof, redundant and
conflicting tags, and the effect of value changes (re-solved, no flip).

  slot           Center to Center, Overall, Center Point (straight); 3-Point
                 Arc and Center Point Arc (curved), with the construction
                 centreline or centre-path arc the boxes need
  polygon        the composite as equal centre distances plus equal sides
                 about a construction centre point; hexagon dof 4, 3 with a
                 radius; the composite removed leaves free chained lines
  ellipse        two construction half-axis lines from the centre (internal
                 alignment), their lengths and angle as dimensions
  arcs           3-Point arc in a tangent chain; Center Point arc's sweep as
                 a dimension (``arc_angle``), values across 180 degrees
  circles        2-Tangent and 3-Tangent (distance-form tangents), which of
                 the candidate circles the solver lands on
  rectangles     3-Point (perpendicular and parallels), Center (sides by
                 horizontal, parallel, perpendicular, parallel; two
                 construction diagonals; a centre point on both)

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_shapes.py
"""

from __future__ import annotations

import math
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

import planegcs  # noqa: E402

from jjcad.solver.backend import create_backend  # noqa: E402

DEG = math.pi / 180
CURVED_SET = "semicircle caps, outer tangents, outer concentric only"  # the set measured with values (chosen from the variants printed above it)


def show(title: str, b, expect: str = "") -> object:
    t0 = time.perf_counter()
    r = b.solve(probe=False)
    ms = 1000 * (time.perf_counter() - t0)
    print(f"   {title}: status={r.status} dof={r.dof} redundant={r.redundant} partial={r.partially_redundant} conflicting={r.conflicting} ({ms:.2f} ms){'  expect ' + expect if expect else ''}")
    return r


def set_value(b, cid: str, value: float) -> None:
    b._sketch.set_param(b._values[cid], float(value))


def raw(b):
    return b._sketch


def pid(b, ref):
    return b._point_id(ref)


def sid(b, eid):
    return b._curves[eid][1]


def chain(b, joints: list[tuple[str, str]], start: int) -> int:
    for a, c in joints:
        b.add_constraint(f"K{start}", "coincident", [a, c])
        start += 1
    return start


# ---------------------------------------------------------------- straight slots


def straight_slot(b, c1=(0.0, 0.0), c2=(40.0, 0.0), r=5.0, prefix=""):
    """Two lines, two caps, chained and tangent at the four joints, equal caps."""
    ux, uy = (c2[0] - c1[0]), (c2[1] - c1[1])
    length = math.hypot(ux, uy)
    ux, uy = ux / length, uy / length
    nx, ny = -uy, ux
    ang = math.atan2(uy, ux)
    top0, top1 = (c1[0] + r * nx, c1[1] + r * ny), (c2[0] + r * nx, c2[1] + r * ny)
    bot1, bot0 = (c2[0] - r * nx, c2[1] - r * ny), (c1[0] - r * nx, c1[1] - r * ny)
    p = prefix
    b.add_line(f"{p}L1", top0, top1)
    b.add_line(f"{p}L2", bot1, bot0)
    b.add_arc(f"{p}A1", c1, r, ang + math.pi / 2, ang + 3 * math.pi / 2)  # left cap: top to bottom, counter-clockwise
    b.add_arc(f"{p}A2", c2, r, ang - math.pi / 2, ang + math.pi / 2)  # right cap: bottom to top
    k = chain(b, [(f"{p}L1.start", f"{p}A1.start"), (f"{p}A1.end", f"{p}L2.end"), (f"{p}L2.start", f"{p}A2.start"), (f"{p}A2.end", f"{p}L1.end")], 1)
    for pair in ((f"{p}L1", f"{p}A1"), (f"{p}A1", f"{p}L2"), (f"{p}L2", f"{p}A2"), (f"{p}A2", f"{p}L1")):
        b.add_constraint(f"K{k}", "tangent", list(pair))
        k += 1
    b.add_constraint(f"K{k}", "equal", [f"{p}A1", f"{p}A2"])
    return k + 1


def slot_center_to_center():
    print("Slot, Center to Center (construction centreline L0 between the cap centres)")
    b = create_backend()
    k = straight_slot(b)
    show("caps, sides, tangents, equal (no centreline)", b, "dof 5: two centres, width")
    b.add_line("L0", (0.0, 0.0), (40.0, 0.0))
    chain(b, [("L0.start", "A1.center"), ("L0.end", "A2.center")], k)
    show("with the centreline", b, "dof 5")
    b.add_constraint("d1", "distance", ["L0.start", "L0.end"], 40.0)
    b.add_constraint("d2", "angle", ["axis:x", "L0"], 0.0)
    b.add_constraint("d3", "distance", ["L1", "L2"], 10.0)
    show("Distance 40, Angle 0, Width 10 (sides apart)", b, "dof 2")
    b.add_constraint("K90", "fix", ["A1.center"])
    show("first centre fixed", b, "dof 0")
    for d3, d1, d2 in ((16.0, 40.0, 0.0), (16.0, 25.0, 0.0), (4.0, 25.0, 30 * DEG), (4.0, 60.0, 150 * DEG)):
        set_value(b, "d3", d3)
        set_value(b, "d1", d1)
        set_value(b, "d2", d2)
        r = b.solve(probe=False)
        (x0, y0), (x1, y1) = b.point("L0.start"), b.point("L0.end")
        top, bottom = b.point("L1.start"), b.point("L2.end")
        side = (x1 - x0) * (top[1] - y0) - (y1 - y0) * (top[0] - x0)
        print(f"     width {d3:4.1f} length {d1:4.1f} angle {d2 / DEG:5.1f}: status {r.status}, length {math.hypot(x1 - x0, y1 - y0):.4f}, cap radii {b.arc('A1')[2]:.4f} {b.arc('A2')[2]:.4f}, L1 on the left of L0 {side > 0}, L2 on the right {((x1 - x0) * (bottom[1] - y0) - (y1 - y0) * (bottom[0] - x0)) < 0}")
    b2 = create_backend()
    straight_slot(b2)
    b2.add_constraint("d3", "diameter", ["A1"], 10.0)
    show("Width as the cap's diameter instead (no centreline)", b2, "dof 4")


def slot_overall():
    print("Slot, Overall (the construction line runs end to end, through both centres)")
    b = create_backend()
    k = straight_slot(b)
    b.add_line("L0", (-5.0, 0.0), (45.0, 0.0))
    s = raw(b)
    tags = [
        s.point_on_line(pid(b, "A1.center"), sid(b, "L0")),
        s.point_on_line(pid(b, "A2.center"), sid(b, "L0")),
        s.point_on_arc(pid(b, "L0.start"), sid(b, "A1")),
        s.point_on_arc(pid(b, "L0.end"), sid(b, "A2")),
    ]
    b._record("K80", tags)
    show("ends on the caps, centres on the line", b, "dof 5")
    b.add_constraint("d1", "distance", ["L0.start", "L0.end"], 50.0)
    b.add_constraint("d2", "angle", ["axis:x", "L0"], 0.0)
    b.add_constraint("d3", "distance", ["L1", "L2"], 10.0)
    b.add_constraint("K91", "fix", ["L0.start"])
    show("Overall 50, Angle 0, Width 10, one end fixed", b, "dof 0")
    for overall, width in ((70.0, 10.0), (30.0, 20.0), (22.0, 20.0)):
        set_value(b, "d1", overall)
        set_value(b, "d3", width)
        r = b.solve(probe=False)
        c1, c2 = b.point("A1.center"), b.point("A2.center")
        print(f"     overall {overall} width {width}: status {r.status}, centres {math.dist(c1, c2):.4f} apart (overall minus width = {overall - width}), ends {math.dist(b.point('L0.start'), b.point('L0.end')):.4f}")


def slot_center_point():
    print("Slot, Center Point (a construction point at the centreline's midpoint)")
    b = create_backend()
    k = straight_slot(b)
    b.add_line("L0", (0.0, 0.0), (40.0, 0.0))
    k = chain(b, [("L0.start", "A1.center"), ("L0.end", "A2.center")], k)
    b.add_point("P1", 20.0, 0.0)
    b.add_constraint(f"K{k}", "midpoint", ["P1", "L0"])
    show("with the centre point", b, "dof 5")
    b.add_constraint("d1", "distance", ["P1", "A2.center"], 20.0)
    b.add_constraint("d2", "angle", ["axis:x", "L0"], 0.0)
    b.add_constraint("d3", "distance", ["L1", "L2"], 10.0)
    b.add_constraint("K92", "fix", ["P1"])
    show("Half-length 20, Angle 0, Width 10, centre fixed", b, "dof 0")
    set_value(b, "d1", 35.0)
    r = b.solve(probe=False)
    print(f"     half-length 35: status {r.status}, centres at {b.point('A1.center')} and {b.point('A2.center')} (symmetric about P1 {b.point('P1')})")


# ---------------------------------------------------------------- curved slots


def curved_slot(variant: str):
    """Centre path Ap (construction), outer Ao and inner Ai concentric with it,
    caps A1 and A2 centred on the path's ends."""
    b = create_backend()
    R, w, a0, a1 = 30.0, 4.0, 30 * DEG, 120 * DEG
    b.add_arc("Ap", (0.0, 0.0), R, a0, a1)
    b.add_arc("Ao", (0.0, 0.0), R + w, a0, a1)
    b.add_arc("Ai", (0.0, 0.0), R - w, a0, a1)
    b.add_arc("A1", (R * math.cos(a0), R * math.sin(a0)), w, a0 + math.pi, a0 + 2 * math.pi)  # inner point to outer point, round the start
    b.add_arc("A2", (R * math.cos(a1), R * math.sin(a1)), w, a1, a1 + math.pi)  # outer point to inner point, round the end
    k = chain(b, [("A1.end", "Ao.start"), ("Ao.end", "A2.start"), ("A2.end", "Ai.end"), ("Ai.start", "A1.start"), ("A1.center", "Ap.start"), ("A2.center", "Ap.end")], 1)
    b.add_constraint(f"K{k}", "concentric", ["Ao", "Ap"])
    k += 1
    if "outer concentric only" not in variant:
        b.add_constraint(f"K{k}", "concentric", ["Ai", "Ap"])
        k += 1
    pairs = [("A1", "Ao"), ("Ao", "A2"), ("A2", "Ai"), ("Ai", "A1")]
    if variant == "three tangents":
        pairs = pairs[:3]
    if variant.startswith("semicircle caps"):
        pairs = [("A1", "Ao"), ("Ao", "A2")] if "outer tangents" in variant else []
    for pair in pairs:
        b.add_constraint(f"K{k}", "tangent", list(pair))
        k += 1
    if variant == "four tangents and equal" or "equal" in variant.split(", "):
        b.add_constraint(f"K{k}", "equal", ["A1", "A2"])
        k += 1
    if variant.startswith("semicircle caps"):
        s = raw(b)
        b._record(f"K{k}", [s.arc_angle(sid(b, "A1"), s.add_param(math.pi, fixed=True)), s.arc_angle(sid(b, "A2"), s.add_param(math.pi, fixed=True))])
    return b


def curved_slot_parametric():
    """No joint coincidents: one free half-width parameter ``w`` and linear
    parameter relations (``difference``) tie the five arcs together, so no
    point has to lie on two touching circles (the double root every joint
    form above hits). The joints coincide by construction."""
    b = create_backend()
    s = raw(b)
    R, w0, a0, a1 = 30.0, 4.0, 30 * DEG, 120 * DEG
    b.add_arc("Ap", (0.0, 0.0), R, a0, a1)
    b.add_arc("Ao", (0.0, 0.0), R + w0, a0, a1)
    b.add_arc("Ai", (0.0, 0.0), R - w0, a0, a1)
    b.add_arc("A1", (R * math.cos(a0), R * math.sin(a0)), w0, a0 + math.pi, a0 + 2 * math.pi)
    b.add_arc("A2", (R * math.cos(a1), R * math.sin(a1)), w0, a1, a1 + math.pi)
    w = s.add_param(w0)
    zero = s.add_param(0.0, fixed=True)
    half = s.add_param(math.pi, fixed=True)
    full = s.add_param(2 * math.pi, fixed=True)
    P = {name: b._params[name] for name in ("Ap", "Ao", "Ai", "A1", "A2")}  # cx, cy, r, a0, a1
    cx, cy, r, s0, s1 = 0, 1, 2, 3, 4
    tags = [
        s.difference(P["Ap"][cx], P["Ao"][cx], zero), s.difference(P["Ap"][cy], P["Ao"][cy], zero),
        s.difference(P["Ap"][cx], P["Ai"][cx], zero), s.difference(P["Ap"][cy], P["Ai"][cy], zero),
        s.difference(P["Ap"][r], P["Ao"][r], w), s.difference(P["Ai"][r], P["Ap"][r], w),
        s.difference(P["Ap"][s0], P["Ao"][s0], zero), s.difference(P["Ap"][s1], P["Ao"][s1], zero),
        s.difference(P["Ap"][s0], P["Ai"][s0], zero), s.difference(P["Ap"][s1], P["Ai"][s1], zero),
        s.difference(w, P["A1"][r], zero), s.difference(w, P["A2"][r], zero),
        s.difference(P["Ap"][s0], P["A1"][s0], half), s.difference(P["Ap"][s0], P["A1"][s1], full),
        s.difference(P["Ap"][s1], P["A2"][s0], zero), s.difference(P["Ap"][s1], P["A2"][s1], half),
    ]
    b._record("K1", tags)
    b._internal_params.append(w)
    chain(b, [("A1.center", "Ap.start"), ("A2.center", "Ap.end")], 2)
    return b


def slot_curved_parametric():
    print("Curved slot, parametric form (a shared half-width parameter, linear relations, no joint coincidents)")
    b = curved_slot_parametric()
    show("the composite", b, "dof 6: path centre, path radius, two angles, width")
    s = raw(b)
    b.add_constraint("d1", "radius", ["Ap"], 30.0)
    sweep = s.add_param(90 * DEG, fixed=True)
    b._record("d2", [s.arc_angle(sid(b, "Ap"), sweep)])
    b.add_constraint("d3", "diameter", ["A1"], 8.0)
    b.add_constraint("K90", "fix", ["Ap.center"])
    b.add_constraint("K91", "horizontal", ["Ap.center", "Ap.start"])
    show("Radius 30, Angle 90 (sweep), Width 8 (a cap's diameter), centre fixed, start level with it", b, "dof 0")
    for radius, sweep_deg, width in ((40.0, 90.0, 8.0), (40.0, 200.0, 12.0), (25.0, 45.0, 4.0), (25.0, 300.0, 20.0)):
        set_value(b, "d1", radius)
        s.set_param(sweep, sweep_deg * DEG)
        set_value(b, "d3", width)
        r = b.solve(probe=False)
        gaps = max(math.dist(b.point(p), b.point(q)) for p, q in (("A1.end", "Ao.start"), ("Ao.end", "A2.start"), ("A2.end", "Ai.end"), ("Ai.start", "A1.start")))
        _cx, _cy, rp, p0, p1 = b.arc("Ap")
        print(f"     radius {radius} sweep {sweep_deg} width {width}: status {r.status}, path r {rp:.4f} sweep {(p1 - p0) / DEG:.3f}, outer r {b.arc('Ao')[2]:.4f}, inner r {b.arc('Ai')[2]:.4f}, caps {b.arc('A1')[2]:.4f} {b.arc('A2')[2]:.4f}, joints apart at most {gaps:.1e} mm")


def slot_curved():
    print("Curved slots (3-Point Arc and Center Point Arc share one set; they differ in the clicks and boxes)")
    for variant in ("four tangents and equal", "four tangents", "three tangents", "four tangents, outer concentric only", "semicircle caps", "semicircle caps, equal", "semicircle caps, outer tangents", "semicircle caps, outer tangents, equal", "semicircle caps, outer tangents, outer concentric only"):
        b = curved_slot(variant)
        show(variant, b, "dof 6: path centre, path radius, two angles, width")
    b = curved_slot(CURVED_SET)
    s = raw(b)
    b.add_constraint("d1", "radius", ["Ap"], 30.0)
    sweep = s.add_param(90 * DEG, fixed=True)
    b._record("d2", [s.arc_angle(sid(b, "Ap"), sweep)])
    b.add_constraint("d3", "radius", ["A1"], 4.0)
    b.add_constraint("K90", "fix", ["Ap.center"])
    b.add_constraint("K91", "horizontal", ["Ap.center", "Ap.start"])
    show(f"{CURVED_SET} + Radius 30, Angle 90 (sweep), cap radius 4, centre fixed, start level with it", b, "dof 0")
    for radius, sweep_deg, cap in ((40.0, 90.0, 4.0), (40.0, 200.0, 6.0), (25.0, 45.0, 2.0)):
        set_value(b, "d1", radius)
        s.set_param(sweep, sweep_deg * DEG)
        set_value(b, "d3", cap)
        r = b.solve(probe=False)
        _cx, _cy, rp, p0, p1 = b.arc("Ap")
        joints = []
        for cap_arc, joint in (("A1", "A1.end"), ("A1", "A1.start"), ("A2", "A2.start"), ("A2", "A2.end")):
            cx, cy = b.point(f"{cap_arc}.center")
            jx, jy = b.point(joint)
            joints.append(abs(cx * jy - cy * jx))  # zero when the joint lies on the radial line through the cap centre: tangent
        print(f"       joints off the radial lines (zero = tangent): {max(joints):.2e}")
        print(f"     radius {radius} sweep {sweep_deg} cap {cap}: status {r.status}, path r {rp:.4f} sweep {(p1 - p0) / DEG:.3f}, outer r {b.arc('Ao')[2]:.4f}, inner r {b.arc('Ai')[2]:.4f}, caps {b.arc('A1')[2]:.4f} {b.arc('A2')[2]:.4f}")


# ---------------------------------------------------------------- polygon


def polygon(n: int = 6, radius: float = 20.0, composite: bool = True, dimension: bool = False):
    b = create_backend()
    pts = [(radius * math.cos(2 * math.pi * i / n + 0.1), radius * math.sin(2 * math.pi * i / n + 0.1)) for i in range(n)]
    for i in range(n):
        b.add_line(f"L{i + 1}", pts[i], pts[(i + 1) % n])
    k = chain(b, [(f"L{i + 1}.end", f"L{(i + 1) % n + 1}.start") for i in range(n)], 1)
    b.add_point("P1", 0.0, 0.0)
    if composite:
        s = raw(b)
        r = s.add_param(radius)
        side = s.add_param(math.dist(pts[0], pts[1]))
        tags = [s.p2p_distance(pid(b, "P1"), pid(b, f"L{i + 1}.start"), r) for i in range(n)]
        tags += [s.p2p_distance(pid(b, f"L{i + 1}.start"), pid(b, f"L{i + 1}.end"), side) for i in range(n)]
        b._record("K100", tags)
        b._internal_params += [r, side]
    if dimension:
        b.add_constraint("d1", "distance", ["P1", "L1.start"], radius)
    return b


def polygons():
    print("Polygon composite (hexagon): equal centre distances and equal sides about the centre point P1")
    show("composite", polygon(), "dof 4: centre, size, rotation")
    show("composite plus Radius (inscribed: centre to a vertex)", polygon(dimension=True), "dof 3")
    b = polygon()
    b.add_constraint("d1", "distance", ["P1", "L1"], 17.32)
    show("composite plus Radius (circumscribed: centre to a side)", b, "dof 3")
    show("composite removed: six chained lines and a free point", polygon(composite=False), "dof 6 * 2 + 2 = 14")
    for n in (3, 5, 12, 64):
        show(f"{n} sides", polygon(n), "dof 4")
    b = polygon(dimension=True)
    b.add_constraint("K90", "fix", ["P1"])
    b.add_constraint("K91", "horizontal", ["L1"])
    show("radius, centre fixed, first side horizontal", b, "dof 0")
    set_value(b, "d1", 35.0)
    r = b.solve(probe=False)
    lengths = [math.dist(b.point(f"L{i}.start"), b.point(f"L{i}.end")) for i in range(1, 7)]
    print(f"     radius 35: status {r.status}, sides {min(lengths):.4f} to {max(lengths):.4f} (35 expected for a hexagon)")


# ---------------------------------------------------------------- ellipse


def ellipse(with_dims: bool = False):
    b = create_backend()
    s = raw(b)
    a, bb, theta = 30.0, 15.0, 30 * DEG
    c = math.sqrt(a * a - bb * bb)
    b.add_line("L1", (0.0, 0.0), (a * math.cos(theta), a * math.sin(theta)))  # major half-axis
    b.add_line("L2", (0.0, 0.0), (-bb * math.sin(theta), bb * math.cos(theta)))  # minor half-axis
    center = pid(b, "L1.start")
    focus = s.add_point(c * math.cos(theta), c * math.sin(theta))
    e = s.add_ellipse(center, focus, bb)  # the minor radius is a number: the ellipse makes its own parameter
    radmin = None
    t = planegcs.InternalAlignmentType
    tags = [
        s.coincident(pid(b, "L2.start"), center),
        s.internal_alignment_point2ellipse(e, pid(b, "L1.end"), t.EllipsePositiveMajorX),
        s.internal_alignment_point2ellipse(e, pid(b, "L1.end"), t.EllipsePositiveMajorY),
        s.internal_alignment_point2ellipse(e, pid(b, "L2.end"), t.EllipsePositiveMinorX),
        s.internal_alignment_point2ellipse(e, pid(b, "L2.end"), t.EllipsePositiveMinorY),
    ]
    b._record("K1", tags)
    if with_dims:
        b.add_constraint("d1", "distance", ["L1.start", "L1.end"], a)
        b.add_constraint("d2", "angle", ["axis:x", "L1"], theta)
        b.add_constraint("d3", "distance", ["L2.start", "L2.end"], bb)
    return b, e, focus, radmin


def ellipses():
    print("Ellipse with two construction half-axis lines (internal alignment of their outer ends)")
    b, *_ = ellipse()
    show("ellipse and its half-axis lines", b, "dof 5: centre, two radii, rotation")
    b, e, focus, radmin = ellipse(True)
    show("Major 30, Angle 30, Minor 15", b, "dof 2")
    b.add_constraint("K90", "fix", ["L1.start"])
    show("centre fixed", b, "dof 0")
    s = raw(b)
    for major, angle, minor in ((40.0, 30.0, 15.0), (40.0, 100.0, 35.0), (20.0, 10.0, 18.0)):
        set_value(b, "d1", major)
        set_value(b, "d2", angle * DEG)
        set_value(b, "d3", minor)
        r = b.solve(probe=False)
        info = s.get_ellipse(e)
        (cx, cy), (fx, fy) = info.center, info.focus1
        c = math.hypot(fx - cx, fy - cy)
        print(f"     major {major} angle {angle} minor {minor}: status {r.status}, a = {math.hypot(c, info.radmin):.4f}, b = {info.radmin:.4f}, focus angle {math.degrees(math.atan2(fy - cy, fx - cx)):.3f}")
    print("   a point on the ellipse and a line tangent to it")
    b, e, *_ = ellipse(True)
    b.add_constraint("K90", "fix", ["L1.start"])
    b.add_point("P1", 20.0, 25.0)
    b.add_line("L3", (-40.0, 30.0), (40.0, 30.0))
    s = raw(b)
    b._record("K91", [s.point_on_ellipse(pid(b, "P1"), e)])
    b._record("K92", [s.tangent_line_ellipse(sid(b, "L3"), e)])
    show("point on it, line tangent to it", b, "dof 1 (P1 slides) + 4 - 1 (L3 tangent) = 4")
    print(f"     P1 at {tuple(round(v, 3) for v in b.point('P1'))}")


# ---------------------------------------------------------------- arcs


def arcs():
    print("3-Point Arc in a tangent chain (line, arc, line)")
    b = create_backend()
    b.add_line("L1", (-30.0, 0.0), (0.0, 0.0))
    b.add_arc("A1", (0.0, 10.0), 10.0, -90 * DEG, 0.0)
    b.add_line("L2", (10.0, 10.0), (10.0, 40.0))
    k = chain(b, [("L1.end", "A1.start"), ("A1.end", "L2.start")], 1)
    b.add_constraint(f"K{k}", "tangent", ["L1", "A1"])
    b.add_constraint(f"K{k + 1}", "tangent", ["A1", "L2"])
    show("two tangents at shared points", b, "dof 13 - 4 - 2 = 7")
    b.add_constraint("d1", "distance", ["A1.start", "A1.end"], math.dist((0, 0), (10, 10)))
    show("plus the Chord length", b, "dof 6")
    print("Center Point Arc: the sweep as a dimension (arc_angle on a counter-clockwise arc)")
    for drawn in ("counter-clockwise", "clockwise (stored counter-clockwise, ends swapped)"):
        b = create_backend()
        if drawn.startswith("counter"):
            b.add_arc("A1", (0.0, 0.0), 20.0, 10 * DEG, 70 * DEG)
        else:
            b.add_arc("A1", (0.0, 0.0), 20.0, -50 * DEG, 10 * DEG)  # cursor went 10 -> -50; stored from -50 to 10
        s = raw(b)
        sweep = s.add_param(60 * DEG, fixed=True)
        b._record("d1", [s.arc_angle(sid(b, "A1"), sweep)])
        b.add_constraint("K1", "fix", ["A1.center"])
        b.add_constraint("d2", "radius", ["A1"], 20.0)
        show(f"{drawn}: Angle 60, radius, centre fixed", b, "dof 1 (rotation)")
        for value in (90.0, 179.0, 181.0, 270.0, 350.0):
            s.set_param(sweep, value * DEG)
            r = b.solve(probe=False)
            _cx, _cy, _r, p0, p1 = b.arc("A1")
            print(f"     sweep {value:5.1f}: status {r.status}, measured {(p1 - p0) / DEG:8.3f}, start angle {p0 / DEG:8.3f}")


# ---------------------------------------------------------------- tangent circles


def circles():
    print("2-Tangent and 3-Tangent circles (lines fixed; distance-form tangents)")
    for start, label in (((8.0, 6.0), "started inside the triangle"), ((30.0, -12.0), "started below the base")):
        b = create_backend()
        b.add_line("L1", (0.0, 0.0), (40.0, 0.0))
        b.add_line("L2", (40.0, 0.0), (0.0, 30.0))
        b.add_line("L3", (0.0, 30.0), (0.0, 0.0))
        for i, line in enumerate(("L1", "L2", "L3"), 1):
            b.add_constraint(f"K{i}", "fix", [line])
        b.add_circle("C1", start, 5.0)
        b.add_constraint("K4", "tangent", ["L1", "C1"])
        b.add_constraint("K5", "tangent", ["L3", "C1"])
        r1 = show(f"2-Tangent ({label})", b, "dof 1 (the radius)")
        b.add_constraint("d1", "radius", ["C1"], 6.0)
        show("   plus Radius 6", b, "dof 0")
        b2 = create_backend()
        b2.add_line("L1", (0.0, 0.0), (40.0, 0.0))
        b2.add_line("L2", (40.0, 0.0), (0.0, 30.0))
        b2.add_line("L3", (0.0, 30.0), (0.0, 0.0))
        for i, line in enumerate(("L1", "L2", "L3"), 1):
            b2.add_constraint(f"K{i}", "fix", [line])
        b2.add_circle("C1", start, 5.0)
        for i, line in enumerate(("L1", "L2", "L3"), 4):
            b2.add_constraint(f"K{i}", "tangent", [line, "C1"])
        show(f"3-Tangent ({label})", b2, "dof 0")
        cx, cy, rad = b2.circle("C1")
        print(f"     lands at centre ({cx:.3f}, {cy:.3f}) radius {rad:.3f} (incircle: (10, 10) r 10)")
        del r1


# ---------------------------------------------------------------- rectangles


def rectangles():
    print("3-Point Rectangle (perpendicular and two parallels)")
    b = create_backend()
    ang = 25 * DEG
    w, h = 40.0, 20.0
    p0 = (0.0, 0.0)
    p1 = (w * math.cos(ang), w * math.sin(ang))
    p2 = (p1[0] - h * math.sin(ang), p1[1] + h * math.cos(ang))
    p3 = (-h * math.sin(ang), h * math.cos(ang))
    for i, (a, c) in enumerate(((p0, p1), (p1, p2), (p2, p3), (p3, p0)), 1):
        b.add_line(f"L{i}", a, c)
    k = chain(b, [("L1.end", "L2.start"), ("L2.end", "L3.start"), ("L3.end", "L4.start"), ("L4.end", "L1.start")], 1)
    b.add_constraint(f"K{k}", "perpendicular", ["L1", "L2"])
    b.add_constraint(f"K{k + 1}", "parallel", ["L1", "L3"])
    b.add_constraint(f"K{k + 2}", "parallel", ["L2", "L4"])
    show("sides", b, "dof 5: corner, angle, two lengths")
    b.add_constraint("d1", "distance", ["L1.start", "L1.end"], w)
    b.add_constraint("d2", "distance", ["L2.start", "L2.end"], h)
    show("plus Distance 1 and Distance 2", b, "dof 3")
    print("Center Rectangle (horizontal, parallel, perpendicular, parallel; diagonals; a centre point on both)")
    b = create_backend()
    pts = [(-20.0, -10.0), (20.0, -10.0), (20.0, 10.0), (-20.0, 10.0)]
    for i in range(4):
        b.add_line(f"L{i + 1}", pts[i], pts[(i + 1) % 4])
    k = chain(b, [("L1.end", "L2.start"), ("L2.end", "L3.start"), ("L3.end", "L4.start"), ("L4.end", "L1.start")], 1)
    for kind, refs in (("horizontal", ["L1"]), ("parallel", ["L1", "L3"]), ("perpendicular", ["L1", "L2"]), ("parallel", ["L2", "L4"])):
        b.add_constraint(f"K{k}", kind, refs)
        k += 1
    show("sides", b, "dof 4")
    b.add_line("L5", pts[0], pts[2])
    b.add_line("L6", pts[1], pts[3])
    k = chain(b, [("L5.start", "L1.start"), ("L5.end", "L3.start"), ("L6.start", "L2.start"), ("L6.end", "L4.start")], k)
    show("plus the construction diagonals", b, "dof 4")
    b.add_point("P1", 0.0, 0.0)
    b.add_constraint(f"K{k}", "coincident", ["P1", "L5"])
    b.add_constraint(f"K{k + 1}", "coincident", ["P1", "L6"])
    show("plus the centre point on both diagonals", b, "dof 4")
    alt = create_backend()
    for i in range(4):
        alt.add_line(f"L{i + 1}", pts[i], pts[(i + 1) % 4])
    k = chain(alt, [("L1.end", "L2.start"), ("L2.end", "L3.start"), ("L3.end", "L4.start"), ("L4.end", "L1.start")], 1)
    for kind, refs in (("horizontal", ["L1"]), ("horizontal", ["L3"]), ("vertical", ["L2"]), ("vertical", ["L4"])):
        alt.add_constraint(f"K{k}", kind, refs)
        k += 1
    alt.add_line("L5", pts[0], pts[2])
    k = chain(alt, [("L5.start", "L1.start"), ("L5.end", "L3.start")], k)
    alt.add_point("P1", 0.0, 0.0)
    alt.add_constraint(f"K{k}", "midpoint", ["P1", "L5"])
    alt.add_line("L6", pts[1], pts[3])
    k = chain(alt, [("L6.start", "L2.start"), ("L6.end", "L4.start")], k + 1)
    alt.add_constraint(f"K{k}", "coincident", ["P1", "L6"])
    show("the alternative: 2-Point's H and V sides, P1 the midpoint of one diagonal and on the other", alt, "dof 4; the last coincident is implied")
    b.add_constraint("d1", "distance", ["L1.start", "L1.end"], 40.0)
    b.add_constraint("d2", "distance", ["L2.start", "L2.end"], 20.0)
    b.add_constraint("K90", "fix", ["P1"])
    show("Width 40, Height 20, centre fixed", b, "dof 0")
    set_value(b, "d1", 60.0)
    r = b.solve(probe=False)
    print(f"     width 60: status {r.status}, P1 {b.point('P1')}, corners {b.point('L1.start')} {b.point('L3.start')} (centred on P1)")


def main() -> None:
    slot_center_to_center()
    slot_overall()
    slot_center_point()
    slot_curved()
    slot_curved_parametric()
    polygons()
    ellipses()
    arcs()
    circles()
    rectangles()


if __name__ == "__main__":
    main()
