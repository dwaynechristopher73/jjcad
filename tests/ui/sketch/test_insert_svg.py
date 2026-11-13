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
from PySide6.QtWidgets import QFileDialog, QMessageBox

from jjcad.core.commands import SetParameter
from jjcad.plugins.sketch.insert_svg_tools import COMMAND
from tests.ui.sketch.conftest import LEFT, at, click, coverage, drag, editor, grab_canvas, has_colour_near, key, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_insert_dxf import answer_file_dialogs, green_pixels, is_fixed_green, retype
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
from tests.ui.sketch.test_sketch_chunk5_dialog_fit import collapsed, form_rows
from tests.ui.sketch.test_sketch_window_fits_screen import shown_whole

DATA = Path(__file__).resolve().parents[2] / "data"
OUTPUT = Path(__file__).resolve().parents[3] / "test-output"
FLAG = DATA / "insert_flag.svg"  # a 40 x 20 mm rectangle and a 10 mm diagonal from its top left corner (y down in the file)
CENTRED = [((-20, 10), (20, 10)), ((20, 10), (20, -10)), ((20, -10), (-20, -10)), ((-20, -10), (-20, 10)), ((-20, 10), (-10, 0))]


def is_preview_blue(rgb) -> bool:
    r, g, b = rgb
    return b >= 170 and b > r + 60 and b > g + 20  # theme.SKETCH_UNDER (120, 170, 230)


def is_amber(rgb) -> bool:
    r, g, b = rgb
    return r >= 200 and g >= 160 and b <= 140  # theme.SKETCH_HANDLE (240, 200, 90), the manipulator's grips


def share(window, canvas, session, segments, predicate) -> float:
    image, ratio = grab_canvas(window, canvas)
    return min(coverage(image, ratio, at(canvas, session, *a), at(canvas, session, *b), predicate) for a, b in segments)


def open_dialog(window, canvas, qtbot, tab: str):
    toolbar_run(qtbot, window, COMMAND, tab)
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
    canvas.scene.zoom(0.5)  # the view was fitted to the drawing when its file was chosen (F22): room to move it about
    settle(qtbot, canvas, 3)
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
    image, ratio = grab_canvas(window, canvas)
    grips = dict(editor(session).tool.handles())  # the ring's grip turned with Z Angle, the Scale grip on the corner (note 5)
    for name in ("ring", "scale"):
        assert has_colour_near(image, ratio, at(canvas, session, *grips[name]), is_amber, radius=3), f"the {name} grip is not drawn"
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
    canvas.scene.zoom(0.5)  # the view was fitted to the drawing when its file was chosen (F22): room to move it about
    settle(qtbot, canvas, 3)
    corner, hub = _grip(session, "scale"), editor(session).tool.hub()
    through = (hub[0] - 0.5 * (corner[0] - hub[0]), hub[1] - 0.5 * (corner[1] - hub[1]))
    drag(qtbot, canvas, at(canvas, session, *corner), at(canvas, session, *through), steps=6)  # the corner grip through the centre
    assert dialog.fields["scale"].text() == "0.0001" and dialog.message.text() == ""  # the smallest it shows, no refusal (note 3)
    retype(qtbot, dialog.fields["scale"], "1")
    settle(qtbot, canvas)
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


def blue_pixels(window, canvas) -> int:
    image, _ratio = grab_canvas(window, canvas)
    return sum(1 for x in range(0, image.width(), 3) for y in range(0, image.height(), 3) if is_preview_blue(image.pixelColor(x, y).getRgb()[:3]))


def preview_on_xy(window, canvas, session, qtbot):
    """Insert SVG from the Solid tab, the flag chosen, the XY plane clicked: the preview sketch made."""
    dialog = open_dialog(window, canvas, qtbot, "solid")
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert session.mode == "sketch" and session.undo.labels() == (["Add Sketch1"], [])
    return dialog


