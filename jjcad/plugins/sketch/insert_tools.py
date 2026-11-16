"""Insert DXF (Phase 2 chunk 6 item X4; the SPEC's X4; Confirm rows DX1 and DX8).

Fusion's dialog, from Autodesk's help ([A2] [A3] [A5] in ``docs/research/chunk-6-dxf-svg-spec.md`` section 1): the
plane or sketch ("If a sketch is active and the Insert Mode is set to Single Sketch then the active sketch is selected
automatically"; otherwise a click on an origin plane or a planar face), the DXF file, Insert Mode (Single Sketch puts
the ticked layers in one sketch, One Sketch per Layer makes a sketch per layer named after it), Units ("Specify the
units to scale the imported DXF", with "The selected DXF file does not contain units information. The design's units
will be used." when the file names none), X and Y Distance (the DXF origin lands on the sketch origin moved by them;
"Positive values move geometry above the origin" for Y), and the layer list, "All layers are checked by default".
No rotation (DX8). Single Sketch is the default mode (DX1). On OK the geometry arrives fixed with its ends joined
(X3) as one undo step and the view fits it (the API's ``isViewFit`` "defaults to true", [A4]); the skipped items and
the count inserted go to the status bar (a JJ CAD addition). With a sketch active, One Sketch per Layer finishes it
and puts the new sketches on its plane (no Autodesk page says; a hands-on confirm step, S123).

Before OK the drawing is shown on the canvas (chunk 6b item N30, KG23; [A3] step 3, the file chosen: "The DXF displays
in the canvas and the DXF origin is placed at the sketch origin."; step 5: "Click OK to insert."). Built to Insert
SVG's pattern: a sketch tool holds the preview in the active sketch; with no sketch active the picked plane gets a
sketch for it once the file is chosen, which OK replaces with the inserted sketches as one step and Cancel, Esc or the
panel's close take away again with no step left (``Session.withdraw``, DX23). That sketch is a provisional step
(``Command.provisional``, chunk 6b item F19): taking it away gives back the redo list its making cleared, and a
design saved while the dialog is open holds no such sketch. What Autodesk's page does not say is
Confirm row U108: the shown drawing follows Units, X Distance, Y Distance and the ticked layers as they change (it is
what OK would insert), and it has no manipulator ([A3] names none; no rotation, DX8).

File > Open takes a ``.dxf`` too (``register_file_opener``, API 1.11): a new document with one sketch on XY holding
every layer, in the file's unit or else the new document's (DX1's second half).
"""

from __future__ import annotations

import logging
from pathlib import Path

from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from jjcad.core.commands import AddFeature, AddFeatures, RemoveFeature
from jjcad.core.document import Document
from jjcad.core.expressions import Quantity, evaluate
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import UNIT_MM, UNIT_NAMES, ImportedDrawing, ImportFileError, place
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.transform import Similarity, transformed
from jjcad.plugins.sketch import controller as ctl
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.insert_display import Display, ViewFit
from jjcad.plugins.sketch.mirror_tools import ROW_SPACING, MessageLabel
from jjcad.plugins.sketch.tools import SketchTool
from jjcad.ui.theme import COMPACT_ROWS_PROPERTY

log = logging.getLogger(__name__)

COMMAND = "sketch.insert_dxf"
OPENER = "dxf"
NAME = "insert_dxf"
SINGLE, PER_LAYER = "single", "per_layer"
INSERT_MODES = ((SINGLE, "Single Sketch"), (PER_LAYER, "One Sketch per Layer"))
UNITS = ("mm", "cm", "m", "in", "ft")  # Fusion's length units
MISSING_UNITS = "The selected DXF file does not contain units information. The design's units will be used."
LAYER_ROWS = 6  # the layer list shows this many rows before it scrolls (the dialog fits 1366 x 768, decisions 43, 62)
XY = {"kind": "origin", "name": "XY"}


