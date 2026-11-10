"""Toolbar: tabs for the active workspace, each tab a row of panels.

While ``Session.mode`` names a context (``"sketch"``), the contextual tabs
registered for it (API 1.6) replace the workspace's tabs, as Fusion's
Sketch tab does, and the tab's ``finish_command`` (Finish Sketch) sits at
the right end of the row as a button in the accent colour.
"""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QTabBar, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.api.ui import CommandButton, Region, theme
from jjcad.plugins.shell.panels import PanelRow

log = logging.getLogger(__name__)

FINISH_STYLE = f"QToolButton {{ background-color: {theme.ACCENT}; color: white; border: 1px solid {theme.ACCENT}; border-radius: 3px; padding: 3px 10px; }} QToolButton:hover {{ background-color: {theme.ACCENT_HOVER}; }}"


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
        self._built_for: tuple = ()
        self._build()

    def on_session_event(self, event: str) -> None:
        if event in ("workspace", "mode"):
            if self.tab_ids and self._tab_set() == self._built_for:
                self._show_running_tool()  # a tool started or ended: the row keeps its tab and its buttons (chunk 6b item N14)
            else:
                self._build()

    def _tab_set(self) -> tuple:
        """What the row's tabs are built from: the workspace, the context and the tabs registered for them. A tool's start
        or end sends "mode" too (``SketchEditor.set_tool``) and changes none of them."""
        specs = self.session.registry.toolbar_tabs(self.session.workspace, self.context)
        return (self.session.workspace, self.context, tuple(spec.id for spec in specs))

    def _show_running_tool(self) -> None:
        """The running tool's button marked on every tab. The row is not rebuilt for it (decision 145), and since the
        row fits its window (chunk 6b item N22) a lit button is in view wherever it shows; a tool with no button on the
        row, one run from a panel's drop-down or one whose icon a narrow window hid, lights none (U34)."""
        for index in range(self.stack.count()):
            self._mark_running_tool(self.stack.widget(index))

    @property
    def context(self) -> str:
        """The contextual tab set showing (``"sketch"``), or "" for the workspace tabs."""
        return self.session.mode if self.session.registry.toolbar_tabs(self.session.workspace, self.session.mode) else ""

    def _build(self) -> None:
        self.tabs.blockSignals(True)
        while self.tabs.count():
            self.tabs.removeTab(0)
        while self.stack.count():
            page = self.stack.widget(0)
            self.stack.removeWidget(page)
            page.deleteLater()
        self.tab_ids = []
        self.finish_button: CommandButton | None = None
        for spec in self.session.registry.toolbar_tabs(self.session.workspace, self.context):
            self.tabs.addTab(spec.label)
            page = PanelRow(self.session, spec.id, self, fit=True)
            self._mark_running_tool(page)
            self._relight_after_clicks(page)
            if spec.finish_command and self.session.registry.has_command(spec.finish_command):
                button = CommandButton(self.session, self.session.registry.command(spec.finish_command), page, text_under_icon=True)
                button.setObjectName(f"finish:{spec.id}")
                button.setStyleSheet(FINISH_STYLE)
                page.layout().addWidget(button, 0)
                self.finish_button = button
            self.stack.addWidget(page)
            self.tab_ids.append(spec.id)
        self.tabs.blockSignals(False)
        self._built_for = self._tab_set()
        if self.tab_ids:
            self.tabs.setCurrentIndex(0)
            self.stack.setCurrentIndex(0)

    def _mark_running_tool(self, page: PanelRow) -> None:
        """The button of the sketch tool that is running shows checked (API 1.6); a row item with ``lit`` (API 1.14:
        the Select panel's Select, lit while no tool runs, decision 268) shows checked while it says so."""
        editor = self.session.active_sketch
        tool_id = getattr(editor, "tool_id", "") if editor is not None else ""
        for panel in page.panels:
            for button in panel.buttons:
                item = panel.row_items.get(button.command_id)
                if item is not None and item.lit is not None:
                    running = self._lit(item)
                else:
                    spec = self.session.registry.sketch_tool_for_command(button.command_id)
                    running = bool(tool_id) and spec is not None and spec.tool_id == tool_id
                button.setCheckable(True)  # Qt ignores setChecked on a button that is not checkable: uncheck it first
                button.setChecked(running)
                button.setCheckable(running)

    def _lit(self, item) -> bool:
        try:
            return bool(item.lit(self.session))
        except Exception:  # noqa: BLE001 - a broken add-on's lit() must not break the row
            log.exception("lit() of %s failed", item.command_id)
            return False

    def _relight_after_clicks(self, page: PanelRow) -> None:
        """A lit button is a checked one, and Qt unchecks a checked button that is clicked. A sketch tool's button is
        marked again by the tool's own start; an item lit by ``lit`` may change nothing when clicked (Select with no
        tool running), so the row is marked again after each click on it."""
        for panel in page.panels:
            for button in panel.buttons:
                item = panel.row_items.get(button.command_id)
                if item is not None and item.lit is not None:
                    button.clicked.connect(lambda _checked=False: self._show_running_tool())

    def current_tab(self) -> str | None:
        index = self.tabs.currentIndex()
        return self.tab_ids[index] if 0 <= index < len(self.tab_ids) else None

    def select_tab(self, tab_id: str) -> None:
        self.tabs.setCurrentIndex(self.tab_ids.index(tab_id))

    def panel_row(self, tab_id: str | None = None) -> PanelRow:
        index = self.tab_ids.index(tab_id) if tab_id else self.tabs.currentIndex()
        return self.stack.widget(index)
