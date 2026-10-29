"""Golden images of the modify tools (Phase 2 chunk 6 item T2, goldens 12 to 18; chunk 5): Trim's hover highlight,
a fillet, Offset's preview, a mirrored chain, the two patterns and the Move/Copy manipulator, each built by QTest
input on the real window as the chunk 5 tests build them (never the real pointer); each setup checked through the
state dump (API 1.11) before its picture is compared."""

from __future__ import annotations

import math

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from jjcad.api import state_dump
from tests.ui.sketch.conftest import LEFT, at, click, key, move_to, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk3_value_box import focused_key, type_text
from tests.ui.sketch.test_sketch_chunk5_mirror import LINES, middle
from tests.ui.sketch.test_sketch_chunk5_move import RECT, side_mids
from tests.ui.sketch.test_sketch_chunk5_offset import choose_direction
from tests.ui.sketch.test_sketch_chunk5_pattern import RADIUS, SEED, retype, rim
from tests.ui.sketch.test_sketch_chunk5_trim import add_lines, modify_button
from tests.unit.sketch.conftest import rectangle

AWAY = (-58.0, 44.0)  # the pointer's rest, clear of every view's geometry


def dialog_of(window):
    return window.region("command_dialogs").active_widget


def rest(canvas, session, qtbot, where=AWAY) -> dict:
    move_to(canvas, at(canvas, session, *where))
    settle(qtbot, canvas, 3)
    return state_dump(session)["sketch"]


@pytest.mark.golden("trim_highlight")
def test_trim_highlight(golden, golden_canvas, golden_window, session, qtbot):
    ed = start_sketch_on_xy(qtbot, golden_canvas, session)
    add_lines(ed, [((-40, 2.5), (40, 2.5)), ((0, -17.5), (0, 22.5)), ((20, -17.5), (20, 22.5))])
    settle(qtbot, golden_canvas, 3)
    key(qtbot, golden_window, Qt.Key.Key_T)
    sketch = rest(golden_canvas, session, qtbot, (10, 2.5))  # the piece between the two crossings, a synthesized move
    assert sketch["tool"] == "trim" and len(sketch["entities"]) == 3, sketch["tool"]
    golden("trim_highlight")


@pytest.mark.golden("fillet_result")
def test_fillet_result(golden, golden_canvas, golden_window, session, qtbot):
    canvas = golden_canvas
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, -30, -12.5, 60, 30)
    ed.commit("Golden rectangle")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(modify_button(golden_window, "sketch.fillet"), LEFT)
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, 15, -12.5))  # the bottom line
    click(qtbot, canvas, at(canvas, session, 30, 2.5))  # the right line: the Radius box opens
    type_text(qtbot, "5")
    focused_key(qtbot, Qt.Key.Key_Return)
    key(qtbot, golden_window, Qt.Key.Key_Escape)
    sketch = rest(canvas, session, qtbot)
    radii = [d for d in sketch["dimensions"].values() if d["type"] == "radius"]
    assert sketch["tool"] is None and len(radii) == 1 and radii[0]["value"] == 5.0, sketch["dimensions"]
    golden("fillet_result")


@pytest.mark.golden("offset_preview")
def test_offset_preview(golden, golden_canvas, golden_window, session, qtbot):
    canvas = golden_canvas
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, -30, -12.5, 60, 30)
    ed.commit("Golden rectangle")
    settle(qtbot, canvas, 3)
    key(qtbot, golden_window, Qt.Key.Key_O)
    QApplication.instance().processEvents()
    click(qtbot, canvas, at(canvas, session, 0, -12.5))  # the bottom line: the whole loop
    move_to(canvas, at(canvas, session, 0, -30))  # the cursor outside
    settle(qtbot, canvas, 3)
    type_text(qtbot, "5")
    sketch = rest(canvas, session, qtbot, (0, -30))
    assert sketch["tool"] == "offset" and ed.tool.distance == 5.0 and ed.tool.preview, sketch["tool"]
    golden("offset_preview")


