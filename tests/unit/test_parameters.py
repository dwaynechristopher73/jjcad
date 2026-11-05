"""``Document.parameters`` v2 (Phase 2 chunk 3 item 3): expression records
with a dependency graph, the commands that set, rename and delete
parameters, model parameters owned by sketch dimensions, document-wide
d-numbers, and the Phase 0 numeric path still working."""

from __future__ import annotations

import pytest

from jjcad.core.commands import AddFeature, DeleteParameter, RenameParameter, SetParameter, SetParameterExpression, UndoStack
from jjcad.core.document import Document, RegenContext
from jjcad.core.expressions import ExpressionError, Quantity
from jjcad.core.parameters import ParameterTable
from jjcad.core.sketch.model import Sketch
from jjcad.core.units import Unit
from jjcad.kernel import topo


@pytest.fixture
def sketch_registry(registry):
    """The shared registry with the sketch plugin loaded as well (cleared by the shared fixture's teardown)."""
    from jjcad.core.plugins import PluginManager

    PluginManager(registry).load("jjcad.plugins.sketch", "builtin")
    return registry


def box_document(registry) -> Document:
    doc = Document()
    doc.parameters.update({"L": 40.0, "W": 20.0, "H": 10.0})
    doc.add_feature(registry.feature_type("Box")("Box1", {"length": "L", "width": "W", "height": "H"}))
    doc.regenerate()
    return doc


def box_size(doc: Document) -> tuple[float, float, float]:
    """(L, W, H) read back from the box: W and H stay at the fixture's values, so the volume gives L."""
    w, h = doc.parameters.value("W"), doc.parameters.value("H")
    return (round(topo.volume(doc.bodies["Body1"].shape) / (w * h), 6), round(w, 6), round(h, 6))


# -- the table ---------------------------------------------------------------------


def test_a_float_becomes_a_record_and_the_value_reads_back():
    table = ParameterTable()
    table["L"] = 40
    assert table["L"] == {"expr": "40 mm", "value": 40.0, "unit": "mm", "comment": ""}
    assert table.value("L") == 40.0
    assert table.quantity("L") == Quantity(40.0, "mm")
    table.update({"W": 20.5, "angle": {"expr": "30", "value": 30.0, "unit": "deg", "comment": "tilt"}})
    assert table.value("W") == 20.5
    assert table.quantity("angle") == Quantity(30.0, "deg")
    assert table["angle"]["comment"] == "tilt"
    with pytest.raises(KeyError):
        table.value("missing")


def test_phase_0_numeric_parameters_still_drive_features(registry):
    doc = box_document(registry)
    assert box_size(doc) == (40, 20, 10)
    ctx = RegenContext(doc)
    assert ctx.resolve("L") == 40.0
    assert ctx.resolve(7) == 7.0
    undo = UndoStack()
    undo.push(SetParameter(doc, "L", 80))
    assert box_size(doc) == (80, 20, 10)
    assert doc.parameters["L"]["expr"] == "80 mm"
    undo.undo()
    assert box_size(doc) == (40, 20, 10)
    with pytest.raises(KeyError, match="Unknown parameter 'Q'"):
        ctx.resolve("Q")


# -- expressions and dependencies ------------------------------------------------------


def test_set_parameter_expression_evaluates_units_and_dependents(registry):
    doc = box_document(registry)
    undo = UndoStack()
    undo.push(SetParameterExpression(doc, "width", "2 in", comment="card width"))
    assert doc.parameters["width"] == {"expr": "2 in", "value": 50.8, "unit": "mm", "comment": "card width"}
    undo.push(SetParameterExpression(doc, "L", "width / 2"))
    assert doc.parameters["L"]["value"] == pytest.approx(25.4)
    assert box_size(doc) == (25.4, 20, 10)
    undo.push(SetParameterExpression(doc, "width", "3 in"))
    assert doc.parameters["L"]["value"] == pytest.approx(38.1)
    assert box_size(doc) == (38.1, 20, 10)
    undo.undo()
    assert doc.parameters["L"]["value"] == pytest.approx(25.4)
    assert box_size(doc) == (25.4, 20, 10)
    undo.undo()
    assert doc.parameters["L"] == {"expr": "40 mm", "value": 40.0, "unit": "mm", "comment": ""}
    assert box_size(doc) == (40, 20, 10)
    undo.undo()
    assert "width" not in doc.parameters


