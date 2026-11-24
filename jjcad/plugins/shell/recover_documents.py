"""Recover Documents (Phase 2.5 item E13): the recovery copies JJ CAD keeps of designs that were never saved, listed with
Open and Delete, as Fusion's File > Recover Documents lists them ("The recovered design opens in a document tab."; "The
recovery file is removed from the cache."; https://help.autodesk.com/cloudhelp/ENU/Fusion-Designs/files/ASM-RECOVER-DESIGN.htm).
What a copy is, and how long it stays, is ``jjcad.core.recovery``.

The list opens in the Command panel from the arrow beside Save (JJ CAD's app bar has no File menu; that arrow's menu is
the File panel's own) and by itself at a launch that finds a copy (``jjcad.ui.recovery_timer``), so nothing at launch
waits for an answer. Its columns are the design and when it was copied; a row's tooltip and the line under the list name
the design's own file, and the last line says how to come back to the list, as Autodesk's does ("showing you the path of
how to retrieve the dialog once closed", its November 2021 post, read 2026-11-24). JJ CAD has one design open at a time,
so one copy opens at a time and the list closes with it.

``recovery.list``, ``recovery.open`` and ``recovery.delete`` are the typed operations: Open replaces the open design, so
its unsaved changes are asked about first, and Delete cannot be taken back, so it asks (Confirm row U126).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QHeaderView, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from jjcad.api import CommandRefused, ExecuteContext, Session, coded
from jjcad.core import recovery
from jjcad.plugins.shell.file_commands import open_failure_text

COMMAND = "file.recover"
LIST, OPEN, DELETE = "recovery.list", "recovery.open", "recovery.delete"
SOME = "Copies JJ CAD kept of designs whose last changes were not saved:"
NONE = "There are no recovery copies."
AGAIN = "Recover Documents, under the arrow beside Save, shows this list again."
NEVER_SAVED = "Never saved to a file"
STATUS_MS = 6000


# -- the typed operations ---------------------------------------------------------------------------------------------
def execute_list(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """``recovery.list``: the copies no running JJ CAD holds, the newest first."""
    return {"copies": [{"copy": c.id, "name": c.name, "path": c.path, "at": c.at, "problem": c.problem} for c in recovery.copies()]}


def execute_open(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """``recovery.open``: the design in a copy, open and unsaved, under its own file's name. The copy stays until the
    design is saved. What the open design had unsaved was asked about before this runs (its class; item E4)."""
    session = ctx.session
    try:
        document = session.open_recovered(str(params["copy"]))
    except OSError as exc:  # the copy's file went or may not be read, between the list and now
        raise coded(OSError(open_failure_text("the recovery copy", exc)), "file.format", params=("copy",)) from exc
    return {"path": document.path or "", "unit": document.display_unit.value, "message": document.open_message or ""}


def execute_delete(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """``recovery.delete``: a copy taken away for good."""
    copy = recovery.delete(str(params["copy"]))
    return {"copy": copy.id, "name": copy.name}


def delete_at_risk(session: Session, params: dict[str, Any] | None) -> str:
    """What Delete destroys: the copy named, or nothing when there is none by that name (the run says so). A copy the
    list does not name at this moment (another JJ CAD holds it) is asked about too."""
    wanted = str((params or {}).get("copy") or "")
    for copy in recovery.copies():
        if copy.id == wanted:
            return f"the recovery copy of {copy.name} of {when(copy.at)} would be gone, and the changes in it with it"
    file = recovery.file_of(wanted)
    return "a recovery copy would be gone, and the changes in it with it" if file is not None and file.exists() else ""


delete_at_risk.param = "copy"  # type: ignore[attr-defined]  # the parameter at fault, named in the refusal


def list_copies(session: Session) -> dict[str, Any]:
    return session.execute(LIST, {}).unwrap()


def open_copy(session: Session, **params: Any) -> dict[str, Any]:
    return session.execute(OPEN, params).unwrap()


def delete_copy(session: Session, **params: Any) -> dict[str, Any]:
    return session.execute(DELETE, params).unwrap()


def recover_documents(session: Session) -> None:
    """Without a window (the command has a dialog, so ``Session.invoke`` normally opens it): nothing to show."""
    raise coded(RuntimeError("Recover Documents needs the window's Command panel"), "needs.window")


def when(at: str) -> str:
    """A copy's time as the list shows it: ``24 Nov 2026 12:04``; the text as it stands where it is no time."""
    try:
        moment = datetime.fromisoformat(at)
    except ValueError:
        return at
    return f"{moment.day} {moment:%b %Y %H:%M}"


