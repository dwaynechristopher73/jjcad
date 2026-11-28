"""The typed way through a command (Phase 2.5; item E7 builds the path a read command takes, item E3a the
transaction a mutating one runs in).

``run(session, command_id, params)`` is what ``Session.execute`` calls. In order it checks that the command is
registered, that no earlier command of an open transaction failed, that it has an ``execute``, that its own record is whole (an add-on's record is not checked when it is
registered), that the values fit its parameter schema (``jjcad.core.schema``), that what it needs is there (a
design, a sketch being edited, the 3D view, the window) and that it applies right now (``enabled``) and that its permission class lets it
run for whoever asks (``jjcad.core.permission``, item E4: a destructive command asks the person at the window first);
then it calls ``spec.execute(ctx, params)`` and answers a ``Result``. Nothing is raised: a refusal, and an exception inside the
command, come back as the result's error object (``jjcad.core.errors``); an exception is written to the log with
its traceback, since its sentence sends the reader there.

A command of class ``read`` is simply called. One of class ``edit`` runs in a transaction of its own
(``Session.transaction``; item E3a): what it pushed is one undo step, its ``Result`` carries the ids it added,
removed and modified, a failure part way leaves the design as it was, and with ``preview`` it is always taken back,
the result saying what it would have changed. A command of any other class writes a file or does what Undo cannot
bring back: it runs as it is, and inside a transaction or as a preview it is refused (``transaction.not_allowed``).
Undo and Redo (``MOVES``, item E5a) are of class edit but move along the undo list: they run as they are, outside any
transaction, and their line in the record is the one the undo itself writes.

A command's ``execute`` takes an ``ExecuteContext`` (the session, who asked, whether this is a preview) and the
checked values, with each default of the schema filled in, and returns the command's value: JSON-ready data that
fits its ``result`` schema.
"""

from __future__ import annotations

import copy
import logging
from dataclasses import dataclass, field
from typing import Any

from jjcad.core import permission, schema
from jjcad.core.errors import INTERNAL, KERNEL, CommandError, coded, error_of

log = logging.getLogger(__name__)

SOURCES = ("user", "script", "assistant")  # who asked; an MCP client is ``mcp:<client>``
# Undo and Redo (item E5a): class edit, yet they make no step of their own, so they run outside a transaction and the
# record of commands writes their line as they move (``Journal.undone``), the step they take back named in it.
MOVES = ("edit.undo", "edit.redo")

# What a command may need, as (the code, the sentence's ending, whether the session has it).
_NEEDS = {
    "design": ("needs.design", "an open design", lambda session: session.document is not None),
    "sketch": ("needs.sketch", "a sketch being edited", lambda session: session.mode == "sketch" and session.active_sketch is not None),
    "view": ("needs.view", "the 3D view, and there is none", lambda session: session.view is not None),
    "window": ("needs.window", "JJ CAD's window, and there is none", lambda session: session.ui is not None),
}


@dataclass(frozen=True)
class Changed:
    """The ids a command changed: added, removed and modified (empty for a read command)."""

    added: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    modified: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, list[str]]:
        return {"added": list(self.added), "removed": list(self.removed), "modified": list(self.modified)}


class CommandRefused(RuntimeError):
    """A command run the typed way was refused or failed, raised by ``Result.unwrap`` for a caller that wants the
    value or an exception; ``error`` is the result's error object, whose code and sentence this carries."""

    code = "command.refused"

    def __init__(self, error: CommandError) -> None:
        super().__init__(error.message)
        self.error = error


