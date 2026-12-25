"""Error objects (Phase 2.5 item E6a): a refusal is one object.

A ``CommandError`` holds a dotted ``code`` from the catalogue, the plain sentence the user reads, the names of the
parameters and the ids of the entities at fault, the commands that would fix it (``Fix``) and a ``detail`` that is for
the log and a script only. ``error_of(exc)`` makes one from any exception:

* an exception that carries a code keeps its own sentence. Every exception class of JJ CAD carries its class's general
  code (``code = "sketch.refused"``); a raise site gives a finer one, with what is at fault, through ``coded``;
* an exception of the geometry kernel (OCCT, through the ``OCP`` package) becomes ``internal.kernel`` with a plain
  sentence, the kernel's own words going to ``detail`` and the log only: they never reach the screen;
* any other exception is a fault of JJ CAD's own (or of an add-on that gave no code): ``internal.error``, a plain
  sentence, its text in ``detail``.

This module imports nothing of JJ CAD and no ``OCP``: the kernel, the solver and the core all use it, and a kernel
exception is known by the package its class comes from.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, TypeVar

log = logging.getLogger(__name__)

SEVERITIES = ("error", "warning", "info")  # every refusal is an error today; a warning that leaves a feature built is Phase 4's
KERNEL = "internal.kernel"
INTERNAL = "internal.error"
KERNEL_SENTENCE = "The geometry kernel could not make the shape."
INTERNAL_SENTENCE = "JJ CAD met a fault of its own and could not finish. The log has the detail."

# Every code with one line saying what it means, exported with the registry (``Registry.to_json``). A class's general
# code comes first in its group; the finer ones under it are given at a raise site.
CATALOGUE: dict[str, str] = {
    "command.held": "An edit was not run: the design takes no other edit while a check it waits on runs in a worker (a new constraint on a large sketch piece); its sentence says how to go on.",
    "command.not_executable": "The command is one of the window's own controls (a switch, a dialog's shell, a key inside a running tool): it runs from the window only.",
    "command.params.invalid": "The values given to a command do not fit its parameters; its sentence names each.",
    "command.record.invalid": "The command's own record is not whole, so it cannot be run the typed way; its sentence says what is wrong.",
    "command.refused": "A command run the typed way was refused; the error carries the refusal's own code when it has one.",
    "command.unavailable": "The command does not apply right now; its sentence says why.",
    "command_line.invalid": "What was typed on the command line cannot be used.",
    "export.curve.unwritable": "A curve could not be written in the file's format.",
    "expression.invalid": "An expression, or a parameter's edit, was refused.",
    "expression.kind.mismatch": "A value is of the wrong kind: an angle where a length is needed, a length where an angle is, or text where a number is.",
    "expression.name.unknown": "An expression names a parameter or dimension the design does not hold.",
    "feature.body.missing": "A feature names a body that does not exist at its point in the history.",
    "feature.element.missing": "A feature names a face, an edge or a vertex that no longer exists.",
    "feature.parameter.unknown": "A feature names a parameter the design does not hold.",
    "feature.refused": "A feature could not be built from its values.",
    "file.format": "A design file could not be read or written.",
    "file.damaged": "A file opened as a design does not read as one: its bytes are damaged, or what it holds does not read as a design (the sentence says which); nothing of it was opened.",
    "file.check": "A design file reads but holds a design that is wrong inside (a reference that names nothing, an id past its counter, a number that is not finite, a place past a sketch's reach...): it was not opened and the file is as it was; its sentences say what is wrong.",
    "design.check": "The design was found wrong inside after a change (the checks the JJCAD_CHECKS switch runs after each commit, undo and redo): a fault of JJ CAD's own; its sentences say what is wrong.",
    "file.no_path": "The design has no file yet, so Save needs Save As and a path.",
    "export.nothing": "A sketch has nothing an export can write, or a curve in it cannot be drawn in the file; its sentence says which.",
    "file.write": "A file could not be written where it was asked for (an exported drawing); its sentence says why.",
    "file.view_only": "Deprecated since API 1.39 and no longer given; removed at API 2. It was the refusal to save a STEP model opened for viewing only, which is a design that saves since item E19.",
    "handle.gone": "A handle names something the design no longer holds.",
    "handle.invalid": "A handle does not read: its kind is unknown or its id is malformed.",
    "handle.several": "A handle now names several things (first answered in Phase 4).",
    "handle.suppressed": "A handle names something whose feature is suppressed.",
    "geometry.invalid": "A shape failed the geometry check and could not be healed, or an operation could not build it.",
    "history.replay.failed": "A record of commands could not be replayed: a step failed, changed other ids than the record says, or was recorded by another version of its command.",
    "history.replay.untyped": "A record of commands holds a step made outside execute, which a replay cannot run.",
    "history.unavailable": "The record of commands could not be written or read; its sentence says why.",
    "import.file.invalid": "A file could not be read as the drawing it was opened or inserted as.",
    "import.file.too_much": "A file was not read: it asks for more than JJ CAD takes from one file (copies drawn through its references, growth through its entities, its size); the sentence says which.",
    "import.step.cancelled": "A STEP file's read was cancelled.",
    "import.step.failed": "A STEP file could not be imported.",
    "import.step.read": "A STEP file could not be read, or held nothing usable.",
    "import.svg.path": "An SVG path's data could not be read.",
    INTERNAL: "JJ CAD met a fault of its own; the detail and the log say what.",
    KERNEL: "The geometry kernel could not do the work; its own words are in the detail and the log, never on screen.",
    "job.carry": "A job's work could not be carried between its worker and JJ CAD; a fault of JJ CAD's own, and nothing of it was kept.",
    "job.carry.read": "A job's work written by its worker could not be read back by JJ CAD; nothing of it was kept.",
    "job.carry.write": "A job's worker could not write its work for JJ CAD to read; nothing of it was kept.",
    "job.cancelled": "A job in a worker process was cancelled before it finished; nothing it was making was kept.",
    "job.failed": "A job in a worker process could not be started or did not finish; its sentence says why.",
    "job.memory": "A job was stopped: its worker needed more memory than a job may take.",
    "job.timed_out": "A job in a worker process ran past its time limit and was stopped.",
    "job.unknown": "A job was asked for by an id no job has, or of a kind JJ CAD does not have.",
    "job.worker_crashed": "A job's worker process ended without an answer (a crash inside it, or a kill from outside); JJ CAD itself was not affected.",
    "needs.design": "The command needs an open design.",
    "needs.sketch": "The command needs a sketch being edited.",
    "needs.view": "The command needs the 3D view, and there is none.",
    "needs.window": "The command needs JJ CAD's window, and there is none.",
    "permission.declined": "The person at the window was asked before a command ran that Undo cannot bring back, and said no.",
    "permission.machine_refused": "The command moves a machine: it runs only when the person at the window of a program that moves machines starts it.",
    "permission.needs_person": "The command does what Undo cannot bring back, nobody is at the window to ask, and the path was not started with destructive commands allowed.",
    "permission.path_outside": "A file named in a command's values lies outside the folders the MCP server was started with (item E8).",
    "permission.read_only": "The MCP server was started read-only: a tool or a command that changes the design or writes a file is refused (decision 301).",
    "plugin.load":"A plugin could not be loaded, or is not loaded.",
    "plugin.command.unclassed": "A plugin left a command without a permission class, so the plugin was not loaded.",
    "plugin.manifest": "An add-on's addon.json is missing, does not read, or does not hold what every add-on declares, so the add-on was not loaded.",
    "plugin.api_range": "An add-on needs API versions this JJ CAD does not provide, so it was not loaded.",
    "plugin.license": "An add-on's licence contradicts its run mode (GPL or AGPL code inside JJ CAD's process, decision 196), so it was not loaded.",
    "plugin.import.forbidden": "An add-on's source imports a part of JJ CAD other than jjcad.api, so it was not loaded (decision 122).",
    "plugin.permission.undeclared": "An add-on registered a command of a permission class its manifest does not declare, so it was not loaded.",
    "plugin.command.unlisted": "An add-on's commands and its manifest's list of them differ, so it was not loaded.",
    "recovery.gone": "A recovery copy was asked for that is not kept any more, or by a name no copy has.",
    "regen.failed": "A feature could not be rebuilt; the error carries its cause's own code when the cause has one.",
    "registry.unknown": "Something was asked of the registry under a name nothing registered.",
    "session.registry": "A design file was not opened: the session's commands are in another registry than the one design files are read with, a fault of JJ CAD's own, so every feature would have opened as a placeholder.",
    "sketch.refused": "The sketch refused an edit; its sentence says why.",
    "sketch.curve.damaged": "A curve's stored numbers make no curve (a spline whose knots do not fit its control points): a damaged file's, or an add-on's; the solver was not given it.",
    "sketch.end.joined": "The end picked is joined to other geometry and the tool moves a free end only; nothing changed.",
    "sketch.fillet.apart": "The two lines picked do not meet and Fillet does not lengthen a line; the fix extends both to their corner.",
    "sketch.fillet.no_fit": "No fillet of that radius fits on the curves picked; a smaller radius may.",
    "sketch.fixed": "The geometry picked is held by a Fix, so the edit would move what is fixed; nothing changed.",
    "sketch.mirror.invalid": "A Mirror's objects or line cannot be mirrored; its sentence says which.",
    "sketch.move.invalid": "A Move/Copy's objects or values cannot move them; its sentence says which.",
    "sketch.pattern.copy": "The geometry picked is a pattern copy, driven by its seed: the edit is made on the seed.",
    "sketch.pattern.invalid": "A pattern's objects or values cannot make it; its sentence says which.",
    "sketch.reach": "An edit was not made: it would put a place or a size of the sketch past 100 km (1e8 mm) from its origin, the most a sketch holds (decision 365); nothing changed.",
    "sketch.pick.invalid":"A pick is missing or is not what the tool takes (a point where a curve is needed, the same curve twice); its sentence says what to pick.",
    "sketch.scale.invalid": "A Scale's objects, point or factor cannot scale them; its sentence says which.",
    "sketch.constraint.conflict": "A constraint was not added: with it the sketch would conflict, collapse a curve to nothing or not solve; nothing changed.",
    "sketch.constraint.redundant": "A constraint was not added: the existing constraints and dimensions already hold it; nothing changed.",
    "sketch.dimension.driven": "A driven dimension shows the measured value and takes none; Toggle Driving makes it driving.",
    "sketch.dimension.flips": "A dimension's new value was not set: the sketch reaches it only by flipping over to its mirror side; nothing changed.",
    "sketch.dimension.over_constrained": "A dimension would over-constrain the sketch: what it measures is already set by the other constraints and dimensions; nothing changed.",
    "sketch.edit.unsolved": "An edit was not made: the sketch would not solve with it (a typed value it cannot meet, a conflict) or could not be rebuilt; nothing changed.",
    "sketch.solver.failed": "The sketch solver could not build a constraint or a reference.",
    "sketch.text.invalid": "A sketch text cannot be built with its font, height or letters.",
    "transaction.failed": "An earlier command of the same transaction failed, so nothing more runs in it and all of it is taken back.",
    "transaction.not_allowed": "The command writes a file or does what Undo cannot bring back, so it cannot run inside a transaction or as a preview.",
    "ui.layout.invalid": "A saved window layout is malformed or of another version.",
    "viewer.scene": "The 3D view could not be created, or its picture could not be made.",
    "viewer.grid.invalid": "A grid spacing typed in the grid settings is not a length within the allowed range.",
}

E = TypeVar("E", bound=BaseException)


@dataclass(frozen=True)
class Fix:
    """A command that would mend a fault: its id, the values to run it with and the words for a button."""

    command: str
    params: dict[str, Any] = field(default_factory=dict)
    label: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"command": self.command, "params": dict(self.params), "label": self.label}

    def __hash__(self) -> int:  # the values are a dict, which the dataclass's own hash cannot take; equal fixes hash alike
        return hash((self.command, self.label))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Fix:
        return cls(str(data["command"]), dict(data.get("params", {})), str(data.get("label", "")))


@dataclass(frozen=True)
class CommandError:
    """One refusal: see the module. ``params`` are the names of a command's parameters at fault, ``ids`` the stable
    ids of the entities at fault; ``detail`` is never shown on screen."""

    code: str
    message: str
    params: tuple[str, ...] = ()
    ids: tuple[str, ...] = ()
    fixes: tuple[Fix, ...] = ()
    detail: str = ""
    severity: str = "error"

    def __post_init__(self) -> None:
        if self.code not in CATALOGUE:
            raise ValueError(f"{self.code!r} is not a code of the error catalogue")
        if self.severity not in SEVERITIES:
            raise ValueError(f"{self.severity!r} is not a severity: {', '.join(SEVERITIES)}")
        for name in ("params", "ids", "fixes"):
            object.__setattr__(self, name, tuple(getattr(self, name)))

    def to_dict(self) -> dict[str, Any]:
        """The error as JSON-ready data; ``from_dict`` reads it back equal."""
        return {
            "code": self.code,
            "message": self.message,
            "params": list(self.params),
            "ids": list(self.ids),
            "fixes": [fix.to_dict() for fix in self.fixes],
            "detail": self.detail,
            "severity": self.severity,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CommandError:
        return cls(
            str(data["code"]),
            str(data["message"]),
            tuple(str(p) for p in data.get("params", ())),
            tuple(str(i) for i in data.get("ids", ())),
            tuple(Fix.from_dict(f) for f in data.get("fixes", ())),
            str(data.get("detail", "")),
            str(data.get("severity", "error")),
        )


def _known(code: str) -> None:
    if code not in CATALOGUE:
        raise ValueError(f"{code!r} is not a code of the error catalogue")


def coded(exc: E, code: str, *, params: Any = (), ids: Any = (), fixes: Any = (), detail: str = "") -> E:
    """``exc`` given a finer code than its class's, with what is at fault: ``raise coded(KeyError("..."),
    "feature.body.missing", ids=[body_id])``. The exception is returned, so its type and its sentence stay."""
    _known(code)
    exc.code = code  # type: ignore[attr-defined]
    exc.error_params = tuple(params)  # type: ignore[attr-defined]
    exc.error_ids = tuple(ids)  # type: ignore[attr-defined]
    exc.error_fixes = tuple(fixes)  # type: ignore[attr-defined]
    if detail:
        exc.detail = detail  # type: ignore[attr-defined]
    return exc


def carry(exc: E, source: object) -> E:
    """``exc``, raised in place of ``source`` with other words, keeps ``source``'s code and what was at fault;
    ``source`` is an exception or a refusal kept as text (``worded``)."""
    code = code_of(source)
    if code is None:
        return exc
    return coded(
        exc,
        code,
        params=getattr(source, "error_params", ()),
        ids=getattr(source, "error_ids", ()),
        fixes=getattr(source, "error_fixes", ()),
        detail=str(getattr(source, "detail", "") or ""),
    )


def code_of(exc: object) -> str | None:
    """The catalogue code ``exc`` carries, its own or its class's; None for an exception that carries none."""
    code = getattr(exc, "code", None)  # other libraries' exceptions have a ``code`` too (an exit status, an HTTP status)
    return code if isinstance(code, str) and code in CATALOGUE else None


