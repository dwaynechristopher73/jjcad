"""Phase 2 chunk 6b item N30 on the real window: Insert DXF shows the drawing on the canvas before OK (KG23).

Autodesk's "Insert a DXF file" ([A3], read whole by session PL23, S149), step 3, the file chosen: "The DXF displays in
the canvas and the DXF origin is placed at the sketch origin."; step 5: "Click OK to insert." What the page does not
say is built to Insert SVG's pattern and is Confirm row U108: the shown drawing follows Units, X Distance, Y Distance
and the ticked layers as they change, and it has no manipulator.

QTest clicks and keys on the toolbar's Insert panels, the dialog's controls and the canvas (the XY origin plane), never
the real pointer; the file selection answered by a stub, as Insert DXF's other tests answer it. Verdicts from screen
grabs: the preview in the sketch blue where the bracket's curves lie, moved, scaled and thinned as the dialog's values
say, nothing in the sketch before OK; after OK the same curves in the Fix green and no blue left. With no sketch
active the clicked plane gets a sketch for the preview once the file is chosen: OK leaves one step, Cancel, Esc, the
panel's close, another dialog or Ctrl+Z leave no sketch and no step.
"""

from __future__ import annotations

import math
import time

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from jjcad.core.commands import SetParameter
from jjcad.plugins.sketch.insert_tools import COMMAND, MISSING_UNITS
from tests.ui.sketch.conftest import LEFT, at, click, coverage, editor, grab_canvas, has_colour_near, key, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_insert_dxf import BRACKET, NO_UNITS, OUTLINE, answer_file_dialogs, green_pixels, green_share, open_dialog, pick_mode, retype, untick
from tests.ui.sketch.test_insert_svg import blue_pixels, is_preview_blue
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
from tests.ui.sketch.test_sketch_chunk5_dialog_fit import form_rows
from tests.ui.sketch.test_sketch_window_fits_screen import shown_whole
from tests.ui.test_benchmark import is_software_renderer

PIXELS_PER_MM = 2.8  # the scale the previews are judged at: 70 x 45 mm is 196 x 126 px from the origin
HOLE_TOP = (40.0, 7.5)  # the top of the HOLES layer's circle at (40, 5), radius 2.5
DETAIL_TOP = (50.0, 30.0)  # the top of the DETAIL layer's half circle at (50, 25), radius 5


def blue_share(window, canvas, session, segments, shift=(0.0, 0.0), scale=1.0) -> float:
    image, ratio = grab_canvas(window, canvas)
    dx, dy = shift
    return min(
        coverage(
            image, ratio, at(canvas, session, a[0] * scale + dx, a[1] * scale + dy), at(canvas, session, b[0] * scale + dx, b[1] * scale + dy), is_preview_blue
        )
        for a, b in segments
    )


def blue_at(window, canvas, session, point, shift=(0.0, 0.0)) -> bool:
    image, ratio = grab_canvas(window, canvas)
    return has_colour_near(image, ratio, at(canvas, session, point[0] + shift[0], point[1] + shift[1]), is_preview_blue, radius=3)


def pick_units(qtbot, dialog, text: str) -> None:
    """A click on Units, then Down picks the next unit (B17); Enter only where the click opened the list, since Enter
    on the closed box is the dialog's OK, as on any of its fields."""
    qtbot.mouseClick(dialog.units, LEFT)
    QTest.keyClick(QApplication.focusWidget() or dialog.units, Qt.Key.Key_Down)
    if dialog.units.currentText() != text:
        QTest.keyClick(QApplication.focusWidget() or dialog.units, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: dialog.units.currentText() == text, timeout=2000)


def zoom_out(qtbot, canvas) -> None:
    """The whole bracket, moved, on the canvas at 1024 x 728 too: the view is fitted when the file is chosen and not
    again when the drawing is moved or scaled (Confirm row U108, as F22 amended it)."""
    a, b = canvas.project_to_screen(0.0, 0.0, 0.0), canvas.project_to_screen(100.0, 0.0, 0.0)
    canvas.scene.zoom(PIXELS_PER_MM / (math.hypot(b.x() - a.x(), b.y() - a.y()) / 100.0))  # from whatever scale the sketch opened at
    settle(qtbot, canvas, 3)


def click_xy(qtbot, canvas) -> None:
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())


