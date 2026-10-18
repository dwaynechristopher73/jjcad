"""Writes solver cases 71 to 100 (Phase 2 chunk 3 item 4): every dimension
form the chunk 3 spike measured, the over-constraint signatures the
Dimension tool relies on, negative and zero values, and the two hands-on
sketches (the bracket and the card holder) fully dimensioned. Run from the
repo root inside .venv (``python tests/unit/sketch/cases/_make_chunk3_cases.py``);
it prints each case's solved result next to the expectation so a wrong
expectation is caught by eye before the test runs."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools" / "spikes"))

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


def k(i, type_, refs, value=None):
    out = {"id": i, "type": type_, "refs": refs}
    if value is not None:
        out["value"] = value
    return out


def sketch_case(name, sketch, expect):
    """A ``core.sketch`` model as a backend case (dimension values as the solver sees them)."""
    from jjcad.core.sketch.dimensions import solver_value
    from jjcad.core.sketch.model import Arc, Circle, Line, Point

    entities = []
    for e in sketch.entities.values():
        if isinstance(e, Line):
            entities.append(line(e.id, e.start, e.end))
        elif isinstance(e, Circle):
            entities.append(circle(e.id, e.center, e.radius))
        elif isinstance(e, Arc):
            entities.append(arc(e.id, e.center, e.radius, e.start_angle, e.end_angle))
        elif isinstance(e, Point):
            entities.append(point(e.id, e.at))
    constraints = [k(c.id, c.type, c.refs) for c in sketch.constraints.values()]
    constraints += [k(d.id, d.type, d.refs, solver_value(d)) for d in sketch.dimensions.values() if not d.driven]
    return {"name": name, "entities": entities, "constraints": constraints, "expect": expect}


def determined_line():
    return [line("L1", (0, 0), (40, 0))], [k("K1", "fix", ["L1.start"]), k("K2", "horizontal", ["L1"]), k("d1", "distance", ["L1.start", "L1.end"], 40)]


def rectangle_width():
    ents = [line("L1", (0, 0), (40, 0)), line("L2", (40, 0), (40, 25)), line("L3", (40, 25), (0, 25)), line("L4", (0, 25), (0, 0))]
    cons = [k("K1", "coincident", ["L1.end", "L2.start"]), k("K2", "coincident", ["L2.end", "L3.start"]), k("K3", "coincident", ["L3.end", "L4.start"]), k("K4", "coincident", ["L4.end", "L1.start"]),
            k("K5", "horizontal", ["L1"]), k("K6", "horizontal", ["L3"]), k("K7", "vertical", ["L2"]), k("K8", "vertical", ["L4"]), k("K9", "fix", ["L1.start"]), k("d1", "distance", ["L1.start", "L1.end"], 40)]
    return ents, cons


def all_true(*ids):
    return {i: True for i in ids}


def cases():
    out = []
    ents, cons = determined_line()
    out.append(("71_horizontal_extent_on_a_free_end", [line("L1", (0, 0), (30, 40))], [k("K1", "fix", ["L1.start"]), k("d1", "distance_x", ["L1.start", "L1.end"], 30)],
                {"status": "ok", "dof": 1, "checks": [["coord", "L1.end", "x", 30], ["coord", "L1.end", "y", 40]], "constrained": {"L1": False}}))
    out.append(("72_vertical_extent_on_a_free_end", [line("L1", (0, 0), (30, 40))], [k("K1", "fix", ["L1.start"]), k("d1", "distance_y", ["L1.start", "L1.end"], 40)],
                {"status": "ok", "dof": 1, "checks": [["coord", "L1.end", "x", 30], ["coord", "L1.end", "y", 40]], "constrained": {"L1": False}}))
    out.append(("73_horizontal_and_vertical_extents_fix_a_line", [line("L1", (0, 0), (30, 40))], [k("K1", "fix", ["L1.start"]), k("d1", "distance_x", ["L1.start", "L1.end"], 30), k("d2", "distance_y", ["L1.start", "L1.end"], 40)],
                {"status": "ok", "dof": 0, "points": {"L1.end": [30, 40]}, "constrained": all_true("L1")}))
    out.append(("74_point_to_line_distance", [line("L1", (0, 0), (40, 0)), point("P1", (10, 7))], [k("K1", "fix", ["L1"]), k("d1", "distance", ["P1", "L1"], 12)],
                {"status": "ok", "dof": 1, "checks": [["point_line_distance", "P1", "L1", 12]], "constrained": {"L1": True, "P1": False}}))
    out.append(("75_distance_between_parallel_lines", [line("L1", (0, 0), (40, 0)), line("L2", (5, 12), (35, 12))], [k("K1", "fix", ["L1"]), k("K2", "parallel", ["L1", "L2"]), k("d1", "distance", ["L2", "L1"], 12)],
                {"status": "ok", "dof": 2, "checks": [["parallel", "L1", "L2"], ["point_line_distance", "L2.start", "L1", 12], ["point_line_distance", "L2.end", "L1", 12]], "constrained": {"L1": True, "L2": False}}))
    for name, start_deg, value_deg, expect_deg in (("76_angle_30_from_150", 150, 30, 30), ("77_angle_minus_30_clockwise", 150, -30, -30), ("78_angle_210_lands_at_minus_150", 150, 210, -150)):
        far = (30 * math.cos(R(start_deg)), 30 * math.sin(R(start_deg)))
        out.append((name, [line("L1", (0, 0), (40, 0)), line("L2", (0, 0), far)], [k("K1", "fix", ["L1"]), k("K2", "fix", ["L2.start"]), k("d1", "angle", ["L1", "L2"], R(value_deg))],
                    {"status": "ok", "dof": 1, "checks": [["angle", "L1", "L2", expect_deg]], "constrained": {"L1": True, "L2": False}}))
    far = (30 * math.cos(R(150)), 30 * math.sin(R(150)))
    out.append(("79_angle_on_a_reversed_line", [line("L1", (0, 0), (40, 0)), line("L2", far, (0, 0))], [k("K1", "fix", ["L1"]), k("K2", "fix", ["L2.end"]), k("d1", "angle", ["L1", "L2"], R(30))],
                {"status": "ok", "dof": 1, "checks": [["angle", "L1", "L2", 30]], "constrained": {"L1": True, "L2": False}}))
    out.append(("80_radius_and_diameter_on_one_circle_is_redundant", [circle("C1", (10, 10), 5)], [k("d1", "radius", ["C1"], 5), k("d2", "diameter", ["C1"], 10)],
                {"status": "ok", "dof": 2, "redundant": ["d2"], "radius": {"C1": 5}, "constrained": {"C1": False}}))
    out.append(("81_line_to_circle_centre", [line("L1", (0, 0), (40, 0)), circle("C1", (20, 15), 5)], [k("K1", "fix", ["L1"]), k("d1", "distance", ["C1.center", "L1"], 15), k("d2", "radius", ["C1"], 5)],
                {"status": "ok", "dof": 1, "checks": [["point_line_distance", "C1.center", "L1", 15]], "radius": {"C1": 5}, "constrained": {"L1": True, "C1": False}}))
    out.append(("82_point_to_circle_edge", [circle("C1", (20, 15), 5), point("P1", (0, 0))], [k("K1", "fix", ["C1"]), k("d1", "distance", ["P1", "C1"], 20)],
                {"status": "ok", "dof": 1, "checks": [["point_distance", "P1", "C1.center", 25]], "constrained": {"C1": True, "P1": False}}))
    out.append(("83_line_to_circle_edge", [line("L1", (0, 0), (40, 0)), circle("C1", (20, 15), 5)], [k("K1", "fix", ["L1"]), k("d1", "radius", ["C1"], 5), k("d2", "distance", ["C1", "L1"], 10)],
                {"status": "ok", "dof": 1, "checks": [["point_line_distance", "C1.center", "L1", 15]], "constrained": {"L1": True, "C1": False}}))
    out.append(("84_circle_to_circle_edge", [circle("C1", (0, 0), 5), circle("C2", (30, 0), 8)], [k("K1", "fix", ["C1"]), k("d1", "radius", ["C2"], 8), k("d2", "distance", ["C1", "C2"], 17)],
                {"status": "ok", "dof": 1, "checks": [["point_distance", "C1.center", "C2.center", 30]], "constrained": {"C1": True, "C2": False}}))
    out.append(("85_arc_to_line_edge", [line("L1", (0, 0), (40, 0)), arc("A1", (20, 15), 5, 0.0, math.pi)], [k("K1", "fix", ["L1"]), k("d1", "radius", ["A1"], 5), k("d2", "distance", ["A1", "L1"], 10)],
                {"status": "ok", "dof": 3, "checks": [["point_line_distance", "A1.center", "L1", 15]], "constrained": {"L1": True, "A1": False}}))
    out.append(("86_point_to_arc_edge", [arc("A1", (20, 15), 5, 0.0, math.pi), point("P1", (0, 0))], [k("K1", "fix", ["A1"]), k("d1", "distance", ["P1", "A1"], 20)],
                {"status": "ok", "dof": 1, "checks": [["point_distance", "P1", "A1.center", 25]], "constrained": {"A1": True, "P1": False}}))
    ents, cons = determined_line()
    out.append(("87_dimension_at_the_measured_value_on_a_set_length_is_redundant", ents, cons + [k("d2", "distance", ["L1.start", "L1.end"], 40)],
                {"status": "ok", "dof": 0, "redundant": ["d2"], "points": {"L1.end": [40, 0]}, "constrained": all_true("L1")}))
    ents, cons = determined_line()
    out.append(("88_vertical_extent_against_horizontal_conflicts", ents, cons + [k("d2", "distance_y", ["L1.start", "L1.end"], 5)],
                {"status": "failed", "dof": -1, "conflicting": ["K2", "d2"]}))
    out.append(("89_angle_on_perpendicular_lines_is_redundant", [line("L1", (0, 0), (40, 0)), line("L2", (0, 0), (0, 30))], [k("K1", "perpendicular", ["L1", "L2"]), k("d1", "angle", ["L1", "L2"], R(90))],
                {"status": "ok", "dof": 7, "redundant": ["d1"], "checks": [["perpendicular", "L1", "L2"]], "constrained": {"L1": False, "L2": False}}))
    out.append(("90_negative_distance_fails_the_solve", [line("L1", (0, 0), (30, 40))], [k("K1", "fix", ["L1.start"]), k("d1", "distance", ["L1.start", "L1.end"], -40)],
                {"status": "failed", "dof": 1}))
    out.append(("91_zero_distance_collapses", [line("L1", (0, 0), (30, 40))], [k("K1", "fix", ["L1.start"]), k("d1", "distance", ["L1.start", "L1.end"], 0)],
                {"status": "degenerate", "dof": 1}))
    from sketch_parameters import bracket, card_holder  # the spike's hands-on sketches

    b = bracket()
    out.append(("92_bracket_fully_dimensioned", b, {
        "status": "ok", "dof": 0, "points": {"L1.start": [0, 0], "L2.start": [80, 0], "L3.start": [80, 15], "L4.start": [15, 15], "L5.start": [15, 60], "L6.start": [0, 60], "C1.center": [50, 7.5], "C2.center": [7.5, 40]},
        "radius": {"C1": 3, "C2": 3}, "constrained": all_true(*b.entities),
    }))
    c = card_holder()
    out.append(("93_card_holder_fully_dimensioned", c, {
        "status": "ok", "dof": 0, "points": {"A4.center": [5, 5], "A5.center": [50, 65], "A2.center": [95, 60], "L1.start": [5, 0], "L2.end": [100, 60]},
        "radius": {"A1": 5, "A2": 5, "A3": 5, "A4": 5, "A5": 12}, "constrained": all_true(*c.entities),
    }))
    ents, cons = rectangle_width()
    out.append(("94_rectangle_width_and_diagonal", ents, cons + [k("d2", "distance", ["L1.start", "L2.end"], 50)],
                {"status": "ok", "dof": 0, "points": {"L2.end": [40, 30], "L3.end": [0, 30]}, "constrained": all_true("L1", "L2", "L3", "L4")}))
    out.append(("95_distance_between_circle_centres", [circle("C1", (0, 0), 5), circle("C2", (30, 0), 8)], [k("K1", "fix", ["C1"]), k("d1", "distance", ["C1.center", "C2.center"], 25), k("d2", "radius", ["C2"], 8)],
                {"status": "ok", "dof": 1, "checks": [["point_distance", "C1.center", "C2.center", 25]], "radius": {"C2": 8}, "constrained": {"C1": True, "C2": False}}))
    out.append(("96_fixed_point_to_a_free_horizontal_line", [point("P1", (10, 7)), line("L1", (0, 0), (40, 0))], [k("K1", "fix", ["P1"]), k("K2", "horizontal", ["L1"]), k("d1", "distance", ["P1", "L1"], 7)],
                {"status": "ok", "dof": 2, "checks": [["horizontal", "L1"], ["point_line_distance", "P1", "L1", 7]], "constrained": {"P1": True, "L1": False}}))
    out.append(("97_angle_at_a_chain_corner", [line("L1", (0, 0), (40, 0)), line("L2", (40, 0), (40, 30))], [k("K1", "fix", ["L1"]), k("K2", "coincident", ["L1.end", "L2.start"]), k("d1", "angle", ["L1", "L2"], R(90))],
                {"status": "ok", "dof": 1, "checks": [["perpendicular", "L1", "L2"], ["same_point", "L1.end", "L2.start"]], "constrained": {"L1": True, "L2": False}}))
    out.append(("98_arc_radius_and_extent_across_its_ends", [arc("A1", (0, 0), 10, 0.0, math.pi / 2)], [k("K1", "fix", ["A1.center"]), k("d1", "radius", ["A1"], 10), k("d2", "distance_x", ["A1.start", "A1.end"], -10)],
                {"status": "ok", "dof": 1, "radius": {"A1": 10}, "checks": [["coord", "A1.start", "x", 10], ["coord", "A1.end", "x", 0]], "constrained": {"A1": False}}))
    out.append(("99_diameter_on_an_arc", [arc("A1", (0, 0), 10, 0.0, math.pi / 2)], [k("K1", "fix", ["A1.center"]), k("d1", "diameter", ["A1"], 20)],
                {"status": "ok", "dof": 2, "radius": {"A1": 10}, "constrained": {"A1": False}}))
    out.append(("100_three_four_five_aligned_length_is_redundant", [line("L1", (0, 0), (30, 40))], [k("K1", "fix", ["L1.start"]), k("d1", "distance_x", ["L1.start", "L1.end"], 30), k("d2", "distance_y", ["L1.start", "L1.end"], 40), k("d3", "distance", ["L1.start", "L1.end"], 50)],
                {"status": "ok", "dof": 0, "redundant": ["d3"], "points": {"L1.end": [30, 40]}, "constrained": all_true("L1")}))
    return out


def main() -> None:
    for name, ents, cons_or_expect, *rest in cases():
        if rest:
            case = {"name": name, "entities": ents, "constraints": cons_or_expect, "expect": rest[0]}
        else:
            case = sketch_case(name, ents, cons_or_expect)
        backend = create_backend()
        load_case(backend, case)
        result = backend.solve()
        expect = case["expect"]
        flags = {i: result.constrained.get(i, False) for i in expect.get("constrained", {})}
        mark = "ok " if (result.status, result.dof, result.conflicting, result.redundant) == (expect["status"], expect["dof"], expect.get("conflicting", []), expect.get("redundant", [])) and flags == expect.get("constrained", {}) else "** "
        print(f"{mark}{name}: status={result.status} dof={result.dof} conflicting={result.conflicting} redundant={result.redundant} flags={flags} ({result.seconds * 1000:.2f} ms)")
        (HERE / f"{name}.json").write_text(json.dumps(case, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
