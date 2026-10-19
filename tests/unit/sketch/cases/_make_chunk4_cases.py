"""Writes solver cases 101 to 140 (Phase 2 chunk 4 item 3): the ellipse with
its half-axis lines, the fit-point spline (form 2 of spike B), the
control-point B-spline, text's frame corners, the polygon and curved-slot
composites, the straight slots, the arcs and their sweep, tangent circles
and the 3-Point and Center rectangles, each set as spike C measured it. Run
from the repo root inside .venv
(``python tests/unit/sketch/cases/_make_chunk4_cases.py``); it prints each
case's solved result next to the expectation so a wrong expectation is
caught by eye before the test runs."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))

from jjcad.core.sketch.splines import interpolate  # noqa: E402
from jjcad.solver.backend import create_backend  # noqa: E402
from tests.unit.sketch.test_solver_cases import load_case  # noqa: E402

R = math.radians


def line(i, start, end):
    return {"id": i, "type": "line", "start": list(start), "end": list(end)}


def circle(i, center, radius):
    return {"id": i, "type": "circle", "center": list(center), "radius": radius}


def arc(i, center, radius, a0, a1):
    return {"id": i, "type": "arc", "center": list(center), "radius": radius, "start_angle": a0, "end_angle": a1}


def point(i, at):
    return {"id": i, "type": "point", "at": list(at)}


def ellipse(i, center, major, minor, angle):
    return {"id": i, "type": "ellipse", "center": list(center), "major": major, "minor": minor, "angle": angle}


def spline(i, fit, closed=False):
    made = interpolate([tuple(p) for p in fit], closed)
    return {
        "id": i, "type": "spline", "fit": [list(p) for p in fit], "closed": closed, "params": made.params,
        "knots": made.knots, "mults": made.mults, "poles": [list(p) for p in made.poles], "degree": made.degree,
    }


def bspline(i, poles, knots, mults, degree):
    return {"id": i, "type": "bspline", "poles": [list(p) for p in poles], "knots": knots, "mults": mults, "degree": degree}


def text(i, corner, opposite):
    return {"id": i, "type": "text", "corner": list(corner), "opposite": list(opposite)}


def k(i, type_, refs, value=None):
    out = {"id": i, "type": type_, "refs": refs}
    if value is not None:
        out["value"] = value
    return out


def chain(pairs, start=1):
    return [k(f"K{start + n}", "coincident", list(p)) for n, p in enumerate(pairs)]


CASES: list[dict] = []


def case(name, entities, constraints, expect):
    CASES.append({"name": name, "entities": entities, "constraints": constraints, "expect": expect})


# ---------------------------------------------------------------------------- ellipses (101 to 106)

A, B, TH = 30.0, 15.0, R(30)
E1 = ellipse("E1", (0.0, 0.0), A, B, TH)
AX = [line("L1", (0, 0), (A * math.cos(TH), A * math.sin(TH))), line("L2", (0, 0), (-B * math.sin(TH), B * math.cos(TH)))]
AXES = chain([("L1.start", "E1.center"), ("L2.start", "E1.center")], 1) + [k("K3", "ellipse_major", ["E1", "L1.end"]), k("K4", "ellipse_minor", ["E1", "L2.end"])]
case("101_ellipse_alone", [E1], [], {"status": "ok", "dof": 5})
case("102_ellipse_with_its_half_axis_lines", [E1, *AX], AXES, {"status": "ok", "dof": 5, "checks": [["point_distance", "L1.start", "L1.end", A], ["point_distance", "L2.start", "L2.end", B], ["perpendicular", "L1", "L2"]]})
case(
    "103_ellipse_major_angle_minor_and_centre_fixed", [E1, *AX],
    AXES + [k("K5", "fix", ["E1.center"]), k("d1", "distance", ["L1.start", "L1.end"], 40.0), k("d2", "angle", ["axis:x", "L1"], R(100)), k("d3", "distance", ["L2.start", "L2.end"], 35.0)],
    {"status": "ok", "dof": 0, "checks": [["ellipse", "E1", 40.0, 35.0, 100.0]]},
)
case("104_point_on_an_ellipse", [E1, point("P1", (20.0, 25.0))], [k("K1", "coincident", ["P1", "E1"])], {"status": "ok", "dof": 6})
case("105_line_tangent_to_an_ellipse", [E1, line("L1", (-40, 30), (40, 30))], [k("K1", "tangent", ["L1", "E1"])], {"status": "ok", "dof": 8})
case("106_ellipse_fixed", [E1], [k("K1", "fix", ["E1"])], {"status": "ok", "dof": 0, "checks": [["ellipse", "E1", A, B, 30.0]]})

# ---------------------------------------------------------------------------- splines (107 to 116)

FIT4 = [(0.0, 0.0), (20.0, 10.0), (40.0, -5.0), (60.0, 8.0)]
FIT20 = [(i * 100.0 / 19, 15.0 * math.sin(i * 6.0 / 19) + 3.0 * (i % 2)) for i in range(20)]
LOOP6 = [(30 * math.cos(2 * math.pi * i / 6), 20 * math.sin(2 * math.pi * i / 6) + 3 * (i % 2)) for i in range(6)]
case("107_spline_four_fit_points_open", [spline("S1", FIT4)], [], {"status": "ok", "dof": 12, "checks": [["fit_on_curve", "S1"]]})
case("108_spline_six_fit_points_closed", [spline("S1", LOOP6, closed=True)], [], {"status": "ok", "dof": 14, "checks": [["fit_on_curve", "S1"]]})
case("109_spline_twenty_fit_points", [spline("S1", FIT20)], [], {"status": "ok", "dof": 44, "checks": [["fit_on_curve", "S1"]]})
case("110_spline_every_fit_point_fixed_leaves_the_end_tangents", [spline("S1", FIT4)], [k(f"K{i + 1}", "fix", [f"S1.p{i}"]) for i in range(4)], {"status": "ok", "dof": 4, "checks": [["fit_on_curve", "S1"]]})
case("111_point_on_a_spline_between_fit_points", [spline("S1", FIT4), point("P1", (30.0, 3.0))], [k("K1", "coincident", ["P1", "S1"])], {"status": "ok", "dof": 13})
case(
    "112_line_tangent_at_a_splines_end", [spline("S1", FIT4), line("L1", (60.0, 8.0), (80.0, 8.0))],
    [k("K1", "coincident", ["S1.p3", "L1.start"]), k("K2", "tangent", ["S1", "L1"])],
    {"status": "ok", "dof": 13, "checks": [["same_point", "S1.p3", "L1.start"], ["fit_on_curve", "S1"]]},
)
case("113_spline_fixed", [spline("S1", FIT4)], [k("K1", "fix", ["S1"])], {"status": "ok", "dof": 0, "checks": [["fit_on_curve", "S1"]]})
case(
    "114_spline_redundant_distance_between_fixed_fit_points", [spline("S1", FIT4)],
    [k("K1", "fix", ["S1.p0"]), k("K2", "fix", ["S1.p2"]), k("d1", "distance", ["S1.p0", "S1.p2"], math.dist(FIT4[0], FIT4[2]))],
    {"status": "ok", "dof": 8, "redundant": ["d1"]},
)
case("115_spline_conflicting_distances", [spline("S1", FIT4)], [k("d1", "distance", ["S1.p0", "S1.p2"], 30.0), k("d2", "distance", ["S1.p0", "S1.p2"], 35.0)], {"status": "failed", "dof": 11, "conflicting": ["d1", "d2"]})
QUAD = [(0.0, -20.0), (10.0, -10.0), (20.0, -20.0)]
case("116_bspline_alone_and_fixed", [bspline("B1", QUAD, [0.0, 1.0], [3, 3], 2)], [k("K1", "fix", ["B1"])], {"status": "ok", "dof": 0, "points": {"B1.start": QUAD[0], "B1.end": QUAD[2]}})
case("117_bspline_free", [bspline("B1", QUAD, [0.0, 1.0], [3, 3], 2)], [], {"status": "ok", "dof": 6})

# ---------------------------------------------------------------------------- text (118 to 119)

case("118_text_frame_corners", [text("T1", (0, 30), (40, 40))], [], {"status": "ok", "dof": 4})
case(
    "119_text_frame_fixed_corner_and_size", [text("T1", (0, 30), (40, 40))],
    [k("K1", "fix", ["T1.corner"]), k("d1", "distance_x", ["T1.corner", "T1.opposite"], 50.0), k("d2", "distance_y", ["T1.corner", "T1.opposite"], 12.0)],
    {"status": "ok", "dof": 0, "points": {"T1.opposite": (50.0, 42.0)}},
)


# ---------------------------------------------------------------------------- polygons (120 to 125)


def polygon(n, radius=20.0, rot=0.1):
    pts = [(radius * math.cos(2 * math.pi * i / n + rot), radius * math.sin(2 * math.pi * i / n + rot)) for i in range(n)]
    ents = [line(f"L{i + 1}", pts[i], pts[(i + 1) % n]) for i in range(n)] + [point("P1", (0.0, 0.0))]
    cons = chain([(f"L{i + 1}.end", f"L{(i + 1) % n + 1}.start") for i in range(n)], 1)
    cons.append(k(f"K{n + 1}", "polygon", ["P1", *[f"L{i + 1}" for i in range(n)]]))
    return ents, cons


ents, cons = polygon(6)
case("120_hexagon_composite", ents, cons, {"status": "ok", "dof": 4, "checks": [["equal_sides", *[f"L{i}" for i in range(1, 7)]]]})
case("121_hexagon_plus_radius_to_a_vertex", ents, cons + [k("d1", "distance", ["P1", "L1.start"], 20.0)], {"status": "ok", "dof": 3})
case("122_hexagon_plus_radius_to_a_side", ents, cons + [k("d1", "distance", ["P1", "L1"], 17.32)], {"status": "ok", "dof": 3})
case(
    "123_hexagon_fully_constrained", ents, cons + [k("K90", "fix", ["P1"]), k("K91", "horizontal", ["L1"]), k("d1", "distance", ["P1", "L1.start"], 35.0)],
    {"status": "ok", "dof": 0, "checks": [["equal_sides", *[f"L{i}" for i in range(1, 7)]], ["length", "L1", 35.0]]},
)
ents3, cons3 = polygon(3)
case("124_triangle_composite", ents3, cons3, {"status": "ok", "dof": 4})
ents12, cons12 = polygon(12)
case("125_twelve_sides_composite", ents12, cons12, {"status": "ok", "dof": 4})


# ---------------------------------------------------------------------------- straight slots (126 to 129)


def straight_slot(c1=(0.0, 0.0), c2=(40.0, 0.0), r=5.0):
    ents = [
        line("L1", (c1[0], c1[1] + r), (c2[0], c2[1] + r)), line("L2", (c2[0], c2[1] - r), (c1[0], c1[1] - r)),
        arc("A1", c1, r, R(90), R(270)), arc("A2", c2, r, R(-90), R(90)),
    ]
    cons = chain([("L1.start", "A1.start"), ("A1.end", "L2.end"), ("L2.start", "A2.start"), ("A2.end", "L1.end")], 1)
    cons += [k(f"K{5 + n}", "tangent", list(p)) for n, p in enumerate((("L1", "A1"), ("A1", "L2"), ("L2", "A2"), ("A2", "L1")))]
    cons.append(k("K9", "equal", ["A1", "A2"]))
    return ents, cons


ents, cons = straight_slot()
centreline = [line("L3", (0.0, 0.0), (40.0, 0.0))]
cl = chain([("L3.start", "A1.center"), ("L3.end", "A2.center")], 10)
case("126_slot_center_to_center", ents + centreline, cons + cl, {"status": "ok", "dof": 5})
case(
    "127_slot_center_to_center_dimensioned", ents + centreline,
    cons + cl + [k("K90", "fix", ["A1.center"]), k("d1", "distance", ["L3.start", "L3.end"], 25.0), k("d2", "angle", ["axis:x", "L3"], R(30)), k("d3", "distance", ["L1", "L2"], 16.0)],
    {"status": "ok", "dof": 0, "checks": [["length", "L3", 25.0], ["point_line_distance", "L2.start", "L1", 16.0], ["equal_radius", "A1", "A2"], ["tangent", "L1", "A1", "L1.start"]]},
)
overall = [line("L3", (-5.0, 0.0), (45.0, 0.0))]
ov = [k("K10", "coincident", ["A1.center", "L3"]), k("K11", "coincident", ["A2.center", "L3"]), k("K12", "coincident", ["L3.start", "A1"]), k("K13", "coincident", ["L3.end", "A2"])]
case("128_slot_overall", ents + overall, cons + ov, {"status": "ok", "dof": 5})
mid = [line("L3", (0.0, 0.0), (40.0, 0.0)), point("P1", (20.0, 0.0))]
case("129_slot_center_point", ents + mid, cons + cl + [k("K12", "midpoint", ["P1", "L3"])], {"status": "ok", "dof": 5})


# ---------------------------------------------------------------------------- curved slot (130 to 131)

RP, W, P0, P1 = 30.0, 4.0, R(30), R(120)
CURVED = [
    arc("A1", (0.0, 0.0), RP, P0, P1), arc("A2", (0.0, 0.0), RP + W, P0, P1), arc("A3", (0.0, 0.0), RP - W, P0, P1),
    arc("A4", (RP * math.cos(P0), RP * math.sin(P0)), W, P0 + math.pi, P0 + 2 * math.pi), arc("A5", (RP * math.cos(P1), RP * math.sin(P1)), W, P1, P1 + math.pi),
]
CS = [k("K1", "slot_arc", ["A1", "A2", "A3", "A4", "A5"])]
case("130_curved_slot_composite", CURVED, CS, {"status": "ok", "dof": 6, "checks": [["same_point", "A4.end", "A2.start"], ["same_point", "A5.end", "A3.end"]]})
case(
    "131_curved_slot_dimensioned", CURVED,
    CS + [k("K2", "fix", ["A1.center"]), k("K3", "horizontal", ["A1.center", "A1.start"]), k("d1", "radius", ["A1"], 40.0), k("d2", "sweep", ["A1"], R(200)), k("d3", "diameter", ["A4"], 12.0)],
    {"status": "ok", "dof": 0, "radius": {"A1": 40.0, "A2": 46.0, "A3": 34.0, "A4": 6.0, "A5": 6.0}, "checks": [["sweep", "A1", 200.0], ["same_point", "A2.end", "A5.start"]]},
)

# ---------------------------------------------------------------------------- arcs (132 to 134)

case(
    "132_three_point_arc_in_a_tangent_chain", [line("L1", (-30, 0), (0, 0)), arc("A1", (0, 10), 10.0, R(-90), 0.0), line("L2", (10, 10), (10, 40))],
    chain([("L1.end", "A1.start"), ("A1.end", "L2.start")], 1) + [k("K3", "tangent", ["L1", "A1"]), k("K4", "tangent", ["A1", "L2"]), k("d1", "distance", ["A1.start", "A1.end"], math.dist((0, 0), (10, 10)))],
    {"status": "ok", "dof": 6, "checks": [["tangent", "L1", "A1", "L1.end"], ["tangent", "A1", "L2", "L2.start"]]},
)
case(
    "133_center_point_arc_sweep_270", [arc("A1", (0.0, 0.0), 20.0, R(10), R(70))],
    [k("K1", "fix", ["A1.center"]), k("d1", "radius", ["A1"], 20.0), k("d2", "sweep", ["A1"], R(270))],
    {"status": "ok", "dof": 1, "checks": [["sweep", "A1", 270.0]]},
)
case(
    "134_sweep_jump_from_45_to_300_does_not_flip", [arc("A1", (0.0, 0.0), 25.0, 0.0, R(45))],
    [k("K1", "fix", ["A1.center"]), k("K2", "fix", ["A1.start"]), k("d1", "sweep", ["A1"], R(300))],
    {"status": "ok", "dof": 0, "checks": [["sweep", "A1", 300.0]]},
)

# ---------------------------------------------------------------------------- tangent circles (135 to 136)

TRI = [line("L1", (0, 0), (40, 0)), line("L2", (40, 0), (0, 30)), line("L3", (0, 30), (0, 0))]
FIXED = [k(f"K{i}", "fix", [f"L{i}"]) for i in (1, 2, 3)]
case("135_two_tangent_circle_with_radius", TRI + [circle("C1", (8.0, 6.0), 5.0)], FIXED + [k("K4", "tangent", ["L1", "C1"]), k("K5", "tangent", ["L3", "C1"]), k("d1", "radius", ["C1"], 6.0)], {"status": "ok", "dof": 0, "points": {"C1.center": (6.0, 6.0)}})
case("136_three_tangent_circle_from_inside_is_the_incircle", TRI + [circle("C1", (8.0, 6.0), 5.0)], FIXED + [k(f"K{i + 3}", "tangent", [f"L{i}", "C1"]) for i in (1, 2, 3)], {"status": "ok", "dof": 0, "points": {"C1.center": (10.0, 10.0)}, "radius": {"C1": 10.0}})

# ---------------------------------------------------------------------------- rectangles (137 to 140)

ang, w, h = R(25), 40.0, 20.0
q0 = (0.0, 0.0)
q1 = (w * math.cos(ang), w * math.sin(ang))
q2 = (q1[0] - h * math.sin(ang), q1[1] + h * math.cos(ang))
q3 = (-h * math.sin(ang), h * math.cos(ang))
RECT3 = [line("L1", q0, q1), line("L2", q1, q2), line("L3", q2, q3), line("L4", q3, q0)]
SIDES = chain([("L1.end", "L2.start"), ("L2.end", "L3.start"), ("L3.end", "L4.start"), ("L4.end", "L1.start")], 1)
case("137_three_point_rectangle", RECT3, SIDES + [k("K5", "perpendicular", ["L1", "L2"]), k("K6", "parallel", ["L1", "L3"]), k("K7", "parallel", ["L2", "L4"])], {"status": "ok", "dof": 5})
pts = [(-20.0, -10.0), (20.0, -10.0), (20.0, 10.0), (-20.0, 10.0)]
RECTC = [line(f"L{i + 1}", pts[i], pts[(i + 1) % 4]) for i in range(4)] + [line("L5", pts[0], pts[2]), line("L6", pts[1], pts[3]), point("P1", (0.0, 0.0))]
CENTRE = SIDES + [k("K5", "horizontal", ["L1"]), k("K6", "parallel", ["L1", "L3"]), k("K7", "perpendicular", ["L1", "L2"]), k("K8", "parallel", ["L2", "L4"])]
CENTRE += chain([("L5.start", "L1.start"), ("L5.end", "L3.start"), ("L6.start", "L2.start"), ("L6.end", "L4.start")], 9) + [k("K13", "coincident", ["P1", "L5"]), k("K14", "coincident", ["P1", "L6"])]
case("138_center_rectangle", RECTC, CENTRE, {"status": "ok", "dof": 4})
case(
    "139_center_rectangle_centred_on_its_point", RECTC, CENTRE + [k("K90", "fix", ["P1"]), k("d1", "distance", ["L1.start", "L1.end"], 60.0), k("d2", "distance", ["L2.start", "L2.end"], 20.0)],
    {"status": "ok", "dof": 0, "points": {"L1.start": (-30.0, -10.0), "L3.start": (30.0, 10.0)}},
)
ALT = SIDES + [k("K5", "horizontal", ["L1"]), k("K6", "horizontal", ["L3"]), k("K7", "vertical", ["L2"]), k("K8", "vertical", ["L4"])]
ALT += chain([("L5.start", "L1.start"), ("L5.end", "L3.start"), ("L6.start", "L2.start"), ("L6.end", "L4.start")], 9) + [k("K13", "midpoint", ["P1", "L5"]), k("K14", "coincident", ["P1", "L6"])]
case("140_center_rectangle_by_a_midpoint_names_the_implied_coincident", RECTC, ALT, {"status": "ok", "dof": 4, "redundant": ["K14"]})


def main() -> None:
    for c in CASES:
        backend = create_backend()
        load_case(backend, c)
        result = backend.solve()
        expect = c["expect"]
        flag = "" if (result.status, result.dof, result.redundant, result.conflicting) == (expect["status"], expect["dof"], expect.get("redundant", []), expect.get("conflicting", [])) else "   <-- MISMATCH"
        print(f"{c['name']}: {result.status} dof {result.dof} redundant {result.redundant} conflicting {result.conflicting} ({result.seconds * 1000:.2f} ms){flag}")
        (HERE / f"{c['name']}.json").write_text(json.dumps(c, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
