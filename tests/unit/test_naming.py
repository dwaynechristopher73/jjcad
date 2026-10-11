import pytest
from OCP.GeomAbs import GeomAbs_Cylinder

from jjcad.core import naming
from jjcad.kernel import shapes, topo


def test_box_faces_edges_vertices_are_all_named():
    result = shapes.make_box(10, 20, 30)
    names = naming.name_new_body("Box1", result)
    assert len(names.ids("face")) == 6
    assert len(names.ids("edge")) == 12
    assert len(names.ids("vertex")) == 8
    assert len(names) == 26
    assert set(names.ids("face")) == {f"F:Box1:{t}" for t in ("top", "bottom", "front", "back", "left", "right")}


def test_edge_and_vertex_ids_come_from_adjacent_faces():
    result = shapes.make_box(10, 20, 30)
    names = naming.name_new_body("Box1", result)
    assert "E:Box1:front|Box1:top" in names
    assert "V:Box1:front|Box1:left|Box1:top" in names
    edge = names.shape_of("E:Box1:front|Box1:top")
    # front is +X, top is +Z, so the edge runs along Y at x=10, z=30
    assert naming._centroid(edge) == pytest.approx((10, 10, 30))


def test_lookup_both_ways():
    result = shapes.make_box(10, 20, 30)
    names = naming.name_new_body("Box1", result)
    top = result.named_faces["top"]
    assert names.id_of(top) == "F:Box1:top"
    assert names.shape_of("F:Box1:top").IsSame(top)
    with pytest.raises(KeyError):
        names.shape_of("F:Box1:nope")


def test_duplicate_assignment_is_rejected():
    result = shapes.make_box(1, 1, 1)
    names = naming.NameMap()
    names.assign(result.named_faces["top"], "F:Box1:top")
    with pytest.raises(ValueError):
        names.assign(result.named_faces["bottom"], "F:Box1:top")
    with pytest.raises(ValueError):
        names.assign(result.named_faces["top"], "F:Box1:again")


def test_carry_names_through_fillet():
    box = shapes.make_box(10, 20, 30)
    box_names = naming.name_new_body("Box1", box)
    edge_id = "E:Box1:front|Box1:top"
    result = shapes.fillet(box.shape, [box_names.shape_of(edge_id)], 2.0)
    names = naming.carry_names("Fillet1", box.shape, box_names, result, consumed=[edge_id])

    faces = set(names.ids("face"))
    assert faces == {
        "F:Box1:top", "F:Box1:bottom", "F:Box1:front", "F:Box1:back",
        "F:Box1:left", "F:Box1:right", "F:Fillet1:Box1:front+Box1:top",
    }
    assert topo.face_surface_type(names.shape_of("F:Fillet1:Box1:front+Box1:top")) == GeomAbs_Cylinder
    # the consumed edge is gone; two new edges border the fillet face
    assert edge_id not in names
    assert "E:Box1:top|Fillet1:Box1:front+Box1:top" in names
    assert "E:Box1:front|Fillet1:Box1:front+Box1:top" in names
    # untouched elements keep their IDs
    assert "E:Box1:back|Box1:bottom" in names
    assert "V:Box1:back|Box1:bottom|Box1:left" in names
    assert len(names.ids("edge")) == 15
    assert len(names.ids("vertex")) == 10
    # the top face is the modified top face, still facing +Z
    assert topo.plane_normal(names.shape_of("F:Box1:top")) == pytest.approx((0, 0, 1))


def test_corner_blend_face_is_named_after_its_vertex():
    box = shapes.make_box(20, 20, 20)
    box_names = naming.name_new_body("Box1", box)
    edge_ids = ["E:Box1:front|Box1:top", "E:Box1:left|Box1:top", "E:Box1:front|Box1:left"]
    result = shapes.fillet(box.shape, [box_names.shape_of(e) for e in edge_ids], 3.0)
    names = naming.carry_names("Fillet1", box.shape, box_names, result, consumed=edge_ids)
    assert "F:Fillet1:Box1:front|Box1:left|Box1:top".replace("|", "+") in names
    assert not any(":f1" in i for i in names.ids("face")), "no face should fall back to an ordinal"
