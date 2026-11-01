"""Phase 2 chunk 6 item X7 on the real window: Insert SVG and File > Open of an ``.svg`` (the SPEC's X7; [A6] [A7]).

QTest clicks, drags and keys on the toolbar's Insert panels, the dialog's controls and the canvas (the XY origin plane,
the manipulator's arrows, ring and corner grip), never the real pointer; the file selection answered by a stub, as
Insert DXF's tests answer it. Verdicts from screen grabs: the preview in the sketch blue centred on the sketch origin
and moved, turned and flipped as typed with Autodesk's signs; the inserted flag in the Fix green where its lines lie
after the view fits, and gone after Ctrl+Z. The manipulator's drags write the fields, and the same values typed give
the same geometry (DX15). With no sketch active the clicked plane gets the sketch: OK keeps it as one step and leaves
it, Cancel or Esc leave nothing, not even an undo step.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt

from jjcad.plugins.sketch.insert_svg_tools import COMMAND
from tests.ui.sketch.conftest import LEFT, at, click, coverage, drag, editor, grab_canvas, key, settle, start_sketch_on_xy
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs, green_pixels, is_fixed_green, retype, row_button
from tests.ui.sketch.test_sketch_chunk5_dialog_fit import form_rows
from tests.ui.sketch.test_sketch_window_fits_screen import shown_whole

DATA = Path(__file__).resolve().parents[2] / "data"
OUTPUT = Path(__file__).resolve().parents[3] / "test-output"
FLAG = DATA / "insert_flag.svg"  # a 40 x 20 mm rectangle and a 10 mm diagonal from its top left corner (y down in the file)
CENTRED = [((-20, 10), (20, 10)), ((20, 10), (20, -10)), ((20, -10), (-20, -10)), ((-20, -10), (-20, 10)), ((-20, 10), (-10, 0))]


def is_preview_blue(rgb) -> bool:
    r, g, b = rgb
    return b >= 170 and b > r + 60 and b > g + 20  # theme.SKETCH_UNDER (120, 170, 230)


def share(window, canvas, session, segments, predicate) -> float:
    image, ratio = grab_canvas(window, canvas)
    return min(coverage(image, ratio, at(canvas, session, *a), at(canvas, session, *b), predicate) for a, b in segments)


def open_dialog(window, canvas, qtbot, tab: str):
    qtbot.mouseClick(row_button(window, tab, COMMAND), LEFT)
    settle(qtbot, canvas, 3)  # the file selection opens first, from a timer once the dialog is up ([A6] step 1)
    dialogs = window.region("command_dialogs")
    assert dialogs.active_command == COMMAND
    return dialogs.active_widget


def tick(qtbot, box) -> None:
    qtbot.mouseClick(box, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(8, box.height() // 2))  # the box's indicator (the row has no text of its own)
    assert box.isChecked()


def lines_of(session) -> list[tuple]:
    sketch = editor(session).sketch
    return sorted((tuple(round(c, 9) + 0.0 for c in e.start), tuple(round(c, 9) + 0.0 for c in e.end)) for e in sketch.entities.values() if e.type == "line")


def test_insert_svg_into_the_active_sketch_opens_the_file_first_and_places_it_with_autodesk_s_signs(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    calls = answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    assert len(calls) == 1 and "*.svg" in calls[0][3]  # the file asked for first, unprompted
    assert dialog.file.text() == "insert_flag.svg" and dialog.target.text() == "Sketch1" and not dialog.target.isEnabled()
    assert [dialog.fields[n].text() for n in ("x", "y", "angle", "scale")] == ["0", "0", "0", "1"]
    cut = [
        label.text() if label else field.objectName()
        for label, field in form_rows(dialog)
        if not (shown_whole(window, field) and (label is None or shown_whole(window, label)))
    ]
    assert not cut and shown_whole(window, dialog.ok) and shown_whole(window, dialog.cancel_button), cut
    # the preview: centred on the sketch origin ("the image geometry is centered on the sketch origin"), the manipulator on it
    qtbot.waitUntil(lambda: share(window, canvas, session, CENTRED, is_preview_blue) >= 0.7, timeout=2000)
    painter = window.canvas_overlay.painter("sketch")
    origin = at(canvas, session, 0.0, 0.0)
    assert painter.manipulator is not None and math.dist(painter.manipulator["hub"], (origin.x(), origin.y())) <= 1.5
    assert not editor(session).sketch.entities  # nothing inserted before OK

    retype(qtbot, dialog.fields["x"], "10")  # "Positive values move geometry to the right of the origin"
    retype(qtbot, dialog.fields["y"], "5")  # "Positive values move geometry below the origin"
    retype(qtbot, dialog.fields["angle"], "90")  # "Positive values are clockwise"
    settle(qtbot, canvas, 2)
    turned = [((0, -25), (20, -25)), ((20, -25), (20, 15)), ((20, 15), (0, 15)), ((0, 15), (0, -25)), ((20, 15), (10, 5))]
    qtbot.waitUntil(lambda: share(window, canvas, session, turned, is_preview_blue) >= 0.7, timeout=2000)
    OUTPUT.mkdir(exist_ok=True)
    grab_canvas(window, canvas)[0].save(str(OUTPUT / "insert_svg_preview.png"))  # the preview and the manipulator, kept for reading by eye
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)

    assert window.region("command_dialogs").active_command is None and editor(session).tool is None
    expected = {
        frozenset({(0.0, 15.0), (20.0, 15.0)}),
        frozenset({(20.0, 15.0), (20.0, -25.0)}),
        frozenset({(20.0, -25.0), (0.0, -25.0)}),
        frozenset({(0.0, -25.0), (0.0, 15.0)}),
        frozenset({(20.0, 15.0), (10.0, 5.0)}),
    }
    assert {frozenset(pair) for pair in lines_of(session)} == expected
    assert session.undo.undo_label() == "Insert SVG (Sketch1)"  # one step, named as every sketch edit is
    message = window.statusBar().currentMessage() or ""
    assert message.startswith("Inserted 5 entities from insert_flag.svg."), message
    assert "Skipped 1 text in insert_flag.svg" in (window.statusBar().toolTip() or message)  # decision 161
    qtbot.waitUntil(lambda: share(window, canvas, session, turned, is_fixed_green) >= 0.75, timeout=2000)  # fixed, as [A1] has it
    assert all(0 <= p.x() < canvas.width() and 0 <= p.y() < canvas.height() for p in (at(canvas, session, 0, -25), at(canvas, session, 20, 15)))  # fitted

    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    assert not editor(session).sketch.entities
    qtbot.waitUntil(lambda: share(window, canvas, session, turned, is_fixed_green) == 0.0, timeout=2000)


def test_the_flips_mirror_the_preview_about_the_geometry_s_centre(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    mark = [((-20, 10), (-10, 0))]  # the diagonal from the top left corner
    qtbot.waitUntil(lambda: share(window, canvas, session, mark, is_preview_blue) >= 0.7, timeout=2000)
    tick(qtbot, dialog.h_flip)  # left to right (DX21)
    settle(qtbot, canvas, 2)
    qtbot.waitUntil(lambda: share(window, canvas, session, [((20, 10), (10, 0))], is_preview_blue) >= 0.7, timeout=2000)
    assert share(window, canvas, session, [((-17, 7), (-13, 3))], is_preview_blue) == 0.0  # gone from the top left
    tick(qtbot, dialog.v_flip)  # and top to bottom
    settle(qtbot, canvas, 2)
    qtbot.waitUntil(lambda: share(window, canvas, session, [((20, -10), (10, 0))], is_preview_blue) >= 0.7, timeout=2000)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert frozenset({(20.0, -10.0), (10.0, 0.0)}) in {frozenset(pair) for pair in lines_of(session)}


def _grip(session, name: str) -> tuple[float, float]:
    return dict(editor(session).tool.handles())[name]


def test_the_manipulator_s_drags_write_the_fields_and_the_same_values_typed_give_the_same_geometry(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    tip = at(canvas, session, *_grip(session, "x"))
    drag(qtbot, canvas, tip, tip + QPoint(40, 0), steps=4)  # the X arrow, 40 px right
    assert float(dialog.fields["x"].text()) > 0 and dialog.fields["y"].text() == "0"
    tip = at(canvas, session, *_grip(session, "y"))
    drag(qtbot, canvas, tip, tip + QPoint(0, -30), steps=4)  # the Y arrow, 30 px up the screen: less below the origin
    assert float(dialog.fields["y"].text()) < 0
    tool = editor(session).tool
    hub = tool.hub()
    radius = math.dist(hub, _grip(session, "ring"))
    grip = at(canvas, session, *_grip(session, "ring"))
    a = math.atan2(_grip(session, "ring")[1] - hub[1], _grip(session, "ring")[0] - hub[0]) - math.radians(30)  # 30 degrees clockwise
    drag(qtbot, canvas, grip, at(canvas, session, hub[0] + radius * math.cos(a), hub[1] + radius * math.sin(a)), steps=6)
    assert 25 < float(dialog.fields["angle"].text()) < 35  # clockwise is positive ([A6])
    corner = _grip(session, "scale")
    out = (hub[0] + 1.5 * (corner[0] - hub[0]), hub[1] + 1.5 * (corner[1] - hub[1]))
    drag(qtbot, canvas, at(canvas, session, *corner), at(canvas, session, *out), steps=6)  # the corner grip half as far again
    assert 1.4 < float(dialog.fields["scale"].text()) < 1.6
    texts = {n: dialog.fields[n].text() for n in ("x", "y", "angle", "scale")}
    settle(qtbot, canvas, 2)
    sides = [(tool.sim.point(a), tool.sim.point(b)) for a, b in (((0.0, 0.0), (40.0, 0.0)), ((0.0, 0.0), (10.0, -10.0)))]  # the top side, the mark
    qtbot.waitUntil(lambda: share(window, canvas, session, sides, is_preview_blue) >= 0.7, timeout=2000)  # the preview follows the drags
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    dragged = lines_of(session)
    assert len(dragged) == 5
    qtbot.waitUntil(lambda: share(window, canvas, session, sides, is_fixed_green) >= 0.75, timeout=2000)

    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    for name, text in texts.items():
        retype(qtbot, dialog.fields[name], text)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert lines_of(session) == dragged  # the drag and the values it showed give one result (DX15)


def test_insert_svg_with_no_sketch_active_makes_its_sketch_on_the_clicked_plane_and_keeps_it_as_one_step(window, canvas, session, qtbot, monkeypatch):
    settle(qtbot, canvas)
    calls = answer_file_dialogs(monkeypatch, FLAG)
    assert green_pixels(window, canvas) == 0
    dialog = open_dialog(window, canvas, qtbot, "solid")
    assert len(calls) == 1 and canvas.scene.origin_planes_shown and dialog.target.text() == "Select"
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert session.mode == "sketch" and dialog.target.text() == "XY plane" and not dialog.target.isEnabled()
    qtbot.waitUntil(lambda: share(window, canvas, session, CENTRED, is_preview_blue) >= 0.7, timeout=2000)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)

    assert session.mode == "" and not canvas.scene.origin_planes_shown  # left, as Insert DXF leaves its new sketches (S123)
    (sketch,) = [f for f in session.document.features if f.type_name == "Sketch"]
    assert sketch.name == "Sketch1" and sketch.params["plane"] == {"kind": "origin", "name": "XY"} and len(sketch.params["entities"]) == 5
    assert session.undo.labels() == (["Insert SVG"], [])  # one step: the sketch and its geometry
    qtbot.waitUntil(lambda: green_pixels(window, canvas) > 150, timeout=2000)
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    assert not [f for f in session.document.features if f.type_name == "Sketch"]
    qtbot.waitUntil(lambda: green_pixels(window, canvas) == 0, timeout=2000)


@pytest.mark.parametrize("how", ["cancel", "escape"])
def test_cancel_or_esc_after_the_plane_pick_leaves_no_sketch_and_no_step(window, canvas, session, qtbot, monkeypatch, how):
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert session.mode == "sketch" and session.undo.labels() == (["Add Sketch1"], [])
    if how == "cancel":
        qtbot.mouseClick(dialog.cancel_button, LEFT)
    else:
        key(qtbot, window, Qt.Key.Key_Escape)  # on the canvas: the tool's Esc ends the command
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.region("command_dialogs").active_command is None, timeout=2000)
    assert session.mode == "" and not [f for f in session.document.features if f.type_name == "Sketch"]
    assert session.undo.labels() == ([], [])  # the sketch it made for the preview, taken back with no step left
    image, ratio = grab_canvas(window, canvas)
    assert sum(1 for x in range(0, image.width(), 3) for y in range(0, image.height(), 3) if is_preview_blue(image.pixelColor(x, y).getRgb()[:3])) < 20


def test_open_takes_an_svg_as_a_new_document_with_the_file_s_origin_on_the_sketch_origin(window, canvas, session, qtbot, monkeypatch):
    settle(qtbot, canvas)
    calls = answer_file_dialogs(monkeypatch, FLAG)
    qtbot.mouseClick(window.region("app_bar").panels.button("file.open"), LEFT)
    settle(qtbot, canvas, 3)
    assert len(calls) == 1 and "SVG (*.svg)" in calls[0][3]
    (sketch,) = [f for f in session.document.features if f.type_name == "Sketch"]
    assert sketch.name == "Sketch1" and sketch.params["plane"] == {"kind": "origin", "name": "XY"} and len(sketch.params["entities"]) == 5
    top = next(e for e in sketch.params["entities"] if e["type"] == "line")
    assert top["start"] == pytest.approx([0.0, 0.0]) and top["end"] == pytest.approx([40.0, 0.0])  # the page's top left on the sketch origin (S137)
    assert not session.document.view_only and session.document.path is None
    assert (window.statusBar().currentMessage() or "").startswith("Inserted 5 entities from insert_flag.svg.")
    qtbot.waitUntil(lambda: green_pixels(window, canvas) > 100, timeout=2000)  # the flag drawn in the Fix green, the view fitted
