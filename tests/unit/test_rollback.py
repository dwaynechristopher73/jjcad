"""Chunk 6b item F3 (decision 203; S22, S23): a parameter edit whose regeneration fails is refused in words with everything
as it was, and the undo stack drops a step only once its undo has succeeded. A feature reads a parameter by name, which no
check before the regeneration sees, so the failure came after the change: the record gone or rewritten, the body gone, no
undo step, and a ``RegenError`` the table does not catch. A failed undo lost its step for good, and a second try found the
document half undone."""

from __future__ import annotations

import pytest

from jjcad.api.sketch import Sketch
from jjcad.core.commands import (
    AddFeature,
    DeleteParameter,
    RemoveFeature,
    RenameParameter,
    SetFeatureParams,
    SetModelParameterExpression,
    SetParameter,
    SetParameterExpression,
    SetSuppressed,
    UndoStack,
)
from jjcad.core.document import Document, Feature, RegenError
from jjcad.core.errors import coded
from jjcad.core.expressions import ExpressionError
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import registry as global_registry
from jjcad.core.sample import SAMPLE_EDGE, sample_document
from jjcad.core.sketch.editor import EditSketch
from jjcad.kernel import topo
from jjcad.plugins.solid.features import FilletFeature


class Reads(Feature):
    """A later feature that reads a dimension by name and has a limit, as a fillet has on the body a dimension sizes."""

    type_name = "Reads"

    def execute(self, ctx) -> None:
        name = self.params["name"]
        value = next((m.value for m in ctx.document.model_parameters() if m.name == name), None)
        if value is None:
            raise coded(KeyError(f"Unknown parameter {name!r}"), "feature.parameter.unknown", params=[name])  # as RegenContext.resolve
        if value > self.params["limit"]:
            raise coded(ValueError(f"{name} is past {self.params['limit']}"), "feature.refused", params=[name])  # its own words, by its code (E6a)


@pytest.fixture
def plugins():
    global_registry.clear()
    manager = PluginManager(global_registry)
    manager.load("jjcad.plugins.solid", "builtin")
    manager.load("jjcad.plugins.sketch", "builtin")
    yield global_registry
    manager.unload_all()
    global_registry.clear()


def rows(doc) -> list[tuple[str, dict]]:
    """The user parameters' records, top to bottom: a row put back at the bottom is a change."""
    return [(name, dict(record)) for name, record in doc.parameters.items()]


def dimensions(doc) -> dict[str, tuple[str, float, str]]:
    return {m.name: (m.expr, m.value, m.comment) for m in doc.model_parameters()}


def state(doc) -> tuple:
    """Everything a step and its undo touch."""
    return rows(doc), dimensions(doc), [(f.name, f.suppressed, dict(f.params)) for f in doc.features], sorted(doc.bodies)


def volume(doc) -> float:
    return topo.volume(doc.bodies["Body1"].shape)


def dimensioned(registry) -> tuple[Document, UndoStack]:
    """Sketch1's lines with d1 = 40 and d2 = d1 / 2, a user parameter quarter = d1 / 4, then a feature reading d1, 50 at most."""
    doc = Document()
    undo = UndoStack()
    sketch = Sketch({"kind": "origin", "name": "XY"})
    for i, expr in enumerate(("40", "d1 / 2")):
        line = sketch.add_line((0, 20 * i), (30, 20 * i))
        sketch.add_constraint("fix", [f"{line.id}.start"])
        sketch.add_constraint("horizontal", [line.id])
        sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 30.0, expr=expr, dimension_id=doc.allocate_dimension_id())
    undo.push(AddFeature(doc, registry.feature_type("Sketch")("Sketch1", sketch.to_params())))
    undo.push(SetParameterExpression(doc, "quarter", "d1 / 4"))
    undo.push(AddFeature(doc, Reads("Check1", {"name": "d1", "limit": 50.0})))
    return doc, undo


