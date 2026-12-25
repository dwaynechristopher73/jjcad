"""Phase 2 chunk 6 item X5 on the real window: Export DXF from the Browser's right-click on a sketch (Fusion's route,
[A8]) and from File > Export DXF on the app bar (a JJ CAD addition), the dialog's Unit, Visible Geometry and version,
the save dialog answered by a stub as the Insert DXF tests answer Open's.

QTest clicks and keys on the Browser's menu, the app bar and the dialog's controls, never the real pointer. Verdicts:
the dialog's rows, OK and Cancel whole and drawn on the screen, R12's note drawn under the version, the status bar's
words, and the file written, read back by the X3 reader.
"""

from __future__ import annotations

import ezdxf
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from jjcad.api import Unit
from jjcad.core.document import Document
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.model import Sketch
from jjcad.plugins.shell.document_settings import set_unit
from jjcad.plugins.sketch.export_tools import COMMAND, NO_SKETCH, SVG_COMMAND
from jjcad.plugins.sketch.feature import SketchFeature
from tests.golden.sketch.offset_shapes import bracket, card_holder
from tests.ui.sketch.conftest import LEFT, choose_in_list, settle
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
from tests.ui.sketch.test_sketch_chunk5_dialog_fit import form_rows, words_drawn
from tests.ui.sketch.test_sketch_window_fits_screen import shown_whole


def two_sketches(session) -> None:
    """Sketch1 the bracket; Sketch2 the card holder, a point in it and a construction line under it; Sketch3 a
    construction line alone."""
    document = Document()
    first, second, third = Sketch(), Sketch(), Sketch()
    bracket(first)
    card_holder(second)
    second.add_point((45.0, 27.5))
    second.add_line((0, -10), (90, -10), "construction")
    third.add_line((0, 0), (20, 0), "construction")
    for name, sketch in (("Sketch1", first), ("Sketch2", second), ("Sketch3", third)):
        document.add_feature(SketchFeature(name, sketch.to_params()))
    document.regenerate()
    session.set_document(document)


def answer_save(monkeypatch, path) -> list[tuple]:
    calls: list[tuple] = []

    def fake(*args, **_kwargs):
        calls.append(args)
        return (str(path) if path else ""), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(fake))
    return calls


def pick_next(qtbot, combo, text: str) -> None:
    """The next entry picked from the open list (B17, ``choose_in_list``)."""
    assert combo.itemText(combo.currentIndex() + 1) == text
    choose_in_list(qtbot, combo, text)


