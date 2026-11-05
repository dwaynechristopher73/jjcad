"""Plugin API 1.8 (Phase 2 chunk 3): ``ToolValueBoxes`` and ``ValueField``
(item 9); ``register_sketch_dimension``, ``Document.parameters`` v2,
``SetParameterExpression``, ``RenameParameter``, ``DeleteParameter`` and the
viewer's ``double_clicked`` signal (item 10). Headless."""

from __future__ import annotations

import pytest

from jjcad.api import API_VERSION
from jjcad.api.sketch import ToolValueBoxes, ValueField

FIELDS = (ValueField("length", "Length", "mm", "distance"), ValueField("angle", "Angle", "deg", "angle"))


def test_api_version_is_at_least_1_8():
    major, minor, _patch = (int(p) for p in API_VERSION.split("."))
    assert (major, minor) >= (1, 8)


def evaluate(text: str, field: ValueField) -> float:
    """A stand-in for the editor's evaluator: numbers, or ``2 in``; the field says the unit."""
    text = text.strip()
    if text.endswith(" in"):
        return float(text[:-3]) * 25.4
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"{text!r} is not a value") from None
    if field.unit == "mm" and value <= 0:
        raise ValueError("A distance must be greater than zero")
    return value


@pytest.fixture
def boxes():
    b = ToolValueBoxes(FIELDS, evaluate=evaluate)
    b.show((100.0, 50.0))
    b.set_live("length", 20.0)
    b.set_live("angle", 0.0)
    return b


def test_fields_live_values_and_the_text_the_boxes_show(boxes):
    assert boxes.keys == ["length", "angle"] and boxes.active == "length" and boxes.shown and boxes.position == (100.0, 50.0)
    assert boxes.text("length") == "20" and boxes.text("angle") == "0"
    boxes.set_live("length", 12.3456)
    assert boxes.text("length") == "12.346"  # the default format: three decimals, trailing zeros dropped
    assert boxes.constrained("length") is None and boxes.value("length") == pytest.approx(12.3456)
    assert boxes.dimensioned() == []  # nothing typed: no dimension
    with pytest.raises(KeyError):
        boxes.set_live("width", 1.0)
    with pytest.raises(ValueError):
        ToolValueBoxes(())


def test_typed_text_constrains_the_value_and_half_typed_text_does_not(boxes):
    boxes.set_typed("length", "3")
    assert boxes.text("length") == "3" and boxes.is_typed("length") and boxes.constrained("length") == 3.0
    boxes.set_typed("length", "2 in")
    assert boxes.constrained("length") == pytest.approx(50.8) and boxes.value("length") == pytest.approx(50.8)
    boxes.set_typed("length", "2 i")  # half-typed: no value yet, the cursor rules
    assert boxes.constrained("length") is None and boxes.value("length") == 20.0
    with pytest.raises(ValueError, match="Length: "):
        boxes.check()
    boxes.set_typed("length", "")  # cleared: nothing typed
    assert not boxes.is_typed("length") and boxes.text("length") == "20"
    assert boxes.dimensioned() == []


def test_tab_locks_only_a_typed_value_and_moves_on_shift_tab_goes_back(boxes):
    assert boxes.tab(True) == "angle" and boxes.locked == set()  # nothing typed: no lock (14.4)
    assert boxes.tab(False) == "length"  # Shift+Tab (U10)
    boxes.set_typed("length", "30")
    assert boxes.tab(True) == "angle" and boxes.is_locked("length")
    assert boxes.dimensioned() == [("length", "30")] and not boxes.all_locked
    boxes.set_typed("angle", "x")
    with pytest.raises(ValueError):
        boxes.tab(True)  # text that does not read is not locked and the focus stays
    assert boxes.active == "angle" and not boxes.is_locked("angle")
    boxes.set_typed("angle", "45")
    assert boxes.tab(True) == "length" and boxes.all_locked
    boxes.set_typed("length", "35")  # typing into a locked box unlocks it until Tab locks it again
    assert not boxes.is_locked("length") and boxes.constrained("length") == 35.0


def test_enter_commits_every_typed_value_and_reset_clears_for_the_next_entity(boxes):
    assert not boxes.any_typed
    boxes.set_typed("length", "30")
    assert boxes.commit() == ["length"] and boxes.is_locked("length") and not boxes.is_locked("angle")
    boxes.set_typed("angle", "oops")
    with pytest.raises(ValueError, match="Angle: "):
        boxes.commit()
    boxes.set_typed("angle", "90")
    assert boxes.commit() == ["length", "angle"] and boxes.all_locked
    assert boxes.dimensioned() == [("length", "30"), ("angle", "90")]
    boxes.tab(True)
    assert boxes.active == "angle"
    boxes.reset()
    assert not boxes.any_typed and not boxes.locked and boxes.active == "length" and boxes.shown
    boxes.hide()
    assert not boxes.shown


