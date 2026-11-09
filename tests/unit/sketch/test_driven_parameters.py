"""Item F13's review, round 1 (decision 138): a driven dimension's row shows the design as it now stands, but a
regeneration still replays the saved params alone (architecture rules 3 and 8). ``d3 = d2`` names the driven ``d2``
on a side that ``d1 = width / 2`` sets: width edited and the edit undone gives the second line back its length, and the
design reads the same after a save and a reopen. ``as_measured`` (the table's and the state query's reading) shows the
driven ``d2`` as measured after the edit."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from jjcad.core import state
from jjcad.core.commands import SetParameterExpression
from jjcad.core.document import Document
from jjcad.core.parameters import as_measured
from tests.unit.sketch.test_dimensions import make_editor


def second_line(sketch) -> None:
    sketch.add_line((0, 20), (30, 20))  # L2
    sketch.add_constraint("fix", ["L2.start"])
    sketch.add_constraint("horizontal", ["L2"])


def solved_length(document: Document, line: str) -> float:
    return document.sketches["Sketch1"].sketch.entities[line].length


def test_an_undone_edit_gives_back_the_design_an_expression_naming_a_driven_dimension_made(sketch_registry):
    editor, session = make_editor(second_line)
    document = session.document
    session.push(SetParameterExpression(document, "width", "2 in", unit="mm"))
    editor.add_dimension("distance", ["L1.start", "L1.end"])  # d1
    assert editor.set_dimension_expression("d1", "width / 2")
    editor.add_dimension("distance", ["L1.start", "L1.end"], driven=True)  # d2, the same side, driven
    editor.add_dimension("distance", ["L2.start", "L2.end"])  # d3
    assert editor.set_dimension_expression("d3", "d2")
    assert editor.sketch.dimensions["d2"].driven
    assert solved_length(document, "L1") == pytest.approx(25.4) and solved_length(document, "L2") == pytest.approx(25.4)
    edit = SetParameterExpression(document, "width", "3 in")
    session.push(edit)
    assert solved_length(document, "L1") == pytest.approx(38.1)
    shown = {m.name: m for m in as_measured(document.model_parameters(), document.sketches)}
    assert shown["d2"].driven and shown["d2"].value == pytest.approx(38.1), shown["d2"]  # the table's driven row (F13)
    queried = {m["name"]: m for m in state._document(SimpleNamespace(document=document, dirty=False))["model_parameters"]}
    assert queried["d2"]["value"] == pytest.approx(38.1), queried["d2"]  # the state query reads it the same way
    after_edit = solved_length(document, "L2")
    edit.undo()
    assert solved_length(document, "L1") == pytest.approx(25.4)
    assert solved_length(document, "L2") == pytest.approx(25.4), "the undone width edit left the second line at another length"
    session.push(SetParameterExpression(document, "width", "3 in"))
    assert solved_length(document, "L2") == pytest.approx(after_edit)
    reopened = Document.deserialize(document.serialize(), document.settings())
    reopened.regenerate()
    assert solved_length(reopened, "L2") == pytest.approx(solved_length(document, "L2")), "the reopened design differs"
