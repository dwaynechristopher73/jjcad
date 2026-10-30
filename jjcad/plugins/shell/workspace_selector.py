"""Workspace selector: the drop-down at the left of the toolbar row.

Lists every workspace in the registry. Disabled workspaces (modules that
are not built yet) are shown greyed out.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QHBoxLayout, QMenu, QToolButton, QWidget

from jjcad.api import Session
from jjcad.api.ui import Region, icon, set_check_mark


class WorkspaceSelector(Region):
    region_id = "workspace_selector"

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.button = QToolButton(self)
        self.button.setObjectName("workspace_button")
        self.button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.button.setIcon(icon("chevron-down"))
        self.menu = QMenu(self.button)
        self.button.setMenu(self.menu)
        row.addWidget(self.button)
        self.actions: dict[str, QAction] = {}
        for spec in session.registry.workspaces():
            action = QAction(spec.label, self.menu)
            action.setObjectName(f"action:workspace.{spec.id}")  # found by name by the hands-on scripts (chunk 6 item T3)
            action.setData(spec.id)
            action.setEnabled(spec.enabled)
            action.setCheckable(True)
            if not spec.enabled:
                action.setToolTip(f"{spec.label} is not available yet")
            action.triggered.connect(lambda checked=False, wid=spec.id: self.session.set_workspace(wid))
            self.menu.addAction(action)
            self.actions[spec.id] = action
        if not session.workspace:
            enabled = [w for w in session.registry.workspaces() if w.enabled]
            if enabled:
                session.set_workspace(enabled[0].id)
        self._refresh()

    def on_session_event(self, event: str) -> None:
        if event == "workspace":
            self._refresh()

    def _refresh(self) -> None:
        current = self.session.workspace
        for wid, action in self.actions.items():
            set_check_mark(action, wid == current)
        label = self.session.registry.workspace(current).label if current else "Workspace"
        self.button.setText(label.upper())
