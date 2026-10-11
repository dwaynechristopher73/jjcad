"""Application bar: file and edit buttons on the left, document title on the right.

Its buttons come from panels registered under the pseudo-tab ``app_bar``, so
any plugin can add a button here with ``add_to_panel``.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from jjcad.api import Session
from jjcad.api.ui import Region
from jjcad.plugins.shell.panels import PanelRow

APP_BAR_TAB = "app_bar"


class AppBar(Region):
    region_id = "app_bar"

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(session, parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        brand = QLabel("JJ CAD")
        brand.setObjectName("brand")
        brand.setStyleSheet("font-weight: bold; padding: 0 10px;")
        row.addWidget(brand)
        self.panels = PanelRow(session, APP_BAR_TAB, self, with_labels=False)
        row.addWidget(self.panels, 1)
        self.title = QLabel()
        self.title.setObjectName("document_title")
        self.title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.title.setStyleSheet("padding: 0 10px;")
        row.addWidget(self.title)
        self._refresh()

    def on_session_event(self, event: str) -> None:
        if event in ("document", "dirty", "history"):
            self._refresh()

    def _refresh(self) -> None:
        self.title.setText(self.session.title)
        save = self.panels.button("file.save")
        if save is not None:
            save.setEnabled(self.session.can_save)
            save.setToolTip("Save (Ctrl+S)" if self.session.can_save else "A file opened for viewing cannot be saved")
            for command_id in ("file.save", "file.save_as"):
                action = save.action(command_id)
                if action is not None:
                    action.setEnabled(self.session.can_save)
        undo = self.panels.button("edit.undo")
        redo = self.panels.button("edit.redo")
        if undo is not None:
            undo.setEnabled(self.session.undo.can_undo)
            undo.setToolTip(f"Undo {self.session.undo.undo_label() or ''}".strip())
        if redo is not None:
            redo.setEnabled(self.session.undo.can_redo)
            redo.setToolTip(f"Redo {self.session.undo.redo_label() or ''}".strip())