def test_bare_numbers_follow_the_document_unit_and_angles_and_plain_numbers_have_their_own_units(registry):
    doc = box_document(registry)
    doc.display_unit = Unit.INCH
    undo = UndoStack()
    undo.push(SetParameterExpression(doc, "L", "2"))
    assert doc.parameters["L"]["value"] == pytest.approx(50.8)
    undo.push(SetParameterExpression(doc, "tilt", "PI / 6 rad", unit="deg"))
    assert doc.parameters["tilt"] == {"expr": "PI / 6 rad", "value": pytest.approx(30.0), "unit": "deg", "comment": ""}
    undo.push(SetParameterExpression(doc, "n", "4", unit=""))
    assert doc.parameters["n"] == {"expr": "4", "value": 4.0, "unit": "", "comment": ""}
    undo.push(SetParameterExpression(doc, "W", "L / n"))
    assert doc.parameters["W"]["value"] == pytest.approx(12.7)
    with pytest.raises(ExpressionError, match="n has no unit, but its expression gives a length"):
        undo.push(SetParameterExpression(doc, "n", "2 in"))
    with pytest.raises(ExpressionError, match="tilt needs an angle, but the expression gives a length"):
        undo.push(SetParameterExpression(doc, "tilt", "2 in"))
    with pytest.raises(ExpressionError, match="L needs a length, but the expression gives an angle"):
        undo.push(SetParameterExpression(doc, "L", "tilt"))


def test_cycles_and_unknown_names_are_refused_before_anything_changes(registry):
    doc = box_document(registry)
    undo = UndoStack()
    undo.push(SetParameterExpression(doc, "height", "L / 2"))
    with pytest.raises(ExpressionError, match="L depends on itself through height"):
        undo.push(SetParameterExpression(doc, "L", "height * 2"))
    assert doc.parameters["L"]["expr"] == "40 mm"
    with pytest.raises(ExpressionError, match="height depends on itself"):
        undo.push(SetParameterExpression(doc, "height", "height + 1"))
    with pytest.raises(ExpressionError, match="foo is not a parameter or dimension name"):
        undo.push(SetParameterExpression(doc, "L", "foo + 1"))
    with pytest.raises(ExpressionError, match="ends too early"):
        undo.push(SetParameterExpression(doc, "L", "2 +"))
    with pytest.raises(ExpressionError, match="'my width' is not a valid name"):
        undo.push(SetParameterExpression(doc, "my width", "3"))
    with pytest.raises(ExpressionError, match="sin is a function"):
        undo.push(SetParameterExpression(doc, "sin", "3"))
    assert box_size(doc) == (40, 20, 10)
    assert len(undo._undo) == 1  # the refused commands were never pushed


def test_rename_updates_every_reference_and_delete_is_refused_while_referenced(registry):
    doc = box_document(registry)
    undo = UndoStack()
    undo.push(SetParameterExpression(doc, "width", "50"))
    undo.push(SetParameterExpression(doc, "L", "width / 2 + max(width; 10)"))
    undo.push(RenameParameter(doc, "width", "w"))
    assert "width" not in doc.parameters
    assert doc.parameters["w"]["expr"] == "50"
    assert doc.parameters["L"]["expr"] == "w / 2 + max(w; 10)"
    assert box_size(doc) == (75, 20, 10)
    with pytest.raises(ExpressionError, match="A parameter named L already exists"):
        undo.push(RenameParameter(doc, "w", "L"))
    with pytest.raises(ExpressionError, match="w cannot be deleted: it is used by L"):
        undo.push(DeleteParameter(doc, "w"))
    undo.undo()
    assert doc.parameters["L"]["expr"] == "width / 2 + max(width; 10)"
    assert "w" not in doc.parameters
    undo.push(SetParameterExpression(doc, "L", "40"))
    undo.push(DeleteParameter(doc, "width"))
    assert "width" not in doc.parameters
    undo.undo()
    assert doc.parameters["width"]["expr"] == "50"
    with pytest.raises(ExpressionError, match="There is no parameter named nothing"):
        undo.push(DeleteParameter(doc, "nothing"))


# -- model parameters (sketch dimensions) --------------------------------------------------


