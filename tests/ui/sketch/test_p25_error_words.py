"""Phase 2.5 item E6a on the real window: the geometry kernel's own text never reaches the screen.

A feature the kernel fails is refused in a plain sentence in the Parameters dialog, under its table and on the status
bar; Export DXF of a curve the kernel cannot turn into a spline says so by the curve's id; the canvas's label for a view the kernel cannot start holds
no kernel text; a command that fails in the kernel shows the plain sentence in its "Command failed" box; a refusal of
the Browser's Show Dimensions reaches the status bar. Each kernel failure carries a marker
word in place of OCCT's text, and no sentence on screen holds it or the word OCCT.

QTest clicks and keys, never the real pointer; the words are read from the widgets and, in the dialogs and on the
status bar, judged drawn on the screen's pixels, as the tests of the same dialogs do. The view's label is read from
the widget alone: the view that fails to start is built by the test, outside the window.
"""

from __future__ import annotations

from OCP.Geom2dConvert import Geom2dConvert
from OCP.Standard import Standard_Failure
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox

from jjcad.core.document import Document
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Sketch
from jjcad.plugins.sketch.export_tools import COMMAND
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.parameters_panel import EXPR
from jjcad.ui.viewer import scene as scene_module
from jjcad.ui.viewer.widget import ViewerWidget
from tests.ui.sketch.conftest import LEFT, full_status, settle
from tests.ui.sketch.test_chunk6b_parameters_dialog import open_dialog
from tests.ui.sketch.test_chunk6b_status_words import grab
from tests.ui.sketch.test_export_dxf import answer_save
from tests.ui.sketch.test_sketch_chunk3_parameters import cell_text, panel, replace_cell
from tests.ui.sketch.test_sketch_chunk4_command_line import lit
from tests.unit.test_errors import MARKER, breaking_document

KERNEL_WORDS = "Breaks1 could not be rebuilt: the geometry kernel could not make its shape."


def test_a_feature_the_kernel_fails_is_refused_in_plain_words_in_the_parameters_dialog(window, canvas, session, qtbot):
    session.set_document(breaking_document())  # the parameter L at 5 and Breaks1, which the kernel fails once L passes 10
    settle(qtbot, canvas, 3)
    open_dialog(window, canvas, qtbot, "solid")
    p = panel(window)
    quiet = grab(window, p.message)
    replace_cell(qtbot, window, "user", "L", EXPR, "20")
    settle(qtbot, canvas)
    said = full_status(window)
    assert said == f"L cannot be 20 mm: {KERNEL_WORDS}", said
    assert MARKER not in said and "OCCT" not in said and "BRep" not in said
    assert p.message.text() == said, p.message.text()
    qtbot.waitUntil(lambda: grab(window, p.message) != quiet, timeout=1000)  # the words drawn under the table
    assert cell_text(window, "user", "L", EXPR) == "5 mm" and session.document.parameters["L"]["value"] == 5.0  # refused whole
    assert not session.undo.can_undo


def test_export_dxf_of_a_curve_the_kernel_cannot_write_says_so_by_the_curves_id(window, canvas, session, qtbot, monkeypatch, tmp_path, caplog):
    document, sketch = Document(), Sketch()
    spline = make_spline(sketch, [(0, 0), (10, 5), (20, -3), (30, 4)])
    document.add_feature(SketchFeature("Sketch1", sketch.to_params()))
    document.regenerate()
    session.set_document(document)
    settle(qtbot, canvas, 3)

    def refuse(_curve):
        raise Standard_Failure(f"Geom2dConvert: {MARKER} conversion not done")

    monkeypatch.setattr(Geom2dConvert, "CurveToBSplineCurve_s", staticmethod(refuse))
    qtbot.mouseClick(window.region("app_bar").button(COMMAND), LEFT)
    settle(qtbot, canvas, 3)
    area = window.region("command_dialogs")
    dialog = area.active_widget
    calls = answer_save(monkeypatch, tmp_path / "x.dxf")
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 2)
    said = dialog.message.text()
    assert said == f"{spline.id} cannot be written: its curve could not be turned into a spline", said
    assert MARKER not in said and "OCCT" not in said and "Geom2dConvert" not in said
    qtbot.waitUntil(lambda: lit(grab(window, dialog.message)) > 10, timeout=1000)  # drawn in the dialog
    assert area.active_widget is dialog and calls == [] and not list(tmp_path.iterdir())  # refused before a file is asked for
    assert MARKER in caplog.text  # the kernel's own words are in the log (the review's major 3)


