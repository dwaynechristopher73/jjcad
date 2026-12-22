"""Insert SVG (Phase 2 chunk 6 item X7; the SPEC's X7; [A6] [A7]; Confirm rows DX15, DX19, DX21 and DX22).

Fusion's tool, from Autodesk's help ([A6], re-read 2026-11-01, S137): Insert > Insert SVG "opens the file selection"
first; the Insert SVG dialog then holds the plane or planar face ("select a planar face to place the sketch. A sketch
is created and the image geometry is centered on the sketch origin"), or the active sketch ("The tool imports an SVG
file into the active sketch"), X Distance ("Positive values move geometry to the right of the origin"), Y Distance
("Positive values move geometry below the origin"), Z Angle ("Positive values are clockwise"), Horizontal Flip and
Vertical Flip (left to right and top to bottom about the geometry's bounding-box centre, [A7] and DX21) and Scale
(applied once, default 1, DX19). The manipulator on the canvas moves (two arrows along the sketch axes), turns (the
ring) and scales (a grip on the geometry's corner) before OK, writing the same fields, so a drag and the values it
shows give one result (G5, DX15). Control Point Frame waits for backlog P7 (G7).

On OK the geometry arrives fixed with its ends joined (X3's ``place``) as one undo step and the view fits it ([A7]'s
``isViewFit`` "defaults to true"); the count and what was skipped go to the status bar (decision 161). With no sketch
active the picked plane gets a sketch that holds the preview and the manipulator while the dialog is open: OK keeps it
with the geometry as one step and leaves it, as Insert DXF leaves its new sketches (S123); Cancel, Esc or the panel's
close take it away again with no step left. That sketch is held back as Insert DXF's is (``Session.hold``, Phase 2.5
item E5f), and OK ends in the typed ``sketch.insert_svg`` (``file_ops``) with what the dialog read.

File > Open takes an ``.svg`` too (a JJ CAD addition, DX22): a new document with one sketch on XY, the file's page origin
(its top left corner) on the sketch origin as the SVG reader gives it, as Open of a DXF keeps the DXF's origin (S137).
"""

from __future__ import annotations

import logging
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QCheckBox, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from jjcad.core.document import Document
from jjcad.core.errors import plain_words
from jjcad.core.expressions import PLAIN, number_text
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.session import Held
from jjcad.core.sketch.check import refuse_past_reach
from jjcad.core.sketch.imported import ImportedDrawing, ImportFileError, centred_map, drawing_box, place
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.read_job import LargeDrawing
from jjcad.core.sketch.svg import read_svg
from jjcad.core.sketch.transform import Similarity
from jjcad.core.units import file_unit
from jjcad.plugins.sketch import controller as ctl
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.insert_display import Display, ViewFit
from jjcad.plugins.sketch.insert_read import FileRead, LargeDisplay, placed_box, read_here
from jjcad.plugins.sketch.insert_tools import ANOTHER, XY, PlaneSelect, document_quantity, insert_in_worker, insert_running, large, leave_held_sketch, open_in_worker, plane_text, preview_options
from jjcad.plugins.sketch.mirror_tools import ROW_SPACING, MessageLabel
from jjcad.plugins.sketch.move_tools import ARROW_PIXELS, RING_GRIP_ANGLE, RING_PIXELS
from jjcad.plugins.sketch.tools import HANDLE_PIXELS, SketchTool
from jjcad.ui.theme import COMPACT_ROWS_PROPERTY

log = logging.getLogger(__name__)

COMMAND = "sketch.insert_svg"
OPENER = "svg"
NAME = "insert_svg"
MIN_SCALE = 1e-6
SHOWN_SCALE = 1e-4  # the smallest scale a drag writes: the field shows 4 decimals


class Placement(NamedTuple):
    """The dialog's values: X and Y Distance in millimetres, Z Angle in degrees (clockwise), the flips, the scale."""

    dx: float = 0.0
    dy: float = 0.0
    z_angle: float = 0.0
    h_flip: bool = False
    v_flip: bool = False
    scale: float = 1.0