def sketches(session) -> list:
    return [f for f in session.document.features if f.type_name == "Sketch"]


def test_the_chosen_file_shows_on_the_canvas_before_ok_and_follows_the_layers_the_distances_and_the_units(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    zoom_out(qtbot, canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    settle(qtbot, canvas, 2)
    assert blue_pixels(window, canvas) < 20  # no file yet: nothing shown
    qtbot.mouseClick(dialog.file, LEFT)
    # [A3] step 3: "The DXF displays in the canvas and the DXF origin is placed at the sketch origin."
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)
    zoom_out(qtbot, canvas)  # the view was fitted to the drawing when its file was chosen (F22): room to move and scale it
    assert blue_at(window, canvas, session, HOLE_TOP) and blue_at(window, canvas, session, DETAIL_TOP)  # every layer, ticked by default
    assert not editor(session).sketch.entities and session.undo.labels()[0][-1:] != ["Insert DXF (Sketch1)"]  # nothing inserted before OK
    assert green_pixels(window, canvas) == 0

    untick(qtbot, dialog.layers, "HOLES")  # a layer left out leaves the preview too
    settle(qtbot, canvas, 2)
    qtbot.waitUntil(lambda: not blue_at(window, canvas, session, HOLE_TOP), timeout=2000)
    assert blue_at(window, canvas, session, DETAIL_TOP)
    retype(qtbot, dialog.x, "10")
    retype(qtbot, dialog.y, "5")  # [A3]: "Positive values move geometry above the origin"
    settle(qtbot, canvas, 2)
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE, (10.0, 5.0)) >= 0.7, timeout=2000)
    assert blue_share(window, canvas, session, [((60, 7.5), (60, 9.5))]) == 0.0  # gone from where it lay unmoved
    retype(qtbot, dialog.y, "5 +")  # half typed: the preview keeps the last value that read, the reason on the message line
    settle(qtbot, canvas, 2)
    assert dialog.message.text() != "" and blue_share(window, canvas, session, OUTLINE, (10.0, 5.0)) >= 0.7
    retype(qtbot, dialog.y, "5")
    assert dialog.message.text() == ""

    pick_units(qtbot, dialog, "cm")  # the file's numbers read in centimetres: ten times the size about the DXF origin
    settle(qtbot, canvas, 2)
    near = [((0, 0), (6, 0)), ((0, 4), (0, 0))]  # the first tenth of the 600 mm base and of the 400 mm side: the part on the canvas
    corner = at(canvas, session, 60.0 + 10.0, 40.0 + 5.0)
    assert 0 <= corner.x() < canvas.width() and 0 <= corner.y() < canvas.height()  # the part judged is on the canvas
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, near, (10.0, 5.0), 10.0) >= 0.7, timeout=2000)
    assert blue_share(window, canvas, session, [((60, 2.5), (60, 8))], (10.0, 5.0)) == 0.0  # the 10 mm end is 100 mm now, out at x = 610
    pick_units(qtbot, dialog, "m")
    QTest.keyClick(dialog.units, Qt.Key.Key_Up)
    QTest.keyClick(dialog.units, Qt.Key.Key_Up)  # back to mm by the arrow keys
    assert dialog.units.currentText() == "mm"
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE, (10.0, 5.0)) >= 0.7, timeout=2000)

    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert window.region("command_dialogs").active_command is None and editor(session).tool is None
    assert len(editor(session).sketch.entities) == 9 and session.undo.undo_label() == "Insert DXF (Sketch1)"  # what was shown, in one step
    qtbot.waitUntil(lambda: green_share(window, canvas, session, OUTLINE, (10.0, 5.0)) >= 0.75, timeout=2000)
    assert blue_pixels(window, canvas) < 20  # the preview went with the dialog