def test_a_parameter_a_feature_reads_cannot_be_deleted_and_nothing_changes(box_doc):
    doc, undo = box_doc
    before, labels, solid = rows(doc), undo.labels(), volume(doc)
    with pytest.raises(ExpressionError) as refused:
        undo.push(DeleteParameter(doc, "L"))
    assert str(refused.value) == "L cannot be deleted: it is used by Box1"
    assert rows(doc) == before and undo.labels() == labels and volume(doc) == pytest.approx(solid)


def test_a_parameter_a_feature_reads_cannot_be_renamed_and_nothing_changes(box_doc):
    doc, undo = box_doc
    undo.push(SetParameterExpression(doc, "twice", "L * 2"))
    before, labels, solid = rows(doc), undo.labels(), volume(doc)
    with pytest.raises(ExpressionError) as refused:
        undo.push(RenameParameter(doc, "L", "M"))
    assert str(refused.value) == "L cannot be renamed to M: Box1 reads it by that name"
    assert rows(doc) == before and undo.labels() == labels and volume(doc) == pytest.approx(solid)


def test_a_dimension_a_feature_reads_cannot_be_renamed_and_every_expression_goes_back(plugins):
    doc, undo = dimensioned(plugins)
    before, table, labels = dimensions(doc), rows(doc), undo.labels()
    with pytest.raises(ExpressionError, match="d1 cannot be renamed to width: Check1 reads it by that name"):
        undo.push(RenameParameter(doc, "d1", "width"))
    assert dimensions(doc) == before and rows(doc) == table and undo.labels() == labels


def test_a_number_a_feature_cannot_take_is_refused_and_nothing_changes(box_doc):
    doc, undo = box_doc
    before, labels, solid = rows(doc), undo.labels(), volume(doc)
    with pytest.raises(ExpressionError) as refused:
        undo.push(SetParameter(doc, "L", 0))
    assert str(refused.value) == "L cannot be 0: Box1 (Box): Box length must be positive, got 0.0"
    assert rows(doc) == before and undo.labels() == labels and volume(doc) == pytest.approx(solid)
    with pytest.raises(ExpressionError, match="L cannot be -1234567: "):  # the number as given, not six figures of it
        undo.push(SetParameter(doc, "L", -1234567))


def test_a_number_that_leaves_a_sketch_unsolved_is_refused_as_an_expression_is(plugins):
    """``SetParameterExpression``'s rule, a change that leaves a sketch unsolvable is refused, for a number too."""
    doc, undo = Document(), UndoStack()
    doc.parameters["L"] = 40
    sketch = Sketch({"kind": "origin", "name": "XY"})
    line = sketch.add_line((0, 0), (30, 0))
    sketch.add_constraint("fix", [f"{line.id}.start"])
    sketch.add_constraint("horizontal", [line.id])
    sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 30.0, expr="L", dimension_id=doc.allocate_dimension_id())
    undo.push(AddFeature(doc, plugins.feature_type("Sketch")("Sketch1", sketch.to_params())))
    before, labels = rows(doc), undo.labels()
    with pytest.raises(ExpressionError, match="L cannot be 0: Sketch1 cannot be solved with it"):
        undo.push(SetParameter(doc, "L", 0))
    assert rows(doc) == before and undo.labels() == labels


def test_a_dimension_a_later_feature_cannot_take_is_refused_and_nothing_changes(plugins):
    doc, undo = dimensioned(plugins)
    before, table, labels = dimensions(doc), rows(doc), undo.labels()
    with pytest.raises(ExpressionError) as refused:
        undo.push(SetModelParameterExpression(doc, "d1", expr="60"))
    assert str(refused.value) == "d1 cannot be 60: Check1 (Reads): d1 is past 50.0"
    assert dimensions(doc) == before and rows(doc) == table and undo.labels() == labels


