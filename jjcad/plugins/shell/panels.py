"""Panel rendering shared by the app bar and the toolbar.

A panel is a named group of command buttons (Fusion's "Create", "Modify"...).
``PanelRow`` renders every panel of one toolbar tab from the registry. The
panels sit in a horizontal scroll area, so a row wider than the window
(the Sketch tab's Create and Constraints panels on a 1024 px screen, found
by the Windows Actions runner in chunk 2) scrolls instead of forcing the
window past the screen edge; widgets added to the row after the panels
(the Finish Sketch button) stay outside the scroll area, always visible.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.api.ui import CommandButton
from jjcad.core.registry import PanelSpec


class PanelWidget(QWidget):
    def __init__(self, session: Session, spec: PanelSpec, parent: QWidget | None = None, with_label: bool = True) -> None:
        super().__init__(parent)
        self.setObjectName("panel")
        self.panel_id = spec.id
        column = QVBoxLayout(self)
        column.setContentsMargins(4, 0, 4, 0)
        column.setSpacing(0)
        buttons = QWidget()
        row = QHBoxLayout(buttons)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        self.buttons: list[CommandButton] = []
        for item in session.registry.panel_items(spec.id):
            if not session.registry.has_command(item.command_id):
                continue
            dropdown = [session.registry.command(cid) for cid in item.dropdown if session.registry.has_command(cid)]
            button = CommandButton(
                session, session.registry.command(item.command_id), buttons,
                text_under_icon=with_label, dropdown=dropdown, menu_only=item.menu_only,
            )
            row.addWidget(button)
            self.buttons.append(button)
        column.addWidget(buttons)
        if with_label:
            label = QLabel(spec.label.upper())
            label.setObjectName("panel_label")
            label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            column.addWidget(label)


class PanelRow(QWidget):
    """All non-empty panels of one tab, separated by thin vertical lines."""

    def __init__(
        self,
        session: Session,
        tab_id: str,
        parent: QWidget | None = None,
        with_labels: bool = True,
        empty_text: str | None = "No tools in this tab yet",
        room_for_bar: bool = True,
    ) -> None:
        super().__init__(parent)
        self.tab_id = tab_id
        self.room_for_bar = room_for_bar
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
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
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

    def sizeHint(self):  # noqa: N802 - Qt override
        """As tall as the panels (the scroll area would otherwise ask for a
        default viewport height); as wide as they are when there is room. A
        ``room_for_bar`` row is taller by the scroll bar if it shows at the moment
        of asking; the toolbar's rows are not: their row kept a height read while
        the window was still narrow, and the canvas changed with the first sketch
        (decision 136)."""
        hint = self.inner.sizeHint()
        bar = self.scroll.horizontalScrollBar()
        extra = bar.sizeHint().height() if self.room_for_bar and bar.isVisible() else 0
        return hint.grownBy(self.layout().contentsMargins()) + type(hint)(0, extra)

    def minimumSizeHint(self):  # noqa: N802 - Qt override
        """Never wider than a few buttons: the row scrolls instead of growing the window."""
        hint = self.sizeHint()
        return type(hint)(min(hint.width(), 120), hint.height())

    @staticmethod
    def _separator() -> QFrame:
        line = QFrame()
        line.setObjectName("panel_separator")
        line.setFrameShape(QFrame.Shape.VLine)
        line.setFixedWidth(1)
        return line

    def button(self, command_id: str) -> CommandButton | None:
        for panel in self.panels:
            for button in panel.buttons:
                if button.command_id == command_id:
                    return button
        return None