def insert_svg(session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to pick from."""
    raise RuntimeError("Insert SVG needs the window's Command panel")


def _status(session, text: str) -> None:
    bar = getattr(session.ui, "statusBar", None)
    if callable(bar):
        bar().showMessage(text)


def summary(drawing: ImportedDrawing, count: int) -> str:
    """The status bar's words after an insert or an open: the count, what was skipped (text among it, decision 161)
    and what was changed to read the file."""
    parts = [f"Inserted {count} {'entity' if count == 1 else 'entities'} from {drawing.name}.", drawing.skipped_message(), *drawing.notes]
    return " ".join(p for p in parts if p)


def open_svg(session, path: str) -> None:
    """File > Open of an ``.svg``: a new document with one sketch on XY, the file's page origin on the sketch origin
    (DX22). The design takes the unit the file's size is given in when JJ CAD offers it, else the default unit for new
    designs (item E19, decision 298, Confirm row U124); the drawing is at its true size either way."""
    parent = session.ui if hasattr(session.ui, "isVisible") else None
    try:
        drawing = read_here(read_svg, path)
        if drawing is None:
            open_in_worker(session, "svg", path, "Cannot open SVG file")
            return
        document = Document()
        document.display_unit = file_unit(drawing.stated_unit) or session.default_design_unit()
        sketch = Sketch(dict(XY))
        made = place(sketch, drawing, Similarity(), None)
        if not made:
            raise SketchError(f"{drawing.name} has no geometry a sketch can hold. {drawing.skipped_message()}".strip())
        refuse_past_reach(sketch, drawing.name, "SVG")  # item E25, decision 365: a drawing past the reach opens nothing
        document.add_feature(SketchFeature("Sketch1", sketch.to_params()))
        document.regenerate()
    except SketchError as exc:  # ImportFileError is one
        QMessageBox.warning(parent, "Cannot open SVG file", str(exc))
        return
    session.set_document(document)
    _status(session, summary(drawing, len(made)))


def _wrap(a: float) -> float:
    a = math.fmod(a, 2 * math.pi)
    if a <= -math.pi:
        a += 2 * math.pi
    elif a > math.pi:
        a -= 2 * math.pi
    return a


class InsertSvgTool(SketchTool):
    """The preview and the manipulator while the dialog is open: the arrows drag X and Y Distance, the ring Z Angle and
    the corner grip Scale, each through the dialog's field (DX15)."""

    tool_id = "insert_svg"
    label = "Insert SVG"
    repeats = False

    def __init__(self, session: Any, editor, dialog: InsertSvgDialog) -> None:
        super().__init__(session, editor)
        self.dialog = dialog
        self.display = Display()
        self.sampled: ImportedDrawing | None = None  # the drawing the display holds, sampled when its file was chosen
        self.large = LargeDisplay(session, editor.plane)  # a drawing a worker read, shown by its arrays (item E28)
        self.sim: Similarity | None = None
        self.finishing = False  # OK or Cancel is ending the tool: its stop is not a cancel to report back
        self.grab_point: tuple[float, float] | None = None
        self.drag_from = Placement()
        self.ring_grab = 0.0
        self.anchor: tuple[float, float] = (0.0, 0.0)
        self.grab_along = 1.0
        self.refresh()

    def prompt(self) -> str:
        return "Insert SVG: type the distances, the angle and the scale, or drag the arrows, the ring and the corner grip; OK"

    def refresh(self) -> None:
        """The preview again from the dialog's values. The drawing's curves are sampled once, when its file is chosen;
        a value typed or a grip dragged only changes the map they are shown through (item E15), drawn as fine as the
        screen's scale asks (F22)."""
        self.sim = self.dialog.placement()
        drawing = self.dialog.drawing
        if isinstance(drawing, LargeDrawing) and self.sim is not None:
            self.display.set([])
            self.sampled = None
            self.large.show(drawing, None, self.sim)
            if self.dialog.view_fit.pending:
                self.dialog.view_fit.shown(self.editor.plane, placed_box(drawing.box(), self.sim))
            self.changed()
            return
        self.large.clear()
        if drawing is not self.sampled or self.sim is None:
            self.display.set(drawing.entities if self.sim is not None and drawing is not None else [])
            self.sampled = drawing if self.sim is not None else None
        if self.sim is not None:
            self.display.place(self.sim)
        if self.dialog.view_fit.pending:  # fitted when its file was just chosen or its size just changed (F22, F26)
            self.dialog.view_fit.shown(self.editor.plane, self.display.box())
        self.changed()

    # -- the manipulator (API 1.10 grips) -----------------------------------------------------------------------------
    def hub(self) -> tuple[float, float] | None:
        """The image of the geometry's centre: the sketch origin moved by X Distance and Y Distance."""
        if self.sim is None:
            return None
        v = self.dialog.current
        return (v.dx, -v.dy)

    def corner(self) -> tuple[float, float] | None:
        """The image of the bounding box's top right corner: the Scale grip."""
        box = self.dialog.box
        if self.sim is None or box is None:
            return None
        return self.sim.point((box[2], box[3]))

    def handles(self) -> list[tuple[str, tuple[float, float]]]:
        hub = self.hub()
        if hub is None:
            return []
        mm = self.mm_per_pixel()
        reach, radius = ARROW_PIXELS * mm, RING_PIXELS * mm
        a = RING_GRIP_ANGLE - math.radians(self.dialog.current.z_angle)  # the ring turns counter-clockwise as Z Angle goes negative
        out = [("x", (hub[0] + reach, hub[1])), ("y", (hub[0], hub[1] + reach)), ("ring", (hub[0] + radius * math.cos(a), hub[1] + radius * math.sin(a)))]
        corner = self.corner()
        if corner is not None and math.dist(corner, hub) > 1e-9:
            out.append(("scale", corner))
        return out

    def handle_at(self, xy: tuple[float, float]) -> str | None:
        """A grip as any tool's, or the ring anywhere round it (``HANDLE_PIXELS`` either side)."""
        name = super().handle_at(xy)
        if name is not None:
            return name
        hub = self.hub()
        if hub is not None and abs(math.dist(self.project(*hub), xy) - RING_PIXELS) <= HANDLE_PIXELS:
            return "ring"
        return None

    def press(self, event) -> bool:
        super().press(event)
        hub, point = self.hub(), event.plane_point
        if self.grabbed is None or hub is None or point is None:
            return True
        self.drag_from, self.grab_point = self.dialog.current, point
        if self.grabbed == "ring":
            self.ring_grab = math.atan2(point[1] - hub[1], point[0] - hub[0]) + math.radians(self.drag_from.z_angle)
        elif self.grabbed == "scale":
            corner = self.corner() or hub
            self.anchor = (corner[0] - hub[0], corner[1] - hub[1])
            length2 = self.anchor[0] ** 2 + self.anchor[1] ** 2
            # the press's own place along the ray, so the scale follows the pointer from where it was grabbed (note 4)
            self.grab_along = ((point[0] - hub[0]) * self.anchor[0] + (point[1] - hub[1]) * self.anchor[1]) / length2 if length2 > 1e-18 else 1.0
        return True

    def drag_handle(self, name: str, point: tuple[float, float]) -> None:
        hub, grab = self.hub(), self.grab_point
        if hub is None or grab is None:
            return
        start = self.drag_from
        if name == "x":
            self.dialog.dragged("x", start.dx + (point[0] - grab[0]))
        elif name == "y":
            self.dialog.dragged("y", start.dy - (point[1] - grab[1]))  # up the screen is less below the origin
        elif name == "ring":
            self.dialog.dragged("angle", -math.degrees(_wrap(math.atan2(point[1] - hub[1], point[0] - hub[0]) - self.ring_grab)))
        elif name == "scale":
            ax, ay = self.anchor
            length2 = ax * ax + ay * ay
            if length2 > 1e-18 and abs(self.grab_along) > 1e-9:  # the grip slides along the ray from the hub through the corner, as Scale's does
                along = ((point[0] - hub[0]) * ax + (point[1] - hub[1]) * ay) / length2
                self.dialog.dragged("scale", start.scale * along / self.grab_along)

    def preview_items(self) -> list[tuple]:
        view = self.session.view
        items = list(self.display.items(self.project, (float(view.width()), float(view.height()))))  # a copy: the manipulator is added to it
        hub = self.hub()
        if hub is not None:
            tips = [point for name, point in self.handles() if name in ("x", "y")]
            items.append(("manipulator", hub, tips, RING_PIXELS))
        return items

    # -- canvas callbacks ---------------------------------------------------------------------------------------------
    def release(self, event) -> bool:
        held = self.grabbed is not None
        super().release(event)
        self.let_go()
        self.press_pos = None
        if held:
            self.dialog.grip_let_go()  # fitted to the drawing now the grip is let go, if the drag made it another size (F26)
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
        self.large.clear()
        if not self.finishing:
            self.dialog.tool_ended()
        super().stop()


class InsertSvgDialog(QWidget):
    """Insert SVG in the Command panel: Plane/Sketch, SVG File, X Distance, Y Distance, Z Angle, Horizontal Flip,
    Vertical Flip, Scale, OK, Cancel ([A6])."""

    FIELDS = ("x", "y", "angle", "scale")

    def __init__(self, session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName(f"{NAME}_dialog")
        self.setProperty(COMPACT_ROWS_PROPERTY, True)  # the 24 px pitch (decision 62)
        self.session = session
        self.region = parent
        self.drawing: ImportedDrawing | LargeDrawing | None = None
        self.read = FileRead(self, session, "svg", self._loaded, self._said)  # a large file, read by a worker (item E28)
        self.box: tuple[float, float, float, float] | None = None
        self.plane: dict | None = None
        self.pick: PlaneSelect | None = None
        self.tool: InsertSvgTool | None = None
        self.view_fit = ViewFit(session)  # the view fitted to the drawing shown, put back on Cancel (F22)
        self.fitted_scale = 1.0  # the Scale in force when the view was last fitted or marked for a fit (F26)
        self.held: Held | None = None  # the sketch made on the picked plane, held back until OK keeps it (E5f)
        self.path = ""  # the file read, as OK hands it to the typed command
        self.inserted = ""  # the typed command's words for the status bar
        self.was_dirty = True
        self.current = Placement()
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
        self.file = QPushButton("Select SVG File...", self)
        self.file.setObjectName(f"{NAME}_file")
        self.file.setToolTip("The SVG file to insert")
        self.file.clicked.connect(self.choose_file)
        form.addRow("SVG File", self.file)
        unit = session.document.display_unit
        self.fields: dict[str, QLineEdit] = {}
        for name, label, text, tooltip in (
            (
                "x",
                "X Distance",
                value_text(0.0, "mm", unit),
                "How far the geometry's centre moves from the sketch origin: positive to the right; or drag the X arrow",
            ),
            (
                "y",
                "Y Distance",
                value_text(0.0, "mm", unit),
                "How far the geometry's centre moves from the sketch origin: positive below it; or drag the Y arrow",
            ),
            ("angle", "Z Angle", value_text(0.0, "deg", unit), "The turn about the geometry's centre in degrees: positive clockwise; or drag the ring"),
        ):
            self.fields[name] = self._field(name, text, tooltip)
            form.addRow(label, self.fields[name])
        self.h_flip = self._flip("h_flip", "Mirror the geometry left to right about its centre")
        form.addRow("Horizontal Flip", self.h_flip)
        self.v_flip = self._flip("v_flip", "Mirror the geometry top to bottom about its centre")
        form.addRow("Vertical Flip", self.v_flip)
        self.fields["scale"] = self._field(
            "scale", "1", "How many times larger (more than 1) or smaller (less than 1): a plain number or an expression; or drag the corner grip"
        )
        form.addRow("Scale", self.fields["scale"])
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
        if changed is not None:  # another command's dialog took the panel
            changed.connect(self._panel_changed)
        self._show_target()
        QTimer.singleShot(0, self._first_file)  # Fusion opens the file selection first ([A6] step 1)

    def _field(self, name: str, text: str, tooltip: str) -> QLineEdit:
        edit = QLineEdit(text, self)
        edit.setObjectName(f"{NAME}_{name}")
        edit.setToolTip(tooltip)
        edit.textEdited.connect(lambda _text: self._edited())
        edit.returnPressed.connect(self.accept)
        return edit

    def _flip(self, name: str, tooltip: str) -> QCheckBox:
        box = QCheckBox("", self)
        box.setObjectName(f"{NAME}_{name}")
        box.setToolTip(tooltip)
        box.toggled.connect(lambda _checked: self._edited())
        return box

    # -- the selector ---------------------------------------------------------------------------------------------
    def _editor(self):
        return self.session.active_sketch if self.session.mode == "sketch" else None

    def _show_target(self) -> None:
        editor = self._editor()
        if self.held is not None or (editor is None and self.plane is not None):
            self.target.setText(f"{self.plane['name']} plane" if self.plane and self.plane.get("kind") == "origin" else "Planar face")
            self.target.setEnabled(self.held is None)
            return
        if editor is not None:
            self.target.setText(editor.feature.name)
            self.target.setEnabled(False)
            return
        self.target.setEnabled(True)
        self.target.setText("Select")
        if self.pick is None:
            self._start_pick()

    def _start_pick(self) -> None:
        canvas = self.session.view
        if self._done or self._editor() is not None or canvas is None or getattr(canvas, "scene", None) is None:
            return
        self.pick = PlaneSelect(self.session, self)  # a click on an origin plane or a planar face; Esc cancels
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
        self._stop_pick()
        self.plane = dict(plane)
        self.message.setText("")
        self._show_target()
        self._start_tool()

    # -- the file -------------------------------------------------------------------------------------------------
    def _first_file(self) -> None:
        if not self._done and self.drawing is None and not self.read.running:
            self.choose_file()

    def choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select SVG File", "", "SVG (*.svg)")
        if path:
            self.load(path)

    def load(self, path: str) -> None:
        """The file chosen: read here and shown at once, or a large one by a worker while the dialog stays in use."""
        self.read.stop()
        try:
            drawing = read_here(read_svg, path)
        except ImportFileError as exc:
            self.message.setText(str(exc))
            return
        if drawing is None:
            self.read.start(str(path))
            return
        self._loaded(str(path), drawing)

    def _said(self, words: str) -> None:
        if not self._done:
            self.message.setText(words)

    def _loaded(self, path: str, drawing: ImportedDrawing | LargeDrawing) -> None:
        if self._done:
            return
        box = drawing.box() if isinstance(drawing, LargeDrawing) else drawing_box(drawing)
        if box is None:
            self.message.setText(f"{drawing.name} has no geometry a sketch can hold. {drawing.skipped_message()}".strip())
            return
        self.drawing, self.box, self.path = drawing, box, str(path)
        self.view_fit.file_chosen()  # the view is fitted to this file's drawing when it shows (F22)
        self.file.setText(Path(path).name)
        self.file.setToolTip(str(path))
        self.message.setText("")
        if self.tool is not None:
            self.tool.refresh()
        else:
            self._start_tool()

    # -- the values -----------------------------------------------------------------------------------------------
    def _value(self, name: str) -> float:
        text = self.fields[name].text()
        editor = self._editor()
        if name == "scale":
            if editor is not None:
                value = editor.evaluate_number(text)
            else:
                quantity = document_quantity(self.session, text)
                if quantity.kind != PLAIN:
                    raise SketchError("A scale factor is a plain number, without a unit")
                value = float(quantity.value)
            if not value > MIN_SCALE:
                raise SketchError("The scale must be more than zero")
            return value
        if editor is not None:
            return editor.evaluate_text(text, "deg" if name == "angle" else "mm")
        quantity = document_quantity(self.session, text)
        return quantity.angle_deg() if name == "angle" else quantity.length_mm(self.session.document.display_unit)

    def read_values(self) -> Placement:
        """Every field as it reads now; a field that does not read raises its plain-English reason."""
        return Placement(self._value("x"), self._value("y"), self._value("angle"), self.h_flip.isChecked(), self.v_flip.isChecked(), self._value("scale"))

    def _edited(self, fit: bool = True) -> None:
        """A field typed or a flip ticked: the preview follows; a field that does not read keeps its last value. A
        Scale that reads another value makes the drawing another size: the view is fitted to it again (decision 292,
        F26), at once when it is typed and when the grip is let go when it is dragged (``grip_let_go``)."""
        try:
            self.current = self.read_values()
            self.message.setText("")
        except (SketchError, ValueError) as exc:  # ValueError: the expression's own error, half-typed
            self.message.setText(str(exc))
        if fit:
            self._fit_if_resized()
        if self.tool is not None:
            self.tool.refresh()

    def _fit_if_resized(self) -> bool:
        """Mark the view for a fit when the Scale in force is not the one the view was last fitted for; whether it was."""
        if self.current.scale == self.fitted_scale:
            return False
        self.fitted_scale = self.current.scale
        self.view_fit.size_changed()
        return True

    def dragged(self, name: str, value: float) -> None:
        """A manipulator drag: the field shows the value and the placement is what the field reads (DX15). The view
        stays where it is while the grip is held: a fit under the pointer would move the grip away from it."""
        unit = self.session.document.display_unit
        # the scale as it is shown, 4 decimals, never below the smallest it shows (a drag through the centre: note 3)
        text = number_text(max(SHOWN_SCALE, round(value, 4))) if name == "scale" else value_text(value, "deg" if name == "angle" else "mm", unit)
        self.fields[name].setText(text)
        self._edited(fit=False)

    def grip_let_go(self) -> None:
        """A grip let go: the view is fitted to the drawing if the Scale in force changed while it was held (the corner
        grip dragged; or an arrow or the ring dragged while a typed Scale waited on a field that did not read, which
        the drag mended). A drag that leaves the Scale as it was, and a click on a grip, fit nothing."""
        if self._fit_if_resized() and self.tool is not None:
            self.tool.refresh()

    def placement(self) -> Similarity | None:
        if self.box is None:
            return None
        v = self.current
        return centred_map(self.box, v.dx, v.dy, math.radians(v.z_angle), v.h_flip, v.v_flip, v.scale)

    # -- the sketch and the tool ------------------------------------------------------------------------------------
    def _start_tool(self) -> None:
        """With the file read and the sketch known: the preview and the manipulator in the sketch, a new one on the
        picked plane when no sketch is active."""
        if self._done or self.drawing is None or self.tool is not None:
            return
        controller = ctl.controller(self.session)
        editor = self._editor()
        if editor is None:
            if self.plane is None:
                return
            self.view_fit.remember()  # the view before the sketch is entered: Cancel puts it back (F22)
            # the sketch made on the picked plane, held back: not the design's until OK (Cancel gives the redo list back,
            # a save leaves it out: F19), its line in the record written only if a later step keeps it (E5f)
            self.was_dirty = self.session.dirty
            held = self.session.hold("sketch.create", {"plane": plane_text(self.plane)})
            if held.step is None:
                self.message.setText(held.result.error.message if held.result.error is not None else "The sketch could not be made")
                return
            self.held = held
            editor = controller.editor
            self._show_target()
        tool = InsertSvgTool(self.session, editor, self)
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
        """The sketch made on the picked plane, left and taken away with no step left (Cancel); once a later step keeps
        it (a parameter added while the dialog was open, X7's review, finding 1), left and deleted as typed steps of their
        own, the later step kept (E5f)."""
        held, self.held = self.held, None
        if held is not None:
            leave_held_sketch(self.session, held)


    def tool_ended(self) -> None:
        """Esc on the canvas, Finish Sketch or another tool ended the preview: the dialog cancels, after the editor is
        done with the tool."""
        self.tool = None
        QTimer.singleShot(0, self._tool_gone)

    def _tool_gone(self) -> None:
        if self.held is None and self._editor() is None and self.session.preferences.get("auto_look_at_sketch"):
            # the user left their own sketch (Finish Sketch), which gave the view it was entered from back: not put back
            # over it (F22); with Auto look at sketch off nothing gave a view back, and the fitted view is put back
            self.view_fit.keep()
        self.reject()

    # -- OK and Cancel --------------------------------------------------------------------------------------------
    def accept(self) -> None:
        if self._done:
            return
        if self.read.running:
            self.message.setText(self.read.still_reading())
            return
        if self.drawing is None:
            self.message.setText("Select an SVG file to insert")
            return
        if large(self.drawing) and (self.session.held or insert_running(self.session)):
            self.message.setText(self.session.held or ANOTHER)
            return
        tool = self.tool
        if tool is None:
            self.message.setText("Click an origin plane or a planar face for the sketch")
            return
        try:
            self.current = self.read_values()
        except (SketchError, ValueError) as exc:
            self.message.setText(str(exc))
            return
        if self.placement() is None:
            return
        v = self.current
        values = {"file": self.path, "x": v.dx, "y": v.dy, "angle": v.z_angle, "h_flip": v.h_flip, "v_flip": v.v_flip, "scale": v.scale}
        held = self.held
        if held is None or held.written:
            # into the active sketch; or into the preview sketch when a later step kept it (a parameter added while the
            # dialog was open, X7's review, finding 1), which keeps it and adds the geometry as a step of its own
            if large(self.drawing):  # item E28: the dialog closes and a worker inserts it, the window answering
                if self._worker_takes(values, then=self._finish_kept if held is not None else None):
                    self.held = None
                    self.view_fit.keep()
                    self.close_quietly()
                return
            tool.finishing = True
            if not self._insert(values):
                tool.finishing = False
                return
            if held is not None:
                self.held = None
                self._end_tool()
                self.session.invoke("sketch.finish", {})  # left, as Insert DXF leaves its new sketches (S123)
        else:
            plane = plane_text(self.plane) if self.plane is not None else "XY"
            options = preview_options(self.session)  # read before the preview's sketch goes
            self._end_tool()
            self._withdraw_sketch()  # the preview's sketch goes; the inserted sketch, under its name, is the one step
            params = {**values, "plane": plane, **({"options": options} if options else {})}
            if large(self.drawing):
                if self._worker_takes(params):
                    self.view_fit.keep()
                    self.close_quietly()
                return
            if not self._insert(params):
                return
        self.view_fit.keep()  # OK: the view is not put back, the design is fitted below as it always was
        self.close_quietly()
        canvas = self.session.view  # the dialog's own last step, not a command started: the design is fitted in the view
        if canvas is not None and getattr(canvas, "scene", None) is not None:
            canvas.fit()
        _status(self.session, self.inserted)

    def _finish_kept(self) -> None:
        """The preview's sketch, kept by a later step, left closed with the drawing in it (S123)."""
        self.session.invoke("sketch.finish", {})

    def _worker_takes(self, values: dict, then: Callable[[], None] | None = None) -> bool:
        """OK's values handed to the worker (``insert_in_worker``); a refusal before it starts is said on the message
        line and the dialog stays."""
        try:
            insert_in_worker(self.session, COMMAND, values, Path(self.path).name, then)
        except Exception as exc:  # noqa: BLE001 - the refusal's words, its code in the log
            self.message.setText(plain_words(exc))
            return False
        return True

    def _insert(self, values: dict) -> bool:
        """OK's values handed to the typed ``sketch.insert_svg``; its words for the status bar kept, or its refusal on
        the message line."""
        try:
            self.inserted = self.session.invoke(COMMAND, values)["message"]
        except Exception as exc:  # noqa: BLE001 - a refusal is said on the message line, its code in the log
            self.message.setText(plain_words(exc))
            return False
        return True

    def reject(self) -> None:
        if self._done:
            return
        self.close_quietly()

    def _closed_by_panel(self) -> None:
        if not self._done:
            self._done = True
            self.read.close()
            self._stop_pick()
            self._end_tool()
            self._withdraw_sketch()
            self.drawing = None  # a large one is some gigabytes
            self.view_fit.put_back()

    def _panel_changed(self, _title: str) -> None:
        if getattr(self.region, "active_widget", None) is not self and not self._done:
            self._done = True
            self.read.close()
            self._stop_pick()
            self._end_tool()
            self._withdraw_sketch()
            self.drawing = None  # a large one is some gigabytes
            self.view_fit.put_back()

    def close_quietly(self) -> None:
        if self._done:
            return
        self._done = True
        self.read.close()
        self._stop_pick()
        self._end_tool()
        self._withdraw_sketch()
        self.drawing = None
        self.view_fit.put_back()  # Cancel: the view back where it was before the drawing showed (F22); OK has kept it
        close = getattr(self.region, "close_command", None)
        if callable(close) and getattr(self.region, "active_widget", None) is self:
            close()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)


def insert_svg_dialog(session, parent: QWidget | None = None) -> InsertSvgDialog:
    return InsertSvgDialog(session, parent)
