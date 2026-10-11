"""File and edit commands for the app bar. Each takes the session."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from jjcad.api import Session
from jjcad.core.fileformat import FILE_EXTENSION

FILTER = f"JJ CAD project (*{FILE_EXTENSION})"


def _parent(session: Session):
    ui = session.ui
    return ui if hasattr(ui, "isVisible") else None


def _confirm_discard(session: Session) -> bool:
    if not session.dirty:
        return True
    answer = QMessageBox.question(
        _parent(session),
        "Unsaved changes",
        f"{session.title.rstrip('*')} has unsaved changes. Discard them?",
        QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Cancel,
    )
    return answer == QMessageBox.StandardButton.Discard


def new_document(session: Session) -> None:
    if _confirm_discard(session):
        session.new_document()


def open_document(session: Session, path: str | None = None) -> None:
    if not _confirm_discard(session):
        return
    if path is None:
        path, _ = QFileDialog.getOpenFileName(_parent(session), "Open project", "", FILTER)
    if path:
        session.open(path)


def _thumbnail(session: Session) -> bytes | None:
    """The viewer's render of the model for the file's thumbnail, if a viewer is up."""
    render = getattr(session.view, "thumbnail", None)
    return render() if callable(render) else None


def save_document(session: Session, path: str | None = None) -> None:
    if path is None and session.document.path is None:
        return save_document_as(session)
    session.save(path, thumbnail=_thumbnail(session))


def save_document_as(session: Session, path: str | None = None) -> None:
    if path is None:
        path, _ = QFileDialog.getSaveFileName(_parent(session), "Save project as", "", FILTER)
    if path:
        if not path.endswith(FILE_EXTENSION):
            path = str(Path(path).with_suffix(FILE_EXTENSION))
        session.save(path, thumbnail=_thumbnail(session))


def undo(session: Session) -> None:
    session.do_undo()


def redo(session: Session) -> None:
    session.do_redo()