def is_kernel_failure(exc: BaseException) -> bool:
    """True for an exception the geometry kernel raised: OCCT's failures reach Python as classes of the ``OCP``
    package (``OCP.OCP.Standard.Standard_Failure``, ``OCP.OCP.StdFail.StdFail_NotDone``, ...), each a direct child of
    ``Exception`` (measured, item E6a)."""
    return type(exc).__module__.split(".")[0] == "OCP"


def text_of(exc: BaseException) -> str:
    """The exception's own words; a ``KeyError`` prints its text in quotes, so its first argument is read."""
    if isinstance(exc, KeyError) and exc.args:
        return str(exc.args[0])
    return str(exc)


def error_of(exc: BaseException) -> CommandError:
    """Any exception as an error object (the module's three cases)."""
    code = code_of(exc)
    if code is not None:
        return CommandError(
            code,
            text_of(exc),
            getattr(exc, "error_params", ()),
            getattr(exc, "error_ids", ()),
            getattr(exc, "error_fixes", ()),
            str(getattr(exc, "detail", "") or ""),
        )
    words = f"{type(exc).__name__}: {text_of(exc)}"
    if is_kernel_failure(exc):
        return CommandError(KERNEL, KERNEL_SENTENCE, detail=words)
    return CommandError(INTERNAL, INTERNAL_SENTENCE, detail=words)


