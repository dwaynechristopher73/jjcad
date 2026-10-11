"""Browser tree: the document, its settings, origin and bodies."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.api.ui import Region, icon

ROLE_ID = Qt.ItemDataRole.UserRole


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
        settings.addChild(QTreeWidgetItem([f"Units: {doc.display_unit.value}"]))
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
        self.tree.expandAll()
        self._updating = False
        self._reflect_selection()

    def body_items(self) -> list[QTreeWidgetItem]:
        root = self.tree.topLevelItem(0)
        bodies = root.child(2)
        return [bodies.child(i) for i in range(bodies.childCount())]

    def _on_tree_selection(self) -> None:
        if self._updating:
            return
        ids = [item.data(0, ROLE_ID) for item in self.tree.selectedItems() if item.data(0, ROLE_ID)]
        self.session.set_selection(ids)

    def _reflect_selection(self) -> None:
        self._updating = True
        selected = set(self.session.selection)
        for item in self.body_items():
            item.setSelected(item.data(0, ROLE_ID) in selected)
        self._updating = False
