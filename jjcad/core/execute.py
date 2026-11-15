"""The typed way through a command (Phase 2.5; item E7 builds the path a read command takes, item E3a the
transaction a mutating one runs in).

``run(session, command_id, params)`` is what ``Session.execute`` calls. In order it checks that the command is
registered, that it has an ``execute``, that its own record is whole (an add-on's record is not checked when it is
registered), that the values fit its parameter schema (``jjcad.core.schema``), that what it needs is there (a
design, a sketch being edited, the 3D view, the window) and that it applies right now (``enabled``); then it calls
``spec.execute(ctx, params)`` and answers a ``Result``. Nothing is raised: a refusal, and an exception inside the
command, come back as the result's error object (``jjcad.core.errors``); an exception is written to the log with
its traceback, since its sentence sends the reader there.

A command's ``execute`` takes an ``ExecuteContext`` (the session, who asked, whether this is a preview) and the
checked values, with each default of the schema filled in, and returns the command's value: JSON-ready data that
fits its ``result`` schema.
"""

from __future__ import annotations

import copy
import logging
from dataclasses import dataclass, field
from typing import Any

from jjcad.core import schema
from jjcad.core.errors import INTERNAL, KERNEL, CommandError, coded, error_of

log = logging.getLogger(__name__)

SOURCES = ("user", "script", "assistant")  # who asked; an MCP client is ``mcp:<client>``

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


def run(session: Any, command_id: str, params: dict[str, Any] | None = None, *, preview: bool = False, source: str = "user") -> Result:
    """Run a command the typed way (the module's order of checks) and answer its ``Result``."""
    registry = session.registry
    if not isinstance(command_id, str) or not registry.has_command(command_id):
        return _refused(str(command_id), "registry.unknown", f"There is no command {command_id!r}.")
    spec = registry.command(command_id)
    if not isinstance(source, str) or not (source in SOURCES or (source.startswith("mcp:") and len(source) > 4)):
        return _refused(command_id, "command.params.invalid", f"{source!r} does not say who asks: user, script, assistant or mcp:<client>.")
    if spec.execute is None:
        return _refused(command_id, "command.not_executable", f"{spec.label} has no typed form yet: it runs from the window only.")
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
    available, reason = spec.availability(session)
    if not available:
        return _refused(command_id, "command.unavailable", reason)
    try:
        value = spec.execute(ExecuteContext(session, source, preview), with_defaults(given, params_schema))
    except Exception as exc:  # noqa: BLE001 - whatever a command raises goes back as its error object
        fault = error_of(exc)
        if fault.code in (INTERNAL, KERNEL):  # a fault, not a refusal: its sentence says the log has the detail
            log.exception("The command %s failed", command_id)
        return Result(command_id, False, error=fault)
    return Result(command_id, True, value)