class Worded(str):
    """A refusal kept as its sentence (a table of errors by name) that still knows its code and what was at fault:
    ``carry(ExpressionError(text), text)`` gives them to the exception raised from it. It is the sentence itself
    wherever text is wanted."""


def worded(exc: BaseException) -> Worded:
    """``exc`` as its own sentence, the code it carries kept with the text."""
    text = Worded(str(exc))
    code = code_of(exc)
    if code is not None:
        text.code = code  # type: ignore[attr-defined]
        text.error_params = tuple(getattr(exc, "error_params", ()))  # type: ignore[attr-defined]
        text.error_ids = tuple(getattr(exc, "error_ids", ()))  # type: ignore[attr-defined]
        text.error_fixes = tuple(getattr(exc, "error_fixes", ()))  # type: ignore[attr-defined]
        text.detail = str(getattr(exc, "detail", "") or "")  # type: ignore[attr-defined]
    return text


def said(words: str, code: str, *, params: Any = (), ids: Any = (), fixes: Any = ()) -> Worded:
    """A refusal kept as its sentence with its code, what is at fault and the commands that would fix it (item E6b):
    what a refusal function returns. It is the sentence wherever text is wanted; ``carry`` gives its code to the
    exception raised from it."""
    _known(code)
    text = Worded(words)
    text.code = code  # type: ignore[attr-defined]
    text.error_params = tuple(params)  # type: ignore[attr-defined]
    text.error_ids = tuple(ids)  # type: ignore[attr-defined]
    text.error_fixes = tuple(fixes)  # type: ignore[attr-defined]
    text.detail = ""  # type: ignore[attr-defined]
    return text


