import pytest

from jjcad.core.commands import AddFeature, RemoveFeature, SetFeatureParams, SetParameter, SetSuppressed, UndoStack
from jjcad.core.document import RegenError
from jjcad.kernel import topo
from jjcad.plugins.solid.features import FilletFeature


def vol(doc):
    return topo.volume(doc.bodies["Body1"].shape)


def test_set_parameter_undo_redo(box_doc):
    doc, undo = box_doc
    undo.push(SetParameter(doc, "L", 80))
    assert vol(doc) == pytest.approx(16000)
    assert undo.undo_label() == "Set L"
    undo.undo()
    assert vol(doc) == pytest.approx(8000)
    assert undo.can_redo and undo.redo_label() == "Set L"
    undo.redo()
    assert vol(doc) == pytest.approx(16000)


def test_new_parameter_is_removed_on_undo(box_doc):
    doc, undo = box_doc
    undo.push(SetParameter(doc, "R", 3))
    assert "R" in doc.parameters
    undo.undo()
    assert "R" not in doc.parameters


def test_add_and_remove_feature(box_doc):
    doc, undo = box_doc
    fillet = FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 2})
    undo.push(AddFeature(doc, fillet))
    filleted = vol(doc)
    assert filleted < 8000
    undo.undo()
    assert vol(doc) == pytest.approx(8000)
    undo.redo()
    assert vol(doc) == pytest.approx(filleted)
    undo.push(RemoveFeature(doc, fillet))
    assert doc.features == [doc.features[0]]
    undo.undo()
    assert doc.features[1] is fillet
    assert vol(doc) == pytest.approx(filleted)


def test_failed_add_leaves_document_unchanged(box_doc):
    doc, undo = box_doc
    bad = FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 500})
    with pytest.raises(RegenError):
        undo.push(AddFeature(doc, bad))
    assert bad not in doc.features
    assert undo.undo_label() == "Add Box1"  # only the fixture's box is on the stack
    assert vol(doc) == pytest.approx(8000)


def test_edit_feature_params_and_suppress(box_doc):
    doc, undo = box_doc
    fillet = FilletFeature("Fillet1", {"body": "Body1", "edges": ["E:Box1:front|Box1:top"], "radius": 2})
    undo.push(AddFeature(doc, fillet))
    r2 = vol(doc)
    undo.push(SetFeatureParams(doc, fillet, {"radius": 4}))
    assert vol(doc) < r2
    undo.undo()
    assert vol(doc) == pytest.approx(r2)
    undo.push(SetSuppressed(doc, fillet, True))
    assert vol(doc) == pytest.approx(8000)
    undo.undo()
    assert vol(doc) == pytest.approx(r2)


def test_redo_stack_clears_on_new_command(box_doc):
    doc, undo = box_doc
    undo.push(SetParameter(doc, "L", 50))
    undo.undo()
    undo.push(SetParameter(doc, "W", 30))
    assert not undo.can_redo


def test_undo_on_empty_stack_is_a_noop():
    undo = UndoStack()
    assert undo.undo() is None
    assert undo.redo() is None
    assert not undo.can_undo and not undo.can_redo