@dataclass(frozen=True)
class Result:
    """What ``Session.execute`` answers: ``ok`` with the command's ``value`` and the ids it ``changed``, or not ok
    with the ``error`` object."""

    command: str
    ok: bool
    value: Any = None
    changed: Changed = field(default_factory=Changed)
    error: CommandError | None = None

    def to_dict(self) -> dict[str, Any]:
        """The result as JSON-ready data."""
        return {
            "command": self.command,
            "ok": self.ok,
            "value": self.value,
            "changed": self.changed.to_dict(),
            "error": self.error.to_dict() if self.error is not None else None,
        }

    def unwrap(self) -> Any:
        """The value, or ``CommandRefused`` with the error."""
        if (error := self.error) is not None:
            raise coded(CommandRefused(error), error.code, params=error.params, ids=error.ids, fixes=error.fixes, detail=error.detail)
        return self.value


@dataclass(frozen=True)
class ExecuteContext:
    """What a command's ``execute`` is handed first: the session it runs on, who asked (``user``, ``script``,
    ``assistant`` or ``mcp:<client>``) and whether this run is a preview."""

    session: Any
    source: str = "user"
    preview: bool = False

    @property
    def document(self) -> Any:
        return self.session.document

    @property
    def registry(self) -> Any:
        return self.session.registry


def _refused(command_id: str, code: str, words: str, params: tuple[str, ...] = ()) -> Result:
    return Result(command_id, False, error=CommandError(code, words, params=params))


def with_defaults(params: dict[str, Any], params_schema: dict[str, Any]) -> dict[str, Any]:
    """``params`` with each default the schema states filled in where a value was not given."""
    out = dict(params)
    for name, child in params_schema.get("properties", {}).items():
        if name not in out and isinstance(child, dict) and "default" in child:
            out[name] = copy.deepcopy(child["default"])  # the command's own copy: the schema's default stays as it is
    return out


_WHY_NOT = {
    "destructive": "Undo cannot bring back what it does",
    "external": "it writes outside the design, and a written file cannot be taken back",
    "machine": "it moves a machine, which cannot be taken back",
}


def _fault(command_id: str, exc: Exception) -> CommandError:
    """What a command raised, as its error object; a fault (not a refusal) is written to the log with its
    traceback, since its sentence says the log has the detail."""
    fault = error_of(exc)
    if fault.code in (INTERNAL, KERNEL):
        log.exception("The command %s failed", command_id)
    return fault


def run(session: Any, command_id: str, params: dict[str, Any] | None = None, *, preview: bool = False, source: str = "user") -> Result:
    """Run a command the typed way (the module's order of checks) and answer its ``Result``. A command refused or
    failed inside an open transaction fails that transaction (``Session.transaction``)."""
    outer = session.active_transaction
    registry, journal = session.registry, session.journal
    spec = registry.command(command_id) if isinstance(command_id, str) and registry.has_command(command_id) else None
    # the record of commands (item E3b): a line for every command that is not a read and not a preview; Undo and Redo
    # write their own line as they move (``Journal.undone``, naming the step they take back), so none is begun here
    entry = None
    if command_id not in MOVES:
        entry = journal.begin_command(
            command_id, spec.version if spec else None, spec.permission if spec else "", params, source, preview or (outer is not None and outer.previewing)
        )
    result: Result | None = None
    try:
        result = _run(session, command_id, params, preview, source, outer)
        if outer is not None and result.error is not None:
            outer.fail(result.error)
        if entry is not None and result.ok and spec is not None:  # the values it ran with, each default filled in
            entry.record["params"] = with_defaults({} if params is None else params, spec.params if spec.params is not None else schema.empty())
        return result
    finally:
        journal.end_command(entry, result, session.undo.depth)