# -- the list ---------------------------------------------------------------------------------------------------------
class RecoverDocuments(QWidget):
    """The list in the Command panel: Open, Delete and Close."""

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("recover_documents")
        self.session = session
        self.region = parent  # the Command panel, which closes the dialog
        column = QVBoxLayout(self)
        column.setContentsMargins(8, 8, 8, 8)
        self.caption = QLabel(self)
        self.caption.setObjectName("recover_caption")
        self.caption.setWordWrap(True)
        column.addWidget(self.caption)
        self.tree = QTreeWidget(self)
        self.tree.setObjectName("recover_list")
        self.tree.setColumnCount(2)
        self.tree.setHeaderLabels(["Design", "Copied"])
        self.tree.setRootIsDecorated(False)
        self.tree.setMinimumHeight(120)
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.itemSelectionChanged.connect(self._selected)
        column.addWidget(self.tree, 1)
        self.place = QLabel(self)
        self.place.setObjectName("recover_place")
        self.place.setWordWrap(True)
        column.addWidget(self.place)
        self.again = QLabel(AGAIN, self)
        self.again.setObjectName("dim")
        self.again.setWordWrap(True)
        column.addWidget(self.again)
        self.button_row = QWidget(self)
        self.button_row.setObjectName("recover_buttons")
        buttons = QHBoxLayout(self.button_row)
        buttons.setContentsMargins(8, 6, 8, 8)
        buttons.addStretch(1)
        self.open_button = QPushButton("Open", self.button_row)
        self.open_button.setObjectName("recover_open")
        self.open_button.clicked.connect(self.open_selected)
        self.delete_button = QPushButton("Delete", self.button_row)
        self.delete_button.setObjectName("recover_delete")
        self.delete_button.clicked.connect(self.delete_selected)
        self.close_button = QPushButton("Close", self.button_row)
        self.close_button.setObjectName("recover_close")
        self.close_button.clicked.connect(self.reject)
        for button in (self.open_button, self.delete_button, self.close_button):
            buttons.addWidget(button)
        column.addWidget(self.button_row)
        self.refresh()

    def refresh(self) -> None:
        """Read the copies again; the first is selected."""
        listed = self.session.execute(LIST, {})
        copies = listed.value["copies"] if listed.ok else []
        self.tree.clear()
        for copy in copies:
            row = QTreeWidgetItem([copy["name"], when(copy["at"])])
            row.setData(0, Qt.ItemDataRole.UserRole, copy)
            place = copy["problem"] or copy["path"] or NEVER_SAVED
            for column in range(2):
                row.setToolTip(column, f"{place}\nCopied {when(copy['at'])}")
            self.tree.addTopLevelItem(row)
        self.caption.setText(SOME if copies else listed.error.message if listed.error is not None else NONE)
        if copies:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self._selected()

    def copy(self) -> dict[str, Any] | None:
        """The selected row's copy."""
        rows = self.tree.selectedItems()
        return rows[0].data(0, Qt.ItemDataRole.UserRole) if rows else None

    def _selected(self) -> None:
        copy = self.copy()
        self.place.setText("" if copy is None else copy["problem"] or copy["path"] or NEVER_SAVED)
        self.open_button.setEnabled(copy is not None and not copy["problem"])
        self.delete_button.setEnabled(copy is not None)

    def open_selected(self) -> None:
        copy = self.copy()
        if copy is None:
            return
        try:
            opened = self.session.invoke(OPEN, {"copy": copy["copy"]})
        except CommandRefused as exc:
            self._say(exc.error.message)
            self.refresh()
            return
        if opened is None:  # the person said no to losing the open design's changes
            return
        self._close()
        self._say(opened["message"] or f"{copy['name']} as it was at {when(copy['at'])}. Save makes it the design; until then the copy is kept.")

    def delete_selected(self) -> None:
        copy = self.copy()
        if copy is None:
            return
        try:
            deleted = self.session.invoke(DELETE, {"copy": copy["copy"]})
        except CommandRefused as exc:
            self._say(exc.error.message)
        else:
            if deleted is None:
                return
        self.refresh()

    def _say(self, text: str) -> None:
        bar = getattr(self.session.ui, "statusBar", None)
        if callable(bar):
            bar().showMessage(text, STATUS_MS)

    def reject(self) -> None:
        self._close()

    def _close(self) -> None:
        close = getattr(self.region, "close_command", None)
        if callable(close) and getattr(self.region, "active_widget", None) is self:
            close()

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)


def recover_dialog(session: Session, parent: QWidget | None = None) -> RecoverDocuments:
    return RecoverDocuments(session, parent)
