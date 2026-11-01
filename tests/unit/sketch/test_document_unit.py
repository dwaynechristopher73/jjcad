"""The document unit (Phase 2 chunk 6 item X2, backlog P23): Change Active Units sets the unit every length is
shown in, undoably and saved with the document, and changes nothing in the model.

Fusion's Browser > Document Settings > Units, "Change Active Units", "Unit Type" (Autodesk's support article "How to
change units in Fusion" and the Sheet Metal tutorial, read 2026-10-31); an expression with a unit keeps its value
whatever the active unit ("3 in" is "always interpreted as 3 inches, regardless of what the active unit is", the
API's Units page). A plain number is read in the document unit (reference 10.4, U29), so before the switch the old
unit is written after each one (``pin_units``): ``25`` typed in millimetres reads ``25 mm`` afterwards.
"""

from __future__ import annotations

import math

import pytest

from jjcad.core.commands import SetDocumentUnit, UndoStack
from jjcad.core.document import Document
from jjcad.core.expressions import LENGTH, Quantity, evaluate, pin_units
from jjcad.core.fileformat import load, save
from jjcad.core.units import Unit
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.core.sketch.model import Sketch


NAMES = {"w": Quantity(40.0, LENGTH), "n": Quantity(3.0), "a": Quantity(30.0, "deg")}


@pytest.mark.parametrize(
    "text, length, expected",
    [
        ("25", True, "25 mm"),  # a plain length
        ("25", False, "25"),  # a plain number feeding a plain parameter
        ("w + 5", True, "w + 5 mm"),  # joining a length
        ("5 - w", True, "5 mm - w"),
        ("w * 2", True, "w * 2"),  # a factor: no unit read
        ("w / 2 + 1", True, "w / 2 + 1 mm"),
        ("2 * 3 + w", True, "2 * 3 mm + w"),  # the run before the unit
        ("-4 + w", True, "-4 mm + w"),
        ("-4", True, "-4 mm"),  # a signed distance's typed value: still a value with a unit, no fx: on its label
        ("-(4 + 1)", True, "(-(4 + 1)) mm"),
        ("n * 2", True, "n * 2 mm"),  # a plain parameter feeding a length: the whole result
        ("if(w > 50; 10; 5)", True, "if(w > 50 mm; 10; 5) mm"),  # the comparison too
        ("if(w > 50; w; 2 in)", True, "if(w > 50 mm; w; 2 in)"),
        ("w + 2 * (3 + 1)", True, "w + 2 * (3 + 1) mm"),
        ("2 in + 3", True, "2 in + 3 mm"),
        ("10 in", True, "10 in"),  # already a unit: unchanged, as typed
        ("w", True, "w"),
        ("sin(a) * 10", True, "sin(a) * 10 mm"),
        ("max(w; 5)", True, "max(w; 5)"),  # max compares the stored numbers: no unit read
        ("30", False, "30"),
    ],
)
def test_pin_units_writes_the_unit_after_each_plain_number_read_in_it_and_keeps_every_value(text, length, expected):
    assert pin_units(text, NAMES, Unit.MM, length=length) == expected
    for unit in Unit:  # the pinned text means the same in every unit
        got = evaluate(expected, NAMES, unit)
        before = evaluate(text, NAMES, Unit.MM)
        if length:
            assert got.length_mm(unit) == pytest.approx(before.length_mm(Unit.MM), abs=1e-12)
        else:
            assert got.value == pytest.approx(before.value, abs=1e-12)


def test_pin_units_in_inches_writes_in():
    assert pin_units("w + 1", NAMES, Unit.INCH, length=True) == "w + 1 in"


@pytest.mark.parametrize("w", [40.0, 60.0])
def test_an_if_whose_branches_differ_in_kind_keeps_its_value_whichever_branch_is_taken_later(w):
    """X2's review, finding 2: ``if`` returns the branch taken, so a plain branch beside a length branch is pinned
    whichever is taken at the switch, and the expression still evaluates when the condition flips."""
    names = {"w": Quantity(w, LENGTH)}
    for text in ("if(w > 50; w; 2)", "w + if(w > 50; 5; w)"):
        pinned = pin_units(text, names, Unit.MM, length=True)
        for flipped in (40.0, 60.0):
            again = {"w": Quantity(flipped, LENGTH)}
            assert evaluate(pinned, again, Unit.INCH).length_mm(Unit.INCH) == pytest.approx(evaluate(text, again, Unit.MM).length_mm(Unit.MM), abs=1e-12), (
                text,
                pinned,
            )


