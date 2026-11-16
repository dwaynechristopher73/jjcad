"""File and edit commands for the app bar. Each takes the session.

Open accepts a ``.jjcad`` project or a STEP file. A STEP file opens for
viewing only: its bodies are read and validated by a worker process
(``core.importers``) on a background thread while the window keeps
responding; a status message shows progress and the result (or the error)
arrives through a timer on the UI thread.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFileDialog, QMessageBox

from jjcad.api import Session, plain_words
from jjcad.core.fileformat import FILE_EXTENSION
from jjcad.core.importers import StepImportJob
from jjcad.kernel.step import is_step_path

log = logging.getLogger(__name__)

FILTER = f"JJ CAD project (*{FILE_EXTENSION})"
STEP_PATTERNS = "*.step *.stp *.STEP *.STP"  # the suffix check is case-insensitive; the dialog lists both spellings
OPEN_FILTER = f"All supported files (*{FILE_EXTENSION} {STEP_PATTERNS});;{FILTER};;STEP ({STEP_PATTERNS})"
CANCEL_BUTTON = "import_cancel"
POLL_MS = 50
SAVED_MESSAGE_MS = 4000  # "Saved name.jjcad" stays in the status bar this long
_jobs: dict[int, tuple[StepImportJob, QTimer]] = {}  # keeps running imports alive, keyed by session id


def _parent(session: Session):
    ui = session.ui
    return ui if hasattr(ui, "isVisible") else None


UNSAVED_TITLE = "Unsaved changes"


def confirm_close(session: Session) -> bool:
    """Before New, Open or closing the window: with unsaved changes, ask
    "Save changes to name.jjcad?" with Save, Don't Save and Cancel. Save
    saves (Save As for a document without a file); a cancelled or failed
    save keeps the document. Returns True when the caller may go ahead."""
    if not session.dirty:
        return True
    name = session.title.rstrip("*")
    box = QMessageBox(_parent(session))
    box.setObjectName("unsaved_changes")
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(UNSAVED_TITLE)
    box.setText(f"Save changes to {name}?")
    box.setInformativeText("Your changes will be lost if you don't save them.")
    box.setStandardButtons(
        QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
    )
    box.button(QMessageBox.StandardButton.Discard).setText("Don't Save")
    for button, name in ((QMessageBox.StandardButton.Save, "save"), (QMessageBox.StandardButton.Discard, "dont_save"), (QMessageBox.StandardButton.Cancel, "cancel")):
        box.button(button).setObjectName(f"unsaved_changes_{name}")  # found by name by the hands-on scripts (chunk 6 item T3)
    box.setDefaultButton(QMessageBox.StandardButton.Save)
    box.setEscapeButton(QMessageBox.StandardButton.Cancel)
    answer = box.exec()
    if answer == QMessageBox.StandardButton.Save:
        return save_document(session)
    return answer == QMessageBox.StandardButton.Discard


def unsaved_at_risk(session: Session, params: dict | None = None) -> str:
    """What New or Open would destroy (their ``at_risk``, item E4): the open design's unsaved changes, or nothing."""
    return f"the unsaved changes to {session.title.rstrip('*')} would be lost" if session.dirty else ""


def new_document(session: Session) -> None:
    """New. Its class is destructive: the unsaved-changes question was asked before this runs, by the class's
    check on every way in (``jjcad.core.permission``, item E4)."""
    session.new_document()


def open_filter(session: Session) -> str:
    """The Open dialog's filter: every type together first, then each, the file types add-ons register too (API 1.11:
    a DXF, chunk 6 item X4)."""
    openers = session.registry.file_openers()
    patterns = " ".join([f"*{FILE_EXTENSION}", STEP_PATTERNS, *(" ".join(o.patterns) for o in openers)])
    return ";;".join([f"All supported files ({patterns})", FILTER, f"STEP ({STEP_PATTERNS})", *(f"{o.label} ({' '.join(o.patterns)})" for o in openers)])


