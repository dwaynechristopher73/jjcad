"""Golden images of the part (Phase 2 chunk 6 item T2, goldens 1 to 3; Phase 1's views): the sample part at home,
with a face selected and after a crossing box selection. QTest input on the real window, never the real pointer;
each view's setup checked through the state dump (API 1.11) before its picture is compared."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.api import state_dump
from tests.ui.conftest import logical_point
from tests.ui.sketch.conftest import drag, move_to, settle

TOP = (20.0, 10.0, 10.0)  # the centre of the sample box's top face (L 40, W 20, H 10)
LEFT = Qt.MouseButton.LeftButton


def park(canvas) -> None:
    """The pointer, as the canvas knows it, in the top-left corner, away from the part: no hover highlight."""
    move_to(canvas, QPoint(12, 12))


@pytest.mark.golden("part_home")
def test_part_home(golden, golden_canvas, session, qtbot):
    park(golden_canvas)
    state = state_dump(session)
    assert state["mode"] == "model" and [f["name"] for f in state["document"]["features"]] == ["Box1", "Fillet1"] and state["selection"] == []
    golden("part_home")


@pytest.mark.golden("part_face_selected")
def test_part_face_selected(golden, golden_canvas, session, qtbot):
    top = logical_point(golden_canvas, *golden_canvas.scene.project(*TOP))
    move_to(golden_canvas, top)
    qtbot.mouseClick(golden_canvas, LEFT, Qt.KeyboardModifier.NoModifier, top)
    park(golden_canvas)
    assert state_dump(session)["selection"] == ["F:Box1:top"]
    golden("part_face_selected")


@pytest.mark.golden("part_box_selected")
def test_part_box_selected(golden, golden_canvas, session, qtbot):
    top = logical_point(golden_canvas, *golden_canvas.scene.project(*TOP))
    drag(qtbot, golden_canvas, top + QPoint(90, 70), top + QPoint(-10, -25), steps=6)  # right to left: a crossing box
    park(golden_canvas)
    settle(qtbot, golden_canvas, 3)
    selection = state_dump(session)["selection"]
    assert len(selection) >= 2 and "F:Box1:top" in selection, selection
    golden("part_box_selected")
