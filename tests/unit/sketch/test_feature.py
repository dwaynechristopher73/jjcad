"""``SketchFeature`` in the history: regeneration on each origin plane and on
a body face, stable names, the plain-English error for a missing face, the
``.jjcad`` round trip (byte-identical) and an empty sketch."""

from __future__ import annotations

import math

import pytest
from OCP.GeomAbs import GeomAbs_Plane

from jjcad.core.commands import AddFeature, SetFeatureParams, SetParameter, UndoStack
from jjcad.core.document import Document, RegenError
from jjcad.core.fileformat import load, save
from jjcad.core.sketch import Sketch, origin_plane
from jjcad.core.sketch.profiles import edge_count, edge_length, vertex_point
from jjcad.kernel import topo
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.solid.features import BoxFeature
from tests.unit.sketch.conftest import plate_sketch

PLATE_EDGES = {"E:Sketch1:L1", "E:Sketch1:L2", "E:Sketch1:L3", "E:Sketch1:L4", "E:Sketch1:C1", "E:Sketch1:A1"}


def _box_doc() -> tuple[Document, UndoStack]:
    doc = Document()
    doc.parameters.update({"L": 100.0, "W": 50.0, "H": 10.0})
    undo = UndoStack()
    undo.push(AddFeature(doc, BoxFeature("Box1", {"length": "L", "width": "W", "height": "H"})))
    return doc, undo


@pytest.mark.parametrize("name", ["XY", "XZ", "YZ"])
def test_sketch_regenerates_on_each_origin_plane(sketch_registry, name):
    doc = Document()
    doc.add_feature(SketchFeature("Sketch1", plate_sketch({"kind": "origin", "name": name}).to_params()))
    doc.regenerate()
    result = doc.sketches["Sketch1"]
    assert result.report.ok and set(result.names.ids("edge")) == PLATE_EDGES
    assert edge_count(result.compound) == 6 and len(result.profiles) == 2 and len(result.open_wires) == 1  # the hole's disc is a profile too (chunk 2 split)
    plane = origin_plane(name)
    assert vertex_point(result.names.shape_of("V:Sketch1:L1.end")) == pytest.approx(plane.to_3d(40, 0))
    assert vertex_point(result.names.shape_of("V:Sketch1:L3.start")) == pytest.approx(plane.to_3d(40, 20))
    assert edge_length(result.edge("A1")) == pytest.approx(math.pi * 5)
    # the larger profile is the rectangle minus the hole, lying in the plane
    assert topo.area(result.profiles[0]) == pytest.approx(math.pi * 16, rel=1e-6)
    assert topo.area(result.profiles[1]) == pytest.approx(40 * 20 - math.pi * 16, rel=1e-6)
    assert topo.face_surface_type(result.profiles[1]) == GeomAbs_Plane
    assert tuple(abs(c) for c in topo.plane_normal(result.profiles[1])) == pytest.approx(tuple(abs(c) for c in plane.normal))
    assert doc.bodies == {}  # a sketch is not a body


def test_sketch_on_a_body_face_follows_the_face(sketch_registry):
    doc, undo = _box_doc()
    feature = SketchFeature("Sketch1", plate_sketch({"kind": "face", "id": "F:Box1:top"}).to_params())
    undo.push(AddFeature(doc, feature))
    result = doc.sketches["Sketch1"]
    assert result.plane.origin == pytest.approx((0, 0, 10)) and result.plane.normal == pytest.approx((0, 0, 1))
    assert vertex_point(result.names.shape_of("V:Sketch1:L1.end")) == pytest.approx((40, 0, 10))
    undo.push(SetParameter(doc, "H", 25))
    result = doc.sketches["Sketch1"]
    assert vertex_point(result.names.shape_of("V:Sketch1:L1.end")) == pytest.approx((40, 0, 25))
    assert set(result.names.ids("edge")) == PLATE_EDGES
    # a vertical face: the sketch X runs along the face plane's own axis, the normal points outwards
    side = SketchFeature("Sketch2", plate_sketch({"kind": "face", "id": "F:Box1:front"}).to_params())
    undo.push(AddFeature(doc, side))
    front = doc.sketches["Sketch2"]
    assert front.plane.normal == pytest.approx((1, 0, 0)) and front.plane.origin == pytest.approx((100, 0, 0))
    assert all(abs(vertex_point(front.names.shape_of(v))[0] - 100) < 1e-9 for v in front.names.ids("vertex"))