def open_document(session: Session, path: str | None = None) -> None:
    """Open. As New, the unsaved-changes question is asked first by the class's check (item E4)."""
    if path is None:
        path, _ = QFileDialog.getOpenFileName(_parent(session), "Open", "", open_filter(session))
    if not path:
        return
    opener = session.registry.file_opener_for(path)
    if is_step_path(path):
        open_step(session, path)
    elif opener is not None:
        opener.callback(session, path)
    else:
        session.open(path)
        if session.document.open_message:  # what opening changed: an expression naming a missing dimension (decision 176)
            _status(session, session.document.open_message)


def _status(session: Session, text: str, timeout_ms: int = 0) -> None:
    ui = session.ui
    status_bar = getattr(ui, "statusBar", None)
    if callable(status_bar):
        status_bar().showMessage(text, timeout_ms)


def import_running(session: Session) -> bool:
    return id(session) in _jobs


def _status_button(session: Session, key: str, text: str | None, callback=None) -> None:
    """Add (text given) or remove (None) a button in the status bar."""
    ui = session.ui
    if text is None:
        remover = getattr(ui, "remove_status_button", None)
        if callable(remover):
            remover(key)
    else:
        adder = getattr(ui, "add_status_button", None)
        if callable(adder):
            adder(key, text, callback)


def cancel_import(session: Session) -> None:
    """Stop a running STEP read (the Cancel button in the status bar)."""
    entry = _jobs.get(id(session))
    if entry is not None:
        entry[0].cancel()


def open_step(session: Session, path: str) -> StepImportJob:
    """Start reading ``path`` in the worker; the UI stays live. A Cancel
    button sits in the status bar while it runs. When the worker is done
    the bodies appear in a new view-only document."""
    if import_running(session):
        QMessageBox.information(_parent(session), "Import running", "Another file is still being read.")
        return _jobs[id(session)][0]
    name = Path(path).name
    _status(session, f"Reading {name}...")
    job = StepImportJob(path).start()
    timer = QTimer()
    timer.setInterval(POLL_MS)
    _jobs[id(session)] = (job, timer)
    _status_button(session, CANCEL_BUTTON, "Cancel", lambda: cancel_import(session))

    def poll() -> None:
        if not job.done:
            return
        timer.stop()
        _jobs.pop(id(session), None)
        _status_button(session, CANCEL_BUTTON, None)
        if job.cancelled:
            _status(session, f"Import of {name} cancelled", SAVED_MESSAGE_MS)
            log.info("STEP import of %s cancelled by the user", name)
            return
        if job.error is not None:
            _status(session, "")
            log.warning("STEP import failed: %s", job.error)
            QMessageBox.warning(_parent(session), "Cannot open STEP file", str(job.error))
            return
        result = job.result
        session.show_imported(result.source, result.bodies)
        bodies = len(result.bodies)
        text = f"{name}: {bodies} {'body' if bodies == 1 else 'bodies'} in {result.seconds:.1f} s (view only)"
        if result.notes:
            text += "; " + "; ".join(result.notes)
        _status(session, text)

    timer.timeout.connect(poll)
    timer.start()
    return job


def _thumbnail(session: Session) -> bytes | None:
    """The viewer's render of the model for the file's thumbnail, if a viewer is up."""
    render = getattr(session.view, "thumbnail", None)
    return render() if callable(render) else None


def _refuse_view_only(session: Session) -> bool:
    if session.can_save:
        return False
    QMessageBox.information(
        _parent(session), "View only",
        f"{session.title} was opened for viewing. Import it into a design (Phase 4) to save it.",
    )
    return True


def save_failure_text(path: str, exc: BaseException) -> str:
    """Plain-English explanation of a failed save."""
    name = Path(path).name
    if isinstance(exc, PermissionError):
        reason = "The file is read-only, or another program has it open."
    elif isinstance(exc, FileNotFoundError):
        reason = "The folder does not exist."
    elif isinstance(exc, IsADirectoryError):
        reason = "That name is a folder, not a file."
    elif isinstance(exc, OSError):
        reason = exc.strerror or str(exc)
        if getattr(exc, "errno", None) == 28:
            reason = "The disk is full."
    else:
        reason = plain_words(exc)
    return f"Could not save {name}.\n\n{reason}"


