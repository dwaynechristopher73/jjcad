"""Export DXF (Phase 2 chunk 6 item X5; the SPEC's X5; Confirm row DX10).

Fusion's route, from Autodesk's help ([A8] in ``docs/research/chunk-6-dxf-svg-spec.md`` section 1): right-click the
sketch's name in the Browser and choose Export DXF; the Export DXF setting dialog takes a unit ("The design's active
unit type is the default for the exported DXF.") and, under Visible Geometry, Points, Projected Geometry and
Construction Geometry; OK opens the Export DXF save dialog, where the file is named and placed. The three boxes start
ticked, the API's defaults ([A9], DX10); nothing in a sketch is projected until Phase 4, so Projected Geometry is
shown ticked and inert. JJ CAD additions, labelled in the SPEC's section 5: File > Export DXF on the app bar (Fusion's
File > Export is the 3D model), with the sketch chosen in the dialog; the version, R2010 or R12, R12 saying it
carries no units; construction geometry on its own layer and polyline chains (``core.sketch.dxf_export``).

When the save dialog is cancelled the command ends, as Fusion's two steps are one command; a file that cannot be
written keeps the dialog open with the reason, so another place can be chosen.

Export SVG (item X8, a JJ CAD addition: Fusion has none [A10]) is File > Export SVG beside it, the same two steps: the
sketch and Construction Geometry (unticked: the SPEC's X8 leaves construction out unless asked), then the save dialog;
the file is ``core.sketch.svg_export``'s (S139).

Each dialog is the collector (Phase 2.5 item E5f): its OK and the save dialog gather the values, and the typed
``sketch.export_dxf`` or ``sketch.export_svg`` (``file_ops``, class ``external``) writes the file. The save dialog's own
question about a file already there is the class's question, asked once (decision 307 (b)).
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from jjcad.core.sketch.dxf_export import UNITS, VERSIONS, DxfExportOptions, dxf_drawing
from jjcad.core.errors import plain_words
from jjcad.core.sketch.imported import UNIT_NAMES
from jjcad.core.sketch.model import SketchError
from jjcad.core.sketch.svg_export import SvgExportOptions, svg_text
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.file_ops import NO_SKETCH, sketch_to_write
from jjcad.plugins.sketch.mirror_tools import ROW_SPACING, MessageLabel
from jjcad.ui.theme import COMPACT_ROWS_PROPERTY

COMMAND = "sketch.export_dxf"
NAME = "export_dxf"


def export_dxf(session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to choose from."""
    raise RuntimeError("Export DXF needs the window's Command panel")


def can_export(session):
    return True if any(isinstance(f, SketchFeature) for f in session.document.features) else NO_SKETCH


def r12_note(unit: str) -> str:
    return f"R12 carries no units: the numbers are in {UNIT_NAMES.get(unit, unit)}. Ellipses, splines and text curves become polylines within 0.1 mm."


def preselected_sketch(session, names: list[str]) -> str | None:
    """The sketch being edited, else the one sketch selected in the Browser, else the first."""
    editor = session.active_sketch if session.mode == "sketch" else None
    if editor is not None:
        return editor.feature.name
    chosen = [s[len("sketch:") :] for s in session.selection if s.startswith("sketch:")]
    return chosen[0] if len(chosen) == 1 else (names[0] if names else None)


def _status(session, text: str) -> None:
    bar = getattr(session.ui, "statusBar", None)
    if callable(bar):
        bar().showMessage(text)