def test_the_evaluator_rules_apply_to_typed_values(boxes):
    boxes.set_typed("length", "-5")
    assert boxes.constrained("length") is None  # refused by the evaluator (a negative distance)
    with pytest.raises(ValueError, match="greater than zero"):
        boxes.typed_value("length")
    with pytest.raises(ValueError, match="Length: A distance must be greater than zero"):
        boxes.commit()


# -- item 10: the rest of API 1.8 -------------------------------------------------------------------------


def _plugin(name: str, register):
    import types

    from jjcad.api import Plugin

    module = types.ModuleType(f"plugin_{name}")

    class P(Plugin):
        def activate(self, ctx):
            register(ctx)

    P.name = name
    module.PLUGIN = P()
    return module


def test_register_sketch_dimension_keeps_the_spec_and_the_builtin_types_go_through_it():
    from jjcad.api import SketchDimensionSpec
    from jjcad.api.sketch import DimensionSpec
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import Registry
    from jjcad.core.sketch.dimension_display import BUILTIN_DIMENSION_SPECS, anchor_linear, layout_linear

    reg = Registry()
    manager = PluginManager(reg)
    spec = DimensionSpec("chord", "Chord", "mm", layout_linear, anchor_linear)
    manager.load_module(_plugin("chords", lambda ctx: ctx.register_sketch_dimension("chord", spec)))
    found = reg.sketch_dimension("chord")
    assert isinstance(found, SketchDimensionSpec) and found.spec is spec and found.owner == "chords" and reg.has_sketch_dimension("chord")
    with pytest.raises(KeyError):
        reg.sketch_dimension("nothing")
    with pytest.raises(Exception, match="chord"):
        PluginManager(reg).load_module(_plugin("rival", lambda ctx: ctx.register_sketch_dimension("chord", spec)))
    manager.unload_all()
    assert not reg.has_sketch_dimension("chord")
    # the built-in sketch plugin registers its types like an add-on (rule 2): chunk 3's six and, since chunk 4 item 9, sweep
    reg2 = Registry()
    manager2 = PluginManager(reg2)
    manager2.load("jjcad.plugins.sketch", "builtin")
    assert sorted(s.type for s in reg2.sketch_dimensions()) == sorted(s.type for s in BUILTIN_DIMENSION_SPECS) == ["angle", "diameter", "distance", "distance_x", "distance_y", "radius", "sweep", "text_height"]
    assert reg2.sketch_dimension("angle").spec.unit == "deg" and reg2.sketch_dimension("distance").spec.unit == "mm"
    manager2.unload_all()


def test_document_parameters_v2_records_and_the_commands_through_the_api():
    from jjcad.api import DeleteParameter, Document, ExpressionError, ParameterTable, RenameParameter, SetParameterExpression, UndoStack, evaluate_expression

    doc = Document()
    assert isinstance(doc.parameters, ParameterTable)
    doc.parameters["L"] = 40  # the Phase 0 numeric path: a millimetre record
    assert doc.parameters["L"] == {"expr": "40 mm", "value": 40.0, "unit": "mm", "comment": ""}
    assert doc.parameters.value("L") == 40.0 and doc.parameters.quantity("L").kind == "mm"
    undo = UndoStack()
    undo.push(SetParameterExpression(doc, "width", "2 in", comment="the overall width"))
    assert doc.parameters["width"] == {"expr": "2 in", "value": pytest.approx(50.8), "unit": "mm", "comment": "the overall width"}
    undo.push(SetParameterExpression(doc, "half", "width / 2"))
    assert doc.parameters.value("half") == pytest.approx(25.4)
    undo.push(SetParameterExpression(doc, "turn", "90", unit="deg"))
    assert doc.parameters["turn"]["unit"] == "deg" and evaluate_expression("turn / 2", doc.parameters.quantity).angle_deg() == 45
    undo.push(RenameParameter(doc, "width", "w"))
    assert doc.parameters["half"]["expr"] == "w / 2" and "width" not in doc.parameters
    with pytest.raises(ExpressionError, match="w cannot be deleted: it is used by half"):
        undo.push(DeleteParameter(doc, "w"))
    undo.push(DeleteParameter(doc, "half"))
    undo.push(DeleteParameter(doc, "w"))
    assert set(doc.parameters) == {"L", "turn"}
    undo.undo()
    undo.undo()
    assert doc.parameters["half"]["expr"] == "w / 2" and doc.parameters.value("w") == pytest.approx(50.8)
    with pytest.raises(ExpressionError, match="nothing is not a parameter or dimension name"):
        undo.push(SetParameterExpression(doc, "bad", "nothing + 1"))
    assert "bad" not in doc.parameters