def sketch_document(registry, expr: str = "40") -> tuple[Document, UndoStack]:
    doc = Document()
    doc.parameters["width"] = 50.8
    sketch = Sketch({"kind": "origin", "name": "XY"})
    sketch.add_line((0, 0), (40, 0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_constraint("horizontal", ["L1"])
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0, expr=expr, dimension_id=doc.allocate_dimension_id())
    feature = registry.feature_type("Sketch")("Sketch1", sketch.to_params())
    undo = UndoStack()
    undo.push(AddFeature(doc, feature))
    return doc, undo


def line_length(doc: Document) -> float:
    """The solved length from the regenerated result (the stored params keep the start point until the editor commits)."""
    return round(doc.sketches["Sketch1"].sketch.entities["L1"].length, 6)


def test_a_dimension_with_an_expression_is_a_model_parameter_that_follows_the_user_parameter(sketch_registry):
    doc, undo = sketch_document(sketch_registry, "width / 2")
    assert [m.name for m in doc.model_parameters()] == ["d1"]
    model = doc.model_parameters()[0]
    assert (model.expr, model.unit, model.driven, model.feature) == ("width / 2", "mm", False, "Sketch1")
    assert model.value == pytest.approx(25.4)
    assert line_length(doc) == pytest.approx(25.4)
    undo.push(SetParameterExpression(doc, "width", "3 in"))
    assert doc.model_parameters()[0].value == pytest.approx(38.1)
    assert line_length(doc) == pytest.approx(38.1)
    undo.undo()
    assert line_length(doc) == pytest.approx(25.4)


def test_user_parameters_can_reference_dimensions_and_rename_reaches_the_sketch(sketch_registry):
    doc, undo = sketch_document(sketch_registry, "width / 2")
    undo.push(SetParameterExpression(doc, "twice", "d1 * 2"))
    assert doc.parameters["twice"]["value"] == pytest.approx(50.8)
    undo.push(RenameParameter(doc, "width", "w"))
    assert doc.model_parameters()[0].expr == "w / 2"
    assert line_length(doc) == pytest.approx(25.4)
    with pytest.raises(ExpressionError, match="w cannot be deleted: it is used by d1"):
        undo.push(DeleteParameter(doc, "w"))
    with pytest.raises(ExpressionError, match="A parameter named d1 already exists"):
        undo.push(SetParameterExpression(doc, "d1", "3"))
    with pytest.raises(ExpressionError, match="w depends on itself through twice, d1"):
        undo.push(SetParameterExpression(doc, "w", "twice"))


def test_a_dimension_expression_error_keeps_the_last_value_and_is_reported(sketch_registry):
    doc, undo = sketch_document(sketch_registry, "width / 2")
    doc.parameters.pop("width")  # a hand-edited file could do this
    doc.regenerate()
    assert doc.parameter_errors == {"d1": "width is not a parameter or dimension name"}
    assert line_length(doc) == pytest.approx(25.4)


def test_d_numbers_are_unique_across_the_document_and_survive_a_round_trip(sketch_registry, tmp_path):
    from jjcad.core import fileformat

    doc, undo = sketch_document(sketch_registry)
    assert doc.dimension_counter == 1
    assert doc.allocate_dimension_id() == "d2"
    second = Sketch({"kind": "origin", "name": "XZ"})
    second.add_line((0, 0), (10, 0))
    second.add_dimension("distance", ["L1.start", "L1.end"], 10.0, dimension_id=doc.allocate_dimension_id())
    undo.push(AddFeature(doc, sketch_registry.feature_type("Sketch")("Sketch2", second.to_params())))
    assert [m.name for m in doc.model_parameters()] == ["d1", "d3"]
    path = fileformat.save(doc, tmp_path / "two.jjcad")
    loaded = fileformat.load(path)
    assert loaded.dimension_counter == 3
    assert loaded.allocate_dimension_id() == "d4"
    assert loaded.serialize()["parameters"] == doc.serialize()["parameters"]
    assert [m.name for m in loaded.model_parameters()] == ["d1", "d3"]


def test_a_loaded_sketch_with_its_own_numbers_bumps_the_counter(sketch_registry):
    doc = Document()
    sketch = Sketch()
    sketch.add_line((0, 0), (10, 0))
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 10.0)
    sketch.add_dimension("distance", ["L1.start", "L1.end"], 10.0, driven=True)
    doc.add_feature(sketch_registry.feature_type("Sketch")("Sketch1", sketch.to_params()))
    doc.regenerate()
    assert doc.allocate_dimension_id() == "d3"


def test_a_number_the_app_writes_as_an_expression_is_the_shortest_that_reads_the_same():
    """F1: decision 176's held value goes through the same writer as a new dimension's: 40, never 40.0; and what the
    writer gives reads back as exactly the number it was given, a long fraction and the exponent forms included."""
    from jjcad.core.expressions import ANGLE, LENGTH, evaluate, number_text, parse
    from jjcad.core.parameters import value_expression
    from jjcad.core.units import Unit

    assert value_expression(40.0, LENGTH, Unit.MM) == "40" and value_expression(40.0, LENGTH, Unit.INCH) == "40 mm"
    assert value_expression(25.4, LENGTH, Unit.INCH) == "25.4 mm" and value_expression(45.0, ANGLE, Unit.INCH) == "45"
    for value in (40.0, 1 / 3, 1e-05, 1.5e-07, 1e16, 123456789.125):
        assert evaluate(parse(number_text(value)), None, Unit.MM).value == value, value
