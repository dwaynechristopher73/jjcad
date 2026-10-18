"""Chunk 3 spike: PlaneGCS forms for every dimension type, and how the
diagnosis tells an over-constraining dimension (to be created driven after
a warning) from a conflicting geometric constraint (refused).

Measured, in this order:

  A  one form per dimension type on free geometry: aligned (p2p_distance),
     horizontal and vertical extent (difference on the x or y parameters),
     point to line (p2l_distance), two parallel lines (p2l_distance from an
     end of the second), angle (l2l_angle), radius, diameter, line or point
     to a circle's centre (p2l_distance / p2p_distance to the centre) or to
     its edge (c2l_distance / p2c_distance), circle to circle edge
     (c2c_distance); each as driving (dof drops by one?) and as driven
     (dof unchanged, the value reads the measurement?), with the sign
     convention of each form.
  B  a driving dimension on an already determined measure, at the measured
     value and at another value: what the diagnosis says before and after
     the solve, and whether the dof changes. The same as driven.
  C  negative and zero values on distance, angle and radius.
  D  the angle PlaneGCS reads for the four quadrants, and where a driving
     angle converges from each.
  E  a value change that would flip a line end for end (40 -> -40) and a
     change through zero.

Run from the repo root inside .venv::

    python tools/spikes/sketch_dimensions.py
"""

from __future__ import annotations

import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from jjcad.solver.backend import create_backend  # noqa: E402


def show(title: str, backend, before_dof: int | None = None) -> object:
    result = backend.solve(probe=False)
    delta = "" if before_dof is None else f" (was {before_dof}, change {result.dof - before_dof:+d})"
    print(f"  {title}: status={result.status} dof={result.dof}{delta} redundant={result.redundant} partial={result.partially_redundant} conflicting={result.conflicting}")
    return result


def pre_diagnosis(backend) -> str:
    backend._realise_tangents()
    d = backend._sketch.diagnose()
    return f"dof={d.dof} redundant={backend._ids(d.redundant)} partial={backend._ids(d.partially_redundant)} conflicting={backend._ids(d.conflicting)}"


def raw_param(backend, cid: str, value: float, driving: bool) -> int:
    param = backend._sketch.add_param(float(value), fixed=driving)
    backend._values[cid] = param
    return param


def xy_params(backend, ref: str) -> tuple[int, int]:
    ids = backend._sketch.get_point_param_ids(backend._point_id(ref))
    return int(ids[0]), int(ids[1])


# ---------------------------------------------------------------------------
# A: one form per type
# ---------------------------------------------------------------------------