@pytest.mark.parametrize("first", ["plane", "file"])
def test_with_no_sketch_active_the_plane_and_the_file_make_a_sketch_for_the_preview_and_ok_leaves_one_step(window, canvas, session, qtbot, monkeypatch, first):
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    if first == "plane":
        click_xy(qtbot, canvas)
        assert dialog.target.text() == "XY plane" and dialog.target.isEnabled()  # no file yet: no sketch, the plane can still be changed
        assert session.mode == "" and canvas.scene.origin_planes_shown and session.undo.labels() == ([], [])
        qtbot.mouseClick(dialog.file, LEFT)
    else:
        qtbot.mouseClick(dialog.file, LEFT)
        assert dialog.target.text() == "Select" and session.mode == "" and session.undo.labels() == ([], [])  # no plane yet: no sketch
        click_xy(qtbot, canvas)
    settle(qtbot, canvas, 3)
    assert session.mode == "sketch" and session.undo.labels() == (["Add Sketch1"], [])  # the sketch that holds the preview
    assert dialog.target.text() == "XY plane" and not dialog.target.isEnabled() and not canvas.scene.origin_planes_shown
    zoom_out(qtbot, canvas)
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)
    assert not editor(session).sketch.entities and green_pixels(window, canvas) == 0
    qtbot.waitUntil(lambda: window.dock_visible("sketch_palette"))
    settle(qtbot, canvas, 3)
    panel = window.region("command_dialogs")
    cut = [
        label.text() if label else field.objectName()
        for label, field in form_rows(dialog)
        if not (shown_whole(window, field) and (label is None or shown_whole(window, label)))
    ]
    cut += [b.text() for b in (dialog.ok, dialog.cancel_button) if not (shown_whole(window, b) and lit(grab(window, b)) > 20)]
    assert not cut and not panel.scroll.verticalScrollBar().isVisible(), f"cut off beside the new sketch's palette: {cut}"  # X19's finding, here

    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "" and not canvas.scene.origin_planes_shown  # the new sketch left closed (DX23)
    assert [(f.name, len(f.params["entities"])) for f in sketches(session)] == [("Sketch1", 11)]
    assert session.undo.labels() == (["Insert DXF"], [])  # one step: the sketch and its curves
    qtbot.waitUntil(lambda: green_pixels(window, canvas) > 150, timeout=2000)
    assert blue_pixels(window, canvas) < 20
    # the status bar's words are shown as whole as the bar's room allows once the display's sketch is closed: its label
    # ("Sketch1: Fully constrained") was still on the bar when OK spoke, and the words stayed cut to their first
    # sentence beside the room it left (p2c6 step 10's whole run, 2026-11-12)
    bar = window.statusBar()
    whole = bar.toolTip() or bar.currentMessage()
    assert whole.startswith("Inserted 11 entities from r12_bracket.dxf.") and MISSING_UNITS in whole
    assert bar.currentMessage() == bar.shortened(whole), f"the bar shows '{bar.currentMessage()}' where '{bar.shortened(whole)}' fits"
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    assert not sketches(session)
    qtbot.waitUntil(lambda: green_pixels(window, canvas) == 0, timeout=2000)


def preview_on_xy(window, canvas, session, qtbot):
    """Insert DXF from the Solid tab, the XY plane clicked, the bracket chosen: the preview sketch made."""
    dialog = open_dialog(window, canvas, qtbot, "solid")
    click_xy(qtbot, canvas)
    qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 2)
    assert session.mode == "sketch" and session.undo.labels() == (["Add Sketch1"], [])
    return dialog


@pytest.mark.parametrize("how", ["cancel", "escape", "panel_close", "another_dialog", "ctrl_z", "finish_sketch", "line_tool"])
def test_cancel_esc_the_panel_s_close_another_dialog_or_ctrl_z_after_the_preview_leave_no_sketch_and_no_step(window, canvas, session, qtbot, monkeypatch, how):
    """DX23 (decision 169) holds with the preview: nothing added, no new sketch, no new timeline step."""
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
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
        key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    elif how == "finish_sketch":
        qtbot.mouseClick(window.region("toolbar").finish_button, LEFT)  # Finish Sketch on the Sketch tab
    elif how == "line_tool":
        key(qtbot, window, Qt.Key.Key_L)  # another sketch tool ends the display, and its sketch goes under it (S150 (6))
    else:
        monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *_args, **_kwargs: ("", "")))
        toolbar_run(qtbot, window, "sketch.insert_svg", "sketch")  # Insert SVG takes the panel
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.region("command_dialogs").active_command != COMMAND, timeout=2000)
    assert session.mode == "" and not sketches(session)
    assert session.undo.labels() == ([], [])  # the sketch made for the preview, taken back with no step left
    assert session.dirty == was_dirty
    if how == "another_dialog":  # Insert SVG, with no sketch now, shows the origin planes for its own pick: closed first
        qtbot.mouseClick(window.region("command_dialogs").active_widget.cancel_button, LEFT)
        settle(qtbot, canvas, 2)
    if how == "ctrl_z":
        key(qtbot, window, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)  # nothing to redo
        settle(qtbot, canvas, 3)
        assert not sketches(session) and session.undo.labels() == ([], [])
    assert blue_pixels(window, canvas) < 20 and green_pixels(window, canvas) == 0