@pytest.mark.parametrize(
    ("edit", "words"),
    [
        (lambda doc: DeleteParameter(doc, "W"), "W cannot be deleted: "),
        (lambda doc: RenameParameter(doc, "W", "K"), "W cannot be renamed to K: "),
        (lambda doc: SetParameter(doc, "W", 30), "W cannot be 30: "),
        (lambda doc: SetModelParameterExpression(doc, "d1", expr="45"), "d1 cannot be 45: "),
        (lambda doc: SetModelParameterExpression(doc, "d1", comment="the width"), "d1's comment cannot be changed: "),
    ],
)
def test_an_edit_in_a_design_that_already_fails_is_refused_in_words_with_everything_as_it_was(plugins, edit, words):
    """S22's case: the regeneration that puts things back fails too, and that second failure must not reach the crash box.
    The refusal names what fails; a ``KeyError``'s own quotes stay out of the words."""
    doc, undo = dimensioned(plugins)
    doc.parameters.update({"L": 40.0, "W": 20.0, "H": 10.0})
    undo.push(AddFeature(doc, plugins.feature_type("Box")("Box1", {"length": "L", "width": "W", "height": "H"})))
    del doc.parameters["L"]
    before, table, labels = dimensions(doc), rows(doc), undo.labels()
    with pytest.raises(ExpressionError) as refused:
        undo.push(edit(doc))
    assert str(refused.value) == f"{words}Box1 (Box): Unknown parameter 'L'"
    assert dimensions(doc) == before and rows(doc) == table and undo.labels() == labels


def test_a_step_whose_undo_fails_stays_and_what_it_did_stands(box_doc):
    """The step that mended a design: undoing it fails, the design failing without it. Tried twice, as a second Ctrl+Z is:
    the first took the step away for good, leaving the design broken with nothing to redo."""
    doc, undo = box_doc
    del doc.parameters["L"]
    undo.push(SetParameterExpression(doc, "L", "40"))
    before, labels, solid = rows(doc), undo.labels(), volume(doc)
    for _attempt in range(2):
        with pytest.raises(RegenError, match="Unknown parameter 'L'"):
            undo.undo()
        assert rows(doc) == before and undo.labels() == labels and volume(doc) == pytest.approx(solid)


def test_a_removed_feature_comes_back_once_though_its_first_undo_failed(registry):
    """A step kept after a failed undo is tried again: the feature must not go in twice."""
    doc, undo = sample_document(registry), UndoStack()
    box, fillet = doc.features
    undo.push(RemoveFeature(doc, fillet))
    radius = doc.parameters["R"]
    del doc.parameters["R"]
    with pytest.raises(RegenError, match="Unknown parameter 'R'"):
        undo.undo()
    assert doc.features == [box] and undo.labels() == (["Remove Fillet1"], [])
    doc.parameters["R"] = radius
    undo.undo()
    assert doc.features == [box, fillet] and undo.labels() == ([], ["Remove Fillet1"])


def test_a_step_withdrawn_stays_when_its_undo_fails(box_doc):
    doc, undo = box_doc
    del doc.parameters["L"]
    command = SetParameterExpression(doc, "L", "40")
    undo.push(command)
    with pytest.raises(RegenError, match="Unknown parameter 'L'"):
        undo.withdraw(command)
    assert undo.last is command and "L" in doc.parameters and doc.bodies


def test_a_step_whose_redo_fails_stays_to_redo(box_doc):
    doc, undo = box_doc
    undo.push(SetParameter(doc, "L", 80))
    undo.undo()
    height = doc.parameters["H"]
    del doc.parameters["H"]
    with pytest.raises(ExpressionError, match="Unknown parameter 'H'"):
        undo.redo()
    assert undo.labels() == (["Add Box1"], ["Set L"]) and doc.parameters["L"]["value"] == pytest.approx(40.0)
    doc.parameters["H"] = height
    undo.redo()
    assert undo.labels() == (["Add Box1", "Set L"], []) and volume(doc) == pytest.approx(16000)


def mend_number(doc):
    del doc.parameters["L"]
    return SetParameter(doc, "L", 40)


def mend_expression(doc):
    del doc.parameters["L"]
    return SetParameterExpression(doc, "L", "40")


def mend_rename(doc):
    doc.parameters["M"] = doc.parameters.pop("L")
    return RenameParameter(doc, "M", "L")


def mend_params(doc):
    box = doc.features[0]
    box.params = {**box.params, "length": "Q"}
    return SetFeatureParams(doc, box, {"length": "L"})


def mend_suppress(doc):
    doc.parameters["R"] = 500.0
    return SetSuppressed(doc, doc.features[1], True)


