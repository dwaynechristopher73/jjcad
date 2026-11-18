"""The Sketch Palette (reference 2.1, plan 1.1 palette row, answer 9): a
right-docked region shown while a sketch is open.

Fixed rows: the **Linetype** selector (Normal, Construction, Centerline)
for new geometry, which also converts the selected entities; **Look At**,
which turns the camera square on to the plane. Then one check box per
option registered through API 1.7 ``register_palette_option`` (the sketch
plugin registers Auto look at sketch, Sketch Grid, Snap to grid, Show
Profile, Show Points, Show Dimensions, Show Constraints and Show
Construction Geometries that way, as an add-on would); the boxes read
their state from the option's getter whenever the sketch, its options or
the mode change. Sketch options live in ``Sketch.options`` and are saved
with the sketch; Auto look at sketch is a preference. **Feature Options**
(chunk 4 item 8; reference 2.1): while a tool of a sub-type group runs
(API 1.9 ``register_tool_subtype``: the rectangles, the circles, the arcs)
a selector lists the group's tools with the running one chosen; choosing
another starts it in place of the running tool, dropping the picks so far
(departure 15). Defaults per U6: grid on, snap off, every Show on.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtCore import QSize
from PySide6.QtWidgets import QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from jjcad.api import Session, plain_words
from jjcad.api.ui import Region, run_safely
from jjcad.core.sketch.model import LINETYPES

REGION_ID = "sketch_palette"
LINETYPE_LABELS = {"normal": "Normal", "construction": "Construction", "centerline": "Centerline"}
FEATURE_OPTIONS_IDLE = "Feature Options appear while a create tool runs"
FEATURE_OPTIONS_NONE = "{label} has no other types"


class SketchPalette(Region):
    region_id = REGION_ID
    # Minimized to its title bar rather than closed, as Fusion's (session 4e, departure 36 as changed):
    # the host gives its title bar a minimize control in place of the close X
    dock_minimizes = True

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        self.setMinimumWidth(200)
        # The rows live in a scroll area so the dock can be short: on a 1024 x 720
        # screen the palette's full height would otherwise force the window past
        # the screen edge (measured in chunk 2, 350 px of rows under the Command dock).
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("palette_scroll")
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setObjectName("palette_body")
        self.body = QWidget()
        self.body.setObjectName("palette_body")
        column = QVBoxLayout(self.body)
        column.setContentsMargins(8, 6, 8, 6)
        column.setSpacing(4)
        heading = QLabel("Options")
        heading.setObjectName("panel_label")
        column.addWidget(heading)
        row = QHBoxLayout()
        row.addWidget(QLabel("Linetype"))
        self.linetype = QComboBox(self)
        self.linetype.setObjectName("palette_linetype")
        for key in LINETYPES:
            self.linetype.addItem(LINETYPE_LABELS[key], key)
        self.linetype.currentIndexChanged.connect(self._on_linetype)
        row.addWidget(self.linetype, 1)
        column.addLayout(row)
        self.look_at = QPushButton("Look At", self)
        self.look_at.setObjectName("palette_look_at")
        self.look_at.setToolTip("Turn the camera to face the sketch plane")
        self.look_at.clicked.connect(lambda: run_safely(self.session, "sketch.look_at", self))
        column.addWidget(self.look_at)
        self.boxes: dict[str, QCheckBox] = {}
        for spec in self.session.registry.palette_options():
            box = QCheckBox(spec.label, self)
            box.setObjectName(f"palette:{spec.id}")
            if spec.tooltip:
                box.setToolTip(spec.tooltip)
            box.toggled.connect(lambda checked, option_id=spec.id: self._on_toggled(option_id, checked))
            column.addWidget(box)
            self.boxes[spec.id] = box
        feature_heading = QLabel("Feature Options")
        feature_heading.setObjectName("panel_label")
        column.addWidget(feature_heading)
        self.feature_options = QLabel(FEATURE_OPTIONS_IDLE)
        self.feature_options.setObjectName("palette_feature_options")
        self.feature_options.setWordWrap(True)
        column.addWidget(self.feature_options)
        self.feature_types = QComboBox(self)
        self.feature_types.setObjectName("palette_feature_types")
        self.feature_types.setToolTip("Switch the running tool to another type (the picks so far are dropped)")
        self.feature_types.activated.connect(self._on_feature_type)
        self.feature_types.hide()
        column.addWidget(self.feature_types)
        column.addStretch(1)
        self.scroll.setWidget(self.body)
        outer.addWidget(self.scroll, 1)
        self._updating = False
        self._editor = None
        self._in_sketch = session.mode == "sketch"  # as the host places the dock (dock_wanted)
        self._attach()
        self.refresh()

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        """Short enough never to grow the window: the rows scroll instead."""
        return QSize(200, 80)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return self.body.sizeHint()

    # -- events ------------------------------------------------------------------------------
    def on_session_event(self, event: str) -> None:
        if event == "mode":
            self._attach()
            self.refresh()
            self._sync_visibility()
        elif event in ("document", "history"):
            self.refresh()

    def _attach(self) -> None:
        editor = self.session.active_sketch if self.session.mode == "sketch" else None
        if editor is self._editor:
            return
        if self._editor is not None:
            self._editor.unsubscribe(self._on_editor_event)
        self._editor = editor
        if editor is not None:
            editor.subscribe(self._on_editor_event)

    def _on_editor_event(self, event: str) -> None:
        if event in ("options", "sketch", "tool", "leave"):
            self.refresh()

    def teardown(self) -> None:
        if self._editor is not None:
            self._editor.unsubscribe(self._on_editor_event)
            self._editor = None
        super().teardown()

    def dock_wanted(self) -> bool:
        """The host hides this dock at placement and on Reset layout while it is not wanted."""
        return self.session.mode == "sketch"

    def _sync_visibility(self) -> None:
        """Shown on entering a sketch, hidden on leaving it (reference section
        1), and only then: a tool starting or ending is a mode event too, and a
        minimized palette stays minimized until it is expanded, Reset layout
        or the View menu's Sketch Palette (departure 36 as changed)."""
        in_sketch = self.session.mode == "sketch"
        if in_sketch == self._in_sketch:
            return
        self._in_sketch = in_sketch
        ui = self.session.ui
        setter = getattr(ui, "set_dock_visible", None)
        if callable(setter) and REGION_ID in getattr(ui, "docks", {}):
            setter(REGION_ID, in_sketch)

    # -- state -------------------------------------------------------------------------------
    def refresh(self) -> None:
        editor = self._editor
        self._updating = True
        try:
            self.setEnabled(editor is not None)
            if editor is not None:
                index = self.linetype.findData(editor.linetype)
                if index >= 0 and index != self.linetype.currentIndex():
                    self.linetype.setCurrentIndex(index)
            for spec in self.session.registry.palette_options():
                box = self.boxes.get(spec.id)
                if box is None:
                    continue
                try:
                    value = bool(spec.getter(self.session)) if editor is not None else False
                except Exception:  # noqa: BLE001 - a broken option must not break the palette
                    value = False
                if box.isChecked() != value:
                    box.setChecked(value)
            self._refresh_feature_options(editor)
        finally:
            self._updating = False

    def _refresh_feature_options(self, editor) -> None:
        tool = getattr(editor, "tool", None) if editor is not None else None
        tool_id = editor.tool_id if tool is not None else ""
        group = self.session.registry.subtype_group(tool_id) if tool_id else None
        if group is None:
            self.feature_types.hide()
            self.feature_options.show()
            label = getattr(tool, "label", "") or tool_id
            self.feature_options.setText(FEATURE_OPTIONS_NONE.format(label=label) if tool is not None else FEATURE_OPTIONS_IDLE)
            return
        subtypes = self.session.registry.tool_subtypes(group)
        ids = [s.tool_id for s in subtypes]
        if [self.feature_types.itemData(i) for i in range(self.feature_types.count())] != ids:
            self.feature_types.clear()
            for spec in subtypes:
                self.feature_types.addItem(spec.label, spec.tool_id)
        self.feature_types.setCurrentIndex(ids.index(tool_id))
        self.feature_options.hide()
        self.feature_types.show()

    def _on_feature_type(self, index: int) -> None:
        if self._updating or self._editor is None:
            return
        tool_id = self.feature_types.itemData(index)
        if not tool_id or tool_id == self._editor.tool_id:
            return
        spec = self.session.registry.sketch_tool(tool_id)
        run_safely(self.session, spec.command_id, self)
        canvas = self.session.view
        if canvas is not None:
            canvas.setFocus()  # the keys go back to the canvas (Esc, the value boxes' digits)

    def _on_linetype(self, index: int) -> None:
        if self._updating or self._editor is None:
            return
        key = self.linetype.itemData(index)
        editor = self._editor
        selected = [i for i in editor.selection if i in editor.sketch.entities]
        try:  # the palette collects: the linetype and the selection handed to its command (item E5e)
            self.session.invoke("sketch.linetype", {"linetype": key, "entities": selected})
        except Exception as exc:  # noqa: BLE001 - say what went wrong, keep the palette alive
            bar = getattr(self.session.ui, "statusBar", None)
            if callable(bar):
                bar().showMessage(f"Linetype: {plain_words(exc)}", 4000)
            self.refresh()

    def _on_toggled(self, option_id: str, checked: bool) -> None:
        if self._updating or self._editor is None:
            return
        spec = self.session.registry.palette_option(option_id)
        try:
            spec.setter(self.session, bool(checked))
        except Exception as exc:  # noqa: BLE001 - say what went wrong, keep the palette alive
            bar = getattr(self.session.ui, "statusBar", None)
            if callable(bar):
                bar().showMessage(f"{spec.label}: {plain_words(exc)}", 4000)
            self.refresh()

    def box(self, option_id: str) -> QCheckBox:
        return self.boxes[option_id]


_ = Qt  # the Qt namespace is kept for readers of the object names
