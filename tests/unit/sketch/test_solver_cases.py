"""Table-driven solver cases (Phase 2 chunk 1: cases 1 to 31).

Each ``cases/NN_name.json`` holds entities, constraints and what to expect:
the solve status, the degrees of freedom, the conflicting and redundant
constraint IDs, exact coordinates where they are determined, geometric
checks (two points coincide, a line is horizontal, two curves are tangent
at a point...) and the per-entity constrained flags. Every case is timed:
solve plus diagnose must stay under ``MAX_SOLVE_S`` (the ROADMAP's 50 ms
pass criterion), and the figures are printed and appended to
``test-output/sketch_solve.txt``.

The cases run straight against the solver backend (``jjcad.solver``), so a
replacement backend can be checked against the same table.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path

import pytest

from jjcad.solver.backend import SolverError, create_backend

CASES_DIR = Path(__file__).with_name("cases")
CASE_FILES = sorted(CASES_DIR.glob("*.json"))
OUTPUT = Path(__file__).resolve().parents[3] / "test-output" / "sketch_solve.txt"
MAX_SOLVE_S = 0.050  # ROADMAP: a fully constrained sketch solves in under 50 ms
MAX_PROBE_S = 0.050  # the constrained-flag probe on these small sketches
TOL = 1e-9  # mm, the plan's coordinate tolerance


def load_case(backend, case: dict) -> None:
    """Feed a case's entities and constraints to a backend."""
    for entity in case["entities"]:
        kind = entity["type"]
        if kind == "point":
            backend.add_point(entity["id"], *entity["at"])
        elif kind == "line":
            backend.add_line(entity["id"], tuple(entity["start"]), tuple(entity["end"]))
        elif kind == "circle":
            backend.add_circle(entity["id"], tuple(entity["center"]), entity["radius"])
        elif kind == "arc":
            backend.add_arc(entity["id"], tuple(entity["center"]), entity["radius"], entity["start_angle"], entity["end_angle"])
        else:
            raise ValueError(f"unknown entity type {kind!r}")
    for constraint in case["constraints"]:
        backend.add_constraint(
            constraint["id"], constraint["type"], constraint["refs"],
            constraint.get("value"), constraint.get("driving", True),
        )


def _direction(backend, line_id: str) -> tuple[float, float]:
    (x0, y0), (x1, y1) = backend.point(f"{line_id}.start"), backend.point(f"{line_id}.end")
    length = math.hypot(x1 - x0, y1 - y0)
    assert length > 1e-9, f"{line_id} collapsed"
    return ((x1 - x0) / length, (y1 - y0) / length)


def _curve_tangent_at(backend, entity_id: str, point_ref: str) -> tuple[float, float]:
    """Unit tangent direction of a curve at one of its points (sign free)."""
    kind = next(e["type"] for e in CURRENT_CASE["entities"] if e["id"] == entity_id)
    if kind == "line":
        return _direction(backend, entity_id)
    if kind == "arc":
        cx, cy, _r, _a0, _a1 = backend.arc(entity_id)
    else:
        cx, cy, _r = backend.circle(entity_id)
    px, py = backend.point(point_ref)
    radial = math.hypot(px - cx, py - cy)
    assert radial > 1e-9
    return (-(py - cy) / radial, (px - cx) / radial)


def _cross(a, b) -> float:
    return a[0] * b[1] - a[1] * b[0]


CURRENT_CASE: dict = {}


def run_check(backend, check: list) -> None:
    kind, *args = check
    if kind == "same_point":
        a, b = backend.point(args[0]), backend.point(args[1])
        assert math.dist(a, b) <= 1e-7, (check, a, b)
    elif kind == "horizontal":
        assert abs(_direction(backend, args[0])[1]) <= 1e-9, check
    elif kind == "vertical":
        assert abs(_direction(backend, args[0])[0]) <= 1e-9, check
    elif kind == "parallel":
        assert abs(_cross(_direction(backend, args[0]), _direction(backend, args[1]))) <= 1e-9, check
    elif kind == "perpendicular":
        da, db = _direction(backend, args[0]), _direction(backend, args[1])
        assert abs(da[0] * db[0] + da[1] * db[1]) <= 1e-9, check
    elif kind == "length":
        (x0, y0), (x1, y1) = backend.point(f"{args[0]}.start"), backend.point(f"{args[0]}.end")
        assert math.hypot(x1 - x0, y1 - y0) == pytest.approx(args[1], abs=1e-7), check
    elif kind == "equal_length":
        lengths = []
        for line_id in args:
            (x0, y0), (x1, y1) = backend.point(f"{line_id}.start"), backend.point(f"{line_id}.end")
            lengths.append(math.hypot(x1 - x0, y1 - y0))
        assert lengths[0] == pytest.approx(lengths[1], abs=1e-7), (check, lengths)
    elif kind == "equal_radius":
        radii = [backend.circle(i)[2] if i.startswith("C") else backend.arc(i)[2] for i in args]
        assert radii[0] == pytest.approx(radii[1], abs=1e-7), (check, radii)
    elif kind == "tangent":
        # tangent at a shared point: the two tangent directions are parallel there
        a, b, at = args
        ta, tb = _curve_tangent_at(backend, a, at), _curve_tangent_at(backend, b, at)
        assert abs(_cross(ta, tb)) <= 1e-7, (check, ta, tb)
    elif kind == "tangent_distance":
        # a line tangent to a circle without a shared point: the centre is one radius from the line
        line_id, circle_id = args
        cx, cy, r = backend.circle(circle_id)
        (x0, y0) = backend.point(f"{line_id}.start")
        dx, dy = _direction(backend, line_id)
        assert abs((cx - x0) * dy - (cy - y0) * dx) == pytest.approx(r, abs=1e-7), check
    else:
        raise ValueError(f"unknown check {kind!r}")


