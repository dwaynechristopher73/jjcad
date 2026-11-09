"""Navigation bar: the strip at the bottom centre of the canvas with orbit,
pan and zoom modes, fit, home, the standard views and the Grids and Snaps
menu with Grid Settings (Autodesk: "On the navigation toolbar ... select the
Grids and Snaps menu", "Select Grid Settings"; chunk 6b item N20).

An ordinary child widget over the canvas (the canvas is a QOpenGLWidget
that Qt composites), so it can be translucent and rounded.
"""

from __future__ import annotations

import shiboken6
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QMenu, QToolButton, QWidget

from jjcad.api import Session
from jjcad.api.ui import CommandButton, Region, icon, run_safely, theme

MODE_COMMANDS = {"view.orbit": "orbit", "view.pan": "pan", "view.zoom": "zoom"}
BUTTONS = ("view.orbit", "view.pan", "view.zoom", "view.fit", "view.home")
VIEW_MENU = ("view.top", "view.bottom", "view.front", "view.back", "view.left", "view.right", "view.iso")
GRID_MENU = ("view.grid_settings",)  # Fusion's Grids and Snaps menu: Grid Settings built (N20), the rest backlog P62
ICON_SIZE = 20


class NavBar(Region):
    region_id = "navbar"

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        self.setObjectName(self.region_id)  # the stylesheet selector below needs it now
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(
            f"QWidget#navbar {{ background-color: rgba(51, 51, 51, 225); border: 1px solid {theme.BORDER};"
            f" border-radius: 6px; }}"
        )
        row = QHBoxLayout(self)
        row.setContentsMargins(4, 2, 4, 2)
        row.setSpacing(2)
        self.buttons: dict[str, CommandButton] = {}
        registry = session.registry
        for command_id in BUTTONS:
            if not registry.has_command(command_id):
                continue
            button = CommandButton(session, registry.command(command_id), self, text_under_icon=False, size=ICON_SIZE)
            if command_id in MODE_COMMANDS:
                button.setCheckable(True)
            row.addWidget(button)
            self.buttons[command_id] = button
        self.views = QToolButton(self)
        self.views.setObjectName("cmd:view.menu")
        self.views.setIcon(icon("cube"))
        self.views.setToolTip("Standard views")
        self.views.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.views)
        for command_id in VIEW_MENU:
            if registry.has_command(command_id):
                spec = registry.command(command_id)
                action = menu.addAction(icon(spec.icon or "cube"), spec.label)
                action.setObjectName(f"action:{command_id}")
                action.triggered.connect(lambda _checked=False, cid=command_id: run_safely(session, cid, self.window()))
        self.views.setMenu(menu)
        row.addWidget(self.views)
        self.grids = QToolButton(self)
        self.grids.setObjectName("cmd:view.grids_menu")
        self.grids.setIcon(icon("grid-pattern"))
        self.grids.setToolTip("Grids and Snaps")
        self.grids.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        grids = QMenu(self.grids)
        grids.setObjectName("menu:view.grids_menu")  # as a toolbar dropdown's menu is named: the hands-on scripts find its entries inside it
        for command_id in GRID_MENU:
            if registry.has_command(command_id):
                spec = registry.command(command_id)
                action = grids.addAction(icon(spec.icon or "grid-pattern"), spec.label)
                action.setObjectName(f"action:{command_id}")
                action.triggered.connect(lambda _checked=False, cid=command_id: run_safely(session, cid, self.window()))
        self.grids.setMenu(grids)
        row.addWidget(self.grids)
        self.refresh()

    def on_session_event(self, event: str) -> None:
        if event == "view":
            self.refresh()

    def refresh(self) -> None:
        if not shiboken6.isValid(self):
            return
        mode = getattr(self.session.view, "mode", None)
        for command_id, button in self.buttons.items():
            if command_id in MODE_COMMANDS:
                button.setChecked(MODE_COMMANDS[command_id] == mode)
