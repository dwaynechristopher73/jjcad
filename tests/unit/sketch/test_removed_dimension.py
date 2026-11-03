"""Decision 176 (chunk 6 item X16, the explore pass's finding 6; Confirm row U78): a dimension that other expressions
name, removed by Delete or by a tool, leaves each dependent expression its value, the geometry unchanged, and the
message names it; one undo brings the dimension and every expression back. A file that names a missing dimension
opens the same way."""

from __future__ import annotations

import pytest

from jjcad.core import fileformat
from jjcad.core.document import Document
from jjcad.core.session import Session
from jjcad.core.sketch.editor import SketchEditor
from jjcad.core.sketch.model import Sketch
from jjcad.core.units import Unit
from jjcad.plugins.sketch.feature import SketchFeature


def two_sketches() -> Document:
    """Finding 6 in an inch design: d1 on L1 is 2 in; d2 (on L2, in the same sketch), d3 (in Sketch2) and the user
    parameter w name it; L3 is the line L1's end is extended to."""
    document = Document()
    document.display_unit = Unit.INCH
    first = Sketch()
    first.add_line((40, -30), (90.8, -30))
    first.add_line((40, -10), (90.8, -10))
    first.add_line((120, -50), (120, 0))
    first.add_dimension("distance", ["L1.start", "L1.end"], 50.8, expr="2", dimension_id="d1")
    first.add_dimension("distance", ["L2.start", "L2.end"], 50.8, expr="d1", dimension_id="d2")
    second = Sketch()
    second.add_line((0, 50), (25.4, 50))
    second.add_dimension("distance", ["L1.start", "L1.end"], 25.4, expr="d1 / 2", dimension_id="d3")
    document.add_feature(SketchFeature("Sketch1", first.to_params()))
    document.add_feature(SketchFeature("Sketch2", second.to_params()))
    document.parameters["w"] = {"expr": "d1 * 2", "value": 101.6, "unit": "mm", "comment": ""}
    document.regenerate()
    return document


def expressions(document: Document) -> dict[str, str]:
    out = {m.name: m.expr for m in document.model_parameters()}
    out.update({name: record["expr"] for name, record in document.parameters.items()})
    return out


def test_extend_removing_a_dimension_others_name_gives_each_dependent_its_value_and_one_undo_brings_all_back(sketch_registry):
    session = Session(sketch_registry)
    document = two_sketches()
    session.set_document(document)
    editor = SketchEditor(session, document.features[0])
    session.set_mode("sketch", editor)
    before = expressions(document)
    assert before == {"d1": "2", "d2": "d1", "d3": "d1 / 2", "w": "d1 * 2"}
    assert editor.extend("L1", "end")
    assert "removed d1 (2 in)" in editor.message, editor.message
    for words in ("d2 used d1 and now holds its value, 2 in", "d3 used d1 and now holds its value, 1 in", "w used d1 and now holds its value, 4 in"):
        assert words in editor.message, editor.message
    assert expressions(document) == {"d2": "50.8 mm", "d3": "25.4 mm", "w": "101.6 mm"}
    assert document.parameter_errors == {}
    assert editor.sketch.entities["L2"].length == pytest.approx(50.8) and document.sketches["Sketch2"].sketch.entities["L1"].length == pytest.approx(25.4)
    assert editor.sketch.entities["L1"].end == pytest.approx((120.0, -30.0))
    assert session.undo.undo_label() == "Extend (Sketch1)"
    session.do_undo()
    assert expressions(document) == before and "d1" in editor.sketch.dimensions
    session.do_redo()
    assert expressions(document) == {"d2": "50.8 mm", "d3": "25.4 mm", "w": "101.6 mm"}


def test_a_file_naming_a_missing_dimension_opens_with_the_dependent_given_its_value(sketch_registry, tmp_path):
    sketch = Sketch()
    sketch.add_line((0, 0), (50.8, 0))
    sketch.add_line((0, 20), (50.8, 20))
    sketch.add_dimension("distance", ["L2.start", "L2.end"], 50.8, expr="d1", dimension_id="d2")  # d1 is not in the file
    document = Document()
    document.add_feature(SketchFeature("Sketch1", sketch.to_params()))
    path = fileformat.save(document, tmp_path / "missing.jjcad")
    opened = fileformat.load(path)
    assert opened.open_message == "d1 is not in this design: d2 used d1 and now holds its value, 50.8 mm"
    assert expressions(opened) == {"d2": "50.8"} and opened.parameter_errors == {}
    assert opened.sketches["Sketch1"].sketch.entities["L2"].length == pytest.approx(50.8)
    assert fileformat.load(tmp_path / "missing.jjcad").open_message  # the file itself is not changed by opening it