def _save_to(session: Session, path: str | None) -> bool:
    """Save, tell the user, and report success. Failures become a message box."""
    target = path or session.document.path or ""
    try:
        saved = session.save(path, thumbnail=_thumbnail(session))
    except Exception as exc:  # noqa: BLE001 - any failure must be shown, not crash
        log.warning("Save to %s failed: %r", target, exc)
        QMessageBox.warning(_parent(session), "Save failed", save_failure_text(target, exc))
        return False
    _status(session, f"Saved {saved.name}", SAVED_MESSAGE_MS)
    return True


def save_document(session: Session, path: str | None = None) -> bool:
    """Save to the document's file; a document that has never been saved
    goes through Save As."""
    if _refuse_view_only(session):
        return False
    if path is None and session.document.path is None:
        return save_document_as(session)
    return _save_to(session, path)


def save_document_as(session: Session, path: str | None = None) -> bool:
    if _refuse_view_only(session):
        return False
    if path is None:
        path, _ = QFileDialog.getSaveFileName(_parent(session), "Save project as", "", FILTER)
    if not path:
        return False
    if not path.endswith(FILE_EXTENSION):
        path = str(Path(path).with_suffix(FILE_EXTENSION))
    return _save_to(session, path)


def show_shortcuts(session: Session) -> None:
    """Fallback when no window hosts the dialog (the command has a dialog, so
    ``Session.invoke`` normally opens it in the Command panel)."""
    binder = getattr(session.ui, "shortcuts", None)
    if binder is None:
        raise RuntimeError("No window to show the shortcut list in")
    for binding in binder.bindings():
        log.info("%s: %s", binding.spec.id, binding.key)


def undo(session: Session) -> None:
    session.do_undo()


def redo(session: Session) -> None:
    session.do_redo()


def can_undo(session: Session):
    return True if session.undo.can_undo else "Nothing to undo"


def can_redo(session: Session):
    return True if session.undo.can_redo else "Nothing to redo"


# -- Repeat Last, Delete, command search (chunk 5 marking menu and S key) -----

def _last(session: Session):
    """The spec of the last repeatable command, or None."""
    last = session.last_command
    if last and session.registry.has_command(last):
        return session.registry.command(last)
    return None


def can_repeat(session: Session):
    return True if _last(session) is not None else "Nothing to repeat yet"


def repeat_label(session: Session) -> str:
    spec = _last(session)
    return f"Repeat {spec.label}" if spec is not None else "Repeat Last"


def repeat_last(session: Session) -> None:
    spec = _last(session)
    if spec is None:
        raise ValueError("Nothing to repeat yet")
    session.invoke(spec.id)


DELETE_LATER = "Delete comes with the sketch tools (Phase 2) and bodies (Phase 4)"
DELETE_NEEDS_SKETCH_SELECTION = "Select a sketch line, arc, circle or point to delete"
DELETE_NOT_A_BARE_POINT = "A line's end or a circle's centre cannot be deleted on its own; delete the line or circle"


def can_delete(session: Session):
    """Inside a sketch, Delete removes the selected sketch entities,
    constraint badges and dimensions (Phase 2); a selected endpoint or
    centre alone cannot go. Outside a sketch, bodies wait for Phase 4."""
    if session.mode == "sketch" and session.active_sketch is not None:
        editor = session.active_sketch
        if not editor.selection:
            return DELETE_NEEDS_SKETCH_SELECTION
        sketch = editor.sketch
        if any(item in sketch.entities or item in sketch.constraints or item in sketch.dimensions for item in editor.selection):
            return True
        return DELETE_NOT_A_BARE_POINT
    return DELETE_LATER


def delete(session: Session) -> None:
    if session.mode == "sketch" and session.active_sketch is not None:
        session.active_sketch.delete_selection()
        return
    raise RuntimeError(DELETE_LATER)


def show_search(session: Session) -> None:
    """The S key: open the command search over the canvas."""
    opener = getattr(session.ui, "show_command_search", None)
    if not callable(opener):
        raise RuntimeError("No window to show the command search in")
    opener()
