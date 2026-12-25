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

import contextlib
import errno
import inspect
import logging
import os
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

from jjcad.core import collecting, execute, fileformat, importers, logging_setup, permission, recovery, state
from jjcad.core.jobs import Jobs
from jjcad.core.commands import Command, UndoStack
from jjcad.core.errors import CommandError, coded, error_of
from jjcad.core.execute import Changed, Result
from jjcad.core.journal import LEAVE, NOTHING, Journal
from jjcad.core.document import Body, Document, RegenError, reading_registry
from jjcad.core.preferences import Preferences
from jjcad.core.selection import still_there
from jjcad.core.sketch.check import REACH, reach_failures
from jjcad.core.sketch.model import SketchError
from jjcad.core.units import Unit

if TYPE_CHECKING:
    from jjcad.core.registry import Registry

log = logging.getLogger(__name__)
# "1": the design checks itself after each commit, undo and redo (item E25, decision 358): ``Document.check``, a
# finding refused as ``design.check``. Off in the user's session until its cost is measured and reported (the
# planner chat; ``tests/unit/test_model_check.py`` prints it at 50 and 400 entities).
CHECKS = "JJCAD_CHECKS"
CHECK_WORDS_SHOWN = 5
ANOTHER_REGISTRY = "Nothing was opened, and the file is as it was: JJ CAD has a fault of its own (this session's commands and the reader of design files use two different registries)."


def checks_on() -> bool:
    """Whether the switch is on: ``JJCAD_CHECKS=1`` in the environment."""
    return os.environ.get(CHECKS, "") == "1"


def design_wrong(after: str, wrong: list[str]) -> RuntimeError:
    """The switch's finding as an error: JJ CAD's own fault, named in plain sentences (the first few; all in its
    detail)."""
    more = f" And {len(wrong) - CHECK_WORDS_SHOWN} more." if len(wrong) > CHECK_WORDS_SHOWN else ""
    return coded(RuntimeError(f"After {after} the design is wrong inside: {' '.join(wrong[:CHECK_WORDS_SHOWN])}{more}"), "design.check", detail="\n".join(wrong))


class CommandDisabled(RuntimeError):
    """A command was invoked while its ``enabled`` check says it does not
    apply; the message is the plain-English reason for the user."""

    code = "command.unavailable"


