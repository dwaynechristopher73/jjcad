"""Chunk 6b item F19 on the real window: Insert DXF's and Insert SVG's display in a sketch of its own leaves nothing behind.

With no sketch active the display is held in a sketch made on the picked plane (N30 for Insert DXF, X7 for Insert
SVG). PL24's finding (S151 notes a and b): making that sketch was an ordinary step, so it cleared the redo list and a
Cancel lost a pending Ctrl+Y, and a save while the dialog was open wrote the empty sketch into the file, where it
stayed after the dialog was cancelled. The outcome: after Cancel the undo and redo lists, the changed flag and a file
saved in between are as if the dialog had never opened; OK stays one step (DX23).

QTest clicks and keys on the toolbar, the canvas and the dialog, never the real pointer; the file selection answered
by a stub, as the dialogs' other tests answer it. The redo's verdict is from screen grabs: the line the redo brings
back is drawn where it was before the undo.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QFileDialog

from jjcad.core import fileformat
from tests.ui.sketch import test_insert_dxf as dxf
from tests.ui.sketch import test_insert_svg as svg
from tests.ui.sketch.conftest import LEFT, click, draw_lines, grab_canvas, key, pixel, settle, start_sketch_on_xy, toolbar_run
from tests.ui.sketch.test_insert_dxf import BRACKET, answer_file_dialogs

CTRL = Qt.KeyboardModifier.ControlModifier
LINE = ((25.0, -10.0), (45.0, -2.0))  # on the canvas in the sketch and, low in the picture, in the model view after Finish Sketch too
KINDS = {"dxf": (dxf.open_dialog, BRACKET, "Insert DXF"), "svg": (svg.open_dialog, svg.FLAG, "Insert SVG")}


def sketches(session) -> list:
    return [f for f in session.document.features if f.type_name == "Sketch"]


def along_the_line(window, canvas) -> list[tuple[int, int, int]]:
    """The screen's colours at sixteen places along the line (the brightest pixel within one of each place)."""
    image, ratio = grab_canvas(window, canvas)
    a, b = (canvas.project_to_screen(x, y, 0.0) for x, y in LINE)
    assert all(4 <= p.x() < canvas.width() - 4 and 4 <= p.y() < canvas.height() - 4 for p in (a, b)), f"the line is off the canvas: {a}, {b}"
    out = []
    for i in range(16):
        t = (i + 0.5) / 16
        x, y = a.x() + (b.x() - a.x()) * t, a.y() + (b.y() - a.y()) * t
        near = [pixel(image, ratio, QPoint(round(x) + dx, round(y) + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        out.append(max(near, key=sum))
    return out


def differs(one: list, other: list) -> float:
    """The share of the places whose colour differs between two grabs by more than 40 in some channel."""
    return sum(max(abs(p - q) for p, q in zip(a, b)) > 40 for a, b in zip(one, other)) / len(one)


def display_on_xy(kind: str, window, canvas, session, qtbot, monkeypatch):
    """Insert DXF or Insert SVG from the Solid tab, the XY plane clicked and the file chosen: the display, in a sketch of its own."""
    open_dialog, path, _label = KINDS[kind]
    answer_file_dialogs(monkeypatch, path)
    dialog = open_dialog(window, canvas, qtbot, "solid")
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    if kind == "dxf":  # Insert SVG asked for its file as it opened
        qtbot.mouseClick(dialog.file, LEFT)
    settle(qtbot, canvas, 2)
    assert session.mode == "sketch"
    qtbot.waitUntil(lambda: svg.blue_pixels(window, canvas) > 20, timeout=2000)
    return dialog


@pytest.mark.parametrize("kind", ["dxf", "svg"])
@pytest.mark.parametrize("how", ["cancel", "escape", "panel_close", "another_dialog", "ctrl_z"])
def test_cancel_keeps_the_redo_list_so_ctrl_y_still_brings_back_what_was_undone(window, canvas, session, qtbot, monkeypatch, kind, how):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, list(LINE), window=window)
    qtbot.mouseClick(window.region("toolbar").finish_button, LEFT)  # Finish Sketch
    settle(qtbot, canvas, 3)
    done, _redo = session.undo.labels()
    assert session.mode == "" and len(done) >= 2, done
    shown = along_the_line(window, canvas)
    for _ in done:
        key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    assert session.undo.labels() == ([], done[::-1]) and not sketches(session)
    gone = along_the_line(window, canvas)
    print(f"the line on screen: {differs(shown, gone):.2f} of its places changed with the undo; drawn {shown[8]}, undone {gone[8]}")
    assert differs(shown, gone) >= 0.6, "the undo did not take the line off the screen"  # 0.81 measured: the model view's grid lies under some places

    dialog = display_on_xy(kind, window, canvas, session, qtbot, monkeypatch)  # the display's sketch on the XY plane
    if how == "cancel":
        qtbot.mouseClick(dialog.cancel_button, LEFT)
    elif how == "escape":
        key(qtbot, window, Qt.Key.Key_Escape)  # on the canvas: the tool's Esc ends the command
    elif how == "panel_close":
        qtbot.mouseClick(window.docks["command_dialogs"].titleBarWidget().close_button, LEFT)  # the dock title's x
    elif how == "ctrl_z":
        key(qtbot, window, Qt.Key.Key_Z, CTRL)  # undoes the display's sketch, and the dialog closes (X17)
    else:
        monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *_args, **_kwargs: ("", "")))
        toolbar_run(qtbot, window, "sketch.insert_svg" if kind == "dxf" else "sketch.insert_dxf", "sketch")  # the other dialog takes the panel
        settle(qtbot, canvas, 3)
        qtbot.mouseClick(window.region("command_dialogs").active_widget.cancel_button, LEFT)  # and is closed in its turn
    settle(qtbot, canvas, 3)
    assert session.mode == "" and not sketches(session)
    assert session.undo.labels() == ([], done[::-1]), f"{how} did not leave the undo and redo lists as they were"
    for _ in done:
        key(qtbot, window, Qt.Key.Key_Y, CTRL)
    settle(qtbot, canvas, 3)
    assert session.undo.labels() == (done, [])
    back = along_the_line(window, canvas)
    assert differs(back, gone) >= 0.6 and differs(back, shown) <= 0.2, (
        f"Ctrl+Y after Cancel did not bring the line back on screen ({differs(back, gone):.2f} of its places differ from the undone view, {differs(back, shown):.2f} from the first)"
    )


