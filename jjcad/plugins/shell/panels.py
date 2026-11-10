"""Panel rendering shared by the app bar and the toolbar.

A panel is a named group of command buttons (Fusion's "Create", "Modify"...).
``PanelRow`` renders every panel of one toolbar tab from the registry.

A toolbar tab's panels are Fusion's (chunk 6b item N22, decisions 44 and
263): the row shows icons alone, and under them each panel's name with a down
arrow, which opens a drop-down listing every tool of the panel, the ones kept
off the row (``on_row=False``) among them, so no tool is lost. Such a row
never scrolls: in a window too narrow for it, icons hide from the right end
of the longest panel first until the row fits, each still run from its
panel's drop-down (``PanelRow.fit``).

The app bar's panels have no names: its row keeps the horizontal scroll area
a row wider than the window scrolls in. Widgets added to a row after the
panels (the Finish Sketch button) stay outside that area, always visible.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMenu, QScrollArea, QToolButton, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.api.ui import CommandButton, command_action, forget_hover_after, icon, theme
from jjcad.core.registry import PanelItemSpec, PanelSpec

MENU_ARROW_PX = 10  # the down arrow beside a panel's name


class PanelWidget(QWidget):
    """One panel: its buttons in a row and, with ``with_label``, its name under them as the button that opens the
    panel's drop-down (``menu_button``, ``menu``; ``action(command_id)`` gives an entry of it or of its submenus)."""

    def __init__(self, session: Session, spec: PanelSpec, parent: QWidget | None = None, with_label: bool = True) -> None:
        super().__init__(parent)
        self.setObjectName("panel")
        self.session = session
        self.panel_id = spec.id
        self.menu_button: QToolButton | None = None
        self.menu: QMenu | None = None
        self.actions_by_id: dict[str, QAction] = {}
        column = QVBoxLayout(self)
        column.setContentsMargins(4, 0, 4, 0)
        column.setSpacing(0)
        self.button_row = QWidget()
        row = QHBoxLayout(self.button_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        self.buttons: list[CommandButton] = []
        self.row_items: dict[str, PanelItemSpec] = {}  # the row's items by command: the toolbar reads an item's ``lit``
        items = [item for item in session.registry.panel_items(spec.id) if session.registry.has_command(item.command_id)]
        for item in items:
            if not item.on_row:
                continue
            self.row_items[item.command_id] = item
            # a named panel's drop-down holds an item's variants as a submenu, so its row button is plain
            split = not with_label or item.menu_only
            dropdown = [session.registry.command(cid) for cid in item.dropdown if session.registry.has_command(cid)] if split else []
            button = CommandButton(
                session, session.registry.command(item.command_id), self.button_row,
                text_under_icon=False, dropdown=dropdown, menu_only=item.menu_only, named_tip=with_label,
            )
            row.addWidget(button)
            self.buttons.append(button)
        column.addWidget(self.button_row, 0, Qt.AlignmentFlag.AlignHCenter)
        if with_label:
            self._add_menu(spec, items)
            column.addWidget(self.menu_button, 0, Qt.AlignmentFlag.AlignHCenter)

    def _add_menu(self, spec: PanelSpec, items: list) -> None:
        """The panel's name with a down arrow, opening the drop-down of every tool of the panel."""
        registry = self.session.registry
        button = QToolButton(self)
        button.setObjectName(f"panel_menu:{spec.id}")
        button.setProperty(theme.PANEL_MENU_PROPERTY, True)  # a quiet label that lights under the pointer
        button.setText(spec.label.upper())
        button.setIcon(icon("chevron-down"))
        button.setIconSize(QSize(MENU_ARROW_PX, MENU_ARROW_PX))
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        button.setLayoutDirection(Qt.LayoutDirection.RightToLeft)  # the arrow after the name, as Fusion's
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setToolTip(f"Every {spec.label} tool")
        menu = QMenu(button)
        menu.setObjectName(f"menu:{spec.id}")
        menu.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        for item in items:
            if item.separator_before and not menu.isEmpty():
                menu.addSeparator()
            command = registry.command(item.command_id)
            variants = [registry.command(cid) for cid in item.dropdown if registry.has_command(cid)]
            if variants and not item.menu_only:
                submenu = menu.addMenu(icon(command.icon or "square-rotated"), item.group_label or command.label)
                submenu.setObjectName(f"menu:{spec.id}:{item.command_id}")
                submenu.menuAction().setObjectName(f"group:{item.command_id}")
                for variant in variants:
                    self.actions_by_id[variant.id] = command_action(self.session, submenu, variant, self)
            else:
                self.actions_by_id[command.id] = command_action(self.session, menu, command, self)
        button.setMenu(menu)
        forget_hover_after(button, menu)
        self.menu_button, self.menu = button, menu

    def action(self, command_id: str) -> QAction | None:
        """The drop-down's entry for a command, in the panel's menu or one of its submenus; None when it has none."""
        return self.actions_by_id.get(command_id)

    def shown_buttons(self) -> list[CommandButton]:
        """The row's buttons a narrow window has not hidden."""
        return [button for button in self.buttons if not button.isHidden()]


class PanelRow(QWidget):
    """All non-empty panels of one tab, separated by thin vertical lines. With ``fit`` (the toolbar's rows) the row
    never scrolls: ``fit`` hides icons until the panels are no wider than the room they have."""

    def __init__(
        self,
        session: Session,
        tab_id: str,
        parent: QWidget | None = None,
        with_labels: bool = True,
        empty_text: str | None = "No tools in this tab yet",
        fit: bool = False,
    ) -> None:
        super().__init__(parent)
        self.tab_id = tab_id
        self.fits = fit
        self.panels: list[PanelWidget] = []
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(2)
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("panel_scroll")
        # a click on a toolbar button never takes the keyboard: a scroll area takes click focus by default, so the
        # row held it after every button click and Qt passed it on to the command line strip when the tool started
        # (Dwayne's finding F2, decision 53); the wheel still scrolls the row
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidgetResizable(True)
        bar = Qt.ScrollBarPolicy.ScrollBarAlwaysOff if fit else Qt.ScrollBarPolicy.ScrollBarAsNeeded
        self.scroll.setHorizontalScrollBarPolicy(bar)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setObjectName("toolbar_row")  # the toolbar's own background, not the window's
        self.inner = QWidget()
        self.inner.setObjectName("toolbar_row")
        row = QHBoxLayout(self.inner)
        row.setContentsMargins(0, 2, 0, 2)
        row.setSpacing(2)
        for spec in session.registry.panels(tab_id):
            if not session.registry.panel_items(spec.id):
                continue  # a panel with nothing in it is not shown
            if self.panels:
                row.addWidget(self._separator())
            panel = PanelWidget(session, spec, self.inner, with_label=with_labels)
            row.addWidget(panel)
            self.panels.append(panel)
        if not self.panels and empty_text:
            empty = QLabel(empty_text)
            empty.setObjectName("dim")
            row.addWidget(empty)
        row.addStretch(1)
        self.scroll.setWidget(self.inner)
        outer.addWidget(self.scroll, 1)
        self._full_hint = None  # the panels' hint with every icon showing: what the row asks for

    def sizeHint(self):  # noqa: N802 - Qt override
        """As tall as the panels (the scroll area would otherwise ask for a default viewport height) and as wide as
        they are with every icon showing. Never taller for a scroll bar: a row that asked for the bar's height kept
        whatever the window's width made of it at the moment of asking, the toolbar's row until the first sketch
        (decision 136) and the app bar's 10 px for good (decision 209)."""
        if self._full_hint is None or not any(button.isHidden() for panel in self.panels for button in panel.buttons):
            self._full_hint = self.inner.sizeHint()
        return self._full_hint.grownBy(self.layout().contentsMargins())

    def minimumSizeHint(self):  # noqa: N802 - Qt override
        """Never wider than a few buttons: the row hides icons, or scrolls, instead of growing the window."""
        hint = self.sizeHint()
        return type(hint)(min(hint.width(), 120), hint.height())

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        if self.fits:
            self.fit(self.width() - self._beside_panels())

    def _beside_panels(self) -> int:
        """The width the row's other widgets take (Finish Sketch, added after the panels) with the gaps between."""
        layout = self.layout()
        others = [layout.itemAt(i).widget() for i in range(layout.count()) if layout.itemAt(i).widget() is not self.scroll]
        return sum(w.sizeHint().width() + layout.spacing() for w in others if w is not None and not w.isHidden())

    def fit(self, room: int) -> None:
        """Hide icons until the panels are no wider than ``room`` pixels: from the right end of the panel showing the
        most icons, the later panel of two showing as many (Constraints, then Create, decision 263). Every panel keeps
        its name and arrow, so a hidden icon's tool still runs from its drop-down; with room again the icons return."""
        self.setUpdatesEnabled(False)
        try:
            for panel in self.panels:
                for button in panel.buttons:
                    button.setHidden(False)
            while self._panels_width() > room:
                longest = max(self.panels, key=lambda p: (len(p.shown_buttons()), self.panels.index(p)), default=None)
                if longest is None or not longest.shown_buttons():
                    break
                longest.shown_buttons()[-1].setHidden(True)
        finally:
            self.setUpdatesEnabled(True)

    def _panels_width(self) -> int:
        """The width the panels ask for with the icons now showing. Each widget between a button and the row is told
        its hint is stale (``updateGeometry`` drops the hint its layout item keeps and marks the layout above it): Qt
        passes a hidden button's news up only through posted events, after this loop has ended."""
        for panel in self.panels:
            panel.button_row.updateGeometry()
            panel.updateGeometry()
        return self.inner.layout().sizeHint().width()

    @staticmethod
    def _separator() -> QFrame:
        line = QFrame()
        line.setObjectName("panel_separator")
        line.setFrameShape(QFrame.Shape.VLine)
        line.setFixedWidth(1)
        return line

    def button(self, command_id: str) -> CommandButton | None:
        """The row's button for a command (hidden or not), None when the command has none on the row."""
        for panel in self.panels:
            for button in panel.buttons:
                if button.command_id == command_id:
                    return button
        return None

    def panel(self, panel_id: str) -> PanelWidget | None:
        return next((panel for panel in self.panels if panel.panel_id == panel_id), None)

    def action(self, command_id: str) -> QAction | None:
        """The drop-down entry for a command in whichever panel lists it."""
        for panel in self.panels:
            action = panel.action(command_id)
            if action is not None:
                return action
        return None
