"""Writes solver cases 167 to 177 (Phase 2 chunk 5 item 7): the pattern composite as the backend sees it, each
built with ``core.sketch.pattern.pattern_entities`` and written with the constraint's ``params``, the expectation
the seed's dof alone (decision 19: a pattern adds no freedom; the ties give exactly each copy's freedoms as
equations, the copies' joints cleared while the ties imply them, decision 29's joint in place of a tie at the
centre). Run from the repo root inside .venv (``python tests/unit/sketch/cases/_make_chunk5_pattern_cases.py``); it
prints each case's solved result next to the expectation so a wrong expectation is caught by eye before the test
runs."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))

from jjcad.core.sketch.curve_types import make_spline  # noqa: E402
from jjcad.core.sketch.model import Sketch  # noqa: E402
from jjcad.core.sketch.pattern import default_params, pattern_entities  # noqa: E402
from jjcad.solver.backend import create_backend  # noqa: E402
from tests.unit.sketch.cases._make_chunk5_mirror_cases import slot  # noqa: E402
from tests.unit.sketch.cases._make_chunk5_offset_cases import CASES, case  # noqa: E402
from tests.unit.sketch.conftest import rectangle  # noqa: E402
from tests.unit.sketch.test_solver_cases import load_case  # noqa: E402

CASES.clear()  # the other makers' cases are their own


def rect(q1: int = 3, q2: int = 2, d1: float = 20.0, d2: float = 15.0, distance_type: str = "spacing", line1=None, line2=None, sym1: bool = False, sym2: bool = False) -> dict:
    p = default_params("rectangular")
    p["distance_type"] = distance_type
    p["direction1"].update(quantity=q1, distance=d1, line=line1, symmetric=sym1)
    p["direction2"].update(quantity=q2, distance=d2, line=line2, symmetric=sym2)
    return p


def circ(q: int = 6, spacing: str = "full", angle: float = math.radians(90.0), center: str = "origin") -> dict:
    p = default_params("circular")
    p.update(quantity=q, spacing=spacing, angle=angle, center=center)
    return p


def patterned(build, kind: str, params: dict) -> Sketch:
    s = Sketch()
    ids = build(s)
    pattern_entities(s, kind, ids, params)
    return s


# 167: a free circle (3) in a 3 x 2 rectangular pattern along the sketch axes, Spacing 20 and 15: dof 3, the last copy at (50, 20)
case("167_rectangular_3x2_of_a_circle_adds_no_freedom", patterned(lambda s: [s.add_circle((10.0, 5.0), 4.0).id], "rectangular", rect()),
     {"status": "ok", "dof": 3, "points": {"C6.center": [50.0, 20.0]}})
# 168: a free circle (3) in a circular pattern of six about the origin, Full: dof 3, across the seam
case("168_circular_6_of_a_circle_about_the_origin_adds_no_freedom", patterned(lambda s: [s.add_circle((30.0, 0.0), 5.0).id], "circular", circ()),
     {"status": "ok", "dof": 3, "points": {"C4.center": [-30.0, 0.0]}})
# 169: a 2-Point Rectangle (4: joints, two Horizontals, two Verticals) in a 2 x 2 pattern: the copies' joints cleared
# while the ties imply them (spike J's "one point per joint"), dof 4
case("169_rectangular_2x2_of_a_joined_rectangle_adds_no_freedom", patterned(lambda s: [e.id for e in rectangle(s, 0.0, 0.0, 8.0, 6.0)], "rectangular", rect(2, 2)),
     {"status": "ok", "dof": 4})
# 170: a straight slot (6, tangent joints) in a 3 x 1 Symmetric pattern with Extent 40: the copies at -20 and +20: dof 6
case("170_rectangular_symmetric_extent_of_a_slot_adds_no_freedom", patterned(slot, "rectangular", rect(3, 1, 40.0, 0.0, "extent", sym1=True)),
     {"status": "ok", "dof": 6, "points": {"L3.start": [-10.0, 0.0], "L5.start": [30.0, 0.0]}})
# 171: a circle (3) along a picked free line (4) with Direction 2 perpendicular to it (decision 26): dof 7
case("171_rectangular_along_a_picked_line_perpendicular_direction_2_adds_no_freedom",
     patterned(lambda s: [s.add_circle((10.0, 5.0), 4.0).id, s.add_line((0.0, -10.0), (30.0, 5.0)).id][:1], "rectangular", rect(3, 2, 20.0, 15.0, line1="L1")),
     {"status": "ok", "dof": 7})
# 172: a spoke from the origin (a line joined to the origin: 2) in a circular pattern of four: the copies' starts joined
# to the seed's at the centre in place of the tie (decision 29): dof 2
case("172_circular_4_of_a_spoke_from_the_origin_joins_the_centre_point", patterned(lambda s: [s.add_line((0.0, 0.0), (20.0, 0.0)).id, s.add_constraint("coincident", ["L1.start", "origin"], badge=False).id][:1], "circular", circ(4)),
     {"status": "ok", "dof": 2, "points": {"L2.end": [0.0, 20.0], "L3.end": [-20.0, 0.0]}})
# 173: a circle (3) in a circular pattern of three over a Total Angle of 90 degrees (decision 27): copies at 45 and 90: dof 3
case("173_circular_3_over_a_total_angle_of_90_adds_no_freedom", patterned(lambda s: [s.add_circle((30.0, 0.0), 5.0).id], "circular", circ(3, "angle")),
     {"status": "ok", "dof": 3, "points": {"C2.center": [30.0 * math.cos(math.pi / 4), 30.0 * math.sin(math.pi / 4)], "C3.center": [0.0, 30.0]}})
# 174: an arc (5), an elliptical arc (7) and a text (4) in a circular pattern of three about a free point entity (2):
# the arc's angles turned with the copies: dof 18
case("174_circular_3_of_an_arc_an_elliptical_arc_and_a_text_about_a_point_adds_no_freedom",
     patterned(lambda s: [s.add_arc((30.0, 0.0), 5.0, 0.3, 2.0).id, s.add_ellipse_arc((30.0, 20.0), 6.0, 3.0, 0.2, 0.1, 2.0).id, s.add_text((40.0, 0.0), (50.0, 4.0), "JJ").id,
                          s.add_point((2.0, 1.0)).id][:3], "circular", circ(3, center="P1")),
     {"status": "ok", "dof": 18})
# 175: an ellipse (5), a B-spline (6) and a point (2) in a 2 x 2 rectangular pattern: dof 13
case("175_rectangular_2x2_of_an_ellipse_a_bspline_and_a_point_adds_no_freedom",
     patterned(lambda s: [s.add_ellipse((30.0, 20.0), 6.0, 3.0, 0.2).id, s.add_bspline([(20.0, 0.0), (23.0, 4.0), (28.0, 1.0)], [0.0, 1.0], [3, 3], 2).id, s.add_point((2.0, 1.0)).id], "rectangular", rect(2, 2)),
     {"status": "ok", "dof": 13})
# 176: a circle (3) with a negative Distance along Direction 1 (decision 31): the copies the other way, dof 3
case("176_rectangular_negative_distance_goes_the_other_way", patterned(lambda s: [s.add_circle((10.0, 5.0), 4.0).id], "rectangular", rect(3, 1, -20.0, 0.0)),
     {"status": "ok", "dof": 3, "points": {"C2.center": [-10.0, 5.0], "C3.center": [-30.0, 5.0]}})
# 177: a four-point open spline (12) in a circular pattern of three about the origin, pole for pole: dof 12
case("177_circular_3_of_a_spline_pole_for_pole_adds_no_freedom", patterned(lambda s: [make_spline(s, [(50.0, 10.0), (55.0, 14.0), (60.0, 9.0), (66.0, 13.0)]).id], "circular", circ(3)),
     {"status": "ok", "dof": 12})


def main() -> None:
    for c in CASES:
        backend = create_backend()
        load_case(backend, c)
        result = backend.solve()
        expect = c["expect"]
        flag = "" if (result.status, result.dof, result.redundant, result.conflicting) == (expect["status"], expect["dof"], expect.get("redundant", []), expect.get("conflicting", [])) else "   <-- MISMATCH"
        points = {ref: tuple(round(v, 9) for v in backend.point(ref)) for ref in expect.get("points", {})}
        print(f"{c['name']}: {result.status} dof {result.dof} (expected {expect['dof']}) redundant {result.redundant} conflicting {result.conflicting} {points} ({result.seconds * 1000:.2f} ms){flag}")
        (HERE / f"{c['name']}.json").write_text(json.dumps(c, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