@pytest.fixture(scope="module", autouse=True)
def _output_file():
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(f"# solver cases, {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    yield


@pytest.mark.parametrize("path", CASE_FILES, ids=[p.stem for p in CASE_FILES])
def test_solver_case(path: Path):
    case = json.loads(path.read_text(encoding="utf-8"))
    CURRENT_CASE.clear()
    CURRENT_CASE.update(case)
    expect = case["expect"]
    backend = create_backend()
    load_case(backend, case)
    t0 = time.perf_counter()
    result = backend.solve()
    elapsed = time.perf_counter() - t0
    line = f"{path.stem}: status={result.status} dof={result.dof} solve+diagnose={result.seconds * 1000:.2f} ms probe={result.probe_seconds * 1000:.2f} ms total={elapsed * 1000:.2f} ms"
    print(line)
    with OUTPUT.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    assert result.status == expect["status"], (result, line)
    assert result.dof == expect["dof"], (result, line)
    assert result.conflicting == expect.get("conflicting", []), result
    assert result.redundant == expect.get("redundant", []), result
    assert result.seconds <= MAX_SOLVE_S, line
    assert result.probe_seconds <= MAX_PROBE_S, line
    if result.status != "ok":
        return
    for ref, (x, y) in expect.get("points", {}).items():
        assert backend.point(ref) == pytest.approx((x, y), abs=TOL), (ref, backend.point(ref))
    for entity_id, radius in expect.get("radius", {}).items():
        actual = backend.circle(entity_id)[2] if entity_id.startswith("C") else backend.arc(entity_id)[2]
        assert actual == pytest.approx(radius, abs=TOL), (entity_id, actual)
    for check in expect.get("checks", []):
        run_check(backend, check)
    for entity_id, flag in expect.get("constrained", {}).items():
        assert result.constrained[entity_id] is flag, (entity_id, result.constrained)
    assert result.degenerate == []


def test_there_are_at_least_thirty_cases():
    assert len(CASE_FILES) >= 30


def test_tangent_formulation_follows_the_shared_point():
    """Lines joined to an arc by a coincident use angle-via-point (no
    redundancy, dof right); a line tangent to a circle it does not touch
    uses the distance form. Both reported through the same constraint ID."""
    joined = create_backend()
    joined.add_line("L1", (-20, 0), (0, 0))
    joined.add_arc("A1", (0, 10), 10, -math.pi / 2, 0)
    joined.add_constraint("K1", "coincident", ["L1.end", "A1.start"])
    joined.add_constraint("K2", "tangent", ["L1", "A1"])
    result = joined.solve()
    assert result.ok and result.dof == 6 and result.redundant == [] and result.partially_redundant == []
    # the same two curves with the distance form would be flagged redundant at the solution
    apart = create_backend()
    apart.add_line("L1", (-20, 0), (0, 0))
    apart.add_circle("C1", (20, 7), 5)
    apart.add_constraint("K1", "tangent", ["L1", "C1"])
    result = apart.solve()
    assert result.ok and result.dof == 6 and result.redundant == []


def test_degenerate_results_are_reported_not_committed():
    backend = create_backend()
    backend.add_line("L1", (0, 0), (10, 0))
    backend.add_constraint("K1", "fix", ["L1.start"])
    backend.add_constraint("d1", "distance", ["L1.start", "L1.end"], 0.0)
    result = backend.solve()
    assert result.status == "degenerate" and result.degenerate == ["L1"]


def test_unknown_references_and_types_are_plain_errors():
    backend = create_backend()
    backend.add_line("L1", (0, 0), (10, 0))
    with pytest.raises(SolverError, match="L9.start is not a point of this sketch"):
        backend.add_constraint("K1", "coincident", ["L1.end", "L9.start"])
    with pytest.raises(SolverError, match="Unknown constraint type"):
        backend.add_constraint("K2", "wobbly", ["L1"])
    with pytest.raises(SolverError, match="is a line, which this constraint does not accept"):
        backend.add_constraint("K3", "radius", ["L1"], 5)
    with pytest.raises(SolverError, match="needs a value"):
        backend.add_constraint("K4", "distance", ["L1.start", "L1.end"])
    with pytest.raises(SolverError, match="added twice"):
        backend.add_line("L1", (0, 0), (1, 1))


def test_driven_dimension_reads_back_the_measured_value():
    backend = create_backend()
    backend.add_line("L1", (0, 0), (30, 40))
    backend.add_constraint("K1", "fix", ["L1"])
    backend.add_constraint("d1", "distance", ["L1.start", "L1.end"], 1.0, driving=False)
    result = backend.solve()
    assert result.ok and result.dof == 0 and result.conflicting == []
    assert backend.value_of("d1") == pytest.approx(50.0)


def test_set_point_then_resolve_moves_the_geometry():
    backend = create_backend()
    backend.add_line("L1", (0, 0), (40, 0))
    backend.add_constraint("K1", "fix", ["L1.start"])
    backend.add_constraint("K2", "horizontal", ["L1"])
    backend.set_point("L1.end", 55.0, 9.0)
    result = backend.solve()
    assert result.ok and backend.point("L1.end") == pytest.approx((55.0, 0.0), abs=1e-9)
