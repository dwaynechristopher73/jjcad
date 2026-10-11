"""Right-docked command dialog host.

A command registered with ``register_command_dialog`` opens here when it is
invoked. The dialog widget is created by the plugin's factory and shown with
a header; the plugin's widget owns its OK and Cancel behaviour and calls
``close_command()`` on this region (via ``session.ui.close_command_dialog``)
when done.
"""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QLabel, QStackedWidget, QToolButton, QVBoxLayout, QWidget

from jjcad.api import Session
from jjcad.api.ui import Region, icon


class CommandDialogs(Region):
    region_id = "command_dialogs"

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        self.setMinimumWidth(260)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        header = QWidget(self)
        header.setObjectName("dialog_header")
        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(8, 4, 4, 4)
        self.header_label = QLabel("No active command")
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
        self.active_command: str | None = None
        self.active_widget: QWidget | None = None

    def open_command(self, command_id: str) -> QWidget | None:
        spec = self.session.registry.command_dialog(command_id)
        if spec is None:
            return None
        self.close_command()
        widget = spec.factory(self.session, self)
        self.stack.addWidget(widget)
        self.stack.setCurrentWidget(widget)
        self.header_label.setText(self.session.registry.command(command_id).label)
        self.close_button.show()
        self.active_command = command_id
        self.active_widget = widget
        return widget

    def close_command(self) -> None:
        if self.active_widget is not None:
            self.stack.removeWidget(self.active_widget)
            self.active_widget.deleteLater()
        self.active_widget = None
        self.active_command = None
        self.header_label.setText("No active command")
        self.close_button.hide()
        self.stack.setCurrentWidget(self.empty)