def section_a() -> None:
    print("A. Forms on free geometry (dof change and driven read-back)")
    forms = {
        "aligned p2p_distance": lambda b, drv: (
            [b.add_line("L1", (0, 0), (30, 40))],
            b.add_constraint("d1", "distance", ["L1.start", "L1.end"], 50.0, driving=drv),
        ),
        "horizontal extent difference(x)": lambda b, drv: (
            b.add_line("L1", (0, 0), (30, 40)),
            b._record("d1", [b._sketch.difference(xy_params(b, "L1.start")[0], xy_params(b, "L1.end")[0], raw_param(b, "d1", 30.0, drv), driving=drv)]),
        ),
        "vertical extent difference(y)": lambda b, drv: (
            b.add_line("L1", (0, 0), (30, 40)),
            b._record("d1", [b._sketch.difference(xy_params(b, "L1.start")[1], xy_params(b, "L1.end")[1], raw_param(b, "d1", 40.0, drv), driving=drv)]),
        ),
        "point to line p2l_distance": lambda b, drv: (
            b.add_line("L1", (0, 0), (40, 0)),
            b.add_point("P1", 10, 7),
            b.add_constraint("d1", "distance", ["P1", "L1"], 7.0, driving=drv),
        ),
        "parallel lines p2l_distance(L2.start, L1)": lambda b, drv: (
            b.add_line("L1", (0, 0), (40, 0)),
            b.add_line("L2", (5, 12), (35, 12)),
            b.add_constraint("K1", "parallel", ["L1", "L2"]),
            b.add_constraint("d1", "distance", ["L2.start", "L1"], 12.0, driving=drv),
        ),
        "angle l2l_angle": lambda b, drv: (
            b.add_line("L1", (0, 0), (40, 0)),
            b.add_line("L2", (0, 0), (30, 30)),
            b.add_constraint("d1", "angle", ["L1", "L2"], math.radians(45), driving=drv),
        ),
        "radius": lambda b, drv: (
            b.add_circle("C1", (10, 10), 5),
            b.add_constraint("d1", "radius", ["C1"], 5.0, driving=drv),
        ),
        "diameter": lambda b, drv: (
            b.add_circle("C1", (10, 10), 5),
            b.add_constraint("d1", "diameter", ["C1"], 10.0, driving=drv),
        ),
        "arc radius": lambda b, drv: (
            b.add_arc("A1", (0, 0), 10, 0.0, math.pi / 2),
            b.add_constraint("d1", "radius", ["A1"], 10.0, driving=drv),
        ),
        "line to circle centre p2l_distance(C1.center, L1)": lambda b, drv: (
            b.add_line("L1", (0, 0), (40, 0)),
            b.add_circle("C1", (20, 15), 5),
            b.add_constraint("d1", "distance", ["C1.center", "L1"], 15.0, driving=drv),
        ),
        "point to circle centre p2p_distance": lambda b, drv: (
            b.add_point("P1", 0, 0),
            b.add_circle("C1", (20, 15), 5),
            b.add_constraint("d1", "distance", ["P1", "C1.center"], 25.0, driving=drv),
        ),
        "line to circle edge c2l_distance": lambda b, drv: (
            b.add_line("L1", (0, 0), (40, 0)),
            b.add_circle("C1", (20, 15), 5),
            b._record("d1", [b._sketch.c2l_distance(b._curve("C1")[1], b._curve("L1")[1], raw_param(b, "d1", 10.0, drv), driving=drv)]),
        ),
        "point to circle edge p2c_distance": lambda b, drv: (
            b.add_point("P1", 0, 0),
            b.add_circle("C1", (20, 15), 5),
            b._record("d1", [b._sketch.p2c_distance(b._point_id("P1"), b._curve("C1")[1], raw_param(b, "d1", 20.0, drv), driving=drv)]),
        ),
        "circle to circle edge c2c_distance": lambda b, drv: (
            b.add_circle("C1", (0, 0), 5),
            b.add_circle("C2", (30, 0), 8),
            b._record("d1", [b._sketch.c2c_distance(b._curve("C1")[1], b._curve("C2")[1], raw_param(b, "d1", 17.0, drv), driving=drv)]),
        ),
        "arc to line edge a2l_distance": lambda b, drv: (
            b.add_line("L1", (0, 0), (40, 0)),
            b.add_arc("A1", (20, 15), 5, 0.0, math.pi),
            b._record("d1", [b._sketch.a2l_distance(b._curve("A1")[1], b._curve("L1")[1], raw_param(b, "d1", 10.0, drv), driving=drv)]),
        ),
    }
    for name, build in forms.items():
        for drv in (True, False):
            b = create_backend()
            build(b, drv)
            res = b.solve(probe=False)
            value = b.value_of("d1")
            print(f"  {name:48s} {'driving' if drv else 'driven '}: status={res.status} dof={res.dof} redundant={res.redundant} conflicting={res.conflicting} value_of={value if value is None else round(value, 6)}")


# ---------------------------------------------------------------------------
# sign conventions
# ---------------------------------------------------------------------------


