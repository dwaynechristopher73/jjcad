"""Browser tree: the document, its settings, origin, bodies and sketches.

The Sketches folder (Phase 2, U2) lists every Sketch feature with a padlock
icon when it is fully constrained (an empty sketch counts) and a
quarter-circle icon when not (reference section 3). Right-click a sketch
row for Edit Sketch; a double-click edits it too (U2); Export DXF is on the
same menu (Fusion's route, chunk 6 item X5).
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.api.ui import Region, icon, run_safely

ROLE_ID = Qt.ItemDataRole.UserRole
SKETCH_PREFIX = "sketch:"
UNITS_COMMAND = "document.units"
EXPORT_DXF_COMMAND = "sketch.export_dxf"  # the sketch plugin's, when it is loaded


class UnitsRow(QWidget):
    """Document Settings > Units: the unit's name, and the Change Active Units button, shown while the pointer is
    over the row (Fusion: "Hover over Units in the browser tree to show the Change Active Units icon"; chunk 6 X2)."""

    def __init__(self, text: str, can_change: bool, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("browser_units_row")
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 4, 0)
        row.setSpacing(4)
        self.label = QLabel(text, self)
        self.label.setObjectName("browser_units")
        row.addWidget(self.label)
        row.addStretch(1)
        self.change = QToolButton(self)
        self.change.setObjectName("browser_change_units")
        self.change.setIcon(icon("ruler-measure"))
        self.change.setToolTip("Change Active Units")
        self.change.setAutoRaise(True)
        policy = self.change.sizePolicy()
        policy.setRetainSizeWhenHidden(True)  # the row keeps its height and width with the button hidden
        self.change.setSizePolicy(policy)
        self.change.setVisible(False)
        self.can_change = can_change
        row.addWidget(self.change)

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.change.setVisible(self.can_change)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.change.setVisible(False)
        super().leaveEvent(event)


class Browser(Region):
    region_id = "browser"

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        self.tree = QTreeWidget(self)
        self.tree.setObjectName("browser_tree")
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
        self.tree.itemSelectionChanged.connect(self._on_tree_selection)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_context_menu)
        column.addWidget(self.tree)
        self._updating = False
        self.refresh()

    def on_session_event(self, event: str) -> None:
        if event in ("document", "history", "dirty"):
            self.refresh()
        elif event == "selection":
            self._reflect_selection()

    def refresh(self) -> None:
        self._updating = True
        self.tree.clear()
        doc = self.session.document
        root = QTreeWidgetItem([self.session.title])
        root.setIcon(0, icon("folder"))
        self.tree.addTopLevelItem(root)
        settings = QTreeWidgetItem(["Document Settings"])
        settings.setIcon(0, icon("settings"))
        units = QTreeWidgetItem([""])  # no ID: clicking the row selects nothing (X2's review, note 1)
        settings.addChild(units)
        root.addChild(settings)
        origin = QTreeWidgetItem(["Origin"])
        origin.setIcon(0, icon("circle-dot"))
        for name in ("XY", "XZ", "YZ"):
            origin.addChild(QTreeWidgetItem([f"{name} plane"]))
        root.addChild(origin)
        bodies = QTreeWidgetItem([f"Bodies ({len(doc.bodies)})"])
        bodies.setIcon(0, icon("box"))
        for body_id in sorted(doc.bodies):
            item = QTreeWidgetItem([body_id])
            item.setIcon(0, icon("cube"))
            item.setData(0, ROLE_ID, body_id)
            item.setToolTip(0, f"{body_id}, created by {doc.bodies[body_id].created_by}")
            bodies.addChild(item)
        root.addChild(bodies)
        sketch_features = [f for f in doc.features if f.type_name == "Sketch"]
        sketches = QTreeWidgetItem([f"Sketches ({len(sketch_features)})"])
        sketches.setIcon(0, icon("folder"))
        for feature in sketch_features:
            result = doc.sketches.get(feature.name)
            constrained = result is not None and result.report.fully_constrained
            item = QTreeWidgetItem([feature.name])
            item.setIcon(0, icon("sketch-locked" if constrained else "sketch-free"))
            item.setData(0, ROLE_ID, SKETCH_PREFIX + feature.name)
            state = "fully constrained" if constrained else (f"{result.report.dof} degrees of freedom" if result is not None else "not regenerated")
            item.setToolTip(0, f"{feature.name}, {state}. Double-click or right-click to edit")
            sketches.addChild(item)
        root.addChild(sketches)
        self.tree.expandAll()
        self.units_row = UnitsRow(f"Units: {doc.display_unit.value}", self.session.registry.has_command(UNITS_COMMAND), self.tree)
        self.units_row.change.clicked.connect(self._change_units)
        self.tree.setItemWidget(units, 0, self.units_row)
        self._updating = False
        self._reflect_selection()

    def _change_units(self) -> None:
        try:
            self.session.invoke(UNITS_COMMAND)
        except Exception as exc:  # noqa: BLE001 - shown, never a crash
            bar = getattr(self.window(), "statusBar", None)
            if callable(bar):
                bar().showMessage(str(exc), 4000)

    def body_items(self) -> list[QTreeWidgetItem]:
        root = self.tree.topLevelItem(0)
        bodies = root.child(2)
        return [bodies.child(i) for i in range(bodies.childCount())]

    def sketch_items(self) -> list[QTreeWidgetItem]:
        root = self.tree.topLevelItem(0)
        sketches = root.child(3)
        return [sketches.child(i) for i in range(sketches.childCount())]

    def sketch_item(self, name: str) -> QTreeWidgetItem | None:
        for item in self.sketch_items():
            if item.text(0) == name:
                return item
        return None

    def _sketch_name(self, item: QTreeWidgetItem | None) -> str | None:
        data = item.data(0, ROLE_ID) if item is not None else None
        return data[len(SKETCH_PREFIX):] if isinstance(data, str) and data.startswith(SKETCH_PREFIX) else None

    def _edit(self, name: str) -> None:
        if self.session.registry.has_command("sketch.edit"):
            try:
                self.session.run("sketch.edit", name)
            except Exception as exc:  # noqa: BLE001 - shown, never a crash
                bar = getattr(self.window(), "statusBar", None)
                if callable(bar):
                    bar().showMessage(str(exc), 4000)

    def _on_double_click(self, item: QTreeWidgetItem, _column: int) -> None:
        name = self._sketch_name(item)
        if name is not None:
            self._edit(name)

    def _on_context_menu(self, pos: QPoint) -> None:
        item = self.tree.itemAt(pos)
        name = self._sketch_name(item)
        if name is None:
            return
        menu = QMenu(self.tree)
        menu.setObjectName("browser_sketch_menu")
        action = menu.addAction(icon("sketch"), "Edit Sketch")
        action.setObjectName("action:sketch.edit")
        action.triggered.connect(lambda _checked=False, n=name: self._edit(n))
        if self.session.registry.has_command("sketch.show_dimensions"):
            # Show Dimensions (reference 1, 10.2): the dimensions shown outside the sketch, off until turned on
            # here, saved with the file (chunk 3; apart from the palette's own since session 4f fix 3)
            feature = next((f for f in self.session.document.features if f.name == name), None)
            shown = bool(feature.params.get("options", {}).get("show_dimensions_outside", False)) if feature is not None and isinstance(getattr(feature, "params", None), dict) else False
            show = menu.addAction("Show Dimensions")
            show.setObjectName("action:sketch.show_dimensions")
            show.setCheckable(True)
            show.setChecked(shown)
            show.triggered.connect(lambda checked=False, n=name: self._show_dimensions(n, checked))
        if self.session.registry.has_command(EXPORT_DXF_COMMAND):
            # Export DXF ([A8]: "Right-click the sketch name and select Export DXF."; chunk 6 item X5)
            export = menu.addAction(icon("file-export"), "Export DXF")
            export.setObjectName(f"action:{EXPORT_DXF_COMMAND}")
            export.triggered.connect(lambda _checked=False, n=name: self._export_dxf(n))
        self.context_menu = menu
        menu.popup(self.tree.viewport().mapToGlobal(pos))

    def _export_dxf(self, name: str) -> None:
        """The Export DXF dialog with the right-clicked sketch chosen in it."""
        try:
            dialog = self.session.invoke(EXPORT_DXF_COMMAND)
        except Exception as exc:  # noqa: BLE001 - shown, never a crash
            bar = getattr(self.window(), "statusBar", None)
            if callable(bar):
                bar().showMessage(str(exc), 4000)
            return
        select = getattr(dialog, "select_sketch", None)
        if callable(select):
            select(name)

    def _show_dimensions(self, name: str, shown: bool) -> None:
        try:
            self.session.run("sketch.show_dimensions", name, bool(shown))
        except Exception as exc:  # noqa: BLE001 - shown, never a crash
            bar = getattr(self.window(), "statusBar", None)
            if callable(bar):
                bar().showMessage(str(exc), 4000)

    def _on_tree_selection(self) -> None:
        if self._updating:
            return
        ids = [item.data(0, ROLE_ID) for item in self.tree.selectedItems() if item.data(0, ROLE_ID)]
        if self.session.mode == "sketch":
            return  # the 3D selection is not changed from the Browser while a sketch is edited
        self.session.set_selection(ids)

    def _reflect_selection(self) -> None:
        self._updating = True
        selected = set(self.session.selection)
        for item in self.body_items():
            item.setSelected(item.data(0, ROLE_ID) in selected)
        self._updating = False
