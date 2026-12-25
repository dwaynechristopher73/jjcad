"""File and edit commands for the app bar. Each takes the session.

Open accepts a ``.jjcad`` project or a STEP file. A STEP file opens as a new
design holding the file's bodies as its base bodies, in the file's own unit
(Phase 2.5 item E19): Save asks for a name and writes a design. Its bodies
are read and validated by a job in a worker process (``core.importers`` on
``core.jobs``, Phase 2.5 item E11) while the window keeps responding; the
status bar shows the job's progress beside a Cancel button, and the result
(or the error) arrives through a timer on the UI thread. The window stays
live while the file is read, so the design can be changed after Open's
unsaved-changes question was answered: when the read ends on a design changed
since then, the question is asked again before the model replaces it
(decision 394). ``jobs.list`` and ``jobs.cancel`` read and stop the session's
jobs.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from jjcad.api import CommandRefused, ExecuteContext, Fix, Session, coded, overwrites, plain_words
from jjcad.core.errors import INTERNAL, KERNEL, worded_error
from jjcad.core.fileformat import FILE_EXTENSION
from jjcad.core.importers import StepImport, StepImportCancelled, StepImportError
from jjcad.core.permission import own_file
from jjcad.core.sketch.check import refusal_code
from jjcad.kernel.step import is_step_path

log = logging.getLogger(__name__)

FILTER = f"JJ CAD project (*{FILE_EXTENSION})"
STEP_PATTERNS = "*.step *.stp *.STEP *.STP"  # the suffix check is case-insensitive; the dialog lists both spellings
OPEN_FILTER = f"All supported files (*{FILE_EXTENSION} {STEP_PATTERNS});;{FILTER};;STEP ({STEP_PATTERNS})"
CANCEL_BUTTON = "import_cancel"
POLL_MS = 50
SAVED_MESSAGE_MS = 4000  # "Saved name.jjcad" stays in the status bar this long
_jobs: dict[int, tuple[StepImport, QTimer]] = {}  # keeps running imports alive, keyed by session id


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
    # a design with no file yet made by opening a file (a STEP model): Save writes a design, never that file
    made_from = session.document.path is None and bool(session.document.source)
    box.setText(f"Save changes to the design made from {name}?" if made_from else f"Save changes to {name}?")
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
        return save_document(session)  # a run on given values: Repeat Last still repeats the command that asked
    return answer == QMessageBox.StandardButton.Discard


def unsaved_at_risk(session: Session, params: dict | None = None) -> str:
    """What New or Open would destroy (their ``at_risk``, item E4): the open design's unsaved changes, or nothing."""
    return f"the unsaved changes to {session.title.rstrip('*')} would be lost" if session.dirty else ""


def new_document(session: Session) -> None:
    """New, by its old name (``Session.run``): the typed operation."""
    session.invoke("file.new", {})


def execute_new(ctx: ExecuteContext, params: dict) -> dict:
    """New (item E5a): an empty design in the unit new designs start in. Its class is destructive: the unsaved-changes
    question was asked before this runs, by the class's check on every way in (``jjcad.core.permission``, item E4)."""
    document = ctx.session.new_document()
    return {"unit": document.display_unit.value}


def execute_open(ctx: ExecuteContext, params: dict) -> dict:
    """Open (item E5a): a ``.jjcad`` design, or a STEP file as a new design (item E19). With no window a STEP file is read in
    the worker process and waited for; the window's Open hands a STEP file to the same worker on a background
    thread instead (``open_step``), so the window keeps responding (architecture rule 12). A DXF or an SVG opens as
    a sketch from the window's Open (the file openers), not here (S57)."""
    session, path = ctx.session, str(params["path"])
    if is_step_path(path):
        session.open_step(path)
    elif session.registry.file_opener_for(path) is not None or not path.lower().endswith(FILE_EXTENSION):
        raise coded(
            ValueError(f"{Path(path).name} is not a JJ CAD design or a STEP file: a DXF or an SVG drawing opens as a sketch from File > Open in the window."),
            "file.format",
            params=("path",),
        )
    else:
        try:
            session.open(path)
        except OSError as exc:  # the file, not the design in it: said in plain words with what is at fault
            raise coded(OSError(open_failure_text(path, exc)), "file.format", params=("path",)) from exc
    document = session.document
    # ``view_only`` is always false since item E19 (API 1.39): the key stays until API 2 (architecture rule 7)
    return {"path": path, "view_only": False, "unit": document.display_unit.value, "message": document.open_message or ""}