def section_signs() -> None:
    print("A2. Sign conventions (driven read-back with the geometry on the other side)")
    b = create_backend()
    b.add_line("L1", (0, 0), (40, 0))
    b.add_point("P1", 10, -7)
    b.add_constraint("d1", "distance", ["P1", "L1"], 7.0, driving=False)
    b.solve(probe=False)
    print(f"  p2l_distance, point below the line: value_of={b.value_of('d1'):.6f}")
    b = create_backend()
    b.add_line("L1", (30, 40), (0, 0))
    b._record("d1", [b._sketch.difference(xy_params(b, "L1.start")[0], xy_params(b, "L1.end")[0], raw_param(b, "d1", 1.0, False), driving=False)])
    b.solve(probe=False)
    print(f"  difference(x) with the end left of the start: value_of={b.value_of('d1'):.6f}")
    b = create_backend()
    b.add_line("L1", (0, 0), (40, 0))
    b.add_circle("C1", (20, 15), 5)
    b._record("d1", [b._sketch.c2l_distance(b._curve("C1")[1], b._curve("L1")[1], raw_param(b, "d1", 1.0, False), driving=False)])
    b.solve(probe=False)
    print(f"  c2l_distance driven, circle 15 above the line, r 5: value_of={b.value_of('d1'):.6f} (edge 10, centre 15)")
    b = create_backend()
    b.add_line("L1", (0, 0), (40, 0))
    b.add_circle("C1", (20, -15), 5)
    b._record("d1", [b._sketch.c2l_distance(b._curve("C1")[1], b._curve("L1")[1], raw_param(b, "d1", 1.0, False), driving=False)])
    b.solve(probe=False)
    print(f"  c2l_distance driven, circle 15 below the line: value_of={b.value_of('d1'):.6f}")
    b = create_backend()
    b.add_point("P1", 0, 0)
    b.add_circle("C1", (20, 15), 5)
    b._record("d1", [b._sketch.p2c_distance(b._point_id("P1"), b._curve("C1")[1], raw_param(b, "d1", 1.0, False), driving=False)])
    b.solve(probe=False)
    print(f"  p2c_distance driven, point 25 from the centre, r 5: value_of={b.value_of('d1'):.6f}")
    b = create_backend()
    b.add_point("P1", 21, 15)
    b.add_circle("C1", (20, 15), 5)
    b._record("d1", [b._sketch.p2c_distance(b._point_id("P1"), b._curve("C1")[1], raw_param(b, "d1", 1.0, False), driving=False)])
    b.solve(probe=False)
    print(f"  p2c_distance driven, point inside the circle 1 from the centre: value_of={b.value_of('d1'):.6f}")
    # p2l_distance driving with the point on the other side: does the point cross over?
    b = create_backend()
    b.add_line("L1", (0, 0), (40, 0))
    b.add_constraint("K1", "fix", ["L1"])
    b.add_point("P1", 10, -7)
    b.add_constraint("d1", "distance", ["P1", "L1"], 12.0, driving=True)
    r = b.solve(probe=False)
    print(f"  p2l_distance driving 12 on a point below a fixed line: status={r.status} point={tuple(round(v, 4) for v in b.point('P1'))}")
    b = create_backend()
    b.add_line("L1", (0, 0), (40, 0))
    b.add_constraint("K1", "fix", ["L1"])
    b.add_point("P1", 10, -7)
    b.add_constraint("d1", "distance", ["P1", "L1"], -12.0, driving=True)
    r = b.solve(probe=False)
    print(f"  p2l_distance driving -12 on a point below a fixed line: status={r.status} point={tuple(round(v, 4) for v in b.point('P1'))}")


# ---------------------------------------------------------------------------
# B: over-constraint
# ---------------------------------------------------------------------------


def determined_line():
    b = create_backend()
    b.add_line("L1", (0, 0), (40, 0))
    b.add_constraint("K1", "fix", ["L1.start"])
    b.add_constraint("K2", "horizontal", ["L1"])
    b.add_constraint("d1", "distance", ["L1.start", "L1.end"], 40.0)
    return b


