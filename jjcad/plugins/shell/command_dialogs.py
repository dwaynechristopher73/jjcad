"""Right-docked command dialog host.

A command registered with ``register_command_dialog`` opens here when it is
invoked. The dialog widget is created by the plugin's factory and shown with
a header; the plugin's widget owns its OK and Cancel behaviour and calls
``close_command()`` on this region (via ``session.ui.close_command_dialog``)
when done.

The dialog sits in a scroll area under the header, so a dialog taller than
the dock scrolls inside it and never asks the dock, and so the window, for
its own height (session 4c Fix B: the Text dialog's ten rows grew the
window to 830 px on a 768 px screen; Fusion's panels never resize the main
window). A dialog's ``button_row`` (its OK and Cancel, API 1.9) is taken
out of the scrolling part and shown under it, at the panel's bottom, so it
is always in view (session 4f fix 1, backlog P19: Fusion shows a command
dialog whole). The panel asks for the dialog's whole height
(``sizeHint``), which the host gives it when the dialog opens, and its
least height is its header and button row (``dock_keeps_minimum``), so
the dock's own scroll never takes OK away.

While a dialog is open the panel's own header is hidden and folds into the
dock's title bar (decision 62): the title reads the dialog's name
(``dock_title_changed``) and the title's close button cancels the dialog
(``close_from_dock``), so the dialog carries one title and its rows get the
header's room.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QStackedWidget, QToolButton, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.api.ui import Region, icon

DIALOG_MIN_BODY = 40  # px of the dialog's own rows kept in view under the header, above the buttons
# The header with no dialog open: "No command dialog" while a sketch tool with no dialog runs (the
# running tool is named by its toolbar highlight, Fusion's way), "No active command" otherwise
# (question 3 of the chunk 5 build order, Dwayne's approval of 2026-10-24).
NO_COMMAND = "No active command"
NO_DIALOG = "No command dialog"


class CommandDialogs(Region):
    region_id = "command_dialogs"
    dock_keeps_minimum = True  # the host's dock body is never shorter than this region's minimum (its header and buttons)
    dock_title_changed = Signal(str)  # the dock's title while a dialog is open; "" gives the dock its own title back

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        self.setMinimumWidth(260)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        header = QWidget(self)
        header.setObjectName("dialog_header")
        self.header = header
        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(8, 4, 4, 4)
        self.header_label = QLabel(NO_COMMAND)
        self.header_label.setObjectName("dialog_title")
        self.close_button = QToolButton(header)
        self.close_button.setObjectName("dialog_close")
        self.close_button.setIcon(icon("x"))
        self.close_button.setToolTip("Cancel")
        self.close_button.clicked.connect(self.close_command)
        self.close_button.hide()
        header_row.addWidget(self.header_label, 1)
        header_row.addWidget(self.close_button)
        column.addWidget(header)
        self.stack = QStackedWidget(self)
        self.empty = QLabel("Pick a command from the toolbar")
        self.empty.setObjectName("dim")
        self.empty.setWordWrap(True)
        self.empty.setContentsMargins(8, 8, 8, 8)
        self.stack.addWidget(self.empty)
        column.addWidget(self.stack, 1)
        self.footer = QWidget(self)  # the active dialog's button row, under the scrolling part
        self.footer.setObjectName("dialog_footer")
        self.footer_layout = QVBoxLayout(self.footer)
        self.footer_layout.setContentsMargins(0, 0, 0, 0)
        self.footer.hide()
        column.addWidget(self.footer)
        self.active_command: str | None = None
        self.active_widget: QWidget | None = None
        self.scroll: QScrollArea | None = None  # the active dialog's scroll area
        self.button_row: QWidget | None = None  # the active dialog's OK and Cancel, in the footer

    def open_command(self, command_id: str) -> QWidget | None:
        spec = self.session.registry.command_dialog(command_id)
        if spec is None:
            return None
        self.close_command()
        widget = spec.factory(self.session, self)
        row = getattr(widget, "button_row", None)
        if isinstance(row, QWidget):
            if widget.layout() is not None:
                widget.layout().removeWidget(row)  # out of the dialog's own column, so the footer takes it without a warning
            self.footer_layout.addWidget(row)
            self.footer.show()
            self.button_row = row
        scroll = QScrollArea(self)
        scroll.setObjectName("dialog_scroll")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.viewport().setObjectName("dialog_body")
        scroll.setWidget(widget)
        self.stack.addWidget(scroll)
        self.stack.setCurrentWidget(scroll)
        label = self.session.registry.command(command_id).label
        self.header_label.setText(label)
        self.close_button.show()
        self.header.hide()  # decision 62: the name and the close button are the dock title's while the dialog is open
        self.active_command = command_id
        self.active_widget = widget
        self.scroll = scroll
        self.dock_title_changed.emit(label)
        self.updateGeometry()
        return widget

    def close_command(self) -> None:
        had_dialog = self.active_widget is not None
        if self.button_row is not None:
            self.footer_layout.removeWidget(self.button_row)
            self.button_row.deleteLater()
        self.button_row = None
        self.footer.hide()
        if self.scroll is not None:
            self.stack.removeWidget(self.scroll)
            self.scroll.deleteLater()  # the dialog with it
        self.scroll = None
        self.active_widget = None
        self.active_command = None
        self.header_label.setText(self._idle_header())
        self.close_button.hide()
        self.header.show()
        self.stack.setCurrentWidget(self.empty)
        if had_dialog:
            self.dock_title_changed.emit("")
        self.updateGeometry()
        closed = getattr(self.window(), "command_dialog_closed", None)
        if had_dialog and callable(closed):  # the keyboard goes back where the command started, now (decision 53)
            closed()

    def close_from_dock(self) -> bool:
        """The dock title's close button: Cancel while a dialog is open (decision 62), as the header's was; False
        with no dialog, and the dock hides as any dock's does."""
        if self.active_widget is None:
            return False
        self.close_button.click()  # the dialogs answer the header button's click as their Cancel
        return True

    def _header_height(self) -> int:
        return 0 if self.header.isHidden() else self.header.sizeHint().height()

    def _idle_header(self) -> str:
        editor = self.session.active_sketch
        running = self.session.mode == "sketch" and editor is not None and getattr(editor, "tool", None) is not None
        return NO_DIALOG if running else NO_COMMAND

    def on_session_event(self, event: str) -> None:
        if event == "mode" and self.active_command is None:  # a sketch tool started or ended (``SketchEditor.set_tool``)
            self.header_label.setText(self._idle_header())

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        """The whole dialog with its header and buttons: the height the host gives the panel when a dialog opens."""
        hint = super().sizeHint()
        if self.active_widget is None:
            return hint
        height = self._header_height() + self.active_widget.sizeHint().height() + (self.footer.sizeHint().height() if self.button_row is not None else 0)
        return QSize(hint.width(), height)

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        """The header and the button row, and a little of the dialog: less than that, and OK would scroll away."""
        hint = super().minimumSizeHint()
        if self.button_row is None:
            return hint
        return QSize(hint.width(), self._header_height() + self.footer.sizeHint().height() + DIALOG_MIN_BODY)

