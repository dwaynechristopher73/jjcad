"""The editing session: one open document, its undo stack, and the selection.

A UI-invoked command receives the ``Session`` as its only positional
argument. The session is the plugin's handle on the application state;
``core`` owns it and the UI subscribes to its events, so plugins never
touch Qt to act on the document.

Events (passed to subscribers as a string):

    "document"   a different document is now open (not sent on save)
    "history"    the feature list or parameters changed (undo, redo, add...)
    "selection"  the selection changed
    "dirty"      the dirty flag changed
    "workspace"  the active workspace changed
    "view"       the viewer changed state (navigation mode, renderer ready)
    "mode"       the editing mode changed ("" or "sketch"), or the active
                 sketch's tool started or stopped (API 1.6)
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from jjcad.core import execute, fileformat, importers, logging_setup
from jjcad.core.commands import Command, UndoStack
from jjcad.core.execute import Result
from jjcad.core.document import Body, Document
from jjcad.core.preferences import Preferences
from jjcad.core.selection import still_there
from jjcad.core.units import Unit

if TYPE_CHECKING:
    from jjcad.core.registry import Registry

log = logging.getLogger(__name__)


class CommandDisabled(RuntimeError):
    """A command was invoked while its ``enabled`` check says it does not
    apply; the message is the plain-English reason for the user."""

    code = "command.unavailable"


class Session:
    def __init__(self, registry: Registry | None = None, document: Document | None = None) -> None:
        if registry is None:
            from jjcad.core.registry import registry as default_registry

            registry = default_registry
        self.registry = registry
        self.document: Document = document or Document()
        self.undo = UndoStack()
        self.selection: list[str] = []
        self.dirty = False
        self._changes = 0  # how many times the design was marked changed
        # a provisional step that stands -> the count of changes at the last save made while it stood (None: no save yet)
        self._provisional: dict[Command, int | None] = {}
        self.workspace: str = ""
        self.view: Any = None  # the canvas region once a viewer exists; see jjcad.ui.viewer
        self.ui: Any = None  # set by the main window; offers open_command_dialog(command_id) and command_starting(command_id)
        self.last_command: str | None = None  # the last repeatable command invoked from the UI (Repeat Last)
        # Editing mode (API 1.6): "" for modelling, "sketch" while a sketch is
        # edited; ``active_sketch`` is then the core ``SketchEditor``.
        self.mode: str = ""
        self.active_sketch: Any = None
        self.preferences: Preferences = Preferences()  # defaults until the app loads the file
        self._listeners: list[Callable[[str], None]] = []

    # -- events -----------------------------------------------------------
    def subscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[str], None]) -> None:
        # Equality, not identity: ``obj.method`` is a new bound-method object
        # on every access, so ``is`` would never match a subscribed method.
        self._listeners = [c for c in self._listeners if c != callback]

    def notify(self, event: str) -> None:
        for callback in list(self._listeners):
            callback(event)

    # -- commands ---------------------------------------------------------
    def run(self, command_id: str, *args: Any, **kwargs: Any) -> Any:
        """Run a registered UI command: the callback receives this session first."""
        return self.registry.run_command(command_id, self, *args, **kwargs)

    def invoke(self, command_id: str) -> Any:
        """What a toolbar button, a key, the search box or the marking menu
        does: open the command's dialog if it has one, otherwise run the
        callback with this session. A command whose ``enabled`` check fails
        raises ``CommandDisabled`` with the reason instead of running.
        Repeatable commands are remembered for Repeat Last."""
        spec = self.registry.command(command_id)
        available, reason = spec.availability(self)
        if not available:
            raise CommandDisabled(reason)
        if spec.repeatable:
            self.last_command = command_id
        starting = getattr(self.ui, "command_starting", None)
        if callable(starting) and not spec.within_command:  # Enter inside a running tool starts nothing (decision 77(c))
            starting(command_id)  # the window clears a message shown until the next command (decision 57)
        if self.registry.command_dialog(command_id) is not None and self.ui is not None:
            return self.ui.open_command_dialog(command_id)
        return spec.callback(self)

    def execute(self, command_id: str, params: dict[str, Any] | None = None, *, preview: bool = False, source: str = "user") -> Result:
        """Run a command the typed way (Phase 2.5; ``jjcad.core.execute``): ``params`` are checked against the
        command's schema, then that it applies and that what it needs is there, and its ``execute`` runs. The answer
        is a ``Result``: ok with the value, or the error object; nothing is raised. ``source`` says who asks
        (``user``, ``script``, ``assistant``, ``mcp:<client>``). It needs no window."""
        return execute.run(self, command_id, params, preview=preview, source=source)

    def push(self, command: Command) -> None:
        """Execute an undoable command and tell the UI the history changed."""
        self.undo.push(command)
        self._mark_dirty()
        if command.provisional:
            self._provisional[command] = None
        self._history_changed()

    def withdraw(self, command: Command, dirty: bool = True) -> bool:
        """Undo the last step and forget it (``UndoStack.withdraw``): True when ``command`` was the last step, or was
        undone already and was the next redo, which goes (X17). The document's changed flag goes back to ``dirty``,
        what it was before the step (X7's review, note 1); a provisional step's feature is left out of a save, so
        when the design was saved while the step stood the flag follows the file: cleared when nothing has changed
        since that save, set when something has (chunk 6b item F19). Whatever comes of it, the step is provisional
        no longer: gone, or, where a later step keeps it in the history, the design's own from here on, so no later
        save leaves its feature out."""
        saved_at = self._provisional.pop(command, None)
        try:
            if not self.undo.withdraw(command):
                return False
        except Exception:
            self._mark_dirty()  # its undo failed and the step stays: the design holds what its file may not
            raise
        finally:
            command.provisional = False
        if saved_at is not None:
            dirty = self._changes != saved_at
        if dirty:
            self._mark_dirty()
        elif self.dirty:
            self.dirty = False
            self.notify("dirty")
        self._history_changed()
        return True

    def do_undo(self) -> Command | None:
        command = self.undo.undo()
        if command is not None:
            unchanged = self._provisional.get(command) == self._changes  # nothing but this step since the save
            self._mark_dirty()
            if unchanged:
                # a provisional step undone: the file never held it, so its undo changes nothing the file holds (F19)
                self._provisional[command] = self._changes
            self._history_changed()
        return command

    def do_redo(self) -> Command | None:
        command = self.undo.redo()
        if command is not None:
            self._mark_dirty()
            self._history_changed()
        return command

    def _history_changed(self) -> None:
        """Tell the UI the history moved. What the step took away leaves the selection first, so the view rebuilds without
        it; "selection" follows, for the label and the Browser, which read it (F5, decision 205)."""
        kept = still_there(self.document, self.selection)
        changed = kept != self.selection
        self.selection = kept
        self.notify("history")
        if changed:
            self.notify("selection")

    # -- editing mode (API 1.6) -----------------------------------------------
    def set_mode(self, mode: str, active_sketch: Any = None) -> None:
        """Enter or leave an editing mode; ``active_sketch`` is the editor
        while the mode is ``"sketch"``. Sends ``"mode"`` on any change."""
        if mode not in ("", "sketch"):
            raise ValueError(f"Unknown editing mode {mode!r}")
        if mode == "sketch" and active_sketch is None:
            raise ValueError("Sketch mode needs the sketch being edited")
        if mode == "":
            active_sketch = None
        if mode == self.mode and active_sketch is self.active_sketch:
            return
        self.mode = mode
        self.active_sketch = active_sketch
        self.notify("mode")

    @property
    def sketch_selection(self) -> list[str]:
        """The active sketch's selection (API 1.7): entity IDs, point
        references and constraint IDs, apart from the 3D ``selection``;
        empty outside a sketch."""
        editor = self.active_sketch
        return list(getattr(editor, "selection", [])) if self.mode == "sketch" and editor is not None else []

    def contexts(self) -> tuple[str, ...]:
        """The active marking-menu and toolbar contexts: the mode, plus
        ``"sketch_command"`` while a sketch tool runs."""
        out: list[str] = []
        if self.mode:
            out.append(self.mode)
        if self.active_sketch is not None and getattr(self.active_sketch, "tool", None) is not None:
            out.append("sketch_command")
        return tuple(out)

    # -- workspace --------------------------------------------------------
    def set_workspace(self, workspace_id: str) -> None:
        spec = self.registry.workspace(workspace_id)
        if not spec.enabled:
            raise ValueError(f"Workspace {spec.label!r} is not available yet")
        if workspace_id != self.workspace:
            self.workspace = workspace_id
            self.notify("workspace")

    # -- selection --------------------------------------------------------
    def set_selection(self, ids: list[str]) -> None:
        ids = list(ids)
        if ids != self.selection:
            self.selection = ids
            self.notify("selection")

    # -- documents --------------------------------------------------------
    def new_document(self) -> Document:
        """A new design in the default unit for new designs (Change Active Units' Set as Default, the preference
        ``default_design_unit``; chunk 6b item N26, backlog P33)."""
        document = Document()
        document.display_unit = self.default_design_unit()
        self._set_document(document)
        return self.document

    def default_design_unit(self) -> Unit:
        try:
            return Unit(self.preferences.get("default_design_unit"))
        except (KeyError, ValueError):
            return Unit.MM  # a preference that does not read: millimetres, as before N26

    def open(self, path: str | os.PathLike[str]) -> Document:
        self._set_document(fileformat.load(path))
        return self.document

    def set_document(self, document: Document) -> Document:
        """Make ``document`` the open document (clears undo and selection)."""
        self._set_document(document)
        return self.document

    def open_step(self, path: str | os.PathLike[str]) -> Document:
        """Open a STEP file for viewing (blocking; the UI uses
        ``importers.StepImportJob`` and ``show_imported``)."""
        result = importers.read_step_validated(path)
        return self.show_imported(result.source, result.bodies)

    def show_imported(self, source: str, bodies: list[Body]) -> Document:
        """A new view-only document holding ``bodies`` from ``source``: the ground every step's regeneration starts
        from (F9), so a sketch can be made on the model's planes and faces as Fusion makes one on an inserted body."""
        document = Document()
        document.view_only = True
        document.source = str(source)
        for body in bodies:
            document.base_bodies[body.id] = body
        document.bodies = dict(document.base_bodies)
        self._set_document(document)
        return document

    def save(self, path: str | os.PathLike[str] | None = None, thumbnail: bytes | None = None) -> Path:
        if self.document.view_only:
            raise ValueError(f"{self.title} is open for viewing only and cannot be saved")
        target = path or self.document.path
        if target is None:
            raise ValueError("No path to save to")
        # A provisional step's feature is not the design's yet (the sketch that holds Insert DXF's or Insert SVG's
        # display while the dialog is open, F19): the file is written without it.
        features = self.document.features
        standing = self.undo.provisional_steps()
        held = {id(getattr(command, "feature", None)) for command in standing}
        self.document.features = [feature for feature in features if id(feature) not in held]
        try:
            saved = fileformat.save(self.document, target, thumbnail)
        finally:
            self.document.features = features
        # which provisional steps stood at this save, and the changes so far: a withdraw compares (a step kept or
        # undone since its push is forgotten here)
        self._provisional = {command: self._changes for command in standing}
        logging_setup.current_document_path = str(saved)
        self.dirty = False
        # Only "dirty": the title and path listeners refresh on it, and the
        # same document stays open, so the viewer must not refit (a save
        # must not move or flicker the view).
        self.notify("dirty")
        return saved

    def _set_document(self, document: Document) -> None:
        if self.mode:
            leave = getattr(self.active_sketch, "leave", None)
            if callable(leave):
                leave()  # another document opens: the sketch is finished first
            self.set_mode("")
        self.document = document
        self.undo.clear()
        self._provisional = {}
        self.selection = []
        self.dirty = False
        logging_setup.current_document_path = document.path
        self.notify("document")

    def mark_dirty(self) -> None:
        """The document changed outside the undo stack (a sketch option)."""
        self._mark_dirty()

    def _mark_dirty(self) -> None:
        self._changes += 1
        if not self.dirty:
            self.dirty = True
            self.notify("dirty")

    @property
    def can_save(self) -> bool:
        return not self.document.view_only

    @property
    def title(self) -> str:
        if self.document.view_only:
            source = Path(self.document.source).name if self.document.source else "Import"
            return f"{source} (view only)"
        name = Path(self.document.path).name if self.document.path else "Untitled"
        return f"{name}*" if self.dirty else name