def section_b() -> None:
    print("B. A dimension on an already determined measure (fixed start, horizontal, d1 = 40)")
    base = show("base", determined_line())
    for value, drv, title in ((40.0, True, "d2 driving at the measured 40"), (45.0, True, "d2 driving at 45"), (40.0, False, "d2 driven at 40"), (45.0, False, "d2 driven, stored 45")):
        b = determined_line()
        b.add_constraint("d2", "distance", ["L1.start", "L1.end"], value, driving=drv)
        print(f"    {title}: before the solve {pre_diagnosis(b)}")
        r = show(f"  {title}", b, base.dof)
        print(f"      value_of(d2)={b.value_of('d2')} residual={b.worst_residual():.2e} end={tuple(round(v, 4) for v in b.point('L1.end'))}")
    print("  the same with a horizontal extent on the determined line (difference form)")
    for value, drv in ((40.0, True), (45.0, True), (40.0, False)):
        b = determined_line()
        b._record("d2", [b._sketch.difference(xy_params(b, "L1.start")[0], xy_params(b, "L1.end")[0], raw_param(b, "d2", value, drv), driving=drv)])
        print(f"    extent {value} {'driving' if drv else 'driven'}: before the solve {pre_diagnosis(b)}")
        show(f"  extent {value} {'driving' if drv else 'driven'}", b, base.dof)
    print("  and a vertical extent on the same line, which the Horizontal already holds at 0")
    for value, drv in ((0.0, True), (5.0, True), (0.0, False)):
        b = determined_line()
        b._record("d2", [b._sketch.difference(xy_params(b, "L1.start")[1], xy_params(b, "L1.end")[1], raw_param(b, "d2", value, drv), driving=drv)])
        print(f"    vertical extent {value} {'driving' if drv else 'driven'}: before the solve {pre_diagnosis(b)}")
        show(f"  vertical extent {value} {'driving' if drv else 'driven'}", b, base.dof)
    print("  geometric constraint for comparison: a second Horizontal, and a Vertical, on the determined line")
    b = determined_line()
    b.add_constraint("K3", "horizontal", ["L1"])
    print(f"    second horizontal: before the solve {pre_diagnosis(b)}")
    show("  second horizontal", b, base.dof)
    b = determined_line()
    b.add_constraint("K3", "vertical", ["L1"])
    print(f"    vertical: before the solve {pre_diagnosis(b)}")
    show("  vertical", b, base.dof)
    print("  angle on two lines already perpendicular by constraint")
    for deg, drv in ((90.0, True), (80.0, True), (90.0, False)):
        b = create_backend()
        b.add_line("L1", (0, 0), (40, 0))
        b.add_line("L2", (0, 0), (0, 30))
        b.add_constraint("K1", "perpendicular", ["L1", "L2"])
        ref = show("    (reference without the angle)", b) if deg == 90.0 and drv else None
        b.add_constraint("d1", "angle", ["L1", "L2"], math.radians(deg), driving=drv)
        print(f"    angle {deg} {'driving' if drv else 'driven'}: before the solve {pre_diagnosis(b)}")
        show(f"  angle {deg} {'driving' if drv else 'driven'}", b, 8)
    print("  radius on a circle made Equal to a dimensioned circle")
    for value, drv in ((5.0, True), (6.0, True), (5.0, False)):
        b = create_backend()
        b.add_circle("C1", (0, 0), 5)
        b.add_circle("C2", (30, 0), 5)
        b.add_constraint("d1", "radius", ["C1"], 5.0)
        b.add_constraint("K1", "equal", ["C1", "C2"])
        b.add_constraint("d2", "radius", ["C2"], value, driving=drv)
        print(f"    radius {value} {'driving' if drv else 'driven'}: before the solve {pre_diagnosis(b)}")
        show(f"  radius {value} {'driving' if drv else 'driven'}", b, 4)
    print("  a partly determined measure: a rectangle's width dimensioned, then its diagonal")
    b = rectangle()
    base_r = show("    rectangle with width 40 (free height)", b)
    b.add_constraint("d2", "distance", ["L1.start", "L2.end"], 50.0)
    show("  diagonal 50 driving (height becomes 30)", b, base_r.dof)
    b = rectangle()
    b.add_constraint("d2", "distance", ["L1.start", "L1.end"], 42.0)
    print(f"    second width 42 driving: before the solve {pre_diagnosis(b)}")
    show("  second width 42 driving on the free-height rectangle", b, base_r.dof)