def test_one_sketch_per_layer_after_the_preview_replaces_its_sketch_with_the_layers_in_one_step(window, canvas, session, qtbot, monkeypatch):
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = preview_on_xy(window, canvas, session, qtbot)
    pick_mode(qtbot, dialog, "One Sketch per Layer")
    assert dialog.target.text() == "XY plane" and not dialog.target.isEnabled()
    zoom_out(qtbot, canvas)
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)  # the preview stays: every ticked layer
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == ""
    assert [(f.name, len(f.params["entities"])) for f in sketches(session)] == [("OUTLINE", 7), ("HOLES", 2), ("DETAIL", 2)]  # no Sketch1 left
    assert session.undo.labels() == (["Insert DXF"], [])
    qtbot.waitUntil(lambda: green_pixels(window, canvas) > 150, timeout=2000)
    assert blue_pixels(window, canvas) < 20


@pytest.mark.parametrize("how", ["ok", "per_layer_ok", "cancel"])
def test_a_step_after_the_preview_sketch_keeps_it_on_ok_and_removes_it_as_a_step_otherwise(window, canvas, session, qtbot, monkeypatch, how):
    """Insert SVG's finding (X7's review, finding 1), here: a parameter added while the dialog is open comes after the
    preview sketch's step, so the sketch cannot be taken back with no trace. Single Sketch's OK puts the curves into
    it; One Sketch per Layer's OK and Cancel remove it as a step of their own, the parameter kept."""
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = preview_on_xy(window, canvas, session, qtbot)
    session.push(SetParameter(session.document, "grow", 2.0))
    if how == "per_layer_ok":
        pick_mode(qtbot, dialog, "One Sketch per Layer")
    qtbot.mouseClick(dialog.cancel_button if how == "cancel" else dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert session.mode == "" and "grow" in session.document.parameters
    names = [(f.name, len(f.params["entities"])) for f in sketches(session)]
    if how == "ok":
        assert names == [("Sketch1", 11)]
        assert session.undo.labels() == (["Add Sketch1", "Set grow", "Insert DXF (Sketch1)"], [])
    elif how == "per_layer_ok":
        assert names == [("OUTLINE", 7), ("HOLES", 2), ("DETAIL", 2)]
        assert session.undo.labels() == (["Add Sketch1", "Set grow", "Remove Sketch1", "Insert DXF"], [])
    else:
        assert not names and session.undo.labels() == (["Add Sketch1", "Set grow", "Remove Sketch1"], [])
    assert blue_pixels(window, canvas) < 20


def test_esc_on_the_canvas_in_the_active_sketch_ends_the_preview_and_inserts_nothing(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    zoom_out(qtbot, canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)
    labels = session.undo.labels()
    click(qtbot, canvas, at(canvas, session, 30, 20))  # a click on the canvas picks nothing and keeps the preview
    assert blue_share(window, canvas, session, OUTLINE) >= 0.7 and window.region("command_dialogs").active_command == COMMAND
    key(qtbot, window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.region("command_dialogs").active_command != COMMAND, timeout=2000)
    assert session.mode == "sketch" and not editor(session).sketch.entities and session.undo.labels() == labels  # the sketch stays open, unchanged
    assert editor(session).tool is None and blue_pixels(window, canvas) < 20


@pytest.mark.parametrize("where", ["sketch", "plane"])
def test_enter_on_the_canvas_is_ok_and_inserts_what_is_shown(window, canvas, session, qtbot, monkeypatch, where):
    """S150 (6), Confirm row U108: with the drawing shown, Enter with the keyboard on the canvas is the dialog's OK
    (the review's finding 1: without the tool's own Enter the editor would end the tool and the dialog would cancel)."""
    answer_file_dialogs(monkeypatch, BRACKET)
    if where == "sketch":
        start_sketch_on_xy(qtbot, canvas, session)
        dialog = open_dialog(window, canvas, qtbot, "sketch")
        qtbot.mouseClick(dialog.file, LEFT)
    else:
        settle(qtbot, canvas)
        dialog = preview_on_xy(window, canvas, session, qtbot)
    qtbot.waitUntil(lambda: blue_pixels(window, canvas) > 20, timeout=2000)
    canvas.setFocus()
    key(qtbot, window, Qt.Key.Key_Return)
    settle(qtbot, canvas, 3)
    qtbot.waitUntil(lambda: window.region("command_dialogs").active_command != COMMAND, timeout=2000)
    if where == "sketch":
        assert len(editor(session).sketch.entities) == 11 and session.undo.undo_label() == "Insert DXF (Sketch1)"
    else:
        assert session.mode == "" and [(f.name, len(f.params["entities"])) for f in sketches(session)] == [("Sketch1", 11)]
        assert session.undo.labels() == (["Insert DXF"], [])
    qtbot.waitUntil(lambda: green_pixels(window, canvas) > 150, timeout=2000)  # arrived in the Fix green
    assert blue_pixels(window, canvas) < 20


def test_a_second_file_chosen_replaces_the_drawing_shown_and_ok_inserts_the_second(window, canvas, session, qtbot, monkeypatch):
    """The review's finding 2: both files read in millimetres and the layer list is filled without its signal, so only
    the load's own rebuild takes the first file off the canvas."""
    start_sketch_on_xy(qtbot, canvas, session)
    zoom_out(qtbot, canvas)
    answers = iter([(str(BRACKET), ""), (str(NO_UNITS), "")])
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *_args, **_kwargs: next(answers)))
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, OUTLINE) >= 0.7, timeout=2000)
    qtbot.mouseClick(dialog.file, LEFT)
    assert dialog.file.text() == "no_units.dxf" and dialog.units.currentText() == "mm"
    settle(qtbot, canvas, 2)
    second = [((20, 0), (20, 10))]  # no_units.dxf's one upright line
    qtbot.waitUntil(lambda: blue_share(window, canvas, session, second) >= 0.7, timeout=2000)
    assert blue_share(window, canvas, session, [((22, 0), (30, 0)), ((60, 2.5), (60, 8)), ((0, 5), (0, 35))]) == 0.0  # the bracket's lines gone
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert len(editor(session).sketch.entities) == 6  # the second file's curves, not the bracket's 11
    assert (window.statusBar().currentMessage() or "").startswith("Inserted 6 entities from no_units.dxf.")