@pytest.mark.parametrize("how", ["ok", "cancel", "ctrl_z"])
def test_the_plane_pick_s_sketch_palette_leaves_the_dialog_every_row_in_view(window, canvas, session, qtbot, monkeypatch, how):
    """X19 (p2c6 step 11's real run, the hands-on checklist's step 5, decision 180): with no sketch active the plane pick
    enters the new sketch, and the Sketch Palette showed in the right column after the dialog had been given its room,
    taking its own height: the dialog was left four rows tall with a scroll bar, Horizontal Flip out of view. The dialog
    gets its room again once the palette shows (decision 43: the palette goes down to its title bar only when the
    column cannot hold both, so at 720 px and more it keeps its rows beside the dialog, as the dialog fit test has it),
    on Dwayne's 1366 x 768 and the runner's 1024 x 728 alike; and however the dialog closes (OK, Cancel, Ctrl+Z) the
    next sketch's palette comes back expanded (the review's major). The verdicts from grabs, as the dialog fit test's."""
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = preview_on_xy(window, canvas, session, qtbot)
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    settle(qtbot, canvas, 3)
    panel = window.region("command_dialogs")
    rows = form_rows(dialog)
    whole = [shown_whole(window, field) and (label is None or shown_whole(window, label)) for label, field in rows]
    assert all(whole), f"rows wholly in view: {whole} (the form's scroll bar shown: {panel.scroll.verticalScrollBar().isVisible()})"
    assert not panel.scroll.verticalScrollBar().isVisible(), "the form scrolls though the column can hold it"
    assert all(lit(grab(window, label)) > 10 for label, _field in rows if label is not None), "a row label is in view but not drawn"
    for button in (dialog.ok, dialog.cancel_button):
        assert shown_whole(window, button) and lit(grab(window, button)) > 20, f"{button.text()} is not wholly in view and drawn"
    palette = window.docks["sketch_palette"]
    if window.available_geometry().height() >= 720:
        assert not collapsed(window, palette) and lit(grab(window, palette.widget())) > 50, "the palette collapsed for a dialog that fits beside it"
    if how == "ok":
        qtbot.mouseClick(dialog.ok, LEFT)
    elif how == "cancel":
        qtbot.mouseClick(dialog.cancel_button, LEFT)
    else:
        key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    sketches = [f for f in session.document.features if f.type_name == "Sketch"]
    assert session.mode == "" and len(sketches) == (1 if how == "ok" else 0)
    start_sketch_on_xy(qtbot, canvas, session)  # the next sketch: its palette expanded with its rows
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    settle(qtbot, canvas, 3)
    assert not window.dock_minimized("sketch_palette") and not collapsed(window, palette), f"after {how} the next sketch's palette is minimized"
    assert lit(grab(window, palette.widget())) > 50, f"after {how} the next sketch's palette has no rows drawn"


@pytest.mark.parametrize("how", ["cancel", "escape", "panel_close", "another_dialog", "ctrl_z"])
def test_cancel_esc_the_panel_s_close_or_another_dialog_after_the_plane_pick_leave_no_sketch_and_no_step(window, canvas, session, qtbot, monkeypatch, how):
    """DX23 (decision 169); "ctrl_z", X17 (the explore pass's finding 9): Ctrl+Z undoes the preview sketch, the dialog
    closes, and no redo step is left that Ctrl+Y would turn into an empty sketch."""
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, FLAG)
    was_dirty = session.dirty
    dialog = preview_on_xy(window, canvas, session, qtbot)
    qtbot.waitUntil(lambda: blue_pixels(window, canvas) > 20, timeout=2000)
    if how == "cancel":
        qtbot.mouseClick(dialog.cancel_button, LEFT)
    elif how == "escape":
        key(qtbot, window, Qt.Key.Key_Escape)  # on the canvas: the tool's Esc ends the command
    elif how == "panel_close":
        qtbot.mouseClick(window.docks["command_dialogs"].titleBarWidget().close_button, LEFT)  # the dock title's x: Cancel
    elif how == "ctrl_z":
        key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)  # "Sketch1 was undone, so the sketch was closed"
    else:
        toolbar_run(qtbot, window, "sketch.insert_dxf", "sketch")  # Insert DXF takes the panel
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.region("command_dialogs").active_command != COMMAND, timeout=2000)
    assert session.mode == "" and not [f for f in session.document.features if f.type_name == "Sketch"]
    assert session.undo.labels() == ([], [])  # the sketch it made for the preview, taken back with no step left
    assert session.dirty == was_dirty  # and the document's changed flag as it was (note 1)
    if how == "another_dialog":  # Insert DXF, with no sketch now, shows the origin planes for its own pick: closed first
        qtbot.mouseClick(window.region("command_dialogs").active_widget.cancel_button, LEFT)
        settle(qtbot, canvas, 2)
    if how == "ctrl_z":
        key(qtbot, window, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)  # nothing to redo
        settle(qtbot, canvas, 3)
        assert not [f for f in session.document.features if f.type_name == "Sketch"] and session.undo.labels() == ([], [])
    assert blue_pixels(window, canvas) < 20