def open_failure_text(path: str, exc: OSError) -> str:
    """Plain words for a design file that could not be read off the disk."""
    name = Path(path).name
    if isinstance(exc, FileNotFoundError):
        return f"Could not open {name}: there is no such file."
    if isinstance(exc, PermissionError):
        return f"Could not open {name}: another program has it open, or it may not be read."
    return f"Could not open {name}: {exc.strerror or exc}."


def open_filter(session: Session) -> str:
    """The Open dialog's filter: every type together first, then each, the file types add-ons register too (API 1.11:
    a DXF, chunk 6 item X4)."""
    openers = session.registry.file_openers()
    patterns = " ".join([f"*{FILE_EXTENSION}", STEP_PATTERNS, *(" ".join(o.patterns) for o in openers)])
    return ";;".join([f"All supported files ({patterns})", FILTER, f"STEP ({STEP_PATTERNS})", *(f"{o.label} ({' '.join(o.patterns)})" for o in openers)])


def open_document(session: Session, path: str | None = None) -> None:
    """Open's collector (item E5a): the file dialog, then the typed ``file.open`` with the path. As New, the
    unsaved-changes question was asked first, by the class's check at the ``invoke`` that started this (item E4), so
    the typed run is told the person was asked (``asked``) and does not ask again. A STEP file goes to the worker on
    a background thread (``open_step``) and a DXF or an SVG to its file opener, each as before."""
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
        try:
            session.invoke("file.open", {"path": path}, asked=True)
        except CommandRefused as exc:  # a file that cannot be opened is a box, as a STEP or an SVG file's is
            log.warning("Open of %s refused: %s (%s)", path, exc.error.code, exc.error.detail or exc.error.message)
            QMessageBox.warning(_parent(session), "Cannot open file", exc.error.message)
            return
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


def import_readout(name: str, progress: float | None, message: str) -> str:
    """The status bar's words for a running read (Confirm row U125): the file, the stage the worker is at and how far
    through it, or, for a stage the geometry kernel gives no figure for, that plainly."""
    if not message:
        return f"Reading {name}..."
    if progress is None:
        return f"Reading {name}: {message} (no progress figure for this stage)"
    return f"Reading {name}: {message} ({progress * 100:.0f}%)"


