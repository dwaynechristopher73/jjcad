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
panel's close take away again with no step left (DX23). That sketch is held back (``Session.hold``, Phase 2.5 item E5f:
the provisional step of chunk 6b item F19 became it): ``sketch.create`` run the typed way, its step provisional, so
taking it away gives back the redo list its making cleared and a design saved while the dialog is open holds no such
sketch, and its line in the record of commands written only if a later step keeps it. OK ends in the typed
``sketch.insert_dxf`` (``file_ops``) with what the dialog read. What Autodesk's page does not say is
Confirm row U108: the shown drawing follows Units, X Distance, Y Distance and the ticked layers as they change (it is
what OK would insert), and it has no manipulator ([A3] names none; no rotation, DX8).

File > Open takes a ``.dxf`` too (``register_file_opener``, API 1.11): a new document with one sketch on XY holding
every layer, in the file's unit or else the new document's (DX1's second half).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from typing import Any

from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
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

from jjcad.core import collecting
from jjcad.core.document import Document
from jjcad.core.errors import plain_words
from jjcad.core.expressions import Quantity, evaluate
from jjcad.core.session import Held
from jjcad.core.sketch.dimension_display import value_text
from jjcad.core.sketch.check import refuse_past_reach
from jjcad.core.sketch.dxf import read_dxf
from jjcad.core.sketch.imported import UNIT_MM, UNIT_NAMES, ImportedDrawing, ImportFileError, place
from jjcad.core.sketch.model import Sketch, SketchError
from jjcad.core.sketch.read_job import LargeDrawing
from jjcad.core.sketch.transform import Similarity, transformed
from jjcad.core.units import Unit, file_unit
from jjcad.plugins.sketch import controller as ctl
from jjcad.plugins.sketch.feature import SketchFeature
from jjcad.plugins.sketch.file_ops import MISSING_UNITS, PER_LAYER, SINGLE, sketch_features, summary, unique_name  # noqa: F401 - unique_name kept importable here
from jjcad.plugins.sketch.insert_display import Display, ViewFit
from jjcad.plugins.sketch.insert_read import FileRead, LargeDisplay, placed_box, read_here
from jjcad.plugins.sketch.mirror_tools import ROW_SPACING, MessageLabel
from jjcad.plugins.sketch.tools import SketchTool
from jjcad.ui.theme import COMPACT_ROWS_PROPERTY

log = logging.getLogger(__name__)

COMMAND = "sketch.insert_dxf"
OPENER = "dxf"
NAME = "insert_dxf"
INSERT_MODES = ((SINGLE, "Single Sketch"), (PER_LAYER, "One Sketch per Layer"))
UNITS = ("mm", "cm", "m", "in", "ft")  # Fusion's length units
LAYER_ROWS = 6  # the layer list shows this many rows before it scrolls (the dialog fits 1366 x 768, decisions 43, 62)
XY = {"kind": "origin", "name": "XY"}


def insert_dxf(session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to pick from."""
    raise RuntimeError("Insert DXF needs the window's Command panel")


def _status(session, text: str) -> None:
    bar = getattr(session.ui, "statusBar", None)
    if callable(bar):
        bar().showMessage(text)


# -- a large drawing inserted by a worker (Phase 2.5 item E28; architecture rule 12) --------------------------------
POLL_MS = 100
CANCEL_BUTTON = "insert_cancel"
HELD = "{name} is being inserted: wait for it, or press Cancel in the status bar"
ANOTHER = "Another file is still being opened or inserted: wait for it, or press Cancel in the status bar"
_running: dict[int, tuple[Any, QTimer]] = {}


def insert_readout(name: str, progress: float | None, message: str, doing: str = "Inserting") -> str:
    """The status bar's line while a large drawing is inserted or opened: the file, the stage the worker is at and how
    far through it, or plainly that the stage gives no figure (the STEP import's words, Confirm row U125)."""
    if not message:
        return f"{doing} {name}..."
    if progress is None:
        return f"{doing} {name}: {message} (no progress figure for this stage)"
    return f"{doing} {name}: {message} ({progress * 100:.0f}%)"


def _status_button(session, key: str, text: str | None, callback=None) -> None:
    ui = session.ui
    if text is None:
        remover = getattr(ui, "remove_status_button", None)
        if callable(remover):
            remover(key)
    else:
        adder = getattr(ui, "add_status_button", None)
        if callable(adder):
            adder(key, text, callback)


def insert_running(session) -> bool:
    """Whether a file is being brought in now, a large drawing's insert or open or a STEP file's: there is one at a time."""
    return id(session) in _running or session.jobs.bringing_a_file()


def _follow(session, job: Any, name: str, doing: str, ended: Callable[[Any, bool], None], stands: Callable[[], bool] = lambda: True) -> None:
    """The status bar's progress line and Cancel button while ``job`` runs, the window's event loop going on; ``ended``
    runs on the window's thread once it is done, however it ended, with no mouse button held (a drag is never cut
    short by a step of the design), told whether Cancel was clicked: a click that comes as the job ends is still a
    cancel. Once ``stands`` says no (the design it was for has gone) the job is stopped and ``ended`` runs at once."""
    cancelled = False

    def cancel() -> None:
        nonlocal cancelled
        cancelled = True
        job.cancel()

    shown = insert_readout(name, None, "", doing)
    _status(session, shown)
    _status_button(session, CANCEL_BUTTON, "Cancel", cancel)
    # the window's own timer: it goes with the window, whose close has stopped the job, and never speaks to one that is gone
    window, key = session.ui, id(session)
    timer = QTimer(window if isinstance(window, QObject) else None)
    timer.setInterval(POLL_MS)
    timer.destroyed.connect(lambda *_gone: _running.pop(key, None))
    _running[key] = (job, timer)

    def over(stopped: bool) -> None:
        timer.stop()
        _running.pop(key, None)
        timer.deleteLater()
        _status_button(session, CANCEL_BUTTON, None)
        ended(job, stopped)

    def poll() -> None:
        nonlocal shown
        if not stands():
            job.cancel()
            over(True)
            return
        if not job.done:
            now = job.snapshot()
            text = insert_readout(name, now.get("progress"), now["message"], doing)
            if text != shown:  # the bar is written only when the worker has said something new
                shown = text
                _status(session, text)
            return
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
            return
        over(cancelled)

    timer.timeout.connect(poll)
    timer.start()


def insert_in_worker(session, command: str, params: dict, name: str, then: Callable[[], None] | None = None) -> Any:
    """OK on a large drawing (``insert_worker.WORKER_FROM`` entities or more): the insert runs as a job in a worker
    (``insert_worker.start``) and the window answers throughout. The status bar shows the stage and how far it is, with
    a Cancel button; the design takes no other edit meanwhile (``Session.held``). Once the job is done the typed
    ``command`` runs with the same ``params`` and takes what the job made: one undo step, the view fitted to the design,
    its words in the status bar; ``then`` runs after it. Cancel leaves the design as it was. A refusal before the job
    starts (``insert_worker.plan``) is raised to the dialog, which says it."""
    from jjcad.plugins.sketch import insert_worker

    job = insert_worker.start(session, command, params)
    document = session.document
    session.held = HELD.format(name=name)

    def ended(job: Any, stopped: bool) -> None:
        session.held = ""
        prepared = job.take()
        if session.document is not document:  # the design was closed meanwhile: what was made was for it alone
            _status(session, f"{name} was not inserted: the design it was for was closed.")
            return
        if stopped or job.state == "cancelled":
            _status(session, f"Insert of {name} cancelled: the design is as it was.")
            return
        if job.error is not None:
            _status(session, f"{name} was not inserted: {job.error.message}")
            return
        insert_worker.keep(session, prepared)
        try:
            words = session.invoke(command, params)["message"]
        except Exception as exc:  # noqa: BLE001 - a refusal is said in the status bar, its code in the log
            _status(session, f"{name} was not inserted: {plain_words(exc)}")
            return
        finally:
            insert_worker.drop(session)
        if then is not None:
            then()
        canvas = session.view
        if canvas is not None and getattr(canvas, "scene", None) is not None:
            canvas.fit()
        _status(session, words)

    _follow(session, job, name, "Inserting", ended, stands=lambda: session.document is document)
    return job


def _may_replace(session) -> bool:
    """Whether the open design's unsaved changes may go, by the window's own question (its registered close checks)."""
    ask = getattr(session.ui, "may_close", None)
    return bool(ask()) if callable(ask) else True


def open_in_worker(session, reader: str, path: str, title: str) -> Any:
    """File > Open of a large SVG or DXF (item E28): the new design's sketch is made by a worker while the window
    answers, the open design kept and editable until then, as a STEP file's open does; once made, the new design takes
    its place, unless the open one was changed since Open asked about it and the person, asked again, keeps it
    (decision 394). ``title`` heads the box a refusal is said in."""
    from jjcad.plugins.sketch import insert_worker

    parent = session.ui if hasattr(session.ui, "isVisible") else None
    if insert_running(session):
        QMessageBox.information(parent, "Open running", "Another file is still being read.")
        return None
    name = Path(path).name
    asked_of = (session.document, session.changes)  # the design Open's unsaved-changes question was answered for
    default = session.default_design_unit()
    job = insert_worker.start_open(session, reader, path, default.value)

    def ended(job: Any, stopped: bool) -> None:
        prepared = job.take()
        if stopped or job.state == "cancelled":
            _status(session, f"Open of {name} cancelled")
            return
        if job.error is not None or prepared is None or not prepared.features:
            _status(session, "")
            QMessageBox.warning(parent, title, job.error.message if job.error is not None else prepared.message)
            return
        if session.dirty and (session.document, session.changes) != asked_of and not _may_replace(session):
            _status(session, f"{name} was not opened: {session.title.rstrip('*')} was kept as it is.")
            return
        document = Document()
        document.display_unit = Unit(prepared.display_unit) if prepared.display_unit else default
        for feature in prepared.features:
            document.add_feature(feature)
        document.regenerate()
        with collecting.handed_over():
            session.set_document(document)
        _status(session, prepared.message)

    _follow(session, job, name, "Opening", ended)
    return job


def large(drawing) -> bool:
    """Whether OK hands a drawing to the worker: every one a worker read for the dialog, whose file is past what the
    window's thread reads at once however little it draws, and any other of ``WORKER_FROM`` entities or more."""
    from jjcad.plugins.sketch.insert_worker import WORKER_FROM

    return isinstance(drawing, LargeDrawing) or (drawing is not None and drawing.size >= WORKER_FROM)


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
    """File > Open of a ``.dxf``: a new document with one sketch on XY holding every layer (DX1's second half). The
    design takes the file's own unit when ``$INSUNITS`` names one JJ CAD offers, else the default unit for new designs
    (item E19, decision 298, Confirm row U124); a file that names none is read in that unit, as before."""
    parent = session.ui if hasattr(session.ui, "isVisible") else None
    try:
        drawing = read_here(read_dxf, path)
        if drawing is None:
            open_in_worker(session, "dxf", path, "Cannot open DXF file")
            return
        document = Document()
        document.display_unit = file_unit(drawing.stated_unit) or session.default_design_unit()
        unit = drawing.unit or document.display_unit.value
        sketch = Sketch(dict(XY))
        made = place(sketch, drawing, Similarity(UNIT_MM[unit]), None)
        if not made:
            raise SketchError(f"{drawing.name} has no geometry a sketch can hold")
        refuse_past_reach(sketch, drawing.name, "DXF")  # item E25, decision 365: a drawing past the reach opens nothing
        document.add_feature(SketchFeature("Sketch1", sketch.to_params()))
        document.regenerate()
    except SketchError as exc:  # ImportFileError is one
        QMessageBox.warning(parent, "Cannot open DXF file", str(exc))
        return
    session.set_document(document)
    _status(session, summary(drawing, len(made)))


def plane_text(plane: dict) -> str:
    """A picked plane as ``sketch.create`` takes it: an origin plane's name or a face's handle."""
    return str(plane.get("name", "XY")) if plane.get("kind") == "origin" else str(plane.get("id", ""))


def preview_options(session) -> dict:
    """The saved options the preview's sketch was given while the dialog was open (those apart from a new sketch's: the
    Sketch Palette's and the Browser's Show Dimensions): OK hands them to the typed insert, whose new sketch takes them,
    as the preview's sketch kept them when it was the inserted one (X7; E5f's review, the blocker and round 2)."""
    from jjcad.core.sketch.model import DEFAULT_OPTIONS

    editor = session.active_sketch if session.mode == "sketch" else None
    options = getattr(getattr(editor, "sketch", None), "options", None) or {}
    return {key: bool(options[key]) for key in DEFAULT_OPTIONS if key in options and options[key] != DEFAULT_OPTIONS[key]}


def leave_held_sketch(session, held: Held) -> None:
    """An Insert dialog's preview sketch (``Session.hold``) left and taken away (E5f). Before anything kept it, it is
    left and withdrawn with no line in the record (its leaving kept back with it); once a later step keeps it, it is
    left and deleted as typed steps of their own (``sketch.finish``, ``feature.delete``), the later step kept."""
    controller = ctl.controller(session)
    feature = getattr(held.step, "feature", None)
    if not held.written:
        with held.quietly():
            if controller.editor is not None and controller.editor.feature is feature:
                controller.finish()
        if held.withdraw() or feature not in session.document.features:
            return
    if controller.editor is not None and controller.editor.feature is feature:
        session.invoke("sketch.finish", {})
    if feature is not None and feature in session.document.features:
        session.invoke("feature.delete", {"name": feature.name})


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
        self.large = LargeDisplay(session, editor.plane)  # a drawing a worker read, shown by its arrays (item E28)
        self.finishing = False  # OK or Cancel is ending the tool: its stop is not a cancel to report back
        self.refresh()

    def prompt(self) -> str:
        return "Insert DXF: set the units, the distances and the layers; OK"

    def refresh(self) -> None:
        """The preview again from the dialog's values: each ticked layer's curves, sampled here once and not on
        every frame, drawn as fine as the screen's scale asks (``Display``, F22); the view fitted to them when their
        file was just chosen or Units just made them another size (F26)."""
        drawing, sim = self.dialog.drawing, self.dialog.placement()
        if isinstance(drawing, LargeDrawing):
            ticked = self.dialog.ticked_layers()
            self.display.set([])
            self.large.show(drawing, ticked, sim)
            self.dialog.view_fit.shown(self.editor.plane, placed_box(drawing.box(ticked), sim))
            self.changed()
            return
        self.large.clear()
        images = []
        for entity, _layer in drawing.on_layers(self.dialog.ticked_layers()) if drawing is not None else ():  # each ticked name compared once (item E15b)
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
        self.large.clear()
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
        self.drawing: ImportedDrawing | LargeDrawing | None = None
        self.read = FileRead(self, session, "dxf", self._loaded, self._said)  # a large file, read by a worker (item E28)
        self.plane: dict | None = None
        self.pick: PlaneSelect | None = None
        self.tool: InsertDxfTool | None = None
        self.view_fit = ViewFit(session)  # the view fitted to the drawing shown, put back on Cancel (F22)
        self.loading = False  # a file is being read in: the unit set from it is not the user's choice of Units (F26)
        self.held: Held | None = None  # the sketch made on the picked plane for the preview, held back until OK or Cancel (E5f)
        self.path = ""  # the file read, as OK hands it to the typed command
        self.was_dirty = True
        self.current: tuple[float, float] = (0.0, 0.0)  # X and Y Distance in millimetres as they last read
        self._done = False
        self.inserted = ""  # the typed command's words for the status bar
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
        if self.held is not None:  # the sketch that holds the preview is on the picked plane: the plane is settled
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
        """The file chosen: read here and shown at once, or a large one by a worker while the dialog stays in use."""
        self.read.stop()
        try:
            drawing = read_here(read_dxf, path)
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
        self.drawing, self.path = drawing, str(path)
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
        self.message.setText(drawing.skipped_message() if not drawing.size else "")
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
        listed = self.drawing.layer_rows() if self.drawing is not None else []  # every layer and its count, from one pass over the drawing
        names = [name for name, _held in listed]
        for name, held in listed:
            item = QListWidgetItem(f"{name} ({held})", self.layers)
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
        if self._done or self.tool is not None or self.drawing is None or not self.drawing.size:
            return
        controller = ctl.controller(self.session)
        editor = self._editor()
        if editor is None:
            if self.plane is None:
                return
            self.view_fit.remember()  # the view before the sketch is entered: Cancel puts it back (F22)
            self._stop_pick()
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
        """The sketch made on the picked plane for the preview, left and taken away with no step left; when a later
        step keeps it (a parameter added while the dialog was open), left and deleted as steps of their own, the
        later step kept (Insert SVG's rule, X7's review, finding 1), each a typed command (E5f)."""
        held, self.held = self.held, None
        if held is None:
            return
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
            self.message.setText("Select a DXF file to insert")
            return
        if large(self.drawing) and (self.session.held or insert_running(self.session)):
            self.message.setText(self.session.held or ANOTHER)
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
        editor, held, tool = self._editor(), self.held, self.tool
        per_layer = self.mode.currentData() == PER_LAYER
        values: dict = {"file": self.path, "mode": PER_LAYER if per_layer else SINGLE, "units": self.units.currentData(), "x": self.current[0], "y": self.current[1], "layers": layers}
        kept = held is not None and held.written  # a step came after the preview's sketch (a parameter added): it stays, the curves go into it
        if editor is not None and not per_layer and (held is None or kept):
            # into the active sketch; or into the preview's sketch when a later step kept it, which keeps it and adds the
            # curves as a step of their own, as Insert SVG does
            if large(self.drawing):  # item E28: the dialog closes and a worker inserts it, the window answering
                if self._worker_takes(values, then=self._finish_kept if held is not None else None):
                    self.held = None
                    self.view_fit.keep()
                    self.close_quietly()
                return
            if tool is not None:
                tool.finishing = True
            if not self._insert(values):
                if tool is not None:
                    tool.finishing = False
                return
            if held is not None:
                self.held = None
                self._end_tool()
                self.session.invoke("sketch.finish", {})  # the new sketch left closed (DX23)
        else:
            plane = self.plane if editor is None or held is not None else dict(editor.sketch.plane)
            if plane is None:
                self.message.setText("Click an origin plane or a planar face for the new sketch")
                return
            document = self.session.document
            counters = document.counters()  # the check names nothing: the command names the sketches it makes
            try:  # refused in words before the preview goes: nothing on the layers ticked (a large drawing: by its worker)
                if not large(self.drawing):
                    sketch_features(document, self.drawing, self.placement(), layers, plane, per_layer)
            except SketchError as exc:
                self.message.setText(str(exc))
                return
            finally:
                document.restore_counters(counters)
            options = preview_options(self.session) if held is not None else {}  # read before the preview's sketch goes
            self._end_tool()
            if held is not None:
                self._withdraw_sketch()  # the preview's sketch goes; the inserted sketches are the one step
            elif editor is not None:
                self.session.invoke("sketch.finish", {})  # One Sketch per Layer: the open sketch is finished first (S123)
            params = {**values, "plane": plane_text(plane), **({"options": options} if options else {})}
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
        """The preview's sketch, kept by a later step, left closed with the drawing in it (DX23)."""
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
        """OK's values handed to the typed ``sketch.insert_dxf``; its words for the status bar kept, or its refusal on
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
        editor = self._editor() if self.held is None else None  # the user's own sketch, which stays open
        self.close_quietly()
        if editor is not None:
            editor.notify("dialog_closed")  # the dialog's refusal goes with it (U88)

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


def insert_dxf_dialog(session, parent: QWidget | None = None) -> InsertDxfDialog:
    return InsertDxfDialog(session, parent)
