"""The sketch model: IDs that never reuse a number, references, removal
with dependants, serialisation, validation and the solve report."""

from __future__ import annotations

import math

import pytest

from jjcad.core.sketch import Arc, Sketch, SketchError, solve_sketch
from tests.unit.sketch.conftest import plate_sketch, rectangle


def test_ids_count_per_kind_and_never_reuse_a_number():
    sketch = Sketch()
    l1 = sketch.add_line((0, 0), (10, 0))
    c1 = sketch.add_circle((0, 0), 5)
    l2 = sketch.add_line((0, 0), (0, 10))
    assert (l1.id, c1.id, l2.id) == ("L1", "C1", "L2")
    sketch.remove_entity("L1")
    assert sketch.add_line((1, 1), (2, 2)).id == "L3"
    k = sketch.add_constraint("horizontal", ["L2"])
    d = sketch.add_dimension("distance", ["L2.start", "L2.end"], 10)
    assert (k.id, d.id) == ("K1", "d1")
    reloaded = Sketch.from_params(sketch.to_params())
    assert reloaded.add_line((0, 0), (1, 0)).id == "L4"  # the counters travel with the sketch


def test_references_resolve_to_points_and_bad_ones_are_refused():
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    arc = sketch.add_arc((0, 0), 10, 0, math.pi / 2)
    assert sketch.point("L1.end") == (40, 0)
    assert sketch.point("A1.end") == pytest.approx((0, 10))
    assert sketch.is_point_ref("L1.start") and not sketch.is_point_ref("L1") and not sketch.is_point_ref("L1.middle")
    with pytest.raises(SketchError, match="L9, which is not in the sketch"):
        sketch.point("L9.start")
    with pytest.raises(SketchError, match="has no point called 'middle'"):
        sketch.add_constraint("coincident", ["L1.middle", arc.id + ".start"])
    sketch.set_point("A1.end", 10, 10)
    assert arc.end_angle == pytest.approx(math.pi / 4) and arc.radius == pytest.approx(math.hypot(10, 10))


def test_removing_an_entity_takes_its_constraints_and_dimensions():
    sketch = Sketch()
    lines = rectangle(sketch, 0, 0, 40, 20)
    d = sketch.add_dimension("distance", ["L1.start", "L1.end"], 40)
    removed = sketch.remove_entity(lines[0].id)
    assert set(removed) == {"L1", "K1", "K4", "K5", d.id}  # the two coincidents at its ends, its horizontal, its dimension
    assert "L1" not in sketch.entities and len(sketch.constraints) == 5 and sketch.dimensions == {}
    with pytest.raises(SketchError, match="is not in the sketch"):
        sketch.remove_entity("L1")


def test_params_round_trip_exactly_and_validate_on_load():
    sketch = plate_sketch({"kind": "face", "id": "F:Box1:top"})
    sketch.add_dimension("diameter", ["C1"], 8, driven=True)
    params = sketch.to_params()
    again = Sketch.from_params(params)
    assert again.to_params() == params
    broken = dict(params)
    broken["constraints"] = params["constraints"] + [{"id": "K9", "type": "coincident", "refs": ["L1.end", "L7.start"]}]
    with pytest.raises(SketchError, match="K9 refers to L7, which is not in the sketch"):
        Sketch.from_params(broken)
    bad_type = dict(params)
    bad_type["entities"] = [{"id": "X1", "type": "spiral"}]
    with pytest.raises(SketchError, match=r"X1 has the type 'spiral', which is not known \(the add-on that draws it is not loaded\)"):
        Sketch.from_params(bad_type)  # chunk 4 item 2: entity types come from the registry (API 1.9)


def test_free_endpoints_are_the_unjoined_ones():
    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    assert sketch.free_endpoints() == []
    line = sketch.add_line((50, 0), (60, 0))
    sketch.add_arc((60, 5), 5, -math.pi / 2, 0)
    sketch.add_constraint("coincident", [f"{line.id}.end", "A1.start"], badge=False)
    assert sketch.free_endpoints() == [f"{line.id}.start", "A1.end"]
    sketch.add_circle((0, 0), 1)  # a circle has no endpoints
    assert sketch.free_endpoints() == [f"{line.id}.start", "A1.end"]


