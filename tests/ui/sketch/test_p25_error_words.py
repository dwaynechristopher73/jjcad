"""Phase 2.5 item E6a on the real window: the geometry kernel's own text never reaches the screen.

A feature the kernel fails is refused in a plain sentence in the Parameters dialog, under its table and on the status
bar; Export DXF of a curve the kernel cannot turn into a spline says so by the curve's id; a command that fails with a
kernel exception shows the plain sentence in its "Command failed" box. Each failure carries a marker word in place of
OCCT's text, and no sentence on screen holds it or the word OCCT.

QTest clicks and keys, never the real pointer; the words are read from the widgets and judged drawn on the screen's
pixels, as the tests of the same dialogs do.
"""

from __future__ import annotations

from OCP.Geom2dConvert import Geom2dConvert
from OCP.Standard import Standard_Failure
from PySide6.QtWidgets import QMessageBox

from jjcad.api import PluginContext
from jjcad.api.ui import run_safely
from jjcad.core.document import Document
from jjcad.core.registry import registry as global_registry
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.model import Sketch
from jjcad.plugins.sketch.export_tools import COMMAND
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.parameters_panel import EXPR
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


def test_export_dxf_of_a_curve_the_kernel_cannot_write_says_so_by_the_curves_id(window, canvas, session, qtbot, monkeypatch, tmp_path):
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


def test_a_command_that_fails_in_the_kernel_shows_the_plain_sentence_in_its_box(window, canvas, session, qtbot, monkeypatch):
    def fails(_session) -> None:
        raise Standard_Failure(f"BRep_API: {MARKER} command not done")

    PluginContext(global_registry, "test").register_command("test.kernel_fault", "Kernel fault", fails)
    shown: list[tuple[str, str]] = []
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda _parent, title, text: shown.append((title, text))))
    run_safely(session, "test.kernel_fault", window)
    assert shown == [("Command failed", "test.kernel_fault: The geometry kernel could not make the shape.")], shown
