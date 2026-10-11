import pytest
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane

from jjcad.kernel import shapes, topo, validate


def test_box_volume_area_and_faces():
    result = shapes.make_box(10, 20, 30)
    assert topo.volume(result.shape) == pytest.approx(6000)
    assert topo.area(result.shape) == pytest.approx(2 * (200 + 300 + 600))
    assert len(topo.sub_shapes(result.shape, "face")) == 6
    assert len(topo.sub_shapes(result.shape, "edge")) == 12
    assert len(topo.sub_shapes(result.shape, "vertex")) == 8
    assert set(result.named_faces) == {"top", "bottom", "front", "back", "left", "right"}


def test_box_named_faces_point_the_right_way():
    result = shapes.make_box(10, 20, 30)
    assert topo.plane_normal(result.named_faces["top"]) == pytest.approx((0, 0, 1))
    assert topo.plane_normal(result.named_faces["bottom"]) == pytest.approx((0, 0, -1))
    assert topo.face_centroid(result.named_faces["top"]) == pytest.approx((5, 10, 30))


@pytest.mark.parametrize("dims", [(0, 1, 1), (1, -1, 1), (1, 1, 0)])
def test_box_rejects_non_positive_dimensions(dims):
    with pytest.raises(ValueError):
        shapes.make_box(*dims)


def test_fillet_one_edge_adds_a_cylindrical_face():
    box = shapes.make_box(10, 20, 30)
    edge = topo.sub_shapes(box.shape, "edge")[0]
    result = shapes.fillet(box.shape, [edge], 2.0)
    assert validate.is_valid(result.shape)
    faces = topo.sub_shapes(result.shape, "face")
    assert len(faces) == 7
    types = [topo.face_surface_type(f) for f in faces]
    assert types.count(GeomAbs_Cylinder) == 1
    assert types.count(GeomAbs_Plane) == 6
    # Material removed: a 2 mm radius along a 30-long... whichever edge, volume shrinks.
    assert topo.volume(result.shape) < 6000
    assert result.is_deleted(edge)
    assert len(result.generated(edge)) == 1


def test_fillet_too_large_reports_a_clear_error():
    box = shapes.make_box(10, 20, 30)
    edge = topo.sub_shapes(box.shape, "edge")[0]
    with pytest.raises(validate.InvalidGeometryError, match="radius"):
        shapes.fillet(box.shape, [edge], 500.0)


def test_fillet_rejects_bad_inputs():
    box = shapes.make_box(10, 20, 30)
    with pytest.raises(ValueError):
        shapes.fillet(box.shape, [], 1.0)
    with pytest.raises(ValueError):
        shapes.fillet(box.shape, topo.sub_shapes(box.shape, "edge")[:1], 0)


def test_validate_retries_with_healing_then_fails(monkeypatch):
    box = shapes.make_box(1, 1, 1).shape
    calls = []

    def fake_is_valid(shape):
        calls.append(shape)
        return len(calls) == 3  # fail twice, pass on the second healed copy

    monkeypatch.setattr(validate, "is_valid", fake_is_valid)
    assert validate.validate(box) is not None
    assert len(calls) == 3

    calls.clear()
    monkeypatch.setattr(validate, "is_valid", lambda shape: False)
    with pytest.raises(validate.InvalidGeometryError, match="could not be healed"):
        validate.validate(box, "test shape")


def test_null_shape_is_invalid():
    from OCP.TopoDS import TopoDS_Shape

    assert not validate.is_valid(TopoDS_Shape())