def tick(qtbot, box) -> None:
    """A click on the check box's mark (its row is the dialog's width; the middle of it is past a short label)."""
    qtbot.mouseClick(box, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(8, box.height() // 2))


def lit_under(window, widget, height: int = 40) -> int:
    """Text pixels on the screen in the band ``height`` px tall under ``widget``, as wide as its dialog."""
    dialog = widget.parentWidget()
    screen = window.screen() or QApplication.primaryScreen()
    left = dialog.mapTo(window, QPoint(0, 0)).x()
    top = widget.mapTo(window, QPoint(0, widget.height())).y()
    return lit(screen.grabWindow(window.winId(), left, top, dialog.width(), height).toImage())


def cut_off(window, dialog) -> list[str]:
    """The rows, OK and Cancel not whole on the screen or not drawn."""
    cut = []
    for label, field in form_rows(dialog):
        widgets = [w for w in (label, field) if w is not None]
        if not all(shown_whole(window, w) for w in widgets) or not all(words_drawn(window, w) for w in widgets):
            cut.append(label.text() if label else field.objectName())
    return cut + [b.text() for b in (dialog.ok, dialog.cancel_button) if not (shown_whole(window, b) and lit(grab(window, b)) > 10)]


def test_the_browsers_export_dxf_on_a_sketch_opens_fusions_dialog_for_it_and_writes_what_reads_back(window, canvas, session, qtbot, monkeypatch, tmp_path):
    two_sketches(session)
    settle(qtbot, canvas, 3)
    browser = window.region("browser")
    rect = browser.tree.visualItemRect(browser.sketch_item("Sketch2"))
    browser.tree.customContextMenuRequested.emit(rect.center())
    menu = browser.context_menu
    assert [a.text() for a in menu.actions()] == ["Edit Sketch", "Show Dimensions", "Export DXF"]
    qtbot.waitUntil(lambda: menu.isVisible(), timeout=2000)
    qtbot.mouseClick(menu, LEFT, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(menu.actions()[2]).center())
    settle(qtbot, canvas, 3)

    panel = window.region("command_dialogs")
    assert panel.active_command == COMMAND
    dialog = panel.active_widget
    assert dialog.sketch.currentText() == "Sketch2" and dialog.unit.currentText() == "mm"  # the right-clicked sketch; the design's unit [A8]
    assert dialog.sketch not in [field for _label, field in form_rows(dialog)]  # no Sketch row on Fusion's route
    assert [(b.text(), b.isChecked(), b.isEnabled()) for b in (dialog.points, dialog.projected, dialog.construction)] == [
        ("Points", True, True),
        ("Projected Geometry", True, False),
        ("Construction Geometry", True, True),
    ]  # DX10; projected is Phase 4
    assert dialog.version.currentText() == "R2010" and lit_under(window, dialog.version) == 0  # no R12 note
    try:
        qtbot.waitUntil(lambda: not cut_off(window, dialog), timeout=2000)
    except Exception:  # noqa: BLE001 - pytest-qt's TimeoutError: say what stayed cut off
        raise AssertionError(f"cut off or not drawn: {cut_off(window, dialog)}") from None

    target = tmp_path / "holder.dxf"
    calls = answer_save(monkeypatch, target)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert len(calls) == 1 and calls[0][1] == "Export DXF" and calls[0][2].endswith("Sketch2.dxf") and calls[0][3] == "DXF (*.dxf)"
    assert panel.active_widget is None
    drawing = read_dxf(target)
    assert drawing.unit == "mm" and sorted(drawing.layers) == ["0"] * 11 + ["Construction"]  # the card holder's ten pieces, the point, the construction line
    assert [e.at for e in drawing.entities if e.type == "point"] == [pytest.approx((45.0, 27.5))]
    message = window.statusBar().currentMessage()
    assert message == "Exported Sketch2 to holder.dxf: 3 entities (R2010, mm)."
    qtbot.waitUntil(lambda: lit(grab(window, window.statusBar())) > 30, timeout=1000)  # the words drawn


def test_file_export_dxf_in_an_inch_design_writes_r12_in_inches_without_construction_and_says_r12_has_no_units(
    window, canvas, session, qtbot, monkeypatch, tmp_path
):
    two_sketches(session)
    set_unit(session, Unit.INCH)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(window.region("app_bar").button(COMMAND), LEFT)
    settle(qtbot, canvas, 3)
    dialog = window.region("command_dialogs").active_widget
    assert dialog.sketch.currentText() == "Sketch1" and dialog.unit.currentText() == "in"  # nothing selected: the first; the design's unit
    pick_next(qtbot, dialog.sketch, "Sketch2")
    pick_next(qtbot, dialog.version, "R12")
    assert "R12 carries no units: the numbers are in inches." in dialog.note.text()
    qtbot.waitUntil(lambda: lit_under(window, dialog.version) > 30, timeout=2000)  # the note drawn under the version
    assert not cut_off(window, dialog)
    for box in (dialog.points, dialog.construction):
        tick(qtbot, box)
    assert not dialog.points.isChecked() and not dialog.construction.isChecked()

    answer_save(monkeypatch, tmp_path / "holder12")  # a name typed with no extension
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    doc = ezdxf.readfile(tmp_path / "holder12.dxf")
    assert doc.dxfversion == "AC1009" and "$INSUNITS" not in doc.header  # R12
    (outline,) = list(doc.modelspace())  # the card holder as one 2D POLYLINE; the point and the construction line left out
    assert outline.dxftype() == "POLYLINE" and max(v.dxf.location.x for v in outline.vertices) == pytest.approx(90 / 25.4, abs=1e-12)
    assert window.statusBar().currentMessage() == "Exported Sketch2 to holder12.dxf: 1 entity (R12, in)."


def test_export_dxf_with_no_sketch_says_why_and_a_cancelled_save_ends_the_command_writing_nothing(window, canvas, session, qtbot, monkeypatch, tmp_path):
    settle(qtbot, canvas)
    button = window.region("app_bar").button(COMMAND)
    qtbot.mouseClick(button, LEFT)
    settle(qtbot, canvas)
    assert window.region("command_dialogs").active_widget is None
    assert window.statusBar().currentMessage() == NO_SKETCH
    two_sketches(session)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(button, LEFT)
    settle(qtbot, canvas, 3)
    dialog = window.region("command_dialogs").active_widget
    calls = answer_save(monkeypatch, None)  # the save dialog cancelled
    monkeypatch.chdir(tmp_path)  # where a file named by nothing would land
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 3)
    assert len(calls) == 1 and window.region("command_dialogs").active_widget is None  # the command ended, as Fusion's does
    assert not list(tmp_path.iterdir()) and not window.statusBar().currentMessage().startswith("Exported")


@pytest.mark.parametrize("command", [COMMAND, SVG_COMMAND])
@pytest.mark.parametrize("where", ["dialog", "canvas", "strip"])
def test_esc_closes_export_dxf_and_export_svg_wherever_the_keyboard_is_writing_nothing(window, canvas, session, qtbot, monkeypatch, tmp_path, command, where):
    """X17 (the explore pass's finding 8; FUSION-REFERENCE section 11, Esc ends the command): Esc after a click inside
    the dialog, on the canvas or in the command line closes it (the strip, X17's review); no save dialog, no file,
    nothing said as exported."""
    from tests.ui.sketch.test_sketch_chunk4_command_line import strip, turn_on

    two_sketches(session)
    settle(qtbot, canvas, 3)
    if where == "strip":
        turn_on(window, qtbot)
        settle(qtbot, canvas)
    calls = answer_save(monkeypatch, tmp_path / "never")
    qtbot.mouseClick(window.region("app_bar").button(command), LEFT)
    settle(qtbot, canvas, 3)
    panel = window.region("command_dialogs")
    assert panel.active_command == command
    dialog = panel.active_widget
    if where == "dialog":
        qtbot.mouseClick(dialog, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(dialog.width() - 6, 4))  # a click inside the dialog, on no control
    elif where == "strip":
        field = strip(window).field
        qtbot.mouseClick(field, LEFT)  # the command line takes the keyboard
        qtbot.waitUntil(lambda: QApplication.focusWidget() is field, timeout=1000)
    else:
        qtbot.mouseClick(canvas, LEFT, Qt.KeyboardModifier.NoModifier, QPoint(30, 30))
        settle(qtbot, canvas)
    QTest.keyClick(QApplication.focusWidget() or window, Qt.Key.Key_Escape)
    settle(qtbot, canvas, 3)
    assert panel.active_widget is None, f"the dialog stayed open (Esc on {QApplication.focusWidget()})"
    assert calls == [] and not list(tmp_path.iterdir()) and not window.statusBar().currentMessage().startswith("Exported")


@pytest.mark.parametrize("command, label", [(COMMAND, "Export DXF"), (SVG_COMMAND, "Export SVG")], ids=["Export DXF", "Export SVG"])
def test_an_export_given_the_designs_own_file_says_so_in_the_dialog_and_writes_nothing(window, canvas, session, qtbot, monkeypatch, tmp_path, command, label):
    """Item E8d (decision 643 (c)): the save dialog's own "replace it?" was answered yes and the design is still there."""
    two_sketches(session)
    path = tmp_path / "part.jjcad"
    session.save(path)
    whole = path.read_bytes()
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(window.region("app_bar").button(command), LEFT)
    settle(qtbot, canvas, 3)
    panel = window.region("command_dialogs")
    dialog = panel.active_widget
    calls = answer_save(monkeypatch, path)
    before = lit(grab(window, dialog.message))
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 2)
    assert len(calls) == 1 and panel.active_widget is dialog  # it stays, for another name
    assert dialog.message.text() == f"{label} writes a drawing: part.jjcad is this design's own file. Give the drawing another name."
    qtbot.waitUntil(lambda: lit(grab(window, dialog.message)) > before + 100, timeout=1000)  # the sentence drawn
    assert path.read_bytes() == whole and [p.name for p in tmp_path.iterdir()] == ["part.jjcad"]