def test_a_drawing_of_two_thousand_curves_is_shown_and_follows_a_typed_distance_without_a_stall(window, canvas, session, qtbot, monkeypatch, tmp_path):
    """What could stall: the preview is built again on every key typed into a distance and drawn on every frame. Two
    thousand lines, the faster of two timings of each (decision 168), the slowest single sample printed."""
    import ezdxf

    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4  # millimetres (a new file says metres)
    space = doc.modelspace()
    for i in range(2000):
        space.add_line((i % 50, i // 50), (i % 50 + 0.8, i // 50 + 0.5))
    path = tmp_path / "two_thousand.dxf"
    doc.saveas(str(path))
    start_sketch_on_xy(qtbot, canvas, session)
    zoom_out(qtbot, canvas)
    answer_file_dialogs(monkeypatch, path)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    qtbot.mouseClick(dialog.file, LEFT)
    qtbot.waitUntil(lambda: blue_pixels(window, canvas) > 200, timeout=5000)
    tool = editor(session).tool
    samples = {"rebuild": [], "frame": []}
    for _ in range(2):
        t0 = time.perf_counter()
        tool.refresh()
        samples["rebuild"].append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        settle(qtbot, canvas, 1)
        samples["frame"].append(time.perf_counter() - t0)
    limit = 1.0 if is_software_renderer(canvas.renderer_info().get("renderer", "")) else 0.25  # the two renderer tiers
    rebuild, frame = min(samples["rebuild"]), min(samples["frame"])
    print(
        f"\nInsert DXF preview, 2000 lines: rebuild {rebuild * 1000:.1f} ms, a frame {frame * 1000:.1f} ms (slowest sample {max(max(v) for v in samples.values()) * 1000:.1f} ms); limit {limit * 1000:.0f} ms each"
    )
    assert rebuild < limit, f"building the preview of 2000 lines took {rebuild * 1000:.0f} ms"
    assert frame < limit, f"a frame with the preview of 2000 lines took {frame * 1000:.0f} ms"
