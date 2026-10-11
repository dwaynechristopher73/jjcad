"""Phase 0 naming test: a box with one edge filleted keeps the same face IDs
after the box size changes, and each ID still points at the right face."""

import pytest
from OCP.GeomAbs import GeomAbs_Cylinder

from jjcad.core.commands import AddFeature, SetParameter
from jjcad.kernel import topo
from jjcad.plugins.solid.features import FilletFeature

EDGE = "E:Box1:front|Box1:top"
FILLET_FACE = "F:Fillet1:Box1:front+Box1:top"
EXPECTED_FACES = {
    "F:Box1:top", "F:Box1:bottom", "F:Box1:front", "F:Box1:back", "F:Box1:left", "F:Box1:right", FILLET_FACE,
}


def _check(doc, L, W, H, r):
    body = doc.bodies["Body1"]
    names = body.names
    assert set(names.ids("face")) == EXPECTED_FACES
    assert len(names.ids("edge")) == 15 and len(names.ids("vertex")) == 10
    # Each named face is geometrically the right one for the current size.
    assert topo.plane_normal(names.shape_of("F:Box1:top")) == pytest.approx((0, 0, 1))
    assert topo.plane_normal(names.shape_of("F:Box1:front")) == pytest.approx((1, 0, 0))
    assert topo.plane_normal(names.shape_of("F:Box1:left")) == pytest.approx((0, -1, 0))
    assert topo.face_centroid(names.shape_of("F:Box1:bottom")) == pytest.approx((L / 2, W / 2, 0))
    assert topo.face_surface_type(names.shape_of(FILLET_FACE)) == GeomAbs_Cylinder
    cx, cy, cz = topo.face_centroid(names.shape_of(FILLET_FACE))
    assert cy == pytest.approx(W / 2)
    assert cx > L - r and cz > H - r  # the blend sits in the +X/+Z corner
    expected_volume = L * W * H - (1 - 3.14159265 / 4) * r * r * W
    assert topo.volume(body.shape) == pytest.approx(expected_volume, rel=1e-6)


@pytest.mark.parametrize("sizes", [(80, 20, 10), (40, 50, 10), (40, 20, 25), (12, 7, 5), (100, 100, 100)])
def test_face_ids_survive_box_resize(box_doc, sizes):
    doc, undo = box_doc
    undo.push(AddFeature(doc, FilletFeature("Fillet1", {"body": "Body1", "edges": [EDGE], "radius": 2})))
    _check(doc, 40, 20, 10, 2)
    original_ids = set(doc.bodies["Body1"].names.ids())

    for name, value in zip("LWH", sizes):
        undo.push(SetParameter(doc, name, value))
    _check(doc, *sizes, 2)
    assert set(doc.bodies["Body1"].names.ids()) == original_ids

    # And back again through undo.
    for _ in sizes:
        undo.undo()
    _check(doc, 40, 20, 10, 2)


def test_fillet_radius_change_keeps_ids(box_doc):
    from jjcad.core.commands import SetFeatureParams

    doc, undo = box_doc
    fillet = FilletFeature("Fillet1", {"body": "Body1", "edges": [EDGE], "radius": 2})
    undo.push(AddFeature(doc, fillet))
    ids = set(doc.bodies["Body1"].names.ids())
    undo.push(SetFeatureParams(doc, fillet, {"radius": 4}))
    _check(doc, 40, 20, 10, 4)
    assert set(doc.bodies["Body1"].names.ids()) == ids


def test_downstream_fillet_references_survive_upstream_edit(box_doc):
    """A second fillet referencing an edge created by the first fillet: the
    arc where the fillet face meets the left face."""
    doc, undo = box_doc
    undo.push(AddFeature(doc, FilletFeature("Fillet1", {"body": "Body1", "edges": [EDGE], "radius": 2})))
    new_edge = f"E:Box1:left|{FILLET_FACE[2:]}"
    assert new_edge in doc.bodies["Body1"].names
    undo.push(AddFeature(doc, FilletFeature("Fillet2", {"body": "Body1", "edges": [new_edge], "radius": 0.5})))
    new_face = f"F:Fillet2:Box1:left+{FILLET_FACE[2:]}"
    assert new_face in doc.bodies["Body1"].names
    undo.push(SetParameter(doc, "L", 90))
    undo.push(SetParameter(doc, "H", 30))
    names = doc.bodies["Body1"].names
    assert new_face in names
    assert topo.face_centroid(names.shape_of(new_face))[1] < 1  # still hugging the left (y=0) side
    # bottom follows the resize (OCCT integrates face properties numerically, hence the tolerance)
    assert topo.face_centroid(names.shape_of("F:Box1:bottom")) == pytest.approx((45, 10, 0), abs=0.01)