def test_solve_report_label_and_write_back():
    sketch = Sketch()
    line = sketch.add_line((0, 0), (39, 3))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_constraint("horizontal", ["L1"])
    report = solve_sketch(sketch)
    assert report.ok and report.dof == 1 and report.label("Sketch1") == "Sketch1: 1 degree of freedom"
    assert line.end == pytest.approx((39, 0), abs=1e-9)  # written back
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40)
    report = solve_sketch(sketch)
    assert report.fully_constrained and report.label("Sketch1") == "Sketch1: Fully constrained"
    assert line.end == pytest.approx((40, 0), abs=1e-9) and report.constrained == {"L1": True}
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 45)
    before = line.end
    report = solve_sketch(sketch)
    assert report.status == "failed" and report.conflicting == ["d1", "d2"]
    assert report.label("Sketch1") == "Sketch1: Over-constrained: d2 (45 mm) conflicts with d1 (40 mm)"
    assert report.message == "The sketch cannot be solved: d2 (45 mm) conflicts with d1 (40 mm). Delete or change one of them."
    assert line.end == before  # nothing written on a failed solve
    assert solve_sketch(Sketch()).status == "empty" and solve_sketch(Sketch()).fully_constrained
    assert solve_sketch(Sketch()).label("Sketch2") == "Sketch2: Fully constrained"


def test_redundant_constraint_is_reported_in_plain_english():
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 2))
    sketch.add_constraint("horizontal", ["L1"])
    sketch.add_constraint("horizontal", ["L1"])
    report = solve_sketch(sketch)
    assert report.ok and report.redundant == ["K2"]
    assert report.message == "The Horizontal constraint on the line is already satisfied by the other constraints."  # in words (chunk 3 item 5)


def test_degenerate_solve_is_refused_with_a_message():
    sketch = Sketch()
    line = sketch.add_line((0, 0), (10, 0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 0)
    report = solve_sketch(sketch)
    assert report.status == "degenerate" and report.degenerate == ["L1"]
    assert report.message == "The solution would collapse the line to nothing; the change was not applied."
    assert line.end == (10, 0)


def test_arc_geometry_helpers():
    arc = Arc("A1", center=(0, 0), radius=10, start_angle=0, end_angle=math.pi / 2)
    assert arc.start == pytest.approx((10, 0)) and arc.end == pytest.approx((0, 10)) and arc.sweep == pytest.approx(math.pi / 2)
    with pytest.raises(SketchError, match="positive radius"):
        Sketch().add_circle((0, 0), 0)
    with pytest.raises(SketchError, match="non-zero sweep"):
        Sketch().add_arc((0, 0), 5, 1.0, 1.0)


def test_a_dimension_may_refer_to_an_offset_link_and_goes_with_it():
    """Schema 7 (chunk 5 item 5; reference 6.5): the offset distance is a ``distance`` dimension on the offset
    link (a constraint ID, the only constraint a dimension may name). Deleting the link takes the dimension (the
    copy is free geometry); deleting a source or copy curve takes the link and the dimension (U36); deleting the
    dimension alone keeps the link; nothing else may be named."""
    s = Sketch()
    s.add_line((0, 0), (40, 0))
    s.add_line((0, -5), (40, -5))
    link = s.add_constraint("offset", ["L1", "L2"], params={"sources": 1, "of": [0], "side": 1, "distance": 5.0})
    d = s.add_dimension("distance", [link.id], 5.0)
    s.validate()
    with pytest.raises(SketchError, match="not in the sketch"):
        s.add_dimension("distance", ["K99"], 5.0)
    joint = s.add_constraint("horizontal", ["L1"])
    with pytest.raises(SketchError, match="not in the sketch"):
        s.add_dimension("distance", [joint.id], 5.0)  # only an offset link may be named
    s.remove_constraint(d.id)
    assert link.id in s.constraints and d.id not in s.dimensions  # the dimension alone: the link stays
    d = s.add_dimension("distance", [link.id], 5.0)
    s.remove_constraint(link.id)
    assert link.id not in s.constraints and d.id not in s.dimensions  # the badge: the dimension goes with it
    link = s.add_constraint("offset", ["L1", "L2"], params={"sources": 1, "of": [0], "side": 1, "distance": 5.0})
    d = s.add_dimension("distance", [link.id], 5.0)
    removed = s.remove_entity("L2")
    assert link.id in removed and d.id in removed and d.id not in s.dimensions and "L1" in s.entities
    s.validate()