@pytest.mark.parametrize("kind", ["dxf", "svg"])
@pytest.mark.parametrize("then", ["cancel", "ok"])
def test_a_palette_option_given_to_the_display_s_sketch_goes_with_it(window, canvas, session, qtbot, monkeypatch, kind, then):
    """E5f's review, the blocker: Show Grid unticked in the display's sketch by a real click wrote the held sketch, so
    Cancel left Add and Remove steps and the design marked changed (Confirm row DX23: no sketch and no step), and OK
    made two steps (X7: one). Now Cancel leaves the undo and redo lists and the changed mark as they were, and OK
    makes the one step, its sketch with the grid off."""
    from tests.ui.sketch.test_sketch_chunk2_palette import tick

    before = session.dirty
    dialog = display_on_xy(kind, window, canvas, session, qtbot, monkeypatch)
    tick(qtbot, window, canvas, "grid")  # off, in the display's own sketch
    assert session.active_sketch.sketch.options["grid"] is False
    qtbot.mouseClick(dialog.cancel_button if then == "cancel" else dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    if then == "cancel":
        assert session.undo.labels() == ([], []) and not sketches(session) and session.dirty == before, (session.undo.labels(), session.dirty)
    else:
        assert session.undo.labels() == ([KINDS[kind][2]], []) and len(sketches(session)) == 1, session.undo.labels()
        assert sketches(session)[0].params["options"]["grid"] is False


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_show_dimensions_from_the_browser_on_the_display_s_sketch_is_kept_by_ok(window, canvas, session, qtbot, monkeypatch, kind):
    """E5f's review, round 2, major 1: OK handed over the seven palette options and not the eighth saved one, the
    Browser's Show Dimensions on the display's sketch, which was lost with the preview with nothing said."""
    dialog = display_on_xy(kind, window, canvas, session, qtbot, monkeypatch)
    browser = window.region("browser")
    rect = browser.tree.visualItemRect(browser.sketch_item("Sketch1"))
    browser.tree.customContextMenuRequested.emit(rect.center())
    menu = browser.context_menu
    qtbot.waitUntil(lambda: menu.isVisible(), timeout=2000)
    assert menu.actions()[1].text() == "Show Dimensions"
    qtbot.mouseClick(menu, LEFT, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(menu.actions()[1]).center())
    settle(qtbot, canvas, 2)
    assert session.active_sketch.sketch.options["show_dimensions_outside"] is True
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert session.undo.labels() == ([KINDS[kind][2]], []) and len(sketches(session)) == 1, session.undo.labels()
    assert sketches(session)[0].params["options"]["show_dimensions_outside"] is True


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_ok_after_the_display_is_one_step_and_clears_the_redo_list_as_any_step_does(window, canvas, session, qtbot, monkeypatch, kind):
    start_sketch_on_xy(qtbot, canvas, session)
    draw_lines(qtbot, canvas, session, list(LINE), window=window)
    qtbot.mouseClick(window.region("toolbar").finish_button, LEFT)
    settle(qtbot, canvas, 3)
    done, _redo = session.undo.labels()
    for _ in done:
        key(qtbot, window, Qt.Key.Key_Z, CTRL)
    settle(qtbot, canvas, 3)
    dialog = display_on_xy(kind, window, canvas, session, qtbot, monkeypatch)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert session.undo.labels() == ([KINDS[kind][2]], []) and len(sketches(session)) == 1 and session.dirty


@pytest.mark.parametrize("kind", ["dxf", "svg"])
@pytest.mark.parametrize("then", ["cancel", "ctrl_z", "ok"])
def test_a_save_while_the_dialog_is_open_writes_no_display_sketch(window, canvas, session, qtbot, monkeypatch, tmp_path, kind, then):
    settle(qtbot, canvas)
    path = tmp_path / "design.jjcad"
    session.save(path)  # the design has its file: Ctrl+S saves with no question
    assert not session.dirty and "*" not in window.windowTitle()
    assert session.execute("parameters.set", {"name": "width", "value": 12.0}).ok  # a change the file does not hold yet
    settle(qtbot, canvas, 2)
    assert session.dirty and "*" in window.windowTitle()
    dialog = display_on_xy(kind, window, canvas, session, qtbot, monkeypatch)
    assert session.dirty and len(sketches(session)) == 1  # the display's sketch is in the design while the dialog is open
    key(qtbot, window, Qt.Key.Key_S, CTRL)
    settle(qtbot, canvas, 2)
    assert not session.dirty and "*" not in window.windowTitle()
    saved = fileformat.load(path)
    assert not [f for f in saved.features if f.type_name == "Sketch"], "the file saved while the dialog was open holds the display's sketch"
    assert len(sketches(session)) == 1 and svg.blue_pixels(window, canvas) > 20  # the dialog and its display go on
    if then in ("cancel", "ctrl_z"):
        if then == "cancel":
            qtbot.mouseClick(dialog.cancel_button, LEFT)
        else:
            key(qtbot, window, Qt.Key.Key_Z, CTRL)  # undoes the display's sketch, which the file never held, and the dialog closes
        settle(qtbot, canvas, 3)
        assert not sketches(session) and session.undo.labels() == (["Set width"], [])
        assert not session.dirty and "*" not in window.windowTitle(), "after Cancel the design is not as it was saved"
        session.open(path)  # reopened: no sketch
        settle(qtbot, canvas, 3)
        assert not sketches(session)
    else:
        qtbot.mouseClick(dialog.ok, LEFT)
        settle(qtbot, canvas, 3)
        assert len(sketches(session)) == 1 and session.undo.labels() == (["Set width", KINDS[kind][2]], [])
        assert session.dirty and "*" in window.windowTitle()  # the inserted sketch is a change the file does not hold
        key(qtbot, window, Qt.Key.Key_S, CTRL)
        settle(qtbot, canvas, 2)
        kept = [f for f in fileformat.load(path).features if f.type_name == "Sketch"]
        assert len(kept) == 1 and kept[0].params.get("entities"), "the inserted sketch is not in the file saved after OK"


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_a_display_sketch_that_ok_keeps_after_a_later_step_is_saved_as_the_design_s_own(window, canvas, session, qtbot, monkeypatch, tmp_path, kind):
    """X7's review, finding 1: a parameter added while the dialog is open comes after the display's sketch, so OK keeps
    that sketch and adds the curves to it. From then on it is the design's own, and a save holds it."""
    settle(qtbot, canvas)
    path = tmp_path / "design.jjcad"
    session.save(path)
    dialog = display_on_xy(kind, window, canvas, session, qtbot, monkeypatch)
    assert session.execute("parameters.set", {"name": "grow", "value": 2.0}).ok
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert len(sketches(session)) == 1 and session.undo.labels()[0][:2] == ["Add Sketch1", "Set grow"]
    key(qtbot, window, Qt.Key.Key_S, CTRL)
    settle(qtbot, canvas, 2)
    kept = [f for f in fileformat.load(path).features if f.type_name == "Sketch"]
    assert len(kept) == 1 and kept[0].params.get("entities"), "the sketch OK kept is not in the saved file"


@pytest.mark.parametrize("kind", ["dxf", "svg"])
def test_a_display_sketch_cancelled_after_a_later_step_and_brought_back_by_undo_is_saved(window, canvas, session, qtbot, monkeypatch, tmp_path, kind):
    """The review's blocker: a parameter added while the dialog is open comes after the display's sketch, so Cancel
    removes the sketch as a step of its own (X7's review, finding 1) and its first step stays in the history. Ctrl+Z
    then brings the sketch back as the design's own: a save holds it."""
    settle(qtbot, canvas)
    path = tmp_path / "design.jjcad"
    session.save(path)
    dialog = display_on_xy(kind, window, canvas, session, qtbot, monkeypatch)
    assert session.execute("parameters.set", {"name": "grow", "value": 2.0}).ok
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert not sketches(session) and session.undo.labels() == (["Add Sketch1", "Set grow", "Remove Sketch1"], [])
    key(qtbot, window, Qt.Key.Key_Z, CTRL)  # Remove Sketch1 undone: the sketch is back
    settle(qtbot, canvas, 3)
    assert [f.name for f in sketches(session)] == ["Sketch1"]
    key(qtbot, window, Qt.Key.Key_S, CTRL)
    settle(qtbot, canvas, 2)
    assert not session.dirty
    assert [f.name for f in fileformat.load(path).features if f.type_name == "Sketch"] == ["Sketch1"], "the file lacks a sketch the design holds"


def test_a_change_made_after_a_save_while_the_dialog_is_open_leaves_the_design_marked_changed_after_cancel(
    window, canvas, session, qtbot, monkeypatch, tmp_path
):
    """The review's major: the display open, Ctrl+S, then a change the undo list does not hold (as a sketch's display
    option is, made here by the session's own call): Cancel leaves a design its file does not match, and the title
    keeps its star. ``tests/unit/sketch/test_provisional_step.py`` holds the order with a parameter saved and undone."""
    settle(qtbot, canvas)
    path = tmp_path / "design.jjcad"
    session.save(path)
    dialog = display_on_xy("dxf", window, canvas, session, qtbot, monkeypatch)
    key(qtbot, window, Qt.Key.Key_S, CTRL)
    settle(qtbot, canvas, 2)
    assert not session.dirty
    session.mark_dirty()  # a change made outside the undo list (a sketch's display option), after the save
    settle(qtbot, canvas, 2)
    qtbot.mouseClick(dialog.cancel_button, LEFT)
    settle(qtbot, canvas, 3)
    assert not sketches(session)
    assert session.dirty and "*" in window.windowTitle(), "Cancel cleared the changed flag over a change made after the save"