def worded_error(error: CommandError) -> Worded:
    """An error object as its sentence that keeps its code and its fixes (the window's status bar offers the first
    fix beside the sentence, item E6b)."""
    return said(error.message, error.code, params=error.params, ids=error.ids, fixes=error.fixes)


def fixes_of(text: object) -> tuple[Fix, ...]:
    """The fixes a refusal kept as text (``said``, ``worded``) carries; none for plain text."""
    return tuple(getattr(text, "error_fixes", ()) or ())


def plain_words(exc: BaseException) -> str:
    """What a window shows for an exception it caught: the exception's own words as ``str`` gives them, or the plain
    sentence when the geometry kernel raised it, so the kernel's text never reaches the screen. A detail kept off
    the screen (the kernel's words, a coded refusal's ``detail``) is written to the log here, since the window that
    shows the sentence is the last to see the exception. An exception that carries no code still shows its own
    text, as before item E6a, until item E6b codes every refusal."""
    kernel = is_kernel_failure(exc)
    if kernel or code_of(exc) is not None:
        fault = error_of(exc)
        if fault.detail:
            log.warning("%s (%s: %s)", fault.message if kernel else str(exc), fault.code, fault.detail)
        if kernel:
            return fault.message
    return str(exc)


def catalogue() -> list[dict[str, str]]:
    """The catalogue as the registry exports it: ``[{"code", "meaning"}]``, sorted by code."""
    return [{"code": code, "meaning": CATALOGUE[code]} for code in sorted(CATALOGUE)]
