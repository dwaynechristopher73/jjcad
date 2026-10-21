"""Session 4, a defect found in item 14's code: the sketch feature handed a
``sweep`` dimension (Center Point Arc's angle, chunk 4 item 9) to the
Parameters table as a length, so it read "90 mm" and an angle expression
was refused. Every dimension's model parameter takes the dimension's own
unit (``Dimension.unit``): angles and sweeps in degrees, the rest in
millimetres. Headless."""

from __future__ import annotations

import math

import pytest

from jjcad.api import AddFeature, Document, ExpressionError, SetModelParameterExpression, UndoStack
from jjcad.api.sketch import Sketch
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry


@pytest.fixture
def sketch_plugin():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.sketch", "builtin")
    yield
    manager.unload_all()
    global_registry.clear()


def document_with_every_dimension_unit():
    doc = Document()
    sketch = Sketch({"kind": "origin", "name": "XY"})
    arc = sketch.add_arc((0, 0), 10, 0.0, math.pi / 2)  # A1
    sketch.add_constraint("fix", [f"{arc.id}.center"])
    sketch.add_constraint("fix", [f"{arc.id}.start"])
    sketch.add_dimension("sweep", [arc.id], 90.0, expr="90", dimension_id=doc.allocate_dimension_id())  # d1
    sketch.add_line((30, 0), (70, 0))  # L1
    sketch.add_line((30, 0), (60, 30))  # L2
    sketch.add_constraint("fix", ["L1"])
    sketch.add_constraint("coincident", ["L1.start", "L2.start"])
    sketch.add_dimension("angle", ["L1", "L2"], 45.0, expr="45", dimension_id=doc.allocate_dimension_id())  # d2
    sketch.add_dimension("distance", ["L2.start", "L2.end"], math.hypot(30, 30), dimension_id=doc.allocate_dimension_id())  # d3
    feature = global_registry.feature_type("Sketch")("Sketch1", sketch.to_params())
    undo = UndoStack()
    undo.push(AddFeature(doc, feature))
    return doc, undo


def test_each_model_parameter_takes_its_dimensions_unit(sketch_plugin):
    doc, _undo = document_with_every_dimension_unit()
    units = {m.name: m.unit for m in doc.model_parameters()}
    assert units == {"d1": "deg", "d2": "deg", "d3": "mm"}


def test_a_sweep_is_described_in_degrees(sketch_plugin):
    """The words for a dimension in messages (``describe_dimension``) took only ``angle`` as degrees too."""
    from jjcad.core.sketch.describe import describe_dimension

    doc, _undo = document_with_every_dimension_unit()
    dimensions = doc.sketches["Sketch1"].sketch.dimensions
    assert describe_dimension(dimensions["d1"]) == "d1 (90 deg)"
    assert describe_dimension(dimensions["d2"]) == "d2 (45 deg)"
    assert describe_dimension(dimensions["d3"]).startswith("d3 (42.") and describe_dimension(dimensions["d3"]).endswith("mm)")


def test_a_sweep_takes_an_angle_expression_from_the_table_and_refuses_a_length(sketch_plugin):
    doc, undo = document_with_every_dimension_unit()
    undo.push(SetModelParameterExpression(doc, "d1", expr="60 deg"))
    arc = doc.sketches["Sketch1"].sketch.entities["A1"]
    assert math.degrees(arc.sweep) == pytest.approx(60.0) and doc.model_parameters()[0].value == pytest.approx(60.0)
    undo.push(SetModelParameterExpression(doc, "d1", expr="PI / 4 rad"))
    assert math.degrees(doc.sketches["Sketch1"].sketch.entities["A1"].sweep) == pytest.approx(45.0)
    with pytest.raises(ExpressionError, match="d1 needs an angle, but the expression gives a length"):
        undo.push(SetModelParameterExpression(doc, "d1", expr="30 mm"))