def _run(session: Any, command_id: str, params: dict[str, Any] | None, preview: bool, source: str, outer: Any) -> Result:
    registry = session.registry
    if outer is not None and not outer.ok:
        return _refused(str(command_id), "transaction.failed", f"An earlier command of {outer.label or 'this transaction'} failed, so nothing more runs in it.")
    if not isinstance(command_id, str) or not registry.has_command(command_id):
        return _refused(str(command_id), "registry.unknown", f"There is no command {command_id!r}.")
    spec = registry.command(command_id)
    if spec.permission == "machine":  # before every other check: a machine command is told this reason, always (item E4)
        refusal = permission.machine(session, spec, source)
        if refusal is not None:
            return Result(command_id, False, error=refusal)
    if not isinstance(source, str) or not (source in SOURCES or (source.startswith("mcp:") and len(source) > 4)):
        return _refused(command_id, "command.params.invalid", f"{source!r} does not say who asks: user, script, assistant or mcp:<client>.")
    if spec.execute is None:  # since item E5f only the window's own controls: a switch, a dialog's shell, a key in a tool
        return _refused(
            command_id, "command.not_executable", f"{spec.label} is one of the window's own controls: it runs from the window only, and has nothing to run without it."
        )
    unsound = spec.record_problems()
    if unsound:
        return _refused(command_id, "command.record.invalid", f"{spec.label} cannot be run: its record is not whole ({'; '.join(unsound)}).")
    params_schema = spec.params if spec.params is not None else schema.empty()
    given = {} if params is None else params
    problems = schema.validate(given, params_schema)
    if problems:
        names = tuple(dict.fromkeys(problem.split(" ", 1)[0].split(".")[0].split("[")[0] for problem in problems if isinstance(given, dict)))
        known = tuple(name for name in names if name in params_schema.get("properties", {}) or name in given)
        return _refused(command_id, "command.params.invalid", f"{spec.label}: {'; '.join(problems)}.", known)
    for need in spec.needs:  # before the availability: what is missing is the finer answer
        code, words, there = _NEEDS[need]
        if not there(session):
            return _refused(command_id, code, f"{spec.label} needs {words}.")
    if getattr(session, "held", "") and (spec.permission == "edit" or command_id in MOVES):
        # an edit waits on a check in a worker (item E14, decision 481): the design takes no other edit meanwhile
        return _refused(command_id, "command.held", str(session.held))
    available, reason = spec.availability(session, given)
    if not available:
        return _refused(command_id, "command.unavailable", reason)
    # a command inside a previewed transaction is told so: what it does is taken back with the rest
    ctx, values = ExecuteContext(session, source, preview or (outer is not None and outer.previewing)), with_defaults(given, params_schema)
    if command_id in MOVES:  # Undo and Redo move along the undo list, which a transaction holds still: never inside one
        if preview or outer is not None:
            return _refused(command_id, "transaction.not_allowed", f"{spec.label} cannot run {'as a preview' if preview else 'inside a transaction'}: it moves along the undo list, which a transaction holds still.")
        try:
            return Result(command_id, True, spec.execute(ctx, values))
        except Exception as exc:  # noqa: BLE001
            return Result(command_id, False, error=_fault(command_id, exc))
    if spec.permission == "read":  # nothing to take back and nothing changed
        try:
            return Result(command_id, True, spec.execute(ctx, values))
        except Exception as exc:  # noqa: BLE001 - whatever a command raises goes back as its error object
            return Result(command_id, False, error=_fault(command_id, exc))
    if spec.permission != "edit":  # a written file cannot be taken back
        if preview or outer is not None:
            return _refused(command_id, "transaction.not_allowed", f"{spec.label} cannot run {'as a preview' if preview else 'inside a transaction'}: {_WHY_NOT[spec.permission]}.")
        refusal = permission.check(session, spec, values, source)  # the class, by who asks (item E4); a question is asked here
        if refusal is not None:
            return Result(command_id, False, error=refusal)
        try:
            return Result(command_id, True, spec.execute(ctx, values))
        except Exception as exc:  # noqa: BLE001
            return Result(command_id, False, error=_fault(command_id, exc))
    step = session.transaction(spec.label, preview=preview)
    step.implicit = True
    try:
        with step:
            value = spec.execute(ctx, values)
    except Exception as exc:  # noqa: BLE001 - the transaction has taken back what the command did
        return Result(command_id, False, error=_fault(command_id, exc))
    if step.error is not None:  # what it changed could not be read: it was taken back
        return Result(command_id, False, error=step.error)
    return Result(command_id, True, value, step.changed)