@pytest.mark.golden("mirror_result")
def test_mirror_result(golden, golden_canvas, golden_window, session, qtbot):
    canvas = golden_canvas
    ed = start_sketch_on_xy(qtbot, canvas, session)
    for a, b in LINES:
        ed.sketch.add_line(a, b)
    ed.sketch.add_line((0.0, -22.5), (0.0, 22.5), linetype="construction")  # L4, the mirror line
    ed.commit("Golden geometry")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(modify_button(golden_window, "sketch.mirror"), LEFT)
    QApplication.instance().processEvents()
    dialog = dialog_of(golden_window)
    for a, b in LINES:
        click(qtbot, canvas, at(canvas, session, *middle(a, b)))
    qtbot.mouseClick(dialog.line, LEFT)
    click(qtbot, canvas, at(canvas, session, 0.0, -20.0))
    qtbot.mouseClick(dialog.ok, LEFT)
    sketch = rest(canvas, session, qtbot)
    assert sum(c["type"] == "symmetric" for c in sketch["constraints"].values()) == 3 and len(sketch["entities"]) == 7
    golden("mirror_result")


@pytest.mark.golden("pattern_rectangular")
def test_pattern_rectangular(golden, golden_canvas, golden_window, session, qtbot):
    canvas = golden_canvas
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_circle(SEED, RADIUS)
    ed.commit("Golden geometry")
    settle(qtbot, canvas, 3)
    ed.set_selection(["C1"])
    qtbot.mouseClick(modify_button(golden_window, "sketch.pattern.rectangular"), LEFT)
    QApplication.instance().processEvents()
    dialog = dialog_of(golden_window)
    choose_direction(qtbot, type("D", (), {"direction": dialog.distance_type})(), "Spacing")
    retype(qtbot, dialog.distance[1], "20")
    retype(qtbot, dialog.quantity[2], "2")
    retype(qtbot, dialog.distance[2], "15")
    sketch = rest(canvas, session, qtbot, (-50.0, 35.0))
    assert sketch["tool"] == "pattern.rectangular" and len(ed.tool.checks.widgets) == 5 and len(ed.tool.preview) == 5
    golden("pattern_rectangular")


@pytest.mark.golden("pattern_circular")
def test_pattern_circular(golden, golden_canvas, golden_window, session, qtbot):
    canvas = golden_canvas
    ed = start_sketch_on_xy(qtbot, canvas, session)
    centre0 = (22.0, 0.0)
    ed.sketch.add_circle(centre0, RADIUS)
    ed.commit("Golden geometry")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(modify_button(golden_window, "sketch.pattern.circular"), LEFT)
    QApplication.instance().processEvents()
    dialog = dialog_of(golden_window)
    click(qtbot, canvas, at(canvas, session, *rim(centre0)))
    qtbot.mouseClick(dialog.center, LEFT)
    click(qtbot, canvas, at(canvas, session, 0.0, 0.0))  # the sketch origin
    retype(qtbot, dialog.quantity, "6")
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(dialog.ok, LEFT)
    sketch = rest(canvas, session, qtbot)
    circles = [e for e in sketch["entities"].values() if e["type"] == "circle"]
    assert len(circles) == 6 and all(abs(math.dist(c["points"]["center"], (0.0, 0.0)) - 22.0) < 1e-6 for c in circles)
    golden("pattern_circular")


@pytest.mark.golden("move_manipulator")
def test_move_manipulator(golden, golden_canvas, golden_window, session, qtbot):
    canvas = golden_canvas
    ed = start_sketch_on_xy(qtbot, canvas, session)
    rectangle(ed.sketch, *RECT)
    ed.commit("Golden geometry")
    settle(qtbot, canvas, 3)
    key(qtbot, golden_window, Qt.Key.Key_M)
    for m in side_mids(*RECT):
        click(qtbot, canvas, at(canvas, session, *m))
    sketch = rest(canvas, session, qtbot, (-60.0, 40.0))
    assert sketch["tool"] == "move" and sorted(ed.tool.objects) == ["L1", "L2", "L3", "L4"]
    golden("move_manipulator")
