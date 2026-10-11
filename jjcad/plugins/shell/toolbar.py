"""Toolbar: tabs for the active workspace, each tab a row of panels."""

from __future__ import annotations

from PySide6.QtWidgets import QStackedWidget, QTabBar, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.api.ui import Region
from jjcad.plugins.shell.panels import PanelRow


class Toolbar(Region):
    region_id = "toolbar"

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        self.tabs = QTabBar(self)
        self.tabs.setObjectName("toolbar_tabs")
        self.tabs.setDrawBase(False)
        self.tabs.setExpanding(False)
        self.stack = QStackedWidget(self)
        column.addWidget(self.tabs)
        column.addWidget(self.stack)
        self.tabs.currentChanged.connect(self.stack.setCurrentIndex)
        self.tab_ids: list[str] = []
        self._build()

    def on_session_event(self, event: str) -> None:
        if event == "workspace":
            self._build()

    def _build(self) -> None:
        self.tabs.blockSignals(True)
        while self.tabs.count():
            self.tabs.removeTab(0)
        while self.stack.count():
            page = self.stack.widget(0)
            self.stack.removeWidget(page)
            page.deleteLater()
        self.tab_ids = []
        for spec in self.session.registry.toolbar_tabs(self.session.workspace):
            self.tabs.addTab(spec.label)
            self.stack.addWidget(PanelRow(self.session, spec.id, self))
            self.tab_ids.append(spec.id)
        self.tabs.blockSignals(False)
        if self.tab_ids:
            self.tabs.setCurrentIndex(0)
            self.stack.setCurrentIndex(0)

    def current_tab(self) -> str | None:
        index = self.tabs.currentIndex()
        return self.tab_ids[index] if 0 <= index < len(self.tab_ids) else None

    def select_tab(self, tab_id: str) -> None:
        self.tabs.setCurrentIndex(self.tab_ids.index(tab_id))

    def panel_row(self, tab_id: str | None = None) -> PanelRow:
        index = self.tab_ids.index(tab_id) if tab_id else self.tabs.currentIndex()
        return self.stack.widget(index)
