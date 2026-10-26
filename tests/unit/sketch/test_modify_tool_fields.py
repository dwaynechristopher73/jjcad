"""The modify dialogs' typed fields while an expression is half typed (session 7, item B's first fault, 2026-10-26;
Dwayne's crash report crash-20261026-042007.txt of the same morning): the Offset distance and the Scale factor read
"d", the first letter of "d1", as text that does not read yet, as the pattern and Move/Copy fields already did, and
OK says why in plain English; nothing raises. ``SketchEditor.evaluate_text`` and ``evaluate_number`` raise the
expression's own ``ExpressionError`` (a ``ValueError``, not a ``SketchError``) for such text."""

from __future__ import annotations

import pytest

from jjcad.core.session import Session
from jjcad.core.sketch import Sketch
from jjcad.core.sketch.editor import SketchEditor
from tests.unit.sketch.conftest import rectangle


def open_sketch(sketch: Sketch):
    from jjcad.plugins.sketch.feature import SketchFeature

    session = Session()
    feature = SketchFeature("Sketch1", sketch.to_params())
    session.document.features.append(feature)
    editor = SketchEditor(session, feature)
    session.set_mode("sketch", editor)
    return session, editor


@pytest.mark.usefixtures("sketch_registry")
def test_a_half_typed_expression_in_the_offset_and_scale_fields_is_not_a_value_yet_and_ok_says_why():
    from jjcad.plugins.sketch.offset_tools import OffsetTool
    from jjcad.plugins.sketch.scale_tools import ScaleTool

    sketch = Sketch()
    rectangle(sketch, 0, 0, 40, 20)
    session, editor = open_sketch(sketch)
    offset = OffsetTool(session, editor)
    editor.set_tool(offset, "sketch.offset")
    offset._pick("L1")
    offset.set_distance_text("d")  # the first letter of d1
    assert offset.distance is None  # not a value yet: the cursor's distance stays
    assert not offset.make("d")
    assert editor.message == "d is not a parameter or dimension name" and editor.tool is offset  # the dialog stays open
    offset.set_distance_text("3")
    assert offset.make("3") and len(editor.sketch.entities) == 8

    editor.set_selection(["L1", "L2", "L3", "L4"])
    scale = ScaleTool(session, editor)
    editor.set_tool(scale, "sketch.scale")
    assert scale.set_factor_text("d") == "d is not a parameter or dimension name"
    assert scale.factor == 1.0