def mend_remove(doc):
    doc.parameters["R"] = 500.0
    return RemoveFeature(doc, doc.features[1])


@pytest.mark.parametrize("mend", [mend_number, mend_expression, mend_rename, mend_params, mend_suppress, mend_remove])
def test_each_command_stands_again_when_its_undo_fails(registry, mend):
    """The sample broken by hand and each command the step that mends it: its undo cannot regenerate, so the step stays and
    what it did stands, on every try. A command that puts things back twice, or only half, shows here."""
    doc, undo = sample_document(registry), UndoStack()
    undo.push(mend(doc))
    before, labels = state(doc), undo.labels()
    for _attempt in range(2):
        with pytest.raises(RegenError):
            undo.undo()
        assert state(doc) == before and undo.labels() == labels


def mend_dimension(doc):
    doc.features[0].set_model_parameter("d1", expr="60")
    return SetModelParameterExpression(doc, "d1", expr="40")


def mend_sketch(doc):
    sketch = doc.features[0]
    good = sketch.params
    sketch.set_model_parameter("d1", expr="60")
    return EditSketch(doc, sketch, sketch.params, good)


@pytest.mark.parametrize("mend", [mend_dimension, mend_sketch])
def test_a_sketch_step_stands_again_when_its_undo_fails(plugins, mend):
    doc, undo = dimensioned(plugins)
    undo.push(mend(doc))
    before, labels = state(doc), undo.labels()
    for _attempt in range(2):
        with pytest.raises(RegenError, match="d1 is past 50"):
            undo.undo()
        assert state(doc) == before and undo.labels() == labels


def test_a_step_undone_in_a_design_that_fails_either_way_comes_off_and_undo_goes_on(box_doc):
    """F3's review, major 1: with the design failing with the step and without it, the way back fails too and leaves the step
    undone. Kept, the next Ctrl+Z found its feature gone and raised a raw ValueError for ever, every step under it out of reach."""
    doc, undo = box_doc
    box = doc.features[0]
    fillet = FilletFeature("Fillet1", {"body": "Body1", "edges": [SAMPLE_EDGE], "radius": 2})
    undo.push(AddFeature(doc, fillet))
    del doc.parameters["L"]
    with pytest.raises(RegenError, match="Unknown parameter 'L'"):
        undo.undo()
    assert doc.features == [box] and undo.labels() == (["Add Box1"], ["Add Fillet1"])
    undo.undo()
    assert doc.features == [] and undo.labels() == ([], ["Add Fillet1", "Add Box1"])


@pytest.mark.parametrize(
    "command",
    [
        lambda doc: RemoveFeature(doc, doc.features[0]),
        lambda doc: SetFeatureParams(doc, doc.features[1], {"radius": 500}),
        lambda doc: SetSuppressed(doc, doc.features[0], True),
    ],
)
def test_a_feature_edit_whose_regeneration_fails_leaves_the_document_as_it_was(registry, command):
    """F3's review, major 2: a kept step is tried again, so a ``do`` that fails must leave nothing half done."""
    doc, undo = sample_document(registry), UndoStack()
    before = state(doc)
    with pytest.raises(RegenError):
        undo.push(command(doc))
    assert state(doc) == before and undo.labels() == ([], [])


def test_a_removed_feature_whose_redo_fails_stays_to_redo_and_can_be_tried_again(registry):
    """F3's review, major 2: the feature stayed gone with the step still to redo, and a second redo raised a raw ValueError."""
    doc, undo = sample_document(registry), UndoStack()
    box, fillet = doc.features
    undo.push(RemoveFeature(doc, fillet))
    undo.undo()
    width = doc.parameters["W"]
    del doc.parameters["W"]
    for _attempt in range(2):
        with pytest.raises(RegenError, match="Unknown parameter 'W'"):
            undo.redo()
        assert doc.features == [box, fillet] and undo.labels() == ([], ["Remove Fillet1"])
    doc.parameters["W"] = width
    undo.redo()
    assert doc.features == [box] and undo.labels() == (["Remove Fillet1"], [])