def insert_dxf(session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to pick from."""
    raise RuntimeError("Insert DXF needs the window's Command panel")


def _status(session, text: str) -> None:
    bar = getattr(session.ui, "statusBar", None)
    if callable(bar):
        bar().showMessage(text)


def summary(drawing: ImportedDrawing, count: int, read_in: str | None = None) -> str:
    """The status bar's words after an insert: the count, then what was skipped and what was changed to read it. A
    file with no unit gets Fusion's sentence when it was read in the design's unit, else the unit the user chose
    (``read_in``)."""
    parts = [f"Inserted {count} {'entity' if count == 1 else 'entities'} from {drawing.name}.", drawing.skipped_message(), *drawing.notes]
    if drawing.unit is None:
        parts.append(MISSING_UNITS if read_in is None else f"{drawing.name} names no units; it was read in {UNIT_NAMES.get(read_in, read_in)}.")
    return " ".join(p for p in parts if p)


def unique_name(name: str, taken: set[str]) -> str:
    """``name``, or ``name (2)``, ``name (3)``... when a feature already has it."""
    if name not in taken:
        return name
    n = 2
    while f"{name} ({n})" in taken:
        n += 1
    return f"{name} ({n})"


def sketch_features(
    document: Document, drawing: ImportedDrawing, sim: Similarity, layers: list[str], plane: dict, per_layer: bool, replacing: SketchFeature | None = None
) -> list[SketchFeature]:
    """The new sketches on ``plane``: one holding every ticked layer, or one per ticked layer named after it; a layer
    with nothing on it makes no sketch. Refused in words when nothing would be inserted. ``replacing`` is the sketch
    that held the preview, which the caller takes away before these are added (N30): its name is free again, and
    Single Sketch's one sketch takes its name and its settings, as Insert SVG's does."""
    taken = {f.name for f in document.features if f is not replacing}
    groups = [[layer] for layer in layers] if per_layer else [layers]
    out: list[SketchFeature] = []
    for group in groups:
        sketch = Sketch.from_params(replacing.params) if replacing is not None and not per_layer else Sketch(plane)
        if not place(sketch, drawing, sim, group):
            continue
        if per_layer:
            name = unique_name(group[0], taken)
        else:
            name = replacing.name if replacing is not None else document.next_feature_name("Sketch")
        taken.add(name)
        out.append(SketchFeature(name, sketch.to_params()))
    if not out:
        raise SketchError(f"{drawing.name} has no geometry on the layers ticked")
    return out


def document_quantity(session, text: str) -> Quantity:
    """A typed value or expression with no sketch active: the document's user and model parameters may be named."""
    document = session.document
    models = {m.name: m for m in document.model_parameters()}

    def lookup(name: str) -> Quantity:
        if name in document.parameters:
            return document.parameters.quantity(name)
        if name in models:
            return models[name].quantity()
        raise KeyError(name)

    if not text.strip():
        raise SketchError("Type a value or an expression")
    return evaluate(text, lookup, document.display_unit)


def open_dxf(session, path: str) -> None:
    """File > Open of a ``.dxf``: a new document with one sketch on XY holding every layer (DX1's second half)."""
    parent = session.ui if hasattr(session.ui, "isVisible") else None
    try:
        drawing = read_dxf(path)
        document = Document()
        unit = drawing.unit or document.display_unit.value
        sketch = Sketch(dict(XY))
        made = place(sketch, drawing, Similarity(UNIT_MM[unit]), None)
        if not made:
            raise SketchError(f"{drawing.name} has no geometry a sketch can hold")
        document.add_feature(SketchFeature("Sketch1", sketch.to_params()))
        document.regenerate()
    except SketchError as exc:  # ImportFileError is one
        QMessageBox.warning(parent, "Cannot open DXF file", str(exc))
        return
    session.set_document(document)
    _status(session, summary(drawing, len(made)))


class PlaneSelect(ctl.PlanePick):
    """The dialog's Plane/Sketch selector with no sketch active: a click on an origin plane or a planar face."""

    def __init__(self, session, dialog: InsertDxfDialog) -> None:
        super().__init__(session, ctl.controller(session))
        self.dialog = dialog

    def chosen(self, plane: dict) -> None:
        self.dialog.set_plane(plane)

    def escape(self) -> bool:
        self.dialog.reject()
        return True


class InsertDxfTool(SketchTool):
    """The drawing shown on the canvas while the dialog is open (N30; [A3] step 3): what OK would insert, in the
    preview colour. No grips: Autodesk's page names no manipulator for Insert DXF (Confirm row U108)."""

    tool_id = "insert_dxf"
    label = "Insert DXF"
    repeats = False

    def __init__(self, session: Any, editor, dialog: InsertDxfDialog) -> None:
        super().__init__(session, editor)
        self.dialog = dialog
        self.display = Display()
        self.finishing = False  # OK or Cancel is ending the tool: its stop is not a cancel to report back
        self.refresh()

    def prompt(self) -> str:
        return "Insert DXF: set the units, the distances and the layers; OK"

    def refresh(self) -> None:
        """The preview again from the dialog's values: each ticked layer's curves, sampled here once and not on
        every frame, drawn as fine as the screen's scale asks (``Display``, F22); the view fitted to them when their
        file was just chosen or Units just made them another size (F26)."""
        drawing, sim = self.dialog.drawing, self.dialog.placement()
        layers = set(self.dialog.ticked_layers())
        images = []
        for entity, layer in zip(drawing.entities, drawing.layers) if drawing is not None else ():
            if layer not in layers:
                continue
            try:
                images.append(transformed(entity, sim))
            except (SketchError, KeyError, ValueError):  # a curve the sketch cannot hold or draw: OK's refusal names it
                continue
        self.display.set(images)
        self.dialog.view_fit.shown(self.editor.plane, self.display.box())
        self.changed()

    def preview_items(self) -> list[tuple]:
        view = self.session.view
        return self.display.items(self.project, (float(view.width()), float(view.height())))

    # -- canvas callbacks ---------------------------------------------------------------------------------------------
    def release(self, event) -> bool:
        super().release(event)
        self.let_go()
        self.press_pos = None
        return True

    def double_click(self, event) -> bool:
        self.press_pos = None
        return True

    def consume_enter(self) -> bool:
        """Enter from the canvas: OK."""
        self.dialog.accept()
        return True

    def cancel(self) -> None:
        if not self.finishing:
            self.dialog.tool_ended()
        super().cancel()

    def stop(self) -> None:
        if not self.finishing:
            self.dialog.tool_ended()
        super().stop()


class InsertDxfDialog(QWidget):
    """Insert DXF in the Command panel: Plane/Sketch, the file, Insert Mode, Units, X and Y Distance, the layers."""

    def __init__(self, session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName(f"{NAME}_dialog")
        self.setProperty(COMPACT_ROWS_PROPERTY, True)  # the 24 px pitch (decision 62)
        self.session = session
        self.region = parent
        self.drawing: ImportedDrawing | None = None
        self.plane: dict | None = None
        self.pick: PlaneSelect | None = None
        self.tool: InsertDxfTool | None = None
        self.view_fit = ViewFit(session)  # the view fitted to the drawing shown, put back on Cancel (F22)
        self.loading = False  # a file is being read in: the unit set from it is not the user's choice of Units (F26)
        self.created: AddFeature | None = None  # the sketch made on the picked plane for the preview, until OK or Cancel
        self.was_dirty = True
        self.current: tuple[float, float] = (0.0, 0.0)  # X and Y Distance in millimetres as they last read
        self._done = False
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        form = self.form = QFormLayout()
        form.setVerticalSpacing(ROW_SPACING)
        column.addLayout(form)
        self.target = QPushButton("Select", self)
        self.target.setObjectName(f"{NAME}_target")
        self.target.setToolTip("The sketch the geometry goes into: the active sketch, or click an origin plane or a planar face for a new one")
        self.target.clicked.connect(self._start_pick)
        form.addRow("Plane/Sketch", self.target)
        self.file = QPushButton("Select DXF File...", self)
        self.file.setObjectName(f"{NAME}_file")
        self.file.setToolTip("The DXF file to insert")
        self.file.clicked.connect(self.choose_file)
        form.addRow("DXF File", self.file)
        self.mode = QComboBox(self)
        self.mode.setObjectName(f"{NAME}_mode")
        self.mode.setToolTip("Single Sketch puts the ticked layers into one sketch; One Sketch per Layer makes a sketch for each, named after it")
        for key, label in INSERT_MODES:
            self.mode.addItem(label, key)
        self.mode.currentIndexChanged.connect(lambda _index: self._show_target())
        form.addRow("Insert Mode", self.mode)
        self.units = QComboBox(self)
        self.units.setObjectName(f"{NAME}_units")
        self.units.setToolTip("The unit the DXF's numbers are read in, which scales the geometry")
        for unit in UNITS:
            self.units.addItem(unit, unit)
        self.units.currentIndexChanged.connect(lambda _index: self._units_chosen())
        form.addRow("Units", self.units)
        self.units_warning = QLabel(MISSING_UNITS, self)
        self.units_warning.setObjectName(f"{NAME}_units_warning")
        self.units_warning.setWordWrap(True)
        self.units_warning.hide()
        form.addRow(self.units_warning)
        zero = value_text(0.0, "mm", session.document.display_unit)
        self.x = self._field("x", zero, "How far the DXF origin is moved along the sketch's X axis")
        form.addRow("X Distance", self.x)
        self.y = self._field("y", zero, "How far the DXF origin is moved along the sketch's Y axis: positive above the origin")
        form.addRow("Y Distance", self.y)
        self.layers = QListWidget(self)
        self.layers.setObjectName(f"{NAME}_layers")
        self.layers.setToolTip("The DXF's layers that hold geometry: untick a layer to leave it out")
        self.layers.itemChanged.connect(lambda _item: self._edited())
        form.addRow("Layers", self.layers)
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
        changed = getattr(parent, "dock_title_changed", None)
        if changed is not None:  # another command's dialog took the panel: the plane pick goes with this one
            changed.connect(self._panel_changed)
        self._show_layers()
        self._show_target()

    def _field(self, name: str, text: str, tooltip: str) -> QLineEdit:
        edit = QLineEdit(text, self)
        edit.setObjectName(f"{NAME}_{name}")
        edit.setToolTip(tooltip)
        edit.textEdited.connect(lambda _text: self._edited())
        edit.returnPressed.connect(self.accept)
        return edit

    # -- the selector ---------------------------------------------------------------------------------------------
    def _editor(self):
        return self.session.active_sketch if self.session.mode == "sketch" else None

    def _show_target(self) -> None:
        editor = self._editor()
        if self.created is not None:  # the sketch that holds the preview is on the picked plane: the plane is settled
            self.target.setText(f"{self.plane['name']} plane" if self.plane and self.plane.get("kind") == "origin" else "Planar face")
            self.target.setEnabled(False)
            return
        if editor is not None:
            name = editor.feature.name
            self.target.setText(name if self.mode.currentData() == SINGLE else f"{name}'s plane")
            self.target.setEnabled(False)
            return
        self.target.setEnabled(True)
        if self.plane is None:
            self.target.setText("Select")
        elif self.plane.get("kind") == "origin":
            self.target.setText(f"{self.plane['name']} plane")
        else:
            self.target.setText("Planar face")
        if self.pick is None and self.plane is None:
            self._start_pick()

    def _start_pick(self) -> None:
        canvas = self.session.view
        if self._done or self._editor() is not None or canvas is None or getattr(canvas, "scene", None) is None:
            return
        self.pick = PlaneSelect(self.session, self)
        canvas.scene.show_origin_planes()
        canvas.set_interaction(self.pick)

    def _stop_pick(self) -> None:
        canvas = self.session.view
        if self.pick is not None and canvas is not None:
            if canvas.interaction is self.pick:
                canvas.set_interaction(None)
            canvas.scene.hide_origin_planes()
        self.pick = None

    def set_plane(self, plane: dict) -> None:
        self.plane = dict(plane)
        self.message.setText("")
        self._show_target()
        self._start_tool()

    # -- the file -------------------------------------------------------------------------------------------------
    def choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select DXF File", "", "DXF (*.dxf)")
        if path:
            self.load(path)

    def load(self, path: str) -> None:
        try:
            drawing = read_dxf(path)
        except ImportFileError as exc:
            self.message.setText(str(exc))
            return
        self.drawing = drawing
        self.file.setText(Path(path).name)
        self.file.setToolTip(str(path))
        unit = drawing.unit or self.session.document.display_unit.value
        self.loading = True  # the file's own unit, set here, is not a unit the user chose: the file's one fit follows below
        try:
            if self.units.findData(unit) < 0:  # a unit the five choices lack (yards, microns...): offered as the file names it
                self.units.addItem(UNIT_NAMES.get(unit, unit), unit)
            self.units.setCurrentIndex(self.units.findData(unit))
        finally:
            self.loading = False
        self.units_warning.setVisible(drawing.unit is None)
        self._show_layers()
        self.message.setText(drawing.skipped_message() if not drawing.entities else "")
        self.updateGeometry()
        refit = getattr(self.window(), "refit_command_dialog", None)
        if callable(refit):  # the layers and the warning made the dialog taller: the column gives it room again
            refit()
        # the view is fitted to this file's drawing when it shows (F22): marked here, once the units and the layers are
        # the new file's, since setting them above redraws the display half changed
        self.view_fit.file_chosen()
        if self.tool is not None:
            self.tool.refresh()  # another file chosen: the preview is the new one's
        else:
            self._start_tool()

    def _show_layers(self) -> None:
        self.layers.blockSignals(True)  # the list filled, not a layer ticked by the user: one preview after it, not one per row
        self.layers.clear()
        names = self.drawing.layer_names() if self.drawing is not None else []
        for name in names:
            item = QListWidgetItem(f"{name} ({self.drawing.count([name])})", self.layers)
            item.setData(Qt.ItemDataRole.UserRole, name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
        self.layers.blockSignals(False)
        rows = max(1, min(LAYER_ROWS, len(names)))
        self.layers.setFixedHeight(self.layers.sizeHintForRow(0) * rows + 2 * self.layers.frameWidth() if names else 24)
        self.form.setRowVisible(self.layers, bool(names))  # the row shows once a file gives it layers

    def ticked_layers(self) -> list[str]:
        return [
            self.layers.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.layers.count()) if self.layers.item(i).checkState() == Qt.CheckState.Checked
        ]

    # -- the values and the preview (N30) -------------------------------------------------------------------------
    def _length(self, edit: QLineEdit) -> float:
        editor = self._editor()
        if editor is not None:
            return editor.evaluate_text(edit.text(), "mm")
        return document_quantity(self.session, edit.text()).length_mm(self.session.document.display_unit)

    def _units_chosen(self) -> None:
        """Units chosen: the drawing is another size (25.4 times as large from mm to in), so the view is fitted to it
        again when it shows and the whole of it stays in sight (decision 292, F26; Confirm row U108)."""
        if not self.loading:
            self.view_fit.size_changed()
        self._edited()

    def _edited(self) -> None:
        """A distance typed, a unit chosen or a layer ticked: the preview follows; a distance that does not read keeps
        its last value, its reason on the message line."""
        try:
            self.current = (self._length(self.x), self._length(self.y))
            self.message.setText("")
        except (SketchError, ValueError) as exc:  # ValueError: the expression's own error, half-typed
            self.message.setText(str(exc))
        if self.tool is not None:
            self.tool.refresh()

    def placement(self) -> Similarity:
        """The DXF's numbers into sketch millimetres: the chosen unit's scale, then X and Y Distance."""
        return Similarity(UNIT_MM[self.units.currentData()], 0.0, False, self.current)

    def _start_tool(self) -> None:
        """With a file that holds geometry and the sketch known: the preview in the sketch, a new one on the picked
        plane when no sketch is active (Insert SVG's pattern)."""
        if self._done or self.tool is not None or self.drawing is None or not self.drawing.entities:
            return
        controller = ctl.controller(self.session)
        editor = self._editor()
        if editor is None:
            if self.plane is None:
                return
            self.view_fit.remember()  # the view before the sketch is entered: Cancel puts it back (F22)
            self._stop_pick()
            document = self.session.document
            feature = SketchFeature(document.next_feature_name("Sketch"), Sketch(dict(self.plane)).to_params())
            self.created = AddFeature(document, feature)
            self.created.provisional = True  # not the design's until OK: Cancel gives the redo list back and a save leaves it out (F19)
            self.was_dirty = self.session.dirty  # what the changed flag goes back to if the sketch is taken back
            self.session.push(self.created)
            editor = controller.enter(feature)
            self._show_target()
        tool = InsertDxfTool(self.session, editor, self)
        tool.ctl = controller
        self.tool = tool
        editor.set_tool(tool, tool.tool_id)
        self.session.view.set_interaction(tool)

    def _end_tool(self) -> None:
        tool, self.tool = self.tool, None
        if tool is None:
            return
        tool.finishing = True
        if tool.editor.tool is tool:
            tool.editor.set_tool(None)  # stops the tool; the controller gives the canvas back to selection

    def _withdraw_sketch(self) -> None:
        """The sketch made on the picked plane for the preview, left and taken away with no step left."""
        created, self.created = self.created, None
        if created is None:
            return
        controller = ctl.controller(self.session)
        if controller.editor is not None and controller.editor.feature is created.feature:
            controller.finish()
        if not self.session.withdraw(created, self.was_dirty) and created.feature in self.session.document.features:
            # a step came after it (a parameter added while the dialog was open): the sketch is removed as a step of
            # its own, the later step kept (Insert SVG's rule, X7's review, finding 1)
            self.session.push(RemoveFeature(self.session.document, created.feature))

    def tool_ended(self) -> None:
        """Esc on the canvas, Finish Sketch or another tool ended the preview: the dialog cancels, after the editor is
        done with the tool."""
        self.tool = None
        QTimer.singleShot(0, self._tool_gone)

    def _tool_gone(self) -> None:
        if self.created is None and self._editor() is None and self.session.preferences.get("auto_look_at_sketch"):
            # the user left their own sketch (Finish Sketch), which gave the view it was entered from back: not put back
            # over it (F22); with Auto look at sketch off nothing gave a view back, and the fitted view is put back
            self.view_fit.keep()
        self.reject()

    # -- OK and Cancel --------------------------------------------------------------------------------------------
    def accept(self) -> None:
        if self._done:
            return
        if self.drawing is None:
            self.message.setText("Select a DXF file to insert")
            return
        layers = self.ticked_layers()
        if not layers:
            self.message.setText("Tick at least one layer")
            return
        try:
            self.current = (self._length(self.x), self._length(self.y))
        except (SketchError, ValueError) as exc:
            self.message.setText(str(exc))
            return
        sim = self.placement()
        editor, created, tool = self._editor(), self.created, self.tool
        per_layer = self.mode.currentData() == PER_LAYER
        if editor is not None and not per_layer and (created is None or self.session.undo.last is not created):
            # into the active sketch; or into the preview's sketch when a step came after it (a parameter added while
            # the dialog was open), which keeps it and adds the curves as a step of their own, as Insert SVG does
            if tool is not None:
                tool.finishing = True
            made = editor.insert_drawing(self.drawing, sim, layers, "Insert DXF")
            if made is None:
                if tool is not None:
                    tool.finishing = False
                self.message.setText(editor.message)
                return
            count = len(made)
            if created is not None:
                created.provisional = False  # kept: the design's own sketch from here on
                self.created = None
                self._end_tool()
                ctl.controller(self.session).finish()  # the new sketch left closed (DX23)
        else:
            plane = self.plane if editor is None or created is not None else dict(editor.sketch.plane)
            if plane is None:
                self.message.setText("Click an origin plane or a planar face for the new sketch")
                return
            document = self.session.document
            try:
                features = sketch_features(document, self.drawing, sim, layers, plane, per_layer, created.feature if created is not None else None)
            except SketchError as exc:
                self.message.setText(str(exc))
                return
            self._end_tool()
            if created is not None:
                self._withdraw_sketch()  # the preview's sketch goes; the inserted sketches are the one step
            elif editor is not None:
                ctl.controller(self.session).finish()
            self.session.push(AddFeatures(document, features, "Insert DXF"))
            count = sum(len(f.params.get("entities", [])) for f in features)
        drawing, unit = self.drawing, self.units.currentData()
        self.view_fit.keep()  # OK: the view is not put back, the design is fitted below as it always was
        self.close_quietly()
        canvas = self.session.view  # the dialog's own last step, not a command started: the design is fitted in the view
        if canvas is not None and getattr(canvas, "scene", None) is not None:
            canvas.fit()
        _status(self.session, summary(drawing, count, None if unit == self.session.document.display_unit.value else unit))

    def reject(self) -> None:
        if self._done:
            return
        editor = self._editor() if self.created is None else None  # the user's own sketch, which stays open
        self.close_quietly()
        if editor is not None:
            editor.notify("dialog_closed")  # the dialog's refusal goes with it (U88)

    def _closed_by_panel(self) -> None:
        if not self._done:
            self._done = True
            self._stop_pick()
            self._end_tool()
            self._withdraw_sketch()
            self.view_fit.put_back()

    def _panel_changed(self, _title: str) -> None:
        if getattr(self.region, "active_widget", None) is not self and not self._done:
            self._done = True
            self._stop_pick()
            self._end_tool()
            self._withdraw_sketch()
            self.view_fit.put_back()

    def close_quietly(self) -> None:
        if self._done:
            return
        self._done = True
        self._stop_pick()
        self._end_tool()
        self._withdraw_sketch()
        self.view_fit.put_back()  # Cancel: the view back where it was before the drawing showed (F22); OK has kept it
        close = getattr(self.region, "close_command", None)
        if callable(close) and getattr(self.region, "active_widget", None) is self:
            close()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)


def insert_dxf_dialog(session, parent: QWidget | None = None) -> InsertDxfDialog:
    return InsertDxfDialog(session, parent)
