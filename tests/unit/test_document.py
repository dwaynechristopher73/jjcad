import pytest

from jjcad.core.document import Document, RegenError
from jjcad.kernel import topo
from jjcad.plugins.solid.features import BoxFeature, FilletFeature


def test_regenerate_replays_history(box_doc):
    doc, _ = box_doc
    assert list(doc.bodies) == ["Body1"]
    assert topo.volume(doc.bodies["Body1"].shape) == pytest.approx(40 * 20 * 10)


def test_parameter_change_regenerates(box_doc):
    doc, _ = box_doc
    doc.parameters["L"] = 80
    doc.regenerate()
    assert topo.volume(doc.bodies["Body1"].shape) == pytest.approx(80 * 20 * 10)


def test_fillet_references_edge_by_stable_id(box_doc):
    doc, _ = box_doc
    doc.add_feature(FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 2}))
    doc.regenerate()
    body = doc.bodies["Body1"]
    assert "F:Fillet1:Box1:front+Box1:top" in body.names
    assert topo.volume(body.shape) < 8000


def test_suppressed_feature_is_skipped(box_doc):
    doc, _ = box_doc
    fillet = FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 2})
    doc.add_feature(fillet)
    doc.regenerate()
    assert "F:Fillet1:Box1:front+Box1:top" in doc.bodies["Body1"].names
    fillet.suppressed = True
    doc.regenerate()
    assert "F:Fillet1:Box1:front+Box1:top" not in doc.bodies["Body1"].names


def test_regen_error_names_the_feature(registry):
    doc = Document()
    doc.add_feature(BoxFeature("Box1", {"length": "L", "width": 1, "height": 1}))
    with pytest.raises(RegenError, match="Box1") as info:
        doc.regenerate()
    assert info.value.feature.name == "Box1"
    assert isinstance(info.value.cause, KeyError)


def test_missing_edge_reports_clearly(box_doc):
    doc, _ = box_doc
    doc.add_feature(FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:nope|Box1:top"], "radius": 2}))
    with pytest.raises(RegenError, match="no longer exist"):
        doc.regenerate()


def test_feature_names_are_unique(registry):
    doc = Document()
    assert doc.next_feature_name("Box") == "Box1"
    doc.add_feature(BoxFeature("Box1", {"length": 1, "width": 1, "height": 1}))
    assert doc.next_feature_name("Box") == "Box2"
    assert doc.next_feature_name("Fillet") == "Fillet1"


def test_serialize_round_trip_in_memory(box_doc):
    doc, _ = box_doc
    doc.add_feature(FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 2}))
    data = doc.serialize()
    clone = Document.deserialize(data, doc.settings())
    assert clone.serialize() == data
    assert clone.created == doc.created
    doc.regenerate()
    clone.regenerate()
    assert set(clone.bodies["Body1"].names.ids()) == set(doc.bodies["Body1"].names.ids())