class ExportDxfDialog(QWidget):
    """Export DXF in the Command panel: the sketch, the unit, Visible Geometry, the version; OK, then the save dialog."""

    def __init__(self, session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName(f"{NAME}_dialog")
        self.setProperty(COMPACT_ROWS_PROPERTY, True)  # the 24 px pitch (decision 62)
        self.session = session
        self.region = parent
        self._done = False
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        form = self.form = QFormLayout()
        form.setVerticalSpacing(ROW_SPACING)
        column.addLayout(form)
        self.sketch = QComboBox(self)
        self.sketch.setObjectName(f"{NAME}_sketch")
        self.sketch.setToolTip("The sketch to export")
        names = [f.name for f in session.document.features if isinstance(f, SketchFeature)]
        self.sketch.addItems(names)
        preselected = preselected_sketch(session, names)
        self.sketch.setCurrentIndex(names.index(preselected) if preselected in names else 0)
        form.addRow("Sketch", self.sketch)
        self.unit = QComboBox(self)
        self.unit.setObjectName(f"{NAME}_unit")
        self.unit.setToolTip("The unit the DXF's numbers are written in: the design's unit to start with")
        for unit in UNITS:
            self.unit.addItem(unit, unit)
        self.unit.setCurrentIndex(max(0, self.unit.findData(session.document.display_unit.value)))
        self.unit.currentIndexChanged.connect(lambda _index: self._show_note())
        form.addRow("Unit", self.unit)
        heading = QLabel("Visible Geometry", self)
        heading.setObjectName(f"{NAME}_visible")
        form.addRow(heading)
        self.points = self._box("points", "Points", "Write the sketch's points")
        self.projected = self._box("projected", "Projected Geometry", "Projected geometry comes with Phase 4: nothing in a sketch is projected yet")
        self.projected.setEnabled(False)
        self.construction = self._box("construction", "Construction Geometry", "Write construction geometry, on its own layer named Construction")
        self.version = QComboBox(self)
        self.version.setObjectName(f"{NAME}_version")
        self.version.setToolTip("R2010 keeps ellipses, splines and the unit; R12 is read by older programs")
        self.version.addItems(list(VERSIONS))
        self.version.currentIndexChanged.connect(lambda _index: self._show_note())
        form.addRow("Version", self.version)
        self.note = QLabel("", self)
        self.note.setObjectName(f"{NAME}_r12_note")
        self.note.setWordWrap(True)
        self.note.hide()
        form.addRow(self.note)
        # the message line, OK and Cancel under the scrolling part of the Command panel (API 1.9 ``button_row``, decision 63)
        self.button_row = QWidget(self)
        self.button_row.setObjectName(f"{NAME}_buttons")
        footer = QVBoxLayout(self.button_row)
        footer.setContentsMargins(8, 6, 8, 8)
        self.message = MessageLabel(self.button_row)
        self.message.setObjectName(f"{NAME}_message")
        footer.addWidget(self.message)
        buttons = QHBoxLayout()
        footer.addLayout(buttons)
        buttons.addStretch(1)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName(f"{NAME}_ok")
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName(f"{NAME}_cancel")
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.ok)
        buttons.addWidget(self.cancel_button)
        column.addWidget(self.button_row)
        column.addStretch(1)
        close = getattr(parent, "close_button", None)
        if close is not None:
            close.clicked.connect(self._closed_by_panel)  # the panel's x: the same as Cancel
        self._show_note()

    def _box(self, name: str, text: str, tooltip: str) -> QCheckBox:
        box = QCheckBox(text, self)
        box.setObjectName(f"{NAME}_{name}")
        box.setToolTip(tooltip)
        box.setChecked(True)  # the API's defaults ([A9], DX10)
        self.form.addRow(box)
        return box

    def select_sketch(self, name: str) -> None:
        """The Browser's route: the sketch right-clicked, and no Sketch row, as Fusion's dialog has none ([A8])."""
        index = self.sketch.findText(name)
        if index >= 0:
            self.sketch.setCurrentIndex(index)
            self.form.setRowVisible(self.sketch, False)

    def _show_note(self) -> None:
        r12 = self.version.currentText() == "R12"
        self.note.setText(r12_note(self.unit.currentData()) if r12 else "")
        self.note.setVisible(r12)
        refit = getattr(self.window(), "refit_command_dialog", None)
        if callable(refit) and self.isVisible():  # the note made the dialog taller: the column gives it room again
            refit()

    def options(self) -> DxfExportOptions:
        return DxfExportOptions(
            unit=self.unit.currentData(),
            version=self.version.currentText(),
            points=self.points.isChecked(),
            projected=self.projected.isChecked(),
            construction=self.construction.isChecked(),
        )

    # -- OK and Cancel --------------------------------------------------------------------------------------------
    def accept(self) -> None:
        name = self.sketch.currentText()
        if not name:
            self.message.setText(NO_SKETCH)
            return
        options = self.options()
        try:  # nothing to write, or a letter that cannot be built, is said before a file is asked for
            doc, count = dxf_drawing(sketch_to_write(self.session, name), options, name)
        except SketchError as exc:
            self.message.setText(plain_words(exc))  # a curve the kernel refused: its own words go to the log
            return
        document_path = getattr(self.session.document, "path", None)
        folder = Path(document_path).parent if document_path else Path.home()
        path, _ = QFileDialog.getSaveFileName(self, "Export DXF", str(folder / f"{name}.dxf"), "DXF (*.dxf)")
        if not path:
            self.close_quietly()  # the save dialog cancelled: the command ends, as Fusion's does
            return
        if not Path(path).suffix:  # a name typed with another extension is kept as typed, as the save dialog showed it
            path += ".dxf"
        values = {"sketch": name, "path": path, "unit": options.unit, "version": options.version, "points": options.points,
                  "projected": options.projected, "construction": options.construction}  # fmt: skip
        try:  # the save dialog asked about a file already there: the class's question is not asked again
            done = self.session.invoke(COMMAND, values, asked=True)
        except Exception as exc:  # noqa: BLE001 - the file could not be written: the dialog stays for another place
            self.message.setText(plain_words(exc))
            return
        self.close_quietly()
        if done is not None:
            _status(self.session, done["message"])

    def reject(self) -> None:
        self.close_quietly()

    def _closed_by_panel(self) -> None:
        self._done = True

    def close_quietly(self) -> None:
        if self._done:
            return
        self._done = True
        close = getattr(self.region, "close_command", None)
        if callable(close) and getattr(self.region, "active_widget", None) is self:
            close()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)