def rectangle():
    b = create_backend()
    b.add_line("L1", (0, 0), (40, 0))
    b.add_line("L2", (40, 0), (40, 25))
    b.add_line("L3", (40, 25), (0, 25))
    b.add_line("L4", (0, 25), (0, 0))
    b.add_constraint("K1", "coincident", ["L1.end", "L2.start"])
    b.add_constraint("K2", "coincident", ["L2.end", "L3.start"])
    b.add_constraint("K3", "coincident", ["L3.end", "L4.start"])
    b.add_constraint("K4", "coincident", ["L4.end", "L1.start"])
    b.add_constraint("K5", "horizontal", ["L1"])
    b.add_constraint("K6", "horizontal", ["L3"])
    b.add_constraint("K7", "vertical", ["L2"])
    b.add_constraint("K8", "vertical", ["L4"])
    b.add_constraint("K9", "fix", ["L1.start"])
    b.add_constraint("d1", "distance", ["L1.start", "L1.end"], 40.0)
    return b


# ---------------------------------------------------------------------------
# C: negative and zero values
# ---------------------------------------------------------------------------


def section_c() -> None:
    print("C. Negative and zero values on free geometry")
    for value in (-40.0, 0.0):
        b = create_backend()
        b.add_line("L1", (0, 0), (30, 40))
        b.add_constraint("K1", "fix", ["L1.start"])
        b.add_constraint("d1", "distance", ["L1.start", "L1.end"], value)
        r = show(f"  p2p_distance {value}", b)
        (x1, y1) = b.point("L1.end")
        print(f"      end=({x1:.4f}, {y1:.4f}) length={math.hypot(x1, y1):.4f}")
    for value in (-7.0, 0.0):
        b = create_backend()
        b.add_line("L1", (0, 0), (40, 0))
        b.add_constraint("K1", "fix", ["L1"])
        b.add_point("P1", 10, 7)
        b.add_constraint("d1", "distance", ["P1", "L1"], value)
        r = show(f"  p2l_distance {value}", b)
        print(f"      point={tuple(round(v, 4) for v in b.point('P1'))}")
    for value in (-5.0, 0.0):
        b = create_backend()
        b.add_circle("C1", (0, 0), 5)
        b.add_constraint("d1", "radius", ["C1"], value)
        r = show(f"  radius {value}", b)
        print(f"      circle={tuple(round(v, 4) for v in b.circle('C1'))}")
    for deg in (-30.0, 0.0):
        b = create_backend()
        b.add_line("L1", (0, 0), (40, 0))
        b.add_constraint("K1", "fix", ["L1"])
        b.add_line("L2", (0, 0), (30, 30))
        b.add_constraint("K2", "fix", ["L2.start"])
        b.add_constraint("d1", "angle", ["L1", "L2"], math.radians(deg))
        r = show(f"  l2l_angle {deg} deg", b)
        (x1, y1) = b.point("L2.end")
        print(f"      L2.end=({x1:.4f}, {y1:.4f}) direction={math.degrees(math.atan2(y1, x1)):.2f} deg")
    for value in (-30.0, 0.0):
        b = create_backend()
        b.add_line("L1", (0, 0), (30, 40))
        b.add_constraint("K1", "fix", ["L1.start"])
        b._record("d1", [b._sketch.difference(xy_params(b, "L1.start")[0], xy_params(b, "L1.end")[0], raw_param(b, "d1", value, True), driving=True)])
        r = show(f"  horizontal extent {value}", b)
        print(f"      end={tuple(round(v, 4) for v in b.point('L1.end'))}")


# ---------------------------------------------------------------------------
# D: angle quadrants
# ---------------------------------------------------------------------------