def open_step(session: Session, path: str) -> StepImport | None:
    """Start reading ``path`` as a job in a worker process; the UI stays live. The status bar shows the job's progress
    and a Cancel button while it runs. When the worker is done the bodies appear as a new design's base bodies (item
    E19), unless the open design was changed since Open asked about it and the person, asked again, keeps it
    (decision 394)."""
    if import_running(session) or session.jobs.bringing_a_file():  # a STEP file's, or a large drawing's (item E28)
        QMessageBox.information(_parent(session), "Import running", "Another file is still being read.")
        return _jobs[id(session)][0] if import_running(session) else None
    name = Path(path).name
    read = StepImport(path, jobs_list=session.jobs)
    asked_of = (session.document, session.changes)  # the design Open's unsaved-changes question was answered for
    try:
        read.start()
    except StepImportError as exc:  # no such file: nothing was started
        log.warning("STEP import failed: %s", exc)
        QMessageBox.warning(_parent(session), "Cannot open STEP file", str(exc))
        return read
    shown = import_readout(name, None, "")
    _status(session, shown)
    timer = QTimer()
    timer.setInterval(POLL_MS)
    _jobs[id(session)] = (read, timer)
    _status_button(session, CANCEL_BUTTON, "Cancel", lambda: cancel_import(session))

    def poll() -> None:
        nonlocal shown
        if not read.done:
            text = import_readout(name, *read.readout())
            if text != shown:  # the bar is written only when the worker has said something new
                shown = text
                _status(session, text)
            return
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
            return  # a drag is held: the read's end, and any question it brings, waits for the button to come up
        timer.stop()
        _jobs.pop(id(session), None)
        _status_button(session, CANCEL_BUTTON, None)
        try:
            result = read.finish()
        except StepImportCancelled:
            _status(session, f"Import of {name} cancelled", SAVED_MESSAGE_MS)
            log.info("STEP import of %s cancelled by the user", name)
            return
        except StepImportError as exc:
            _status(session, "")
            log.warning("STEP import failed: %s", exc)
            QMessageBox.warning(_parent(session), "Cannot open STEP file", str(exc))
            return
        if session.dirty and (session.document, session.changes) != asked_of and not confirm_close(session):
            # changed since the question was answered, and kept: work is never replaced unasked (decision 394)
            _status(session, f"{name} was not opened: {session.title.rstrip('*')} was kept as it is.")
            log.info("STEP import of %s given up: the open design was changed while it was read, and kept", name)
            return
        session.show_imported(result.source, result.bodies, result.unit)
        bodies = len(result.bodies)
        text = f"{name}: {bodies} {'body' if bodies == 1 else 'bodies'} in {result.seconds:.1f} s"
        if result.notes:
            text += "; " + "; ".join(result.notes)
        _status(session, text)

    timer.timeout.connect(poll)
    timer.start()
    return read


def execute_jobs_list(ctx: ExecuteContext, params: dict) -> dict:
    """``jobs.list`` (item E11): the session's jobs, oldest first: the running ones and the last that ended."""
    return {"jobs": [job.snapshot() for job in ctx.session.jobs.all()]}


def execute_jobs_cancel(ctx: ExecuteContext, params: dict) -> dict:
    """``jobs.cancel`` (item E11): one running job by its id, or every running one; each ends as cancelled within a
    second and what it was making is not kept. A job that has ended is left; an id no job has is ``job.unknown``."""
    job_id = params.get("job")
    return {"cancelled": ctx.session.jobs.cancel(None if job_id is None else str(job_id))}


def jobs_list(session: Session) -> dict:
    return session.execute("jobs.list", {}).unwrap()


def jobs_cancel(session: Session, **params) -> dict:
    return session.execute("jobs.cancel", params).unwrap()


def _thumbnail(session: Session) -> bytes | None:
    """The viewer's render of the model for the file's thumbnail, if a viewer is up."""
    render = getattr(session.view, "thumbnail", None)
    return render() if callable(render) else None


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


def with_extension(path: str) -> str:
    """The path a design is written to: ``.jjcad`` put in place of any other suffix, as Save As has always done."""
    return path if path.lower().endswith(FILE_EXTENSION) else str(Path(path).with_suffix(FILE_EXTENSION))  # part.JJCAD is one


def _save(ctx: ExecuteContext, path: str | None) -> dict:
    session = ctx.session
    target = path or session.document.path
    if target is None:
        raise coded(
            ValueError(f"{session.title} has no file yet: Save As writes it to one."),
            "file.no_path",
            fixes=[Fix("file.save_as", {}, "Save As")],
        )
    try:
        saved = session.save(target, thumbnail=_thumbnail(session))
    except Exception as exc:  # the folder, the disk or another program: the plain words the window shows
        raise coded(OSError(save_failure_text(str(target), exc)), "file.format", params=("path",) if path else ()) from exc
    return {"path": str(saved), "problem": session.previous_problem}


def execute_save(ctx: ExecuteContext, params: dict) -> dict:
    """Save (item E5a): the design to its own file; a design with none is refused (``file.no_path``), Save As
    being the way to give it one."""
    return _save(ctx, None)