def test_nothing_to_export_is_said_before_the_save_dialog_and_a_file_that_cannot_be_written_keeps_the_dialog(
    window, canvas, session, qtbot, monkeypatch, tmp_path
):
    two_sketches(session)
    settle(qtbot, canvas, 3)
    qtbot.mouseClick(window.region("app_bar").button(COMMAND), LEFT)
    settle(qtbot, canvas, 3)
    panel = window.region("command_dialogs")
    dialog = panel.active_widget
    pick_next(qtbot, dialog.sketch, "Sketch2")
    pick_next(qtbot, dialog.sketch, "Sketch3")  # a construction line alone
    tick(qtbot, dialog.construction)
    calls = answer_save(monkeypatch, tmp_path / "missing" / "x.dxf")  # a folder that is not there
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 2)
    assert calls == [] and panel.active_widget is dialog  # refused before a file is asked for
    assert dialog.message.text() == "Sketch3 has nothing to export with these settings"
    qtbot.waitUntil(lambda: lit(grab(window, dialog.message)) > 10, timeout=1000)
    tick(qtbot, dialog.construction)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 2)
    assert len(calls) == 1 and panel.active_widget is dialog  # the dialog stays for another place
    assert dialog.message.text().startswith("x.dxf could not be written: ")
    qtbot.waitUntil(lambda: lit(grab(window, dialog.message)) > 10, timeout=1000)
    assert not (tmp_path / "missing").exists()
