"""The keyboard shortcut list: a command dialog in the right dock, opened by
the Help button or Ctrl+/. Rows come from the window's shortcut bindings
(every command with a shortcut, grouped by category), so a plugin's keys
appear here without any extra registration. A filter field narrows the list
and doubles as the chunk 4 text-entry test field.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLineEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from jjcad.api import Session


HELP_TEXT = "Keys work anywhere in the window except inside a text field."


class ShortcutList(QWidget):
    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 6, 6, 6)
        column.setSpacing(4)
        self.filter = QLineEdit(self)
        self.filter.setObjectName("shortcut_filter")
        self.filter.setPlaceholderText("Filter")
        self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(self.refresh)
        column.addWidget(self.filter)
        self.tree = QTreeWidget(self)
        self.tree.setObjectName("shortcut_tree")
        self.tree.setColumnCount(2)
        self.tree.setHeaderLabels(["Command", "Key"])
        self.tree.setRootIsDecorated(False)
        self.tree.setIndentation(10)
        self.tree.setSelectionMode(QTreeWidget.SelectionMode.NoSelection)
        self.tree.setToolTip(HELP_TEXT)
        column.addWidget(self.tree, 1)
        self.refresh()

    def bindings(self):
        binder = getattr(self.session.ui, "shortcuts", None)
        return binder.bindings() if binder is not None else []

    def refresh(self) -> None:
        needle = self.filter.text().strip().lower()
        self.tree.clear()
        groups: dict[str, QTreeWidgetItem] = {}
        for binding in self.bindings():
            text = f"{binding.spec.label} {binding.key} {binding.spec.category}".lower()
            if needle and needle not in text:
                continue
            group = groups.get(binding.spec.category)
            if group is None:
                group = QTreeWidgetItem([binding.spec.category])
                group.setFlags(Qt.ItemFlag.ItemIsEnabled)
                group.setForeground(0, Qt.GlobalColor.gray)
                self.tree.addTopLevelItem(group)
                groups[binding.spec.category] = group
            row = QTreeWidgetItem([binding.spec.label, binding.key])
            row.setData(0, Qt.ItemDataRole.UserRole, binding.spec.id)
            if binding.conflict_with:
                row.setText(1, f"{binding.key} (used by {binding.conflict_with})")
                row.setForeground(1, Qt.GlobalColor.gray)
                row.setToolTip(1, f"{binding.spec.label} did not get this key: {binding.conflict_with} registered it first.")
            group.addChild(row)
        self.tree.expandAll()
        self.tree.resizeColumnToContents(0)

    def rows(self) -> list[tuple[str, str]]:
        """(command ID, key text) for every visible row, for tests."""
        out: list[tuple[str, str]] = []
        for i in range(self.tree.topLevelItemCount()):
            group = self.tree.topLevelItem(i)
            for j in range(group.childCount()):
                child = group.child(j)
                out.append((child.data(0, Qt.ItemDataRole.UserRole), child.text(1)))
        return out