def section_d() -> None:
    print("D. The angle PlaneGCS reads between L1 (along +X from the origin) and L2 from the origin at each direction (driven)")
    for deg in (30, 150, 210, 330, 90, 180):
        b = create_backend()
        b.add_line("L1", (0, 0), (40, 0))
        b.add_line("L2", (0, 0), (30 * math.cos(math.radians(deg)), 30 * math.sin(math.radians(deg))))
        b.add_constraint("d1", "angle", ["L1", "L2"], 0.0, driving=False)
        b.solve(probe=False)
        print(f"  L2 at {deg:3d} deg: value_of={math.degrees(b.value_of('d1')):8.3f} deg")
    print("  the same with L2 reversed (drawn from its far end to the origin)")
    for deg in (30, 150):
        b = create_backend()
        b.add_line("L1", (0, 0), (40, 0))
        b.add_line("L2", (30 * math.cos(math.radians(deg)), 30 * math.sin(math.radians(deg))), (0, 0))
        b.add_constraint("d1", "angle", ["L1", "L2"], 0.0, driving=False)
        b.solve(probe=False)
        print(f"  L2 at {deg:3d} deg reversed: value_of={math.degrees(b.value_of('d1')):8.3f} deg")
    print("  where a driving angle converges from each start (L1 fixed, L2.start fixed, value 30 deg)")
    for deg in (30, 150, 210, 330):
        b = create_backend()
        b.add_line("L1", (0, 0), (40, 0))
        b.add_constraint("K1", "fix", ["L1"])
        b.add_line("L2", (0, 0), (30 * math.cos(math.radians(deg)), 30 * math.sin(math.radians(deg))))
        b.add_constraint("K2", "fix", ["L2.start"])
        b.add_constraint("d1", "angle", ["L1", "L2"], math.radians(30))
        r = b.solve(probe=False)
        (x1, y1) = b.point("L2.end")
        print(f"  L2 starting at {deg:3d} deg: status={r.status} L2 now at {math.degrees(math.atan2(y1, x1)):8.3f} deg")
    print("  driving values past 180 and negative (L2 starts at 150 deg)")
    for value in (150, 210, -30, 330):
        b = create_backend()
        b.add_line("L1", (0, 0), (40, 0))
        b.add_constraint("K1", "fix", ["L1"])
        b.add_line("L2", (0, 0), (30 * math.cos(math.radians(150)), 30 * math.sin(math.radians(150))))
        b.add_constraint("K2", "fix", ["L2.start"])
        b.add_constraint("d1", "angle", ["L1", "L2"], math.radians(value))
        r = b.solve(probe=False)
        (x1, y1) = b.point("L2.end")
        print(f"  value {value:4d} deg: status={r.status} L2 now at {math.degrees(math.atan2(y1, x1)):8.3f} deg, read back {math.degrees(b.value_of('d1')):8.3f}")


# ---------------------------------------------------------------------------
# E: value changes that flip
# ---------------------------------------------------------------------------


def section_e() -> None:
    print("E. Changing a driving value on a solved line (fixed start, horizontal, d1)")
    for new in (-40.0, 0.0, 0.001, 80.0):
        b = determined_line()
        b.solve(probe=False)
        b._sketch.set_param(b._values["d1"], new)
        r = show(f"  d1 40 -> {new}", b)
        print(f"      end={tuple(round(v, 4) for v in b.point('L1.end'))} residual={b.worst_residual():.2e}")
    print("  the rectangle's width 40 -> -40 and -> 0")
    for new in (-40.0, 0.0):
        b = rectangle()
        b.solve(probe=False)
        b._sketch.set_param(b._values["d1"], new)
        r = show(f"  width 40 -> {new}", b)
        print(f"      L1.end={tuple(round(v, 4) for v in b.point('L1.end'))} L3={tuple(round(v, 4) for v in b.point('L3.start'))}")


def main() -> None:
    section_a()
    section_signs()
    section_b()
    section_c()
    section_d()
    section_e()


if __name__ == "__main__":
    main()
