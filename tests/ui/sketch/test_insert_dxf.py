"""Phase 2 chunk 6 item X4 on the real window: Insert DXF and File > Open of a ``.dxf`` (the SPEC's X4; [A2] [A3] [A5]).

QTest clicks and keys on the toolbar's Insert panel, the dialog's controls and the canvas (the XY origin plane), never
the real pointer; the file dialogs answered by a stub, as the STEP tests answer Open's. Verdicts from screen grabs:
the inserted geometry is drawn in the Fix green where the bracket's lines lie after the view fits, and gone after
Ctrl+Z; the units warning is drawn; the dialog's rows, OK and Cancel are whole on the screen with a file loaded.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from jjcad.plugins.sketch.insert_tools import COMMAND, MISSING_UNITS
from tests.ui.sketch.conftest import LEFT, at, click, coverage, editor, grab_canvas, key, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
from tests.ui.sketch.test_sketch_chunk5_dialog_fit import form_rows
from tests.ui.sketch.test_sketch_window_fits_screen import shown_whole

DATA = Path(__file__).resolve().parents[2] / "data"
BRACKET = DATA / "r12_bracket.dxf"
OUTLINE = [((0, 0), (60, 0)), ((60, 0), (60, 10)), ((60, 10), (15, 10)), ((10, 15), (10, 40)), ((10, 40), (0, 40)), ((0, 40), (0, 0))]


def is_fixed_green(rgb) -> bool:
    r, g, b = rgb
    return g >= 140 and g > r + 50 and g > b + 25  # theme.SKETCH_FIXED (90, 200, 120)


def row_button(window, tab: str, command_id: str):
    """``command_id``'s button on ``tab``'s row, scrolled into view by real clicks on the row's scroll bar when the row
    overflows a small screen (``modify_button``'s way)."""
    row = window.region("toolbar").panel_row(tab)
    button = row.button(command_id)
    assert button is not None, f"{command_id} is not on the {tab} tab"
    bar = row.scroll.horizontalScrollBar()
    viewport = row.scroll.viewport()
    for _ in range(40):
        left = button.mapTo(viewport, QPoint(0, 0)).x()
        if 0 <= left and left + button.width() <= viewport.width():
            break
        step = QPoint(bar.width() - 3, bar.height() // 2) if left + button.width() > viewport.width() else QPoint(3, bar.height() // 2)
        QTest.mouseClick(bar, LEFT, Qt.KeyboardModifier.NoModifier, step)
        QApplication.instance().processEvents()
    return button


def answer_file_dialogs(monkeypatch, path: Path) -> list[tuple]:
    calls: list[tuple] = []

    def fake(*args, **_kwargs):
        calls.append(args)
        return str(path), ""

    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(fake))
    return calls


def open_dialog(window, canvas, qtbot, tab: str):
    qtbot.mouseClick(row_button(window, tab, COMMAND), LEFT)
    settle(qtbot, canvas, 3)
    dialogs = window.region("command_dialogs")
    assert dialogs.active_command == COMMAND
    return dialogs.active_widget


def retype(qtbot, edit, text: str) -> None:
    qtbot.mouseClick(edit, LEFT)
    QTest.keyClick(edit, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(edit, text)


def untick(qtbot, layers, name: str) -> None:
    """Click the layer's row, then Space: the check box of the current row flips (Qt's item views)."""
    item = next(layers.item(i) for i in range(layers.count()) if layers.item(i).data(Qt.ItemDataRole.UserRole) == name)
    qtbot.mouseClick(layers.viewport(), LEFT, Qt.KeyboardModifier.NoModifier, layers.visualItemRect(item).center())
    QTest.keyClick(layers, Qt.Key.Key_Space)
    assert item.checkState() == Qt.CheckState.Unchecked


def green_pixels(window, canvas) -> int:
    """The Fix green on a screen grab of the canvas, every second pixel each way."""
    image, _ratio = grab_canvas(window, canvas)
    return sum(1 for x in range(0, image.width(), 2) for y in range(0, image.height(), 2) if is_fixed_green(image.pixelColor(x, y).getRgb()[:3]))


def green_share(window, canvas, session, segments, shift=(0.0, 0.0)) -> float:
    image, ratio = grab_canvas(window, canvas)
    dx, dy = shift
    shares = [coverage(image, ratio, at(canvas, session, a[0] + dx, a[1] + dy), at(canvas, session, b[0] + dx, b[1] + dy), is_fixed_green) for a, b in segments]
    return min(shares)


def test_insert_dxf_into_the_active_sketch_with_a_layer_left_out_then_ctrl_z_takes_it_back(window, canvas, session, qtbot, monkeypatch):
    start_sketch_on_xy(qtbot, canvas, session)
    calls = answer_file_dialogs(monkeypatch, BRACKET)
    dialog = open_dialog(window, canvas, qtbot, "sketch")
    assert dialog.target.text() == editor(session).feature.name and not dialog.target.isEnabled()  # the active sketch, picked for the user
    assert dialog.mode.currentText() == "Single Sketch"  # Confirm row DX1
    qtbot.mouseClick(dialog.file, LEFT)
    assert len(calls) == 1 and "*.dxf" in calls[0][3]
    assert dialog.file.text() == "r12_bracket.dxf" and dialog.units.currentText() == "mm"  # no units in the file: the design's
    assert dialog.units_warning.text() == MISSING_UNITS
    qtbot.waitUntil(lambda: lit(grab(window, dialog.units_warning)) > 30, timeout=1000)  # the warning drawn
    assert [dialog.layers.item(i).text() for i in range(dialog.layers.count())] == ["OUTLINE (7)", "HOLES (2)", "DETAIL (2)"]

    def whole() -> list[str]:
        cut = [
            label.text() if label else field.objectName()
            for label, field in form_rows(dialog)
            if not (shown_whole(window, field) and (label is None or shown_whole(window, label)))
        ]
        return cut + [b.text() for b in (dialog.ok, dialog.cancel_button) if not shown_whole(window, b)]

    try:  # every row, OK and Cancel whole on the screen once the column has made room for the file's layers and the warning
        qtbot.waitUntil(lambda: not whole(), timeout=2000)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: say what stayed cut off
        raise AssertionError(f"cut off with the file loaded: {whole()}") from None
    assert lit(grab(window, dialog.layers)) > 30  # the layer names drawn
    untick(qtbot, dialog.layers, "HOLES")
    retype(qtbot, dialog.x, "10")
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)

    assert window.region("command_dialogs").active_command is None
    sketch = editor(session).sketch
    assert sorted(e.type for e in sketch.entities.values()) == ["arc", "arc", "line", "line", "line", "line", "line", "line", "point"]  # no holes
    assert session.undo.undo_label() == "Insert DXF (Sketch1)"  # one step, named as every sketch edit is
    assert window.statusBar().currentMessage().startswith("Inserted 9 entities from r12_bracket.dxf.")
    qtbot.waitUntil(lambda: green_share(window, canvas, session, OUTLINE, (10.0, 0.0)) >= 0.75, timeout=2000)  # drawn, moved 10 mm along X
    assert at(canvas, session, 10, 0).x() > 0 and at(canvas, session, 70, 40).x() < canvas.width()  # the view fits it
    hole = coverage(*grab_canvas(window, canvas), at(canvas, session, 47.5, 5), at(canvas, session, 52.5, 5), is_fixed_green)
    assert hole == 0.0  # the HOLES layer left out

    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    assert not editor(session).sketch.entities
    qtbot.waitUntil(lambda: green_share(window, canvas, session, OUTLINE, (10.0, 0.0)) == 0.0, timeout=2000)


def test_insert_dxf_with_no_sketch_active_takes_the_clicked_plane_and_one_sketch_per_layer_is_one_undo_step(window, canvas, session, qtbot, monkeypatch):
    settle(qtbot, canvas)
    answer_file_dialogs(monkeypatch, BRACKET)
    assert green_pixels(window, canvas) == 0
    dialog = open_dialog(window, canvas, qtbot, "solid")
    assert canvas.scene.origin_planes_shown and dialog.target.text() == "Select"
    px, py = canvas.scene.origin_plane_pixel("XY")
    click(qtbot, canvas, canvas.from_device(px, py).toPoint())
    assert dialog.target.text() == "XY plane"
    qtbot.mouseClick(dialog.file, LEFT)
    qtbot.mouseClick(dialog.mode, LEFT)  # the list opens; Down and Enter pick One Sketch per Layer (B17)
    QTest.keyClick(QApplication.focusWidget() or dialog.mode, Qt.Key.Key_Down)
    QTest.keyClick(QApplication.focusWidget() or dialog.mode, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: dialog.mode.currentText() == "One Sketch per Layer", timeout=2000)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)

    assert session.mode == "" and not canvas.scene.origin_planes_shown
    sketches = [f for f in session.document.features if f.type_name == "Sketch"]
    assert [(f.name, len(f.params["entities"])) for f in sketches] == [("OUTLINE", 7), ("HOLES", 2), ("DETAIL", 2)]
    assert all(f.params["plane"] == {"kind": "origin", "name": "XY"} for f in sketches)
    assert session.undo.undo_label() == "Insert DXF"
    qtbot.waitUntil(lambda: green_pixels(window, canvas) > 150, timeout=2000)  # the three sketches drawn in the Fix green
    key(qtbot, window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    settle(qtbot, canvas, 3)
    assert not [f for f in session.document.features if f.type_name == "Sketch"]  # all three in one step
    qtbot.waitUntil(lambda: green_pixels(window, canvas) == 0, timeout=2000)


def test_open_takes_a_dxf_as_a_new_document_with_one_sketch_on_xy(window, canvas, session, qtbot, monkeypatch):
    settle(qtbot, canvas)
    calls = answer_file_dialogs(monkeypatch, BRACKET)
    assert green_pixels(window, canvas) == 0
    qtbot.mouseClick(window.region("app_bar").panels.button("file.open"), LEFT)
    settle(qtbot, canvas, 3)
    assert len(calls) == 1 and "*.dxf" in calls[0][3] and "DXF (*.dxf)" in calls[0][3]
    (sketch,) = [f for f in session.document.features if f.type_name == "Sketch"]
    assert sketch.name == "Sketch1" and sketch.params["plane"] == {"kind": "origin", "name": "XY"} and len(sketch.params["entities"]) == 11
    assert not session.document.view_only and session.document.path is None
    bar = window.statusBar()
    assert bar.currentMessage().startswith("Inserted 11 entities from r12_bracket.dxf.")
    assert MISSING_UNITS in (bar.toolTip() or bar.currentMessage())  # a message the bar shortens keeps its whole text as the tooltip (B15)
    qtbot.waitUntil(lambda: green_pixels(window, canvas) > 150, timeout=2000)  # the bracket drawn in the Fix green, the view fitted
