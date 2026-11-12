"""Chunk 6b item F19, headless: a step a command sets up to work in and does not keep (``Command.provisional``).

Insert DXF's and Insert SVG's display is held in a sketch made on the picked plane while the dialog is open. Taken
back (``withdraw``), the step was never made: the redo list its push cleared is there again. While it stands, a save
leaves its feature out of the file, and a design saved in that time is unchanged once the step is withdrawn.
``tests/ui/sketch/test_chunk6b_insert_display_leaves_nothing.py`` holds the same on the real window.
"""

from __future__ import annotations

from jjcad.core import fileformat
from jjcad.core.commands import AddFeature, SetParameter, UndoStack
from jjcad.core.document import Document
from jjcad.core.session import Session
from jjcad.core.sketch import Sketch


def sketch_step(document: Document, provisional: bool) -> AddFeature:
    from jjcad.plugins.sketch.feature import SketchFeature

    step = AddFeature(document, SketchFeature(document.next_feature_name("Sketch"), Sketch({"kind": "origin", "name": "XY"}).to_params()))
    step.provisional = provisional
    return step


def test_a_withdrawn_step_gives_back_the_redo_list_its_push_cleared():
    document = Document()
    stack = UndoStack()
    first, second = SetParameter(document, "a", 1.0), SetParameter(document, "b", 2.0)
    stack.push(first)
    stack.push(second)
    stack.undo()
    stack.undo()
    assert stack.labels() == ([], ["Set b", "Set a"])
    step = sketch_step(document, True)
    stack.push(step)
    assert stack.labels() == (["Add Sketch1"], [])  # a push clears the redo list, as ever
    assert stack.withdraw(step) and stack.labels() == ([], ["Set b", "Set a"])  # withdrawn: never made
    assert stack.redo() is first and stack.redo() is second and "b" in document.parameters
    # undone first (Ctrl+Z while the dialog was open, X17) and then withdrawn from the redo list: the same
    stack.undo()
    step = sketch_step(document, True)
    stack.push(step)
    stack.undo()
    assert stack.labels() == (["Set a"], [step.label])
    assert stack.withdraw(step) and stack.labels() == (["Set a"], ["Set b"])
    # a step pushed after it is an ordinary push: nothing comes back
    step = sketch_step(document, True)
    stack.push(step)
    stack.push(SetParameter(document, "c", 3.0))
    assert not stack.withdraw(step) and stack.labels() == (["Set a", step.label, "Set c"], [])


def test_a_save_leaves_a_provisional_steps_feature_out_and_a_withdraw_after_it_leaves_the_design_as_saved(tmp_path, sketch_registry):
    session = Session()
    path = tmp_path / "design.jjcad"
    session.push(SetParameter(session.document, "a", 1.0))
    session.save(path)
    step = sketch_step(session.document, True)
    session.push(step)
    assert session.dirty and [f.name for f in session.document.features] == ["Sketch1"]
    session.save(path)
    assert not session.dirty and [f.name for f in session.document.features] == ["Sketch1"]  # still in the design in memory
    assert fileformat.load(path).features == [] and "a" in fileformat.load(path).parameters
    assert session.withdraw(step, dirty=True) and session.document.features == []
    assert not session.dirty  # the design is as its file holds it, whatever the caller remembered
    # not saved in between: the flag goes back to what the caller says it was
    step = sketch_step(session.document, True)
    session.push(step)
    assert session.withdraw(step, dirty=False) and not session.dirty
    session.mark_dirty()
    step = sketch_step(session.document, True)
    session.push(step)
    assert session.withdraw(step, dirty=True) and session.dirty
    # kept (no longer provisional): the design's own, and saved
    step = sketch_step(session.document, True)
    session.push(step)
    step.provisional = False
    session.save(path)
    assert [f.name for f in fileformat.load(path).features] == [step.feature.name]