def export_dxf_dialog(session, parent: QWidget | None = None) -> ExportDxfDialog:
    return ExportDxfDialog(session, parent)


SVG_COMMAND = "sketch.export_svg"
SVG_NAME = "export_svg"


def export_svg(session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to choose from."""
    raise RuntimeError("Export SVG needs the window's Command panel")


class ExportSvgDialog(QWidget):
    """Export SVG in the Command panel (chunk 6 item X8, a JJ CAD addition: Fusion has none [A10]): the sketch and
    Construction Geometry, unticked (the SPEC's X8); OK, then the save dialog, as Export DXF's two steps."""

    def __init__(self, session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName(f"{SVG_NAME}_dialog")
        self.setProperty(COMPACT_ROWS_PROPERTY, True)  # the 24 px pitch (decision 62)
        self.session = session
        self.region = parent
        self._done = False
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        form = self.form = QFormLayout()
        form.setVerticalSpacing(ROW_SPACING)
        column.addLayout(form)
        self.sketch = QComboBox(self)
        self.sketch.setObjectName(f"{SVG_NAME}_sketch")
        self.sketch.setToolTip("The sketch to export")
        names = [f.name for f in session.document.features if isinstance(f, SketchFeature)]
        self.sketch.addItems(names)
        preselected = preselected_sketch(session, names)
        self.sketch.setCurrentIndex(names.index(preselected) if preselected in names else 0)
        form.addRow("Sketch", self.sketch)
        self.construction = QCheckBox("Construction Geometry", self)
        self.construction.setObjectName(f"{SVG_NAME}_construction")
        self.construction.setToolTip("Write construction geometry too, dashed, in its own layer named Construction; points are never written (an SVG has no point)")
        form.addRow(self.construction)
        # the message line, OK and Cancel under the scrolling part of the Command panel (API 1.9 ``button_row``, decision 63)
        self.button_row = QWidget(self)
        self.button_row.setObjectName(f"{SVG_NAME}_buttons")
        footer = QVBoxLayout(self.button_row)
        footer.setContentsMargins(8, 6, 8, 8)
        self.message = MessageLabel(self.button_row)
        self.message.setObjectName(f"{SVG_NAME}_message")
        footer.addWidget(self.message)
        buttons = QHBoxLayout()
        footer.addLayout(buttons)
        buttons.addStretch(1)
        self.ok = QPushButton("OK", self.button_row)
        self.ok.setObjectName(f"{SVG_NAME}_ok")
        self.ok.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Cancel", self.button_row)
        self.cancel_button.setObjectName(f"{SVG_NAME}_cancel")
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.ok)
        buttons.addWidget(self.cancel_button)
        column.addWidget(self.button_row)
        column.addStretch(1)
        close = getattr(parent, "close_button", None)
        if close is not None:
            close.clicked.connect(self._closed_by_panel)  # the panel's x: the same as Cancel

    def accept(self) -> None:
        name = self.sketch.currentText()
        if not name:
            self.message.setText(NO_SKETCH)
            return
        options = SvgExportOptions(construction=self.construction.isChecked())
        try:  # nothing to write, or a letter that cannot be built, is said before a file is asked for
            text, count = svg_text(sketch_to_write(self.session, name), options, name)
        except SketchError as exc:
            self.message.setText(plain_words(exc))  # a curve the kernel refused: its own words go to the log
            return
        document_path = getattr(self.session.document, "path", None)
        folder = Path(document_path).parent if document_path else Path.home()
        path, _ = QFileDialog.getSaveFileName(self, "Export SVG", str(folder / f"{name}.svg"), "SVG (*.svg)")
        if not path:
            self.close_quietly()  # the save dialog cancelled: the command ends, as Export DXF's does
            return
        if not Path(path).suffix:
            path += ".svg"
        try:  # the save dialog asked about a file already there: the class's question is not asked again
            done = self.session.invoke(SVG_COMMAND, {"sketch": name, "path": path, "construction": options.construction}, asked=True)
        except Exception as exc:  # noqa: BLE001 - the file could not be written: the dialog stays for another place
            self.message.setText(plain_words(exc))
            return
        self.close_quietly()
        if done is not None:
            _status(self.session, done["message"])

    def reject(self) -> None:
        self.close_quietly()

    def _closed_by_panel(self) -> None:
        self._done = True

    def close_quietly(self) -> None:
        if self._done:
            return
        self._done = True
        close = getattr(self.region, "close_command", None)
        if callable(close) and getattr(self.region, "active_widget", None) is self:
            close()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)


def export_svg_dialog(session, parent: QWidget | None = None) -> ExportSvgDialog:
    return ExportSvgDialog(session, parent)