class Transaction:
    """Several steps as one (Phase 2.5 item E3a), made by ``Session.transaction``. While it is open every step pushed
    is its own; when it closes they become one undo step named ``label``, or, when a command in it failed, an
    exception left it or it is a ``preview``, every step since it opened is undone in reverse and dropped, the redo
    list, the changed mark, the selection and the id counters put back as they were, and every value changed inside
    it with no undo step of its own put back too (``Session.outside_undo``, item E5a). Afterwards ``ok`` and ``error``
    say how it went and ``changed`` holds the ids it added, removed and modified (a preview's: what it would have).
    One opened inside another is part of it: kept, its steps are the outer one's; failed, it takes the outer one
    with it."""

    def __init__(self, session: Session, label: str, preview: bool = False, implicit: bool = False) -> None:
        self.session = session
        self.label = label
        self.preview = preview
        self.implicit = implicit  # one command's own: a single step keeps its own name
        self.ok = True
        self.error: CommandError | None = None
        self.changed = Changed()
        self.parent: Transaction | None = None
        self._held: dict[str, Any] = {}
        self._entry: Any = None  # its line in the record of commands, in the making (item E3b)
        # how to take back each change made inside it with no undo step of its own (``Session.outside_undo``; item E5a),
        # each with whether it changes the design (True) or what stands round it (False: the open sketch, a preference)
        self._put_backs: list[tuple[Callable[[], None], bool]] = []

    @property
    def previewing(self) -> bool:
        """Whether what runs inside is taken back whatever comes of it: this is a preview, or is inside one."""
        return self.preview or (self.parent is not None and self.parent.previewing)

    def fail(self, error: CommandError) -> None:
        """Mark this transaction, and every one it is inside, failed with ``error``: nothing more runs in it and all
        of it is taken back when it closes."""
        level: Transaction | None = self
        while level is not None:
            if level.ok:
                level.ok, level.error = False, error
            level = level.parent

    def __enter__(self) -> Transaction:
        session = self.session
        self.parent = session.active_transaction
        self._held = {
            "mark": session.undo.mark(),
            "dirty": session.dirty,
            "changes": session._changes,
            "provisional": dict(session._provisional),
            "selection": list(session.selection),
            "counters": session.document.counters(),
            "keys": state.read_keys(session.document),
        }
        # Last, once nothing more can fail here (no ``__exit__`` follows a failed ``__enter__``): no step is dropped for
        # the undo limit while this is open, since the mark is a place in the list.
        session.undo.hold()
        if self.parent is None:
            session._held_events = []
        session.active_transaction = self
        self._entry = session.journal.begin_transaction(self.label, self.preview)
        return self

    def __exit__(self, exc_type: Any, exc: BaseException | None, traceback: Any) -> bool:
        session, held = self.session, self._held
        session.active_transaction = self.parent
        events: list[str] = []
        if self.parent is None:
            events, session._held_events = session._held_events or [], None
            if "history" in events and "selection" in events:  # as a step outside a transaction sends them: the view is
                events.remove("selection")  # rebuilt before the selection is drawn on it (decision 205)
                events.append("selection")
        try:
            if exc is not None:  # an interrupt too: nothing half done is kept
                self.fail(error_of(exc))
            if self.ok:
                try:
                    added, removed, modified = state.changed_ids(held["keys"], state.read_keys(session.document))
                    self.changed = Changed(tuple(added), tuple(removed), tuple(modified))
                except Exception as fault:  # noqa: BLE001 - what changed cannot be read: the transaction fails and is taken back
                    log.exception("What %s changed could not be read", self.label or "the transaction")
                    self.fail(error_of(fault))
            if self.ok and not self.preview:
                if self.parent is not None:  # kept inside another: its changes outside undo are the outer one's to take back
                    self.parent._put_backs.extend(self._put_backs)
                self._put_backs = []
                folded = None
                if self.parent is None:
                    folded = session.undo.fold(held["mark"], "" if self.implicit and len(session.undo.since(held["mark"])) == 1 else self.label)
                # a transaction's own line is written before the window hears of it (a command's is written as the command
                # ends, after its own transaction has told the window); the depth is the one the list is cut to on release
                depth = min(session.undo.depth, session.undo.limit) if self.parent is None else session.undo.depth
                session.journal.end_transaction(self._entry, True, None, self.changed, folded, depth)
                for event in events if self.parent is None else []:
                    session.notify(event)
                return False
            session.undo.rollback(held["mark"])
            # the counters first, so a working copy or a sketch a put-back opens again reads the id marks as they were
            # and the commit that follows names what this named (what was never kept leaves no mark; the E5b review)
            session.document.restore_counters(held["counters"])
            put_backs, self._put_backs = self._put_backs, []
            # what changed outside undo inside it goes back too, the last first: the design's first, then what stands
            # round it, so a sketch opened again reads its params as they are put back (the E5a review, round 2)
            for put_back, _design in [entry for entry in reversed(put_backs) if entry[1]] + [entry for entry in reversed(put_backs) if not entry[1]]:
                put_back()
        except Exception:
            for event in events or ["history"]:  # the design may stand part way: whoever shows it reads it again
                session.notify(event)
            raise
        finally:
            session.undo.release()
            # taken back (a kept one's line is written already): a failed transaction is a line that changed nothing
            session.journal.end_transaction(self._entry, False, self.error, None, None, session.undo.depth)
        session.dirty, session._changes, session._provisional, session.selection = held["dirty"], held["changes"], held["provisional"], held["selection"]
        return False


class Held:
    """A command run and held back by ``Session.hold`` (item E5f): ``result`` is its ``Result``, ``step`` the undo
    step it made (None when it was refused), ``written`` whether a later step kept it, so its line is in the record
    and it is the design's own."""

    def __init__(self, session: Session, result: Result, step: Command | None, kept: Any, dirty: bool, counters: dict[str, Any]) -> None:
        self.session, self.result, self.step = session, result, step
        self._kept, self._dirty, self._counters = kept, dirty, counters

    @property
    def written(self) -> bool:
        return self._kept is not None and self._kept.written

    def quietly(self) -> Any:
        """A ``with`` block whose lines are kept back with the held step's (leaving its sketch before it is withdrawn),
        so they go with it; once it is written, or when nothing was held, what is done is the record's own."""
        return self.session.journal.keeping_back(self._kept) if self._kept is not None else contextlib.nullcontext()

    def withdraw(self) -> bool:
        """Take the held step back with no line left (``Session.withdraw``): the changed mark as it was before it and
        the name counters too, so the next feature takes the name it had. False, and nothing done, once it is written
        (a later step keeps it: what takes it away is a command of its own) or when it was refused."""
        if self.step is None or self.written:
            return False
        if not self.session.withdraw(self.step, self._dirty):
            return False
        self.session.document.restore_counters(self._counters)
        return True


