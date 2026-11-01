"""Phase 2 chunk 6 item X8 on the real window: File > Export SVG (a JJ CAD addition; Fusion has none).

QTest clicks on the app bar's Export SVG, the dialog's controls and the save dialog's stub, never the real pointer.
Verdicts: the dialog's rows; the file written, its status-bar words; the file drawn by QtSvg as the sketch's outline
(the rectangle's sides black where the viewBox puts them, the construction line not drawn), so it renders as the same
outline; a cancelled save writes nothing; a sketch with nothing to write is refused in the dialog's message line.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QFileDialog

from jjcad.core.sketch.svg_export import MARGIN_MM
from jjcad.plugins.sketch.export_tools import SVG_COMMAND
from tests.ui.sketch.conftest import LEFT, settle, start_sketch_on_xy
from tests.ui.sketch.test_sketch_chunk4_command_line import grab, lit
from tests.ui.sketch.test_sketch_chunk5_dialog_fit import form_rows
from tests.ui.sketch.test_sketch_window_fits_screen import shown_whole

PX_PER_MM = 8.0


def answer_save(monkeypatch, path: Path | None) -> list[tuple]:
    calls: list[tuple] = []

    def fake(*args, **_kwargs):
        calls.append(args)
        return (str(path), "") if path is not None else ("", "")

    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(fake))
    return calls


def open_export(window, canvas, qtbot):
    button = window.region("app_bar").button(SVG_COMMAND)
    assert button is not None, "File > Export SVG is not on the app bar"
    qtbot.mouseClick(button, LEFT)
    settle(qtbot, canvas, 3)
    dialogs = window.region("command_dialogs")
    assert dialogs.active_command == SVG_COMMAND
    return dialogs.active_widget


def render(path: Path) -> tuple[QImage, tuple[float, float]]:
    """The file drawn by QtSvg at ``PX_PER_MM`` pixels to the millimetre, and its viewBox's corner."""
    renderer = QSvgRenderer(str(path))
    box = renderer.viewBoxF()
    image = QImage(round(box.width() * PX_PER_MM), round(box.height() * PX_PER_MM), QImage.Format.Format_ARGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    renderer.render(painter, QRectF(0, 0, image.width(), image.height()))
    painter.end()
    return image, (box.x(), box.y())


def dark(image: QImage, corner: tuple[float, float], x: float, y: float) -> bool:
    """Is the sketch point (x, y) drawn dark in the rendered file (its Y flipped back, 2 px either way)?"""
    px, py = (x - corner[0]) * PX_PER_MM, (-y - corner[1]) * PX_PER_MM
    return any(
        image.pixelColor(round(px) + dx, round(py) + dy).lightness() < 128
        for dx in range(-2, 3)
        for dy in range(-2, 3)
        if 0 <= round(px) + dx < image.width() and 0 <= round(py) + dy < image.height()
    )


def test_file_export_svg_writes_the_sketch_and_the_file_draws_as_its_outline(window, canvas, session, qtbot, monkeypatch, tmp_path):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    corners = [(0.0, 0.0), (40.0, 0.0), (40.0, 25.0), (0.0, 25.0)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        ed.sketch.add_line(a, b)
    ed.sketch.add_line((0.0, 0.0), (40.0, 25.0), "construction")
    ed.commit("Test geometry")
    settle(qtbot, canvas)
    target = tmp_path / "plate.svg"
    calls = answer_save(monkeypatch, target)
    dialog = open_export(window, canvas, qtbot)
    assert dialog.sketch.currentText() == "Sketch1" and not dialog.construction.isChecked()  # construction left out unless asked
    assert all(shown_whole(window, field) and (label is None or shown_whole(window, label)) for label, field in form_rows(dialog))
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)

    assert len(calls) == 1 and "SVG (*.svg)" in calls[0][3] and calls[0][2].endswith("Sketch1.svg")
    assert window.region("command_dialogs").active_command is None and target.is_file()
    assert window.statusBar().currentMessage() == "Exported Sketch1 to plate.svg: 1 shape (SVG, mm)."  # the four sides one path
    root = ET.parse(target).getroot()
    assert root.get("width") == f"{40 + 2 * MARGIN_MM:g}mm" and root.get("height") == f"{25 + 2 * MARGIN_MM:g}mm"  # true size
    image, corner = render(target)
    assert all(dark(image, corner, x, y) for a, b in zip(corners, corners[1:] + corners[:1]) for x, y in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)))
    assert not dark(image, corner, 20.0, 12.5) and not dark(image, corner, 10.0, 6.25)  # inside: no construction line drawn


def test_a_cancelled_save_writes_nothing_and_a_sketch_with_nothing_to_write_is_refused(window, canvas, session, qtbot, monkeypatch, tmp_path):
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_point((5.0, 5.0))
    ed.commit("Test geometry")
    settle(qtbot, canvas)
    calls = answer_save(monkeypatch, None)
    dialog = open_export(window, canvas, qtbot)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert dialog.message.text() == "Sketch1 has nothing to export with these settings" and not calls  # said before a file is asked for
    qtbot.waitUntil(lambda: lit(grab(window, dialog.message)) > 10, timeout=1000)  # and drawn on the message line
    ed.sketch.add_line((0.0, 0.0), (10.0, 0.0))
    ed.commit("Test geometry")
    monkeypatch.chdir(tmp_path)  # where a file named by nothing would land (X8's review, finding 5)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas)
    assert len(calls) == 1 and window.region("command_dialogs").active_command is None  # the save cancelled: the command ends
    assert not list(tmp_path.iterdir()) and not (window.statusBar().currentMessage() or "").startswith("Exported")


def test_a_file_that_cannot_be_written_keeps_the_dialog_with_the_reason(window, canvas, session, qtbot, monkeypatch, tmp_path):
    """X8's review, finding 6: S139 (6), as X5's Export DXF: the dialog stays for another place, the reason drawn."""
    ed = start_sketch_on_xy(qtbot, canvas, session)
    ed.sketch.add_line((0.0, 0.0), (10.0, 0.0))
    ed.commit("Test geometry")
    settle(qtbot, canvas)
    calls = answer_save(monkeypatch, tmp_path / "missing" / "x.svg")  # a folder that is not there
    dialog = open_export(window, canvas, qtbot)
    qtbot.mouseClick(dialog.ok, LEFT)
    settle(qtbot, canvas, 2)
    assert len(calls) == 1 and window.region("command_dialogs").active_widget is dialog  # the dialog stays
    assert dialog.message.text().startswith("x.svg could not be written: ")
    qtbot.waitUntil(lambda: lit(grab(window, dialog.message)) > 10, timeout=1000)
    assert not (tmp_path / "missing").exists()
