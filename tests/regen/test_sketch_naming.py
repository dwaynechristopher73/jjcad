"""Phase 2 naming test (rule 4 for sketches): the sketch's edges and
vertices keep their stable names ``E:Sketch1:L1`` / ``V:Sketch1:L1.start``
when the sketch's own coordinates change and when the face it sits on
moves."""

from __future__ import annotations

import pytest

from jjcad.core.commands import AddFeature, SetFeatureParams, SetParameter, UndoStack
from jjcad.core.document import Document
from jjcad.core.sketch.profiles import edge_length, vertex_point
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.solid.features import BoxFeature
from tests.unit.sketch.conftest import plate_sketch, sketch_registry  # noqa: F401 - fixture

PLATE_EDGES = {"E:Sketch1:L1", "E:Sketch1:L2", "E:Sketch1:L3", "E:Sketch1:L4", "E:Sketch1:C1", "E:Sketch1:A1"}


def test_stable_names_survive_a_coordinate_change(sketch_registry):
    """E:Sketch1:L1 and V:Sketch1:L1.start keep pointing at the same curve
    after the sketch's own coordinates change (regen test for rule 4)."""
    doc = Document()
    sketch = plate_sketch()
    feature = SketchFeature("Sketch1", sketch.to_params())
    undo = UndoStack()
    undo.push(AddFeature(doc, feature))
    ids = set(doc.sketches["Sketch1"].names.ids())
    assert ids == PLATE_EDGES | {
        "V:Sketch1:L1.start", "V:Sketch1:L1.end", "V:Sketch1:L2.start", "V:Sketch1:L2.end", "V:Sketch1:L3.start", "V:Sketch1:L3.end",
        "V:Sketch1:L4.start", "V:Sketch1:L4.end", "V:Sketch1:A1.start", "V:Sketch1:A1.end",
    }
    edited = feature.sketch()
    edited.set_point("L1.end", 60, 0)
    edited.set_point("L2.start", 60, 0)
    edited.set_point("L2.end", 60, 20)
    edited.set_point("L3.start", 60, 20)
    undo.push(SetFeatureParams(doc, feature, edited.to_params()))
    result = doc.sketches["Sketch1"]
    # every stable name survives; the moved side now crosses the arc at (60, 15), so the
    # region split (chunk 2) adds names for the side's two pieces and nothing else
    assert set(result.names.ids()) == ids | {"E:Sketch1:L2#1", "E:Sketch1:L2#2"}
    assert vertex_point(result.names.shape_of("V:Sketch1:L1.end")) == pytest.approx((60, 0, 0))
    assert edge_length(result.names.shape_of("E:Sketch1:L1")) == pytest.approx(60)
    assert edge_length(result.names.shape_of("E:Sketch1:L2")) == pytest.approx(20)
    undo.undo()
    assert edge_length(doc.sketches["Sketch1"].names.shape_of("E:Sketch1:L1")) == pytest.approx(40)




def test_names_survive_the_face_moving_under_the_sketch(sketch_registry):
    doc = Document()
    doc.parameters.update({"L": 100.0, "W": 50.0, "H": 10.0})
    undo = UndoStack()
    undo.push(AddFeature(doc, BoxFeature("Box1", {"length": "L", "width": "W", "height": "H"})))
    undo.push(AddFeature(doc, SketchFeature("Sketch1", plate_sketch({"kind": "face", "id": "F:Box1:top"}).to_params())))
    ids = set(doc.sketches["Sketch1"].names.ids())
    for value in (25, 3, 60):
        undo.push(SetParameter(doc, "H", value))
        result = doc.sketches["Sketch1"]
        assert set(result.names.ids()) == ids
        assert vertex_point(result.names.shape_of("V:Sketch1:L1.start")) == pytest.approx((0, 0, value))