def test_set_model_parameter_expression_sets_a_dimension_from_the_table_and_refuses_what_the_sketch_cannot_take():
    from jjcad.api import AddFeature, Document, ExpressionError, SetModelParameterExpression, SetParameterExpression, UndoStack
    from jjcad.api.sketch import Sketch
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry as global_registry

    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.sketch", "builtin")
    try:
        doc = Document()
        doc.parameters["width"] = 50.8
        sketch = Sketch({"kind": "origin", "name": "XY"})
        sketch.add_line((0, 0), (40, 0))
        sketch.add_constraint("fix", ["L1.start"])
        sketch.add_constraint("horizontal", ["L1"])
        sketch.add_dimension("distance", ["L1.start", "L1.end"], 40.0, expr="40", dimension_id=doc.allocate_dimension_id())
        sketch.add_line((0, 20), (30, 20))
        sketch.add_dimension("distance", ["L2.start", "L2.end"], 30.0, driven=True, dimension_id=doc.allocate_dimension_id())
        feature = global_registry.feature_type("Sketch")("Sketch1", sketch.to_params())
        undo = UndoStack()
        undo.push(AddFeature(doc, feature))

        def length() -> float:
            return round(doc.sketches["Sketch1"].sketch.entities["L1"].length, 6)

        undo.push(SetModelParameterExpression(doc, "d1", expr="width / 2"))
        assert length() == pytest.approx(25.4) and doc.model_parameters()[0].expr == "width / 2"
        undo.push(SetModelParameterExpression(doc, "d1", comment="the base"))
        assert doc.model_parameters()[0].comment == "the base" and doc.model_parameters()[0].expr == "width / 2"
        undo.undo()
        undo.undo()
        assert length() == pytest.approx(40) and doc.model_parameters()[0].expr == "40" and doc.model_parameters()[0].comment == ""
        with pytest.raises(ExpressionError, match="d2 is a driven dimension"):
            undo.push(SetModelParameterExpression(doc, "d2", expr="12"))
        with pytest.raises(ExpressionError, match="A distance must be greater than zero"):
            undo.push(SetModelParameterExpression(doc, "d1", expr="-5"))
        with pytest.raises(ExpressionError, match="depends on itself"):
            undo.push(SetModelParameterExpression(doc, "d1", expr="d1 + 1"))
        with pytest.raises(ExpressionError, match="There is no dimension named d9"):
            undo.push(SetModelParameterExpression(doc, "d9", expr="1"))
        assert length() == pytest.approx(40)
        # a value the sketch cannot take: the other end fixed as well, so no length but 40 solves
        feature.params = {**feature.params, "constraints": [*feature.params["constraints"], {"id": "K3", "type": "fix", "refs": ["L1.end"], "badge": True}]}
        doc.regenerate()
        assert doc.sketches["Sketch1"].report.status == "ok"
        with pytest.raises(ExpressionError, match="d1 cannot be 80: Sketch1 cannot be solved with it"):
            undo.push(SetModelParameterExpression(doc, "d1", expr="80"))
        assert doc.model_parameters()[0].expr == "40" and length() == pytest.approx(40) and doc.sketches["Sketch1"].report.status == "ok"
        undo.push(SetParameterExpression(doc, "width", "40"))
        undo.push(SetModelParameterExpression(doc, "d1", expr="width"))
        with pytest.raises(ExpressionError, match="width cannot be 3 in: Sketch1 cannot be solved with it"):
            undo.push(SetParameterExpression(doc, "width", "3 in"))  # a user parameter change that breaks a sketch is refused too
        assert doc.parameters["width"]["expr"] == "40" and length() == pytest.approx(40)
    finally:
        manager.unload_all()
        global_registry.clear()


def test_the_viewer_has_a_double_clicked_signal():
    from PySide6.QtCore import Signal

    from jjcad.ui.viewer.widget import ViewerWidget

    assert isinstance(ViewerWidget.__dict__.get("double_clicked"), Signal)
