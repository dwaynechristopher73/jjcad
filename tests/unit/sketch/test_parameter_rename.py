"""Chunk 4 item 14, headless: model parameters renamed (reference 10.5,
"Click a Name cell to rename; every referencing expression updates").
``RenameParameter`` on a dimension sets its name (``Dimension.name``) and
keeps its ID; every expression that used the old name follows, in user
parameters and in dimensions of any sketch; undo puts it all back. A name
already used by a parameter or a dimension, one that belongs to another
dimension's ID, or one that cannot be used in an expression is refused in
plain English before anything changes. The open sketch editor reads the
new name, and the d-number counter stays ahead of a dimension renamed to a
d-number."""

from __future__ import annotations

import pytest

from jjcad.api import AddFeature, Document, ExpressionError, RenameParameter, SetParameterExpression, UndoStack
from jjcad.api.sketch import Sketch
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.sketch.describe import describe_dimension
from jjcad.core.sketch.editor import SketchEditor


@pytest.fixture
def sketch_plugin():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.sketch", "builtin")
    yield
    manager.unload_all()
    global_registry.clear()


def document():
    """d1 = 40 on L1; d2 = d1 / 2 on L2; the user parameter quarter = d1 / 4; Sketch2's d3 = d1 + 5."""
    doc = Document()
    undo = UndoStack()
    for name, y, dimensions in (("Sketch1", 0, (("40", None), ("d1 / 2", None))), ("Sketch2", 50, (("d1 + 5", None),))):
        sketch = Sketch({"kind": "origin", "name": "XY"})
        for i, (expr, _unused) in enumerate(dimensions):
            line = sketch.add_line((0, y + 20 * i), (30, y + 20 * i))
            sketch.add_constraint("fix", [f"{line.id}.start"])
            sketch.add_constraint("horizontal", [line.id])
            sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 30.0, expr=expr, dimension_id=doc.allocate_dimension_id())
        undo.push(AddFeature(doc, global_registry.feature_type("Sketch")(name, sketch.to_params())))
    undo.push(SetParameterExpression(doc, "quarter", "d1 / 4"))
    return doc, undo


def exprs(doc) -> dict[str, str]:
    out = {m.name: m.expr for m in doc.model_parameters()}
    out.update({name: record["expr"] for name, record in doc.parameters.items()})
    return out


def test_renaming_a_dimension_keeps_its_id_and_every_expression_follows(sketch_plugin):
    doc, undo = document()
    assert exprs(doc) == {"d1": "40", "d2": "d1 / 2", "d3": "d1 + 5", "quarter": "d1 / 4"}
    undo.push(RenameParameter(doc, "d1", "side"))
    assert exprs(doc) == {"side": "40", "d2": "side / 2", "d3": "side + 5", "quarter": "side / 4"}
    (first, second) = doc.model_parameters()[:2]
    assert (first.name, first.id, first.dimension_id) == ("side", "d1", "d1") and second.dimension_id == "d2"
    stored = doc.features[0].params["dimensions"][0]
    assert stored["id"] == "d1" and stored["name"] == "side"
    sketch = Sketch.from_params(doc.features[0].params)
    assert sketch.dimensions["d1"].parameter_name == "side" and describe_dimension(sketch.dimensions["d1"]) == "side (40 mm)"
    assert doc.parameters.value("quarter") == pytest.approx(10.0) and doc.model_parameters()[2].value == pytest.approx(45.0)
    assert undo.labels()[0][-1] == "Rename d1 to side"
    undo.undo()
    assert exprs(doc) == {"d1": "40", "d2": "d1 / 2", "d3": "d1 + 5", "quarter": "d1 / 4"}
    assert "name" not in doc.features[0].params["dimensions"][0]
    undo.redo()
    assert exprs(doc)["d2"] == "side / 2"


def test_a_name_in_use_or_not_usable_is_refused_in_plain_english(sketch_plugin):
    doc, undo = document()
    before = exprs(doc)
    for new, message in (
        ("quarter", "A parameter named quarter already exists"),
        ("d2", "A parameter named d2 already exists"),
        ("2x", "'2x' is not a valid name"),
        ("mm", "mm is a unit and cannot be a parameter name"),
    ):
        with pytest.raises(ExpressionError, match=message):
            undo.push(RenameParameter(doc, "d1", new))
        assert exprs(doc) == before
    undo.push(RenameParameter(doc, "d2", "half"))
    with pytest.raises(ExpressionError, match="d2 belongs to another dimension; choose another name"):
        undo.push(RenameParameter(doc, "d1", "d2"))  # d2's ID, though it is called half now
    with pytest.raises(ExpressionError, match=r"A parameter named d2 already exists \(it is a dimension\)"):
        undo.push(SetParameterExpression(doc, "d2", "5"))  # nor a new user parameter by that ID
    undo.push(RenameParameter(doc, "half", "d2"))  # back to its own d-number: no name stored
    assert "name" not in doc.features[0].params["dimensions"][1] and exprs(doc)["d2"] == "d1 / 2"


def test_the_counter_stays_ahead_of_a_dimension_renamed_to_a_d_number(sketch_plugin):
    doc, undo = document()
    undo.push(RenameParameter(doc, "d1", "d7"))
    assert exprs(doc)["d2"] == "d7 / 2" and doc.allocate_dimension_id() == "d8"


def test_an_open_sketch_reads_the_new_name(sketch_plugin):
    from tests.unit.sketch.test_selection import FakeSession

    doc, undo = document()
    undo.push(RenameParameter(doc, "d1", "side"))
    session = FakeSession()
    session.document = doc
    editor = SketchEditor(session, doc.features[0])
    assert editor.evaluate_text("side * 2", "mm") == pytest.approx(80.0)
    with pytest.raises(ExpressionError, match="d1 is not a parameter or dimension name"):
        editor.evaluate_text("d1 * 2", "mm")
    assert editor.set_dimension_expression("d2", "side / 4")
    assert editor.sketch.dimensions["d2"].expr == "side / 4" and editor.sketch.entities["L2"].length == pytest.approx(10.0)
    with pytest.raises(Exception, match="side cannot refer to itself"):
        editor.set_dimension_expression("d1", "side + 1")