class Session:
    def __init__(self, registry: Registry | None = None, document: Document | None = None, *, allow_destructive: bool = False) -> None:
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
        # Whether a destructive command may run with nobody at the window to ask (item E4): given by the person who
        # starts a path with no window (item E8's start option), never by a command.
        self.allow_destructive = bool(allow_destructive)
        self.last_command: str | None = None  # the last repeatable command invoked from the UI (Repeat Last)
        # Editing mode (API 1.6): "" for modelling, "sketch" while a sketch is
        # edited; ``active_sketch`` is then the core ``SketchEditor``.
        self.mode: str = ""
        self.active_sketch: Any = None
        self.preferences: Preferences = Preferences()  # defaults until the app loads the file
        self._listeners: list[Callable[[str], None]] = []
        self.active_transaction: Transaction | None = None  # the innermost open one (item E3a)
        # the record of commands (item E3b): one line for each committed step, in JJ CAD's own folder
        self.journal = Journal()
        self.journal.start("new" if document is None else "given", self.document)
        self.jobs = Jobs()  # the heavy work run in worker processes (item E11): ``jobs.list`` and ``jobs.cancel`` read it
        # while a check runs in a worker that an edit waits on (item E14, decision 481: a new constraint on a large sketch
        # piece), the sentence every other edit and Undo or Redo is refused with (``command.held``); "" when none runs
        self.held = ""
        # a finished sketch's editor the window made for one edit and lends the command that makes it (item E14b: the
        # value box over a shown dimension outside its sketch, reference 10.2), so the window's look before the edit
        # and its worker's answer reach the editor the command runs on; None but for that look and that run
        self.sketch_on_loan: Any = None
        self.recovery = recovery.Recovery(self)  # the open design's recovery copy, in JJ CAD's own folder (item E13)
        self.recovered_from: tuple[str, ...] = ()  # the recovery copies the open design came from, kept until it is saved
        self.previous_problem = ""  # why the last save could not keep the file's previous version; "" when it did
        self._held_events: list[str] | None = None  # the events kept back while a transaction is open
        # the command a collector said the person was asked about already (``invoke``'s ``asked``; item E5a), while it runs,
        # and, from ``run``, the values that question was about (None: any, the risk reading none of them)
        self._asked_for: str | None = None
        self._asked_values: dict[str, Any] | None = None

    # -- events -----------------------------------------------------------
    def subscribe(self, callback: Callable[[str], None]) -> None:
        self._listeners.append(callback)

    def unsubscribe(self, callback: Callable[[str], None]) -> None:
        # Equality, not identity: ``obj.method`` is a new bound-method object
        # on every access, so ``is`` would never match a subscribed method.
        self._listeners = [c for c in self._listeners if c != callback]

    def notify(self, event: str) -> None:
        """Tell every subscriber. While a transaction is open the event is kept back, once, and sent when the
        transaction is kept; one that is taken back sends nothing, since nothing it did stands (item E3a)."""
        if self._held_events is not None:
            if event not in self._held_events:
                self._held_events.append(event)
            return
        for callback in list(self._listeners):
            callback(event)

    # -- commands ---------------------------------------------------------
    def run(self, command_id: str, *args: Any, **kwargs: Any) -> Any:
        """Deprecated since API 1.25 and kept through API major 1 (architecture rule 7): ``invoke(command_id, {name:
        value})`` is the way in. Runs a registered command's callback with this session first and ``args`` after it.
        It is checked as every way in is: the command's permission class is judged (item E4: a refusal is raised as
        ``CommandRefused``, and a question the person declined runs nothing and answers None), and since item E1b a
        command that does not apply raises ``CommandDisabled``, its ``enabled`` check reading the values under the
        names the callback gives them."""
        spec = self.registry.command(command_id)
        if spec.permission == "machine":
            self._class_refuses(spec)
        named = self._named(spec, args, kwargs)
        self._refuse_unavailable(spec, named)
        if self._class_refuses(spec, named):  # the class's question is asked of the values the command will run on
            return None
        # Asked here: the callback's own typed run of the same command is not asked again, but only about what was
        # judged (the E5a review's round 2, blocker 1): a command whose risk reads its values passes the question on for
        # those values alone, so a path a collector finds later (a dialog's name, .jjcad added) is judged again.
        reads = isinstance(getattr(spec.at_risk, "param", None), str)
        held = (self._asked_for, self._asked_values)
        self._asked_for = command_id if (named is not None or not reads) else None
        self._asked_values = named if reads else None
        try:
            return self.registry.run_command(command_id, self, *args, **kwargs)
        finally:
            self._asked_for, self._asked_values = held

    def _refuse_unavailable(self, spec: Any, params: dict[str, Any] | None) -> None:
        """``CommandDisabled`` with the reason when the command's ``enabled`` check says it does not apply, on
        ``invoke`` and on ``run`` alike (item E1b)."""
        available, reason = spec.availability(self, params)
        if not available:
            raise CommandDisabled(reason)

    def _named(self, spec: Any, args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any] | None:
        """``run``'s values under the names the command's callback gives them (``run("sketch.edit", "Sketch1")`` is
        ``{"sketch": "Sketch1"}``); None when there are none, or they do not fit the callback."""
        if not args and not kwargs:
            return None
        try:
            bound = inspect.signature(spec.callback).bind(self, *args, **kwargs)
        except (TypeError, ValueError):
            return None
        return dict(list(bound.arguments.items())[1:])

    def _refuse_without_view(self, spec: Any) -> None:
        """A command that gathers its values on the canvas (a sketch tool, the plane pick), or whose record says it
        needs the 3D view, cannot start with none: refused with ``needs.view`` and its sentence (item E1b), where
        the collector used to raise part way. One whose values a file dialog gathers cannot start with no window:
        ``needs.window`` (item E5a)."""
        if self.view is None and ("view" in spec.needs or spec.collects == "view" or self.registry.sketch_tool_for_command(spec.id) is not None):
            code, words, _there = execute._NEEDS["view"]
            Result(spec.id, False, error=CommandError(code, f"{spec.label} needs {words}.")).unwrap()
        if self.ui is None and spec.collects == "window":
            code, words, _there = execute._NEEDS["window"]
            Result(spec.id, False, error=CommandError(code, f"{spec.label} needs {words} to gather its values; with none it runs on the values it is given.")).unwrap()

    def _class_refuses(self, spec: Any, params: dict[str, Any] | None = None) -> bool:
        """The permission class's answer for the person's own ways in (``invoke`` and ``run``; item E4): False when
        the command may run; True when the person was asked and said no, which is no failure; any other refusal is
        raised as ``CommandRefused`` with its error object."""
        refusal = permission.check(self, spec, {} if params is None else params, "user")
        if refusal is None:
            return False
        if refusal.code == permission.DECLINED:
            return True
        Result(spec.id, False, error=refusal).unwrap()  # raises ``CommandRefused`` carrying the refusal's code
        return True

    def invoke(self, command_id: str, params: dict[str, Any] | None = None, *, asked: bool = False) -> Any:
        """The one way in for the person at the window (item E1b): what a toolbar button, a menu entry, a key, the
        marking menu, the search box, an alias, the Browser and the timeline do, and what a tool does to open its
        own dialog. With no ``params`` (a button): open the command's dialog if it has one; run its callback when
        the record says the callback collects the values (``collects``: the plane pick, a file dialog; item E5a),
        which ends in ``invoke(id, values)``; execute it the typed way when it has an ``execute`` and nothing
        collects its values (``Session.execute``); otherwise run the callback with this session. With ``params``
        (the Browser's Edit Sketch names its sketch) the command runs on those values with nothing collected:
        through its ``execute`` when it has one, else its callback is handed them by name. On every path a command
        whose ``enabled`` check fails raises ``CommandDisabled`` with the reason, one that needs the 3D view and has
        none is refused with ``needs.view``, and its permission class is judged (item E4).

        ``asked`` is a collector's word that the person at the window has been asked already about what this run
        puts at risk: by the class's question at the ``invoke`` that started the collector (Open's unsaved-changes
        box), or by a file dialog's own "replace it?" for the very name it hands in (decision 307 (b)); the class's
        question is then not asked a second time (S54). It is the person's way in only: ``execute`` takes no such
        word, and a machine command is refused whatever it says. Repeatable commands started with no values are
        remembered for Repeat Last; a run on given values (a collector's end, the Browser's Edit Sketch) is not."""
        spec = self.registry.command(command_id)
        if spec.permission == "machine":  # judged before whether it applies: its refusal is never hidden (item E4)
            self._class_refuses(spec)
        typed = params is not None and spec.execute is not None  # runs through execute, which checks what it needs itself
        if not typed:  # the typed way keeps its own order: the values against the schema, what it needs, whether it applies
            self._refuse_without_view(spec)
            self._refuse_unavailable(spec, params)
        if spec.repeatable and params is None:  # started by the person; a run on given values is a collector's end,
            self.last_command = command_id  # never what Repeat Last repeats (it keeps no values: S56 (4), the E5a review)
        starting = getattr(self.ui, "command_starting", None)
        # a running sketch tool handing its entity to its command (item E5b) is that tool going on, no new command
        placing = params is not None and self.registry.sketch_tool_for_command(command_id) is not None and getattr(self.active_sketch, "tool", None) is not None
        if callable(starting) and not spec.within_command and not placing:  # Enter inside a running tool starts nothing (decision 77(c))
            starting(command_id)  # the window clears a message shown until the next command (decision 57)
        collects = (
            self.registry.command_dialog(command_id) is not None
            or self.registry.sketch_tool_for_command(command_id) is not None
            or (bool(spec.collects) and spec.execute is not None)
        )
        if spec.execute is None or (params is None and collects):
            # the class is judged before a dialog, a tool or a callback starts (item E4); a command executed at once
            # is judged by ``execute``, once
            if self._class_refuses(spec, params):
                return None
        if params is not None:  # the values are given: nothing is collected
            if spec.execute is None:
                return spec.callback(self, **params)
            # asked by the collector, or by the ``run`` whose callback this is about these very values (the E5a review)
            inherited = self._asked_for == command_id and (self._asked_values is None or self._asked_values == params)
            held, self._asked_for = self._asked_for, (command_id if asked or inherited else None)
            try:
                result = self.execute(command_id, params)
            finally:
                self._asked_for = held
            if result.error is not None and result.error.code == permission.DECLINED:
                return None
            return result.unwrap()
        if self.registry.command_dialog(command_id) is not None and self.ui is not None:
            return self.ui.open_command_dialog(command_id)
        if spec.collects and spec.execute is not None:  # its callback gathers the values and invokes it with them
            return spec.callback(self)
        if spec.execute is not None and self.registry.sketch_tool_for_command(command_id) is None:
            # nothing collects its values: it executes at once, on its defaults (item E3a); a refusal is raised as
            # ``CommandRefused`` with the error object
            result = self.execute(command_id, {})
            if result.error is not None and result.error.code == permission.DECLINED:
                return None  # the person's own no is no failure
            return result.unwrap()
        return spec.callback(self)

    def execute(self, command_id: str, params: dict[str, Any] | None = None, *, preview: bool = False, source: str = "user") -> Result:
        """Run a command the typed way (Phase 2.5; ``jjcad.core.execute``): ``params`` are checked against the
        command's schema, then that it applies and that what it needs is there, and its ``execute`` runs. The answer
        is a ``Result``: ok with the value, or the error object; nothing is raised. ``source`` says who asks
        (``user``, ``script``, ``assistant``, ``mcp:<client>``). It needs no window."""
        return execute.run(self, command_id, params, preview=preview, source=source)

    def transaction(self, label: str, *, preview: bool = False) -> Transaction:
        """``with session.transaction("Bracket") as step:`` groups what is done inside into one undo step named
        ``label`` that fails whole (``Transaction``; item E3a): a command run inside that is refused or fails, or an
        exception leaving the block, takes every step since it opened back. With ``preview`` it is always taken
        back, and ``step.changed`` says what it would have changed."""
        return Transaction(self, label, preview)

    def batch(self, label: str, steps: list[tuple[str, dict[str, Any] | None]], *, preview: bool = False, source: str = "user") -> Result:
        """Run ``steps`` (each a command id and its values) as one transaction named ``label``: one undo step when
        every one succeeds; when one fails, none is run after it, the design is as it was and no undo step is added.
        The ``Result``'s value holds each step's own result as data, in order; its ``changed`` is the whole batch's;
        its ``error`` is the failed step's."""
        results: list[Result] = []
        with self.transaction(label, preview=preview) as step:
            for command_id, params in steps:
                results.append(self.execute(command_id, params, source=source))
                if not results[-1].ok:
                    break
        return Result(label, step.ok, [result.to_dict() for result in results], step.changed, step.error)

    def push(self, command: Command) -> None:
        """Execute an undoable command and tell the UI the history changed. A step whose rebuild leaves a sketch past
        its reach (decision 365: a dimension another sketch's expression names, a parameter, a feature's values set
        through the API) is refused with ``sketch.reach``; with the switch on (``JJCAD_CHECKS``, item E25) one that
        leaves the design wrong inside is refused with ``design.check``. Either is taken back, as if never made, with
        each feature's values and the parameter table as they stood before it: a rebuild writes values into other
        features than the command's own, and the command's undo (or its own refusal) puts back its own alone."""
        far_before = reach_failures(self.document)
        held = [(feature, feature.params) for feature in self.document.features], self.document.parameters.copy()
        mark = self.undo.mark()
        self.undo.hold()  # a step refused below drops no older one for the limit: it was never made (its release trims)
        try:
            try:
                self.undo.push(command)
            except Exception:
                self._restore(held)  # the command refused itself: what the rebuild wrote elsewhere (the review's round 3)
                raise
            far = {key: found for key, found in reach_failures(self.document).items() if far_before.get(key, ("", ""))[1] != found[1]}
            if far:  # decision 365 (item E25): a step whose rebuild leaves a sketch past its reach (a dimension another sketch's
                # expression names, a parameter, a feature's values set through the API) is taken back and refused, as if never made
                self._take_back(command, mark, held)
                name, words = next(iter(far.values()))
                raise coded(SketchError(f"{command.label or 'The step'} was not done, so nothing changed: in {name}, {words}"), REACH, ids=[name])
            if checks_on():
                wrong = self.document.check()
                if wrong:
                    self._take_back(command, mark, held)
                    raise design_wrong(command.label or "the step", wrong)
        finally:
            self.undo.release()
        self._stands(command)

    def _stands(self, command: Command) -> None:
        """The design holds ``command``'s step from here on: marked changed, its line written, its listeners told."""
        self._mark_dirty()
        if command.provisional:
            self._provisional[command] = None
        self.journal.step(command, self.undo.depth)  # inside a command's execute it is part of that command's line
        self._history_changed()

    def _take_back(self, command: Command, mark: Any, held: tuple[list[tuple[Any, dict[str, Any]]], Any]) -> None:
        """``command``, the last step, undone and forgotten with nothing to show it was made (``UndoStack.rollback``),
        and the values its rebuild wrote put back (``_restore``). The undo rebuilds with what the step's own rebuild left
        (a parameter whose expression no longer evaluates keeps the step's value), which may be a state the design cannot
        be rebuilt in: the values as they were before the step are then written and the undo tried once more (the review's
        round 4, major 1). A step that still cannot be undone stays, recorded as a step is; one whose undo and the do
        after it both failed came off the history (``UndoStack._take_back``), and nothing is recorded for it."""
        try:
            self.undo.rollback(mark)
        except Exception as first:
            if self.undo.last is not command:
                self.undo.reset(mark)
                self._restore(held)
                self._mark_dirty()
                self._history_changed()
                raise
            self._write_values(held)
            try:
                self.undo.rollback(mark)
            except Exception:
                self._stands(command)  # the step stays, as in ``withdraw``: the design holds what it may not
                raise first from None
        self._restore(held)

    def _write_values(self, held: tuple[list[tuple[Any, dict[str, Any]]], Any]) -> None:
        """Each user parameter's value and each sketch dimension's value (by its id) as ``held`` has them, the names and
        the expressions as they stand now: what the undo's own rebuild would otherwise start from."""
        values, table = held
        for name, record in self.document.parameters.items():
            if name in table:
                record["value"] = table[name]["value"]
        for feature, params in values:
            before = {d.get("id"): d.get("value") for d in params.get("dimensions", []) if isinstance(d, dict)}
            now = feature.params.get("dimensions", [])
            if before and isinstance(now, list):
                feature.params = {**feature.params, "dimensions": [{**d, "value": before[d["id"]]} if isinstance(d, dict) and d.get("id") in before else d for d in now]}

    def _restore(self, held: tuple[list[tuple[Any, dict[str, Any]]], Any]) -> None:
        """Each feature's values and the parameter table as ``held`` has them, and the design rebuilt with them where
        they differ: the undo restores what the command changed and evaluates again, and an expression that does not
        evaluate in that state keeps the refused step's value (item E25's review, rounds 2 and 3)."""
        values, table = held
        before = [(feature, params) for feature, params in values if feature.params is not params and feature.params != params]
        same_table = list(self.document.parameters.items()) == list(table.items())  # its rows in their places too
        if not before and same_table:
            return
        for feature, params in before:
            feature.params = params
        if not same_table:
            self.document.parameters = table
        try:
            self.document.regenerate()
        except RegenError:  # the design failed before the step as it fails now (``commands._put_back``)
            pass

    def withdraw(self, command: Command, dirty: bool = True) -> bool:
        """Undo the last step and forget it (``UndoStack.withdraw``): True when ``command`` was the last step, or was
        undone already and was the next redo, which goes (X17). The document's changed flag goes back to ``dirty``,
        what it was before the step (X7's review, note 1); a provisional step's feature is left out of a save, so
        when the design was saved while the step stood the flag follows the file: cleared when nothing has changed
        since that save, set when something has (chunk 6b item F19). Whatever comes of it, the step is provisional
        no longer: gone, or, where a later step keeps it in the history, the design's own from here on, so no later
        save leaves its feature out."""
        saved_at = self._provisional.pop(command, None)
        undid = self.undo.last is command  # else it is the next redo, which goes: nothing is undone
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
            self.recovery.saved()  # the design is as its file has it again: nothing to recover
            self.notify("dirty")
        self.journal.withdrawn(command, self.undo.depth, undid)
        self._history_changed()
        return True

    def hold(self, command_id: str, params: dict[str, Any] | None = None) -> Held:
        """Run a command the typed way and hold its step back (item E5f): the preview a dialog holds open while it
        shows, as Insert DXF and Insert SVG make the sketch their drawing shows in on a picked plane (the provisional
        step of chunk 6b item F19 is this). The step is provisional (a save leaves its feature out) and its line in
        the record of commands is kept back: written, before the step's own, once a step that keeps it comes after it,
        or dropped with it when ``Held.withdraw`` takes it back. A refused command holds nothing (``Held.step`` None;
        the error is ``Held.result``'s)."""
        dirty, counters, last = self.dirty, self.document.counters(), self.undo.last
        with self.journal.keeping_back() as lines:
            result = self.execute(command_id, params)
        step = self.undo.last if result.ok and self.undo.last is not last else None
        kept = None
        if step is not None:
            step.provisional = True
            self._provisional[step] = None
            kept = self.journal.keep_back(step, lines)
        return Held(self, result, step, kept, dirty, counters)

    def do_undo(self, source: str | None = None) -> Command | None:
        """Undo the last step; ``source`` is who asked, for its line in the record of commands (``edit.undo`` run
        through ``execute`` names it; item E5a)."""
        command = self.undo.undo()
        if command is not None:
            unchanged = self._provisional.get(command) == self._changes  # nothing but this step since the save
            self._mark_dirty()
            if unchanged:
                # a provisional step undone: the file never held it, so its undo changes nothing the file holds (F19)
                self._provisional[command] = self._changes
            self.journal.undone(command, self.undo.depth, source=source)
            self._moved()
            self._checked(f"the undo of {command.label or 'the step'}")
        return command

    def do_redo(self, source: str | None = None) -> Command | None:
        command = self.undo.redo()
        if command is not None:
            self._mark_dirty()
            self.journal.undone(command, self.undo.depth, redo=True, source=source)
            self._moved()
            self._checked(f"the redo of {command.label or 'the step'}")
        return command

    def _checked(self, after: str) -> None:
        """With the switch on (item E25): the design after an undo or a redo, which stands; a finding is raised."""
        if checks_on():
            wrong = self.document.check()
            if wrong:
                raise design_wrong(after, wrong)

    def _moved(self) -> None:
        """An undo or a redo moved: its listeners told, and a sketch whose feature it took away left, as the window's
        sketch controller leaves it, with no window too (item E5f: the move's line replays to the state the window
        shows); both are the move's own, not steps made outside ``execute``."""
        with self.journal.moving():
            self._history_changed()
            editor = self.active_sketch
            if self.mode == "sketch" and editor is not None and getattr(editor, "feature", None) not in self.document.features:
                editor.leave()
                self.set_mode("")

    def outside_undo(self, put_back: Callable[[], None], *, design: bool = True) -> None:
        """A value was just changed with no undo step of its own (a sketch's saved option such as Show Dimensions, a
        preference such as Set as Default; item E5a): Ctrl+Z never sees it, as before, but the open transaction keeps
        ``put_back`` and calls it if the transaction is taken back (a command in it failed, or it is a preview), so a
        transaction leaves nothing of itself behind. With ``design`` the design is marked changed, as ``mark_dirty``
        marks it; a preference is JJ CAD's own and changes no design."""
        if self.active_transaction is not None:
            self.active_transaction._put_backs.append((put_back, design))
        if design:
            self.mark_dirty()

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
        # until Edit Sketch and Finish Sketch run through ``execute`` (item E5), a sketch entered or left is a line made outside it
        self.journal.note(f"Edit {getattr(active_sketch, 'name', '') or 'a sketch'}" if mode else LEAVE, self.undo.depth, NOTHING)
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
        self._set_document(document, "new")
        return self.document

    def default_design_unit(self) -> Unit:
        try:
            return Unit(self.preferences.get("default_design_unit"))
        except (KeyError, ValueError):
            return Unit.MM  # a preference that does not read: millimetres, as before N26

    def _refuse_another_registry(self) -> None:
        """A session whose commands are in another registry than the one a design file is read with opens nothing (item
        E8d): every feature would come back a placeholder, and a save would write its parameters' expressions as plain
        numbers (decision 631). The fault is JJ CAD's, never the file's."""
        if self.registry is not reading_registry():
            raise coded(RuntimeError(ANOTHER_REGISTRY), "session.registry")

    def open(self, path: str | os.PathLike[str]) -> Document:
        self._refuse_another_registry()
        self._set_document(fileformat.load(path), "open")
        return self.document

    def open_recovered(self, copy_id: str) -> Document:
        """Open a recovery copy (item E13; ``recovery.find``): the design in it is the open design, unsaved, its file
        the one it was a copy of, so Save makes it that design and the copy goes then; until it is saved the copy
        stays (decision 296). A copy that does not read is refused and nothing changes."""
        self._refuse_another_registry()
        copy = recovery.find(copy_id)
        document = fileformat.load(copy.file)
        document.path = copy.path or None
        self._set_document(document, "given")
        self.recovered_from = (copy.id, *copy.came_from)
        self._mark_dirty()
        self.recovery.opened(copy.file)
        return document

    def set_document(self, document: Document) -> Document:
        """Make ``document`` the open document (clears undo and selection)."""
        self._set_document(document)
        return self.document

    def open_step(self, path: str | os.PathLike[str]) -> Document:
        """Open a STEP file as a new design (blocking: the read is a job in a worker process, waited for; the window
        polls the same job, ``importers.StepImport``, and then calls ``show_imported``)."""
        result = importers.read_step_validated(path, jobs_list=self.jobs)
        return self.show_imported(result.source, result.bodies, result.unit)

    def show_imported(self, source: str, bodies: list[Body], unit: Unit | None = None) -> Document:
        """A new design holding ``bodies`` from ``source`` as its base bodies, one group (item E19, Confirm row U123):
        the ground every step's regeneration starts from (F9), so a sketch can be made on the model's planes and
        faces as Fusion makes one on an inserted body. It has no file yet: Save asks for a name, and the design saved
        holds the model (Fusion converts an opened STEP file to its own format, backlog P61). Its unit is the file's
        own, ``unit``, when the file states one JJ CAD offers, else the default unit for new designs (decision
        298); the bodies are at their true size either way."""
        document = Document()
        document.display_unit = unit or self.default_design_unit()
        document.source = str(source)
        document.add_base_group(Path(source).name, bodies)
        document.bodies = dict(document.base_bodies)
        self._set_document(document, "import")
        return document

    def save(self, path: str | os.PathLike[str] | None = None, thumbnail: bytes | None = None) -> Path:
        target = path or self.document.path
        if target is None:
            raise ValueError("No path to save to")
        standing = self.undo.provisional_steps()
        kept = recovery.keep_previous(target)  # the file as it was, in JJ CAD's own folder (item E13)
        with self.as_saved() as document:
            try:
                saved = fileformat.save(document, target, thumbnail)
            except OSError as exc:
                if exc.errno != errno.ENOSPC or not kept.give_up():
                    raise
                saved = fileformat.save(document, target, thumbnail)  # with the room the version just kept took
        self.previous_problem = kept.problem
        # which provisional steps stood at this save, and the changes so far: a withdraw compares (a step kept or
        # undone since its push is forgotten here)
        self._provisional = {command: self._changes for command in standing}
        logging_setup.note_document(str(saved))
        self.dirty = False
        recovery.forget(self.recovered_from)  # a copy opened and saved is the design now (decision 296)
        self.recovered_from = ()
        self.recovery.saved()
        self.journal.note("Save", self.undo.depth, NOTHING)  # a save outside ``execute`` (file.save's own is its line); the ids are as they were
        # Only "dirty": the title and path listeners refresh on it, and the
        # same document stays open, so the viewer must not refit (a save
        # must not move or flicker the view).
        self.notify("dirty")
        return saved

    @contextlib.contextmanager
    def as_saved(self) -> Iterator[Document]:
        """The open design as a save writes it, for the length of the block: a provisional step's feature is not the
        design's yet (the sketch that holds Insert DXF's or Insert SVG's display while the dialog is open, F19), so it
        is left out."""
        features = self.document.features
        held = {id(getattr(command, "feature", None)) for command in self.undo.provisional_steps()}
        self.document.features = [feature for feature in features if id(feature) not in held]
        try:
            yield self.document
        finally:
            self.document.features = features

    def _set_document(self, document: Document, how: str = "given") -> None:
        if self.mode:
            leave = getattr(self.active_sketch, "leave", None)
            if callable(leave):
                leave()  # another document opens: the sketch is finished first
            self.set_mode("")
        self.document = document
        self.undo.clear()
        collecting.thaw()  # what a large insert's build kept out of the collector's reach goes with its design (item E28)
        self._provisional = {}
        self.selection = []
        self.dirty = False
        self.recovery.saved()  # the design that was open is saved, or the person chose Don't Save: its own copy goes
        self.recovered_from = ()  # (a copy it was opened from stays until it is opened and saved, or deleted)
        logging_setup.note_document(document.path)
        self.journal.start(how, document)  # another design: its record of commands is a file of its own
        self.notify("document")

    def mark_dirty(self) -> None:
        """The document changed outside the undo stack (a sketch option)."""
        self._mark_dirty()
        self.journal.note("Change with no undo step", self.undo.depth)

    def _mark_dirty(self) -> None:
        self._changes += 1
        if not self.dirty:
            self.dirty = True
            self.notify("dirty")

    @property
    def changes(self) -> int:
        """How many times the design was marked changed: a recovery copy is written again only once this has moved."""
        return self._changes

    @property
    def can_save(self) -> bool:
        """Deprecated since API 1.39, removed at API 2 (architecture rule 7): always True. It was False for a STEP
        file opened for viewing; since item E19 an opened STEP model is a design that saves."""
        return True

    @property
    def title(self) -> str:
        """The design's file's name; for a design with no file yet, the name of the file it was made from by opening
        it (a STEP file, item E19), else Untitled. A star follows while it has unsaved changes."""
        document = self.document
        name = Path(document.path).name if document.path else Path(document.source).name if document.source else "Untitled"
        return f"{name}*" if self.dirty else name