@pytest.mark.parametrize("how", ["ok", "cancel"])
def test_a_step_after_the_preview_sketch_keeps_it_on_ok_and_removes_it_as_a_step_on_cancel(window, canvas, session, qtbot, monkeypatch, how):
    """X7's review, finding 1: a parameter added while the dialog is open (to type it into Scale) comes after the
    preview sketch's step, so the sketch cannot be taken back with no trace: OK puts the flag into it, one sketch named
    once; Cancel removes it as a step of its own, the parameter kept."""
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, FLAG)
    dialog = preview_on_xy(window, canvas, session, qtbot)
    session.push(SetParameter(session.document, "grow", 2.0))
    qtbot.mouseClick(dialog.ok if how == "ok" else dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    sketches = [f for f in session.document.features if f.type_name == "Sketch"]
    assert session.mode == "" and "grow" in session.document.parameters
    if how == "ok":
        assert [(f.name, len(f.params["entities"])) for f in sketches] == [("Sketch1", 5)]
        assert session.undo.labels() == (["Add Sketch1", "Set grow", "Insert SVG (Sketch1)"], [])
        qtbot.waitUntil(lambda: green_pixels(window, canvas) > 150, timeout=2000)
    else:
        assert not sketches and session.undo.labels() == (["Add Sketch1", "Set grow", "Remove Sketch1"], [])


def project(canvas, x: float, y: float) -> QPoint:
    """A point of the XY plane on the canvas, with or without a sketch open."""
    p = canvas.project_to_screen(x, y, 0.0)
    return QPoint(round(p.x()), round(p.y()))


@pytest.mark.parametrize("where", ["sketch", "plane"])
def test_ok_fits_the_view_to_geometry_placed_out_of_sight(window, canvas, session, qtbot, monkeypatch, where):
    """[A7]'s ``isViewFit`` "defaults to true": the flag placed 400 mm to the right, off the canvas, is in view after OK
    (X7's review, finding 2), into the active sketch and on a picked plane. The fit is the document's (the sample's box
    at the origin is in it too), so it is judged by the flag being on the canvas, not by its share of it."""
    answer_file_dialogs(monkeypatch, FLAG)
    if where == "sketch":
        start_sketch_on_xy(qtbot, canvas, session)
        dialog = open_dialog(window, canvas, qtbot, "sketch")
    else:
        settle(qtbot, canvas)
        dialog = preview_on_xy(window, canvas, session, qtbot)
    retype(qtbot, dialog.fields["x"], "400")
    settle(qtbot, canvas, 2)
    assert project(canvas, 380.0, 0.0).x() > canvas.width()  # out of sight before OK
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    left, right = project(canvas, 380.0, 10.0), project(canvas, 420.0, -10.0)
    assert all(0 <= p.x() < canvas.width() and 0 <= p.y() < canvas.height() for p in (left, right)), (left, right)
    qtbot.waitUntil(lambda: green_pixels(window, canvas) > 20, timeout=2000)  # and drawn there in the Fix green


@pytest.mark.parametrize(
    "name, words",
    [
        ("malformed.svg", "malformed.svg could not be read: it is not an SVG file, or it is damaged."),
        ("text_only.svg", "text_only.svg has no geometry a sketch can hold. Skipped 1 text in text_only.svg: only sketch geometry is inserted."),
    ],
)
def test_a_file_it_cannot_insert_is_named_on_the_dialog_s_message_line(window, canvas, session, qtbot, monkeypatch, name, words):
    start_sketch_on_xy(qtbot, canvas, session)
    answer_file_dialogs(monkeypatch, DATA / name)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    assert dialog.message.text() == words and dialog.file.text() == "Select SVG File..."  # said on the message line, nothing loaded
    qtbot.mouseClick(dialog.ok, LEFT)
    assert dialog.message.text() == "Select an SVG file to insert" and not editor(session).sketch.entities


@pytest.mark.parametrize(
    "name, words",
    [
        ("malformed.svg", "malformed.svg could not be read: it is not an SVG file, or it is damaged."),
        ("text_only.svg", "text_only.svg has no geometry a sketch can hold. Skipped 1 text in text_only.svg: only sketch geometry is inserted."),
    ],
)
def test_a_file_open_cannot_take_is_named_in_its_warning(window, canvas, session, qtbot, monkeypatch, name, words):
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, DATA / name)
    warnings: list[tuple] = []
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *args, **_kwargs: warnings.append(args)))
    features = list(session.document.features)
    qtbot.mouseClick(window.region("app_bar").panels.button("file.open"), LEFT)
    settle(qtbot, canvas, 2)
    assert [(title, text) for _parent, title, text, *_rest in warnings] == [("Cannot open SVG file", words)]
    assert list(session.document.features) == features  # the open document kept


def test_a_file_chosen_after_the_plane_makes_the_sketch_then(window, canvas, session, qtbot, monkeypatch):
    """S137 (1): the first file selection cancelled, the plane clicked: no sketch yet; the SVG File row's choice makes
    it, and OK keeps it as one step."""
    answers = iter([("", ""), (str(FLAG), "")])
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *_args, **_kwargs: next(answers)))
    settle(qtbot, canvas)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert dialog.target.text() == "XY plane" and session.mode == "" and session.undo.labels() == ([], [])  # no file, no sketch
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 2)
    assert dialog.file.text() == "insert_flag.svg" and session.mode == "sketch" and session.undo.labels() == (["Add Sketch1"], [])
    qtbot.waitUntil(lambda: share(window, canvas, session, CENTRED, is_preview_blue) >= 0.7, timeout=2000)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "" and session.undo.labels() == (["Insert SVG"], [])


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