def execute_save_as(ctx: ExecuteContext, params: dict) -> dict:
    """Save As (item E5a): the design to ``path``, ``.jjcad`` put in place of any other suffix first; the design's
    file is that file from here on."""
    return _save(ctx, with_extension(str(params["path"])))


_overwrites = overwrites("path")


def save_as_at_risk(session: Session, params: dict) -> str:
    """Save As's ``at_risk`` (decision 307 (b), S54): judged on the name it writes, after ``.jjcad`` is added. The
    design's own file is no file at risk here, and here alone (decision 643 (c)): it is what every save writes."""
    path = params.get("path") if isinstance(params, dict) else None
    if not isinstance(path, str) or not path:
        return ""
    target = with_extension(path)
    return "" if own_file(session, target) else _overwrites(session, {"path": target})


save_as_at_risk.param = "path"  # type: ignore[attr-defined]  # the parameter at fault, named in the refusal


def _save_to(session: Session, command_id: str, params: dict, asked: bool = False) -> bool:
    """The typed save, then the status bar's "Saved name.jjcad"; a refusal or a failure becomes a message box. False
    when nothing was written (a no to the question too)."""
    try:
        value = session.invoke(command_id, params, asked=asked)
    except CommandRefused as exc:
        log.warning("%s refused: %s (%s)", command_id, exc.error.code, exc.error.detail or exc.error.message)
        QMessageBox.warning(_parent(session), "Save failed", exc.error.message)
        return False
    if value is None:  # the person said no to writing over another file
        return False
    saved, problem = f"Saved {Path(value['path']).name}", value["problem"]
    _status(session, f"{saved}; {problem}" if problem else saved, SAVED_MESSAGE_MS * (2 if problem else 1))
    return True


def save_document(session: Session, path: str | None = None) -> bool:
    """Save's collector (item E5a): the typed ``file.save``; a document that has never been saved goes through Save
    As's dialog, an opened STEP model among them (item E19). With ``path`` (``Session.run``'s old form), Save As to
    that path."""
    if path is not None:
        return _save_to(session, "file.save_as", {"path": path})
    if session.document.path is None:
        return save_document_as(session)
    return _save_to(session, "file.save", {})


def save_document_as(session: Session, path: str | None = None) -> bool:
    """Save As's collector (item E5a): the file dialog, then the typed ``file.save_as`` with the path. The dialog
    asked "replace it?" about the very name it handed back, so when ``.jjcad`` adds nothing to it the typed run is
    told the person was asked (decision 307 (b)); a name the extension changes is judged again, so a file the
    dialog never named is not written over unasked (S54, notes 4 and 6). For a design made by opening a file (a STEP
    model, item E19) the dialog starts at that file's folder with its name offered as the design's."""
    chosen = path
    if path is None:
        chosen, _ = QFileDialog.getSaveFileName(_parent(session), "Save project as", offered_name(session), FILTER)
    if not chosen:
        return False
    return _save_to(session, "file.save_as", {"path": chosen}, asked=path is None and with_extension(chosen) == chosen)


def offered_name(session: Session) -> str:
    """The name Save As's dialog offers: for a design with no file yet that was made by opening a file, that file's
    own with ``.jjcad`` (bracket.step gives bracket.jjcad beside it); else none, the dialog's own start."""
    document = session.document
    return str(Path(document.source).with_suffix(FILE_EXTENSION)) if document.path is None and document.source else ""


def show_shortcuts(session: Session) -> None:
    """Fallback when no window hosts the dialog (the command has a dialog, so
    ``Session.invoke`` normally opens it in the Command panel)."""
    binder = getattr(session.ui, "shortcuts", None)
    if binder is None:
        raise RuntimeError("No window to show the shortcut list in")
    for binding in binder.bindings():
        log.info("%s: %s", binding.spec.id, binding.key)