def inch_editor():
    """A sketch open in an inch document: one 40 mm line, its start fixed."""
    from jjcad.core.sketch.editor import SketchEditor
    from tests.unit.sketch.test_selection import FakeSession

    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (40.0, 0.0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_constraint("horizontal", ["L1"])
    session = FakeSession()
    session.document.display_unit = Unit.INCH
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    session.document.regenerate()
    editor = SketchEditor(session, feature)
    session.active_sketch = editor
    return editor, session


def regenerated_length(session, entity_id: str = "L1") -> float:
    session.document.regenerate()
    entity = session.document.sketches["Sketch1"].sketch.entities[entity_id]
    return math.dist(entity.start, entity.end)


def test_a_dimension_placed_in_an_inch_document_keeps_its_millimetres():
    """X2's review, the blocker: the Dimension tool writes the measured value as the expression; in an inch document a
    bare number would be read in inches at the next regeneration (40 mm read as 40 in)."""
    editor, session = inch_editor()
    dimension = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert dimension is not None and dimension.expr == "40.0 mm"
    assert regenerated_length(session) == pytest.approx(40.0, abs=1e-9)


def test_toggle_driving_in_an_inch_document_keeps_its_millimetres():
    editor, session = inch_editor()
    dimension = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert editor.toggle_driven(dimension.id) and editor.toggle_driven(dimension.id)  # driven, then driving again
    assert editor.sketch.dimensions[dimension.id].expr == "40 mm"
    assert regenerated_length(session) == pytest.approx(40.0, abs=1e-9)


def test_edit_text_on_a_text_with_no_height_dimension_keeps_its_height_in_an_inch_document():
    """X2's review, round 2's blocker: a text with no height dimension (a Mirror or pattern copy, or its dimension
    deleted) filled Edit Text's Height box with its bare millimetres, read in inches on OK."""
    from jjcad.plugins.sketch.text_tools import height_box_text

    editor, session = inch_editor()
    text = editor.sketch.add_text((0.0, 10.0), (30.0, 15.0), "AB", {"height": 5.0, "font": "Arial"})
    editor.commit("Add a text")
    box = height_box_text(editor, text.id)
    assert box == "5 mm"
    assert editor.edit_text(text.id, "AB", {}, box)
    assert editor.sketch.entities[text.id].settings["height"] == pytest.approx(5.0, abs=1e-12)


def test_a_dimension_placed_after_an_open_sketch_switches_to_inches_keeps_its_millimetres(sketch_registry):
    """X2's review, round 2's major 3: the user's own path, a sketch open while the unit changes; the editor's
    working copy is taken again on "history" and learns the new unit."""
    from jjcad.core.session import Session
    from jjcad.core.sketch.editor import SketchEditor

    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (40.0, 0.0))
    sketch.add_constraint("fix", ["L1.start"])
    sketch.add_constraint("horizontal", ["L1"])
    session = Session(sketch_registry)
    doc = Document()
    doc.add_feature(SketchFeature("Sketch1", sketch.to_params()))
    doc.regenerate()
    session.set_document(doc)
    editor = SketchEditor(session, doc.features[0])
    session.set_mode("sketch", editor)
    session.push(SetDocumentUnit(doc, Unit.INCH))
    dimension = editor.add_dimension("distance", ["L1.start", "L1.end"])
    assert dimension is not None and dimension.expr == "40.0 mm"
    doc.regenerate()
    line = doc.sketches["Sketch1"].sketch.entities["L1"]
    assert math.dist(line.start, line.end) == pytest.approx(40.0, abs=1e-9)


def test_an_offset_with_no_typed_distance_in_an_inch_document_keeps_its_millimetres():
    editor, session = inch_editor()
    assert editor.offset("L1", 5.0, 1)
    dimension = next(d for d in editor.sketch.dimensions.values())
    assert dimension.expr == "5.0 mm"
    session.document.regenerate()
    copy = next(e for eid, e in session.document.sketches["Sketch1"].sketch.entities.items() if eid != "L1")
    assert abs(copy.start[1]) == pytest.approx(5.0, abs=1e-9)


def sketch_document() -> tuple[Document, SketchFeature]:
    doc = Document()
    doc.parameters["width"] = {"expr": "40", "value": 40.0, "unit": LENGTH}
    doc.parameters["half"] = {"expr": "width / 2 + 3", "value": 23.0, "unit": LENGTH}
    sketch = Sketch()
    line = sketch.add_line((0.0, 0.0), (40.0, 0.0))
    d1 = sketch.add_dimension("distance", [f"{line.id}.start", f"{line.id}.end"], 40.0, expr="width", dimension_id="d1")
    other = sketch.add_line((0.0, 20.0), (25.0, 20.0))
    sketch.add_dimension("distance", [f"{other.id}.start", f"{other.id}.end"], 25.0, expr="25", dimension_id="d2")
    sketch.add_constraint("horizontal", [line.id])
    feature = SketchFeature("Sketch1", sketch.to_params())
    doc.add_feature(feature)
    doc.regenerate()
    assert d1.id == "d1"
    return doc, feature


def lengths(doc: Document) -> dict[str, float]:
    out = {name: record["value"] for name, record in doc.parameters.items()}
    out.update({m.name: m.value for m in doc.model_parameters()})
    sketch = doc.sketches["Sketch1"].sketch
    for entity in sketch.entities.values():
        out[entity.id] = math.dist(entity.start, entity.end)
    return out


def test_changing_the_unit_keeps_every_length_and_undo_and_redo_put_it_back():
    doc, _feature = sketch_document()
    before = lengths(doc)
    stack = UndoStack()
    stack.push(SetDocumentUnit(doc, Unit.INCH))
    assert doc.display_unit is Unit.INCH
    assert lengths(doc) == pytest.approx(before, abs=1e-9)
    assert doc.parameters["width"]["expr"] == "40 mm" and doc.parameters["half"]["expr"] == "width / 2 + 3 mm"
    exprs = {m.name: m.expr for m in doc.model_parameters()}
    assert exprs == {"d1": "width", "d2": "25 mm"}  # a name keeps its text; a plain number gets its unit
    assert stack.undo_label() == "Change Active Units to in"
    stack.undo()
    assert doc.display_unit is Unit.MM and doc.parameters["width"]["expr"] == "40"
    assert {m.name: m.expr for m in doc.model_parameters()} == {"d1": "width", "d2": "25"}
    assert lengths(doc) == pytest.approx(before, abs=1e-9)
    stack.redo()
    assert doc.display_unit is Unit.INCH and lengths(doc) == pytest.approx(before, abs=1e-9)


def test_the_unit_is_saved_with_the_document(sketch_registry, tmp_path):
    doc, _feature = sketch_document()
    UndoStack().push(SetDocumentUnit(doc, Unit.INCH))
    path = tmp_path / "inch.jjcad"
    save(doc, path)
    again = load(path)
    assert again.display_unit is Unit.INCH
    assert lengths(again) == pytest.approx(lengths(doc), abs=1e-9)