def test_show_dimensions_refused_from_the_browsers_menu_says_why_on_the_status_bar(window, canvas, session, qtbot):
    """E6a's review, blocker 1: the Browser's handler named a parameter as the function that words a caught exception,
    so a refusal there raised a TypeError inside the handler and nothing was said."""
    document, sketch = Document(), Sketch()
    sketch.add_line((0, 0), (30, 0))
    document.add_feature(SketchFeature("Sketch1", sketch.to_params()))
    document.regenerate()
    session.set_document(document)
    settle(qtbot, canvas, 3)
    browser = window.region("browser")
    rect = browser.tree.visualItemRect(browser.sketch_item("Sketch1"))
    browser.tree.customContextMenuRequested.emit(rect.center())
    menu = browser.context_menu
    qtbot.waitUntil(lambda: menu.isVisible(), timeout=2000)
    assert menu.actions()[1].text() == "Show Dimensions"
    assert session.execute("feature.delete", {"name": "Sketch1"}).ok  # the sketch goes while its menu is open: the command has nothing to act on
    quiet = grab(window, window.statusBar())
    qtbot.mouseClick(menu, LEFT, Qt.KeyboardModifier.NoModifier, menu.actionGeometry(menu.actions()[1]).center())
    settle(qtbot, canvas, 2)
    assert full_status(window) == "There is no sketch called Sketch1", full_status(window)
    qtbot.waitUntil(lambda: grab(window, window.statusBar()) != quiet, timeout=1000)  # the words drawn on the bar


def test_a_view_the_kernel_cannot_start_says_so_without_the_kernels_text(session, qtbot, monkeypatch, caplog):
    """E6a's review, major 6: the canvas's "3D view unavailable" label carried OCCT's own text after the sentence."""

    def refuse(*_args):
        raise Standard_Failure(f"OpenGl_GraphicDriver: {MARKER} no display")

    monkeypatch.setattr(scene_module, "OpenGl_GraphicDriver", refuse)
    view = ViewerWidget(session)
    qtbot.addWidget(view)
    label = view.findChild(QLabel, "canvas_error")
    assert label is not None and label.text() == "3D view unavailable\nCannot start the OpenGL driver", label.text() if label else None
    assert MARKER in caplog.text  # the kernel's own words are in the log


def test_a_command_that_fails_in_the_kernel_shows_the_plain_sentence_in_its_box(window, canvas, session, qtbot, monkeypatch, caplog):
    """F6 (Fit) with a view the kernel fails: the real "Command failed" box, read where it stands on the screen and
    closed by a click on its OK (E6a's review, major 5)."""

    def refuse(*_args, **_kwargs):
        raise Standard_Failure(f"V3d_View: {MARKER} fit not done")

    monkeypatch.setattr(canvas, "fit", refuse)
    seen: list[tuple[str, str, int]] = []

    def attempt(tries: int = 0) -> None:
        box = QApplication.activeModalWidget()
        if not isinstance(box, QMessageBox):
            if tries < 200:
                QTimer.singleShot(25, lambda: attempt(tries + 1))
            return
        QApplication.processEvents()
        drawn = lit(QGuiApplication.primaryScreen().grabWindow(box.winId()).toImage())
        seen.append((box.windowTitle(), box.text(), drawn))
        qtbot.mouseClick(box.button(QMessageBox.StandardButton.Ok), LEFT)

    QTimer.singleShot(0, attempt)
    QTest.keyClick(window, Qt.Key.Key_F6)
    assert len(seen) == 1, seen
    title, said, drawn = seen[0]
    assert (title, said) == ("Command failed", "view.fit: The geometry kernel could not make the shape."), seen
    assert drawn > 50, f"the box's words are not drawn on the screen ({drawn} lit pixels)"
    assert MARKER in caplog.text and QApplication.activeModalWidget() is None  # the kernel's words in the log; the box closed