def test_missing_face_is_a_plain_english_regen_error(sketch_registry):
    doc, undo = _box_doc()
    undo.push(AddFeature(doc, SketchFeature("Sketch1", plate_sketch({"kind": "face", "id": "F:Box1:top"}).to_params())))
    box = doc.features[0]
    doc.remove_feature(box)
    with pytest.raises(RegenError) as info:
        doc.regenerate()
    assert "Sketch1 was drawn on face F:Box1:top, which no longer exists" in str(info.value)
    assert info.value.feature.name == "Sketch1" and doc.sketches == {}
    # a sketch on a face that a later edit removes: the AddFeature command rolls back
    doc.add_feature(box, 0)
    doc.regenerate()
    assert "Sketch1" in doc.sketches


def test_file_round_trip_is_byte_identical_and_regenerates_the_same(sketch_registry, tmp_path):
    doc, undo = _box_doc()
    sketch = plate_sketch({"kind": "face", "id": "F:Box1:top"})
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40)
    sketch.add_dimension("diameter", ["C1"], 8, driven=True)
    undo.push(AddFeature(doc, SketchFeature("Sketch1", sketch.to_params())))
    first = tmp_path / "plate.jjcad"
    save(doc, first)
    loaded = load(first)
    assert [f.type_name for f in loaded.features] == ["Box", "Sketch"]
    assert loaded.features[1].params == doc.features[1].params
    second = tmp_path / "again.jjcad"
    save(loaded, second)
    assert first.read_bytes() == second.read_bytes()
    before, after = doc.sketches["Sketch1"], loaded.sketches["Sketch1"]
    assert edge_count(before.compound) == edge_count(after.compound) == 6
    for name in before.names.ids("vertex"):
        assert vertex_point(after.names.shape_of(name)) == pytest.approx(vertex_point(before.names.shape_of(name)))
    assert after.report.dof == before.report.dof and after.sketch.dimensions["d2"].driven


def test_empty_sketch_saves_reloads_and_counts_as_constrained(sketch_registry, tmp_path):
    doc = Document()
    undo = UndoStack()
    undo.push(AddFeature(doc, SketchFeature("Sketch1")))
    result = doc.sketches["Sketch1"]
    assert result.report.status == "empty" and result.report.fully_constrained
    assert edge_count(result.compound) == 0 and result.profiles == [] and len(result.names) == 0
    path = tmp_path / "empty.jjcad"
    save(doc, path)
    loaded = load(path)
    assert [f.name for f in loaded.features] == ["Sketch1"]
    assert loaded.features[0].params == Sketch().to_params()
    assert loaded.sketches["Sketch1"].report.fully_constrained


def test_sketch_with_conflicting_constraints_still_loads_with_the_report(sketch_registry):
    """A saved sketch that cannot be solved is shown from its stored
    coordinates with the conflict named, never refused outright."""
    sketch = Sketch()
    sketch.add_line((0, 0), (40, 0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40)
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 45)
    doc = Document()
    doc.add_feature(SketchFeature("Sketch1", sketch.to_params()))
    doc.regenerate()
    result = doc.sketches["Sketch1"]
    assert result.report.status == "failed" and result.report.conflicting == ["d1", "d2"]
    assert edge_length(result.edge("L1")) == pytest.approx(40)
    assert result.report.label("Sketch1") == "Sketch1: Over-constrained: d2 (45 mm) conflicts with d1 (40 mm)"