def undo(session: Session) -> None:
    """Undo by its old name (``Session.run``): the typed operation."""
    session.invoke("edit.undo", {})


def redo(session: Session) -> None:
    session.invoke("edit.redo", {})


def execute_undo(ctx: ExecuteContext, params: dict) -> dict:
    """Undo (item E5a): the last step taken back; its line in the record of commands names it and who asked."""
    command = ctx.session.do_undo(source=ctx.source)
    return {"label": str(getattr(command, "label", "") or "")}


def execute_redo(ctx: ExecuteContext, params: dict) -> dict:
    """Redo (item E5a): the last step undone done again."""
    command = ctx.session.do_redo(source=ctx.source)
    return {"label": str(getattr(command, "label", "") or "")}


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
    """Delete's collector (Phase 2.5 item E5d): the sketch's selection handed to the typed operation; a refusal's words
    stay in the status bar until the next command (decision 60), as the sketch's own did."""
    editor = session.active_sketch
    if session.mode != "sketch" or editor is None:
        raise RuntimeError(DELETE_LATER)
    try:
        session.invoke("edit.delete", {"items": list(editor.selection)})
    except CommandRefused as exc:
        if exc.error.code in (INTERNAL, KERNEL):
            raise
        editor.message = worded_error(exc.error)
        editor.notify("message")


def can_delete_given(session: Session, params: dict | None = None):
    """Delete's availability: from a button or a key (no values) the selection's (``can_delete``); with values, only
    that a sketch is being edited, the values being judged by the operation (item E5d)."""
    if params is None:
        return can_delete(session)
    return True if session.mode == "sketch" and session.active_sketch is not None else DELETE_LATER


def execute_delete(ctx, params: dict) -> dict:
    """Delete (reference 6.8; U22): the items go from the sketch being edited, an entity with its constraints and
    dimensions, one undo step; an id that is not in the sketch is ``handle.gone``, what cannot go on its own (an end, the
    origin, a profile) ``sketch.refused``. A refused delete leaves the working copy and its words as they were."""
    from jjcad.core.sketch.model import SketchError

    session = ctx.session
    editor = session.active_sketch
    sketch = editor.sketch
    items = list(dict.fromkeys(str(i) for i in params["items"]))
    if not items:  # as the other operations' empty lists (the review's note)
        raise coded(SketchError(DELETE_NEEDS_SKETCH_SELECTION), "command.params.invalid", params=("items",))
    for item in items:
        if not editor.is_selectable(item):
            raise coded(SketchError(f"There is nothing called {item} in this sketch"), "handle.gone", params=("items",), ids=(item,))
    editor.cancel_drag()  # a drag held while Delete is pressed goes, its motion with it: no record holds it (item E5e's review)
    sketch = editor.sketch
    message, words = editor.message, editor.tool_words

    def put_back() -> None:  # the working copy is no undo step's: a transaction taken back reads it again (item E5b)
        if editor.feature in session.document.features:
            editor.revert()
        editor.message, editor.tool_words = message, words
        editor.notify("message")

    session.outside_undo(put_back, design=False)
    before, saved = [*sketch.entities, *sketch.constraints, *sketch.dimensions], editor.feature.params
    try:
        editor.delete_selection(items)
    except SketchError as exc:
        raise coded(exc, "sketch.refused", params=("items",)) from None
    if editor.feature.params is saved:  # the commit was refused: the solve would not take it
        raise coded(SketchError(editor.message or "The delete was refused"), refusal_code(editor.message, "sketch.edit.unsolved"))
    after = editor.sketch
    kept = {*after.entities, *after.constraints, *after.dimensions}
    return {"sketch": editor.name, "removed": [i for i in before if i not in kept], "message": editor.message}


def show_search(session: Session) -> None:
    """The S key: open the command search over the canvas."""
    opener = getattr(session.ui, "show_command_search", None)
    if not callable(opener):
        raise RuntimeError("No window to show the command search in")
    opener()
