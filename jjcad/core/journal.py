"""The record of commands (Phase 2.5 item E3b; API 1.23): every committed step of a design as one JSON line, kept
in JJ CAD's own folder, read back by ``history.list`` and ``history.diff`` and run again by ``replay``.

One file for each design opened in an app session: ``<data folder>/journal/<stamp>-<n>.jsonl``, the stamp the moment
the app session's first record was made and ``n`` the design's number in it. A line is appended, and the file closed,
at each step, so what is on disk is whole up to the last step; the oldest files are removed past ``Journal.keep``.
The folder is JJ CAD's own (``logging_setup.journal_dir``): nothing is ever written beside or inside a design file
(decision 197's rule for recovery copies). A record that cannot be written never stops an edit, whatever the cause
(the folder, the disk, a value JSON or the file cannot hold): the fault is logged once and kept in ``Journal.fault``,
and ``history.list`` then answers with it. The text is ASCII, every other character escaped, so any string a
command was given reads back as it was.

The file's first line is its header: ``seq`` 0, ``at``, ``journal`` (``jjcad.journal/1``), ``app`` (the app's
version) and ``design``: how the design began (``start``: ``new``, ``open``, ``import`` or ``given``, a document handed
to the session), its ``path`` and its ``unit``. Every line after it is one step:

| Key | Holds |
|---|---|
| ``seq`` | the step's number in this file, from 1 |
| ``at`` | when, local time with its offset |
| ``source`` | who asked: ``user``, ``script``, ``assistant``, ``mcp:<client>``; null where the step was made outside ``execute`` and nobody said |
| ``command`` | the command's id; ``edit.undo`` and ``edit.redo`` for an undo and a redo; null for a transaction and for a step made outside ``execute`` |
| ``version`` | the command's version, null with no command |
| ``params`` | the values it ran with, each default filled in; as given when it was refused |
| ``ok`` | whether it was done; a refused or failed command is a line too, and changed nothing |
| ``changed`` | the ids ``added``, ``removed`` and ``modified``; null where that is not known (a step made outside ``execute``) |
| ``undo_depth`` | how many undo steps the design holds after it |
| ``error`` | the error's code, or null |
| ``label``, ``steps`` | a transaction's name and what ran in it, in order: each a command (``command``, ``version``, ``params``, ``source``, ``ok``, ``changed``, ``error``) or a step made outside ``execute`` (``untyped``, ``label``) |
| ``untyped``, ``label`` | true, and the undo label or what was done, for a step made outside ``execute``: the record is honest about what it cannot replay (until item E5f every tool and dialog of the window is one) |
| ``undoes``, ``redoes`` | on an undo, a redo and a withdrawn step: the ``seq`` of the step taken back or done again |

What is a line: a command of class edit, destructive, external or machine run through ``Session.execute`` (not a
preview, which is taken back, and not a read command, which changes nothing); a transaction kept or failed
(``Session.transaction``, ``Session.batch``); an undo and a redo; and, marked ``untyped``, an undo step pushed
outside ``execute``, a step withdrawn, a change made with no undo step (``Session.mark_dirty``), a sketch entered or
left and a save. What a command does inside its own ``execute`` is part of its line.

A held command (``Session.hold``, item E5f: the sketch an Insert dialog shows its drawing in while it is open) is no
line yet: its line, and what is done in its sketch before anything keeps it, are kept back (``keeping_back``). A step
that keeps it (a step pushed after it, an edit command or a transaction kept) writes them first, before its own, in
the order they were made; withdrawn before then, they go with it, unwritten, and so does an undo of it.
"""

from __future__ import annotations

import contextlib
import copy
import itertools
import json
import logging
import re
import weakref
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import jjcad
from jjcad.core import logging_setup
from jjcad.core.errors import coded

log = logging.getLogger(__name__)

JOURNAL_SCHEMA = "jjcad.journal/1"
KEEP = 200  # how many designs' records the folder holds before the oldest go
UNDO, REDO = "edit.undo", "edit.redo"
KEPT = object()  # in a kept-back undo or redo: the held command's own line, whose number it takes when it is written
LEAVE = "Leave the sketch"  # the note of a sketch left outside ``execute`` (``Session.set_mode``)
STARTS = ("new", "open", "import", "given")
NOTHING: dict[str, list[str]] = {"added": [], "removed": [], "modified": []}

_NAME = re.compile(r"^(\d{8}-\d{6})-(\d+)\.jsonl$")
_stamp = ""  # the app session's: set when its first record is made
_numbers = itertools.count(1)  # the designs opened in this app session


class JournalError(RuntimeError):
    """A record of commands could not be replayed, or could not be read or written; the sentence says which step
    and why."""

    code = "history.replay.failed"


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def _plain(changed: Any) -> dict[str, list[str]] | None:
    """What a step changed as the line holds it: three sorted lists, or None where it is not known."""
    if changed is None:
        return None
    if hasattr(changed, "to_dict"):
        changed = changed.to_dict()
    return {key: list(changed.get(key, ())) for key in ("added", "removed", "modified")}


def _held(values: Any) -> Any:
    """A copy of a command's values that the caller cannot change afterwards (a line inside a transaction is written
    when the transaction closes); the values themselves where they cannot be copied."""
    try:
        return copy.deepcopy(values)
    except Exception:  # noqa: BLE001 - whatever a caller handed in: the record never stops a command
        return values


def _words(changed: Any) -> str:
    """What a step changed, in words: ``added Body1, feature:Box1; removed nothing; modified nothing``."""
    plain = _plain(changed) or NOTHING
    return "; ".join(f"{kind} {', '.join(plain[kind]) or 'nothing'}" for kind in ("added", "removed", "modified"))


def _inverse(changed: dict[str, list[str]] | None) -> dict[str, list[str]] | None:
    """What taking a step back changes: what it added goes, what it removed is back."""
    if changed is None:
        return None
    return {"added": list(changed["removed"]), "removed": list(changed["added"]), "modified": list(changed["modified"])}


@dataclass
class _Entry:
    """A command or a transaction that is running: its line in the making."""

    kind: str  # "command", "transaction" or "muted" (a preview: nothing inside it is written)
    record: dict[str, Any] = field(default_factory=dict)
    steps: list[dict[str, Any]] = field(default_factory=list)  # a transaction's, in order
    step: Any = None  # the undo step it became
    closed: bool = False
    permission: str = ""  # a command's class: an edit's line keeps a held command's step (item E5f)


@dataclass(eq=False)
class KeptBack:
    """The lines of a held command (``Session.hold``, item E5f), not written yet: written, before the step's own,
    once a step that keeps it comes after it, or dropped with it when it is withdrawn."""

    step: Any  # the undo step the held command made
    records: list[dict[str, Any]] = field(default_factory=list)
    written: bool = False
    own: frozenset[str] = frozenset()  # what the held command added (the preview's sketch): a stepless change to it goes with it


class Journal:
    """One session's record of commands: the open design's file and the lines being made (the module's text)."""

    def __init__(self, folder: Callable[[], Path] | None = None, keep: int = KEEP) -> None:
        self._folder = folder or logging_setup.journal_dir
        self.keep = keep
        self.path: Path | None = None  # the open design's file, once it has a step
        self.seq = 0  # the last step's number
        self.design = 0  # how many designs this record has started on
        self.fault = ""  # why the last line could not be written, in plain words
        self._header: dict[str, Any] = {}
        self._steps: weakref.WeakKeyDictionary[Any, tuple[int, dict[str, list[str]] | None]] = weakref.WeakKeyDictionary()
        self._open: list[_Entry] = []  # the commands and transactions running, outermost first
        self._kept: list[KeptBack] = []  # held commands' lines not written yet (``Session.hold``, item E5f)
        self._diverted: list[dict[str, Any]] | None = None  # where the lines go while one is kept back
        self._moving = 0  # an undo or a redo is telling its listeners (``moving``, item E5f)

    # -- the design ---------------------------------------------------------------
    def start(self, how: str, document: Any) -> None:
        """Another design is open: its record is a file of its own, made when its first step is."""
        self.design += 1
        self.path, self.seq = None, 0
        self._steps = weakref.WeakKeyDictionary()
        self._kept = []
        self._header = {
            "seq": 0,
            "at": _now(),
            "journal": JOURNAL_SCHEMA,
            "app": jjcad.__version__,
            "design": {
                "start": how if how in STARTS else "given",
                "path": getattr(document, "path", None) or getattr(document, "source", None) or None,
                "unit": getattr(getattr(document, "display_unit", None), "value", "mm"),
            },
        }

    # -- what is running ----------------------------------------------------------
    @contextlib.contextmanager
    def moving(self) -> Iterator[None]:
        """While an undo or a redo tells its listeners what moved (item E5f): a sketch left because the move took its
        feature away is the move's own, which its line already names and which the session does with no window too
        (``Session._moved``), so no note of it is written as made outside ``execute``; any other note still is."""
        self._moving += 1
        try:
            yield
        finally:
            self._moving -= 1

    def _muted(self) -> bool:
        return any(entry.kind == "muted" for entry in self._open)

    def within_operation(self) -> bool:
        """Whether what is done now is a command's own (inside its ``execute``), a preview's, or kept back with a held
        command (item E5f): anything else that changes the design is an edit made outside ``execute``."""
        return self._inside_command() is not None or self._muted() or self._diverted is not None

    def _inside_command(self) -> _Entry | None:
        for entry in reversed(self._open):
            if entry.kind == "command":
                return entry
        return None

    def running_command(self) -> str:
        """The command whose ``execute`` runs now, the innermost where one runs inside another; "" when none does
        (item E14: what a warning of the window's names)."""
        entry = self._inside_command()
        return str(entry.record.get("command", "")) if entry is not None else ""

    def begin_command(self, command_id: Any, version: int | None, permission: str, params: Any, source: Any, preview: bool) -> _Entry | None:
        """A command starts through ``execute``. None for a read command, which changes nothing and is no line (a
        step pushed inside one is written as made outside ``execute``, which it was)."""
        if permission == "read":
            return None
        entry = _Entry(
            "muted" if preview else "command",
            {"source": source if isinstance(source, str) else str(source), "command": str(command_id), "version": version, "params": _held(params)},
            permission=str(permission),
        )
        self._open.append(entry)
        return entry

    def end_command(self, entry: _Entry | None, result: Any, undo_depth: int) -> None:
        """The command is over: its line is written, or handed to the transaction it ran in. With no ``result``
        (something other than an exception a command may raise left it) nothing is written."""
        if entry is None or entry.closed:
            return
        entry.closed = True
        if entry in self._open:
            self._open.remove(entry)
        if entry.kind == "muted" or result is None or self._muted() or self._inside_command() is not None:
            return  # a preview is taken back; a command run by another command is part of that one's line
        ok = bool(result.ok)
        record = {
            **entry.record,
            "params": _held(entry.record["params"]) if entry.record["params"] is not None else {},
            "ok": ok,
            "changed": _plain(result.changed) if ok else dict(NOTHING),
            "error": result.error.code if result.error is not None else None,
        }
        if self._open:  # inside a transaction: one of its steps
            self._open[0].steps.append(record)
            return
        if ok and entry.permission == "edit" and self._kept and self._diverted is None:
            touched = {str(i) for kind in ("added", "removed", "modified") for i in record["changed"].get(kind) or ()}
            if not touched or (entry.step is None and touched <= self._kept[-1].own):
                # an edit that changed nothing (Finish Sketch on the held sketch), or one with no undo step that changed
                # only what the held command made (a palette option of the preview's sketch): it goes with the held
                # command, kept back with it and withdrawn with it (Confirm row DX23: Cancel leaves no step; E5f's review)
                self._kept[-1].records.append({**record, "undo_depth": undo_depth})
                return
            self._write_kept()  # an edit after a held command keeps it: its line first
        line = self._write({**record, "undo_depth": undo_depth})
        if ok and entry.step is not None:
            self._steps[entry.step] = (line["seq"], line["changed"])

    def begin_transaction(self, label: str, preview: bool) -> _Entry:
        entry = _Entry("muted" if preview else "transaction", {"label": label})
        self._open.append(entry)
        return entry

    def end_transaction(self, entry: _Entry | None, ok: bool, error: Any, changed: Any, step: Any, undo_depth: int) -> None:
        """The transaction closed, kept (``ok``) or taken back; ``step`` is the undo step it became. Calling it again
        for the same transaction does nothing."""
        if entry is None or entry.closed:
            return
        entry.closed = True
        if entry in self._open:
            self._open.remove(entry)
        if entry.kind == "muted" or self._muted():
            return
        command = self._inside_command()
        if command is not None:  # a command's own transaction, or one it opened: part of that command's line
            if ok and step is not None:
                command.step = step
            return
        if self._open:  # inside another transaction: its steps are the outer one's already
            self._open[0].steps.extend(entry.steps)
            return
        sources = {child.get("source") for child in entry.steps if not child.get("untyped")}
        if ok:
            self._write_kept()
        line = self._write(
            {
                "source": sources.pop() if len(sources) == 1 else None,
                "command": None,
                "version": None,
                "params": {},
                "ok": bool(ok),
                "changed": _plain(changed) if ok else dict(NOTHING),
                "undo_depth": undo_depth,
                "error": getattr(error, "code", None) if not ok else None,
                "label": entry.record["label"],
                "steps": entry.steps,
            }
        )
        if ok and step is not None:
            self._steps[step] = (line["seq"], line["changed"])

    # -- steps made outside execute ---------------------------------------------------
    def step(self, command: Any, undo_depth: int) -> None:
        """An undo step was pushed. Inside a command it is that command's; anywhere else it is written as a step made
        outside ``execute``, with its undo label."""
        if self._muted() or self._inside_command() is not None:
            return
        record = {"untyped": True, "label": str(getattr(command, "label", "") or "")}
        if self._open:
            self._open[0].steps.append(record)
            return
        self._write_kept()
        line = self._write(
            {"source": None, "command": None, "version": None, "params": {}, "ok": True, "changed": None, "undo_depth": undo_depth, "error": None, **record}
        )
        self._steps[command] = (line["seq"], None)

    def note(self, label: str, undo_depth: int, changed: dict[str, list[str]] | None = None) -> None:
        """Something was done outside ``execute`` that is no undo step (a sketch entered, a save, a change with no
        undo step): a line marked untyped, with what it changed where that is known. A sketch left while an undo or a
        redo tells its listeners (``moving``) is the move's own and no line (E5f's review, note 1: only that)."""
        if self._muted() or self._inside_command() is not None or (self._moving and label == LEAVE):
            return
        record: dict[str, Any] = {"untyped": True, "label": label}
        if self._open:
            self._open[0].steps.append(record)
            return
        self._write(
            {
                "source": None,
                "command": None,
                "version": None,
                "params": {},
                "ok": True,
                "changed": _plain(changed),
                "undo_depth": undo_depth,
                "error": None,
                **record,
            }
        )

    def undone(self, command: Any, undo_depth: int, redo: bool = False, source: str | None = None) -> None:
        """An undo (or, with ``redo``, a redo) ran: a line of its own, naming the step it took back or did again, and
        who asked when it ran through ``execute`` (``edit.undo``, ``edit.redo``; item E5a)."""
        kept = self._unwritten(command)
        if kept is not None:
            # a held command's step undone or done again before its line was written: the undo or the redo is kept back
            # with it, so a later step that keeps it writes the two in order and the record replays to the design (a
            # held step undone and then pushed off the redo list by a new step is the design's no longer, while its name
            # stays taken); a withdraw drops them together (E5f's review, major 2)
            own = next((r for r in kept.records if r.get("command") is not None and r.get("command") not in (UNDO, REDO)), {})
            changed = own.get("changed")
            way = {"redoes": KEPT} if redo else {"undoes": KEPT}
            kept.records.append(
                {"source": source, "command": REDO if redo else UNDO, "version": 1, "params": {}, "ok": True,
                 "changed": changed if redo else _inverse(changed), "undo_depth": undo_depth, "error": None, **way}
            )  # fmt: skip
            return
        if self._muted() or self._inside_command() is not None:
            return
        seq, changed = self._steps.get(command, (None, None))
        record = {"source": source, "command": REDO if redo else UNDO, "version": 1, "params": {}, "ok": True}
        if self._open:
            self._open[0].steps.append({**record, "changed": changed if redo else _inverse(changed), "error": None})
            return
        self._write({**record, "changed": changed if redo else _inverse(changed), "undo_depth": undo_depth, "error": None, "redoes" if redo else "undoes": seq})

    def withdrawn(self, command: Any, undo_depth: int, undid: bool) -> None:
        """A step was withdrawn (``Session.withdraw``): undone and forgotten (``undid``), or dropped from the redo
        list, which changes nothing. No command does this yet, so the line is untyped."""
        kept = self._unwritten(command)
        if kept is not None:  # a held command taken back before anything kept it: its lines go with it, unwritten
            self._kept.remove(kept)
            return
        if self._muted() or self._inside_command() is not None:
            return
        seq, changed = self._steps.pop(command, (None, None))
        record: dict[str, Any] = {"untyped": True, "label": f"Withdraw {getattr(command, 'label', '') or 'a step'}"}
        if self._open:
            self._open[0].steps.append(record)
            return
        line = {
            "source": None,
            "command": None,
            "version": None,
            "params": {},
            "ok": True,
            "changed": _inverse(changed) if undid else dict(NOTHING),
            "undo_depth": undo_depth,
            "error": None,
            **record,
        }
        if undid:
            line["undoes"] = seq
        self._write(line)

    # -- held commands (``Session.hold``, item E5f) -------------------------------------------
    @contextlib.contextmanager
    def keeping_back(self, kept: KeptBack | None = None) -> Iterator[list[dict[str, Any]]]:
        """Inside, every line is kept back, not written: into ``kept``'s lines when given (what is done in a held
        command's own sketch before anything kept it, so it goes with it), else into the list it yields. Nothing is
        kept back for a ``kept`` whose lines are written already: what is done then is the record's own."""
        if kept is not None and kept.written:
            yield []
            return
        held, self._diverted = self._diverted, (kept.records if kept is not None else [])
        try:
            yield self._diverted
        finally:
            self._diverted = held

    def keep_back(self, step: Any, records: list[dict[str, Any]]) -> KeptBack:
        """A held command's lines, kept back until a step that keeps ``step`` comes after it (``_write_kept``)."""
        own = frozenset(str(i) for record in records for i in ((record.get("changed") or {}).get("added") or ()))
        kept = KeptBack(step, list(records), own=own)
        self._kept.append(kept)
        return kept

    def _unwritten(self, step: Any) -> KeptBack | None:
        return next((kept for kept in self._kept if kept.step is step), None)

    def _write_kept(self) -> None:
        """A step came after the held commands and keeps them: their lines are written now, before its own, each
        step named by the line it was written in (an undo of it says which). Nothing is written while lines are kept
        back: what is done in a held command's own sketch before it is kept goes with it, and keeps nothing."""
        if self._diverted is not None or not self._kept:
            return
        kept, self._kept = self._kept, []
        for held in kept:
            own = None  # the held command's own line, which names its step (an undo of it says which)
            for record in held.records:
                for way in ("undoes", "redoes"):  # an undo or a redo kept back with it names its line once it has a number
                    if record.get(way) is KEPT:
                        record = {**record, way: own["seq"] if own is not None else None}
                line = self._write(record)
                if own is None and line.get("command") not in (None, UNDO, REDO):
                    own = line
            held.written = True
            if held.step is not None:  # kept by a later step: the design's own from here on, so a save holds it (F19)
                held.step.provisional = False
            if own is not None and held.step is not None:
                self._steps[held.step] = (own["seq"], own.get("changed"))

    # -- the file ---------------------------------------------------------------------
    def _write(self, record: dict[str, Any]) -> dict[str, Any]:
        if self._diverted is not None:  # kept back (``keeping_back``): its number comes when it is written
            self._diverted.append(record)
            return {"seq": None, **record}
        self.seq += 1
        line = {"seq": self.seq, "at": _now(), **record}
        try:
            if self.path is None:
                self.path = self._new_file()
            text = json.dumps(line, separators=(",", ":"), default=str) + "\n"
            with open(self.path, "a", encoding="utf-8", newline="\n") as handle:
                if handle.tell() == 0:  # the file went (another JJ CAD's count of kept records): it starts again
                    handle.write(self._header_text())
                handle.write(text)
            self.fault = ""
        except Exception as exc:  # noqa: BLE001 - the record is never a reason to stop an edit: the folder, the disk, a value JSON cannot hold
            if not self.fault:
                log.warning("The record of commands could not be written: %s", exc)
            self.fault = f"The record of commands could not be written ({getattr(exc, 'strerror', None) or exc})."
        return line

    def _header_text(self) -> str:
        return json.dumps(self._header, separators=(",", ":"), default=str) + "\n"

    def _new_file(self) -> Path:
        """This design's file, made with its header under a name no other record has, and the oldest records past
        ``keep`` removed."""
        global _stamp
        folder = self._folder()
        folder.mkdir(parents=True, exist_ok=True)
        _stamp = _stamp or datetime.now().strftime("%Y%m%d-%H%M%S")
        while True:
            path = folder / f"{_stamp}-{next(_numbers)}.jsonl"
            try:
                with open(path, "x", encoding="utf-8", newline="\n") as handle:
                    handle.write(self._header_text())
                break
            except FileExistsError:  # another JJ CAD started in the same second
                continue
        self._prune(folder, path)
        return path

    def _prune(self, folder: Path, keep_this: Path) -> None:
        """Remove the oldest records past ``keep``: only files named as a record is, never this design's. No file is
        held open between lines, so the record of a JJ CAD left running across ``keep`` newer designs can go; its
        next line starts the file again with its header."""
        try:
            found = sorted((m.group(1), int(m.group(2)), entry) for entry in folder.iterdir() if (m := _NAME.match(entry.name)))
        except OSError:
            return
        for _stamp_text, _number, entry in found[: max(0, len(found) - max(1, int(self.keep)))]:
            if entry == keep_this:
                continue
            try:
                entry.unlink()
            except OSError:  # it cannot be removed: it stays
                pass

    def lines(self) -> list[dict[str, Any]]:
        """The open design's record as it is on disk: the header, then every step. Empty before the first step."""
        if self.path is None:
            return []
        try:
            return read(self.path)
        except OSError as exc:
            raise coded(JournalError(f"The record of commands could not be read ({exc.strerror or exc})."), "history.unavailable") from exc

    def steps(self, after: int = 0, upto: int | None = None) -> list[dict[str, Any]]:
        """The steps between two points: those numbered above ``after`` up to ``upto`` (the last, when None)."""
        return [line for line in self.lines() if "journal" not in line and line.get("seq", 0) > after and (upto is None or line.get("seq", 0) <= upto)]


def read(path: str | Path) -> list[dict[str, Any]]:
    """A record file's lines, in order. A line that does not read (the last one, cut short by a crash) is left out."""
    out = []
    with open(path, encoding="utf-8") as handle:
        for text in handle:
            try:
                line = json.loads(text)
            except ValueError:
                continue
            if isinstance(line, dict):
                out.append(line)
    return out


def net_changed(lines: list[dict[str, Any]], after: int = 0, upto: int | None = None) -> dict[str, Any]:
    """The ids changed between two points of a record, net: what was added and then removed (or done and then
    undone) is left out; what was changed and then removed is removed. ``untyped`` lists the steps in between whose
    changes the record does not know (made outside ``execute``), so the answer is whole only when it is empty."""
    steps = {line["seq"]: line for line in lines if isinstance(line.get("seq"), int) and "journal" not in line}
    count: dict[int, int] = {}  # a step -> how many more times it was done than taken back between the points
    last: dict[int, int] = {}  # a step -> the line that last touched it
    unknown: list[int] = []
    for seq in sorted(steps):
        line = steps[seq]
        if seq <= after or (upto is not None and seq > upto) or line.get("ok") is False:
            continue
        if "undoes" in line or "redoes" in line or line.get("command") in (UNDO, REDO):
            target, way = (line.get("undoes"), -1) if ("undoes" in line or line.get("command") == UNDO) else (line.get("redoes"), 1)
            if target is None:
                unknown.append(seq)
                continue
        else:
            target, way = seq, 1
        count[target] = count.get(target, 0) + way
        last[target] = seq
    # the steps taken back first, in the order they were (the newest first), then the steps done, in their order
    events = sorted((key for key, n in count.items() if n < 0), key=lambda key: last[key]) + sorted(key for key, n in count.items() if n > 0)
    seen: dict[str, list[str]] = {}
    for key in events:
        changed = steps[key].get("changed") if key in steps else None
        if changed is None:
            unknown.append(last[key])
            continue
        if count[key] < 0:
            changed = _inverse(changed)
        for kind in ("added", "removed", "modified"):
            for name in changed.get(kind, []) if changed else []:
                seen.setdefault(name, []).append(kind)
    out: dict[str, Any] = {"added": [], "removed": [], "modified": []}
    for name, kinds in seen.items():
        before, after_it = kinds[0] != "added", kinds[-1] != "removed"
        if before and after_it:
            out["modified"].append(name)
        elif after_it:
            out["added"].append(name)
        elif before:
            out["removed"].append(name)
    return {**{key: sorted(names) for key, names in out.items()}, "untyped": sorted(set(unknown))}


@dataclass(frozen=True)
class Replayed:
    """What a replay did: how many steps it ran, and the steps it left out because they write a file or do what
    Undo cannot bring back (by their ``seq``)."""

    done: int = 0
    skipped: tuple[int, ...] = ()


NEW = "file.new"


def _made_the_design(line: dict[str, Any]) -> bool:
    """Whether ``line`` is New's own, which made the design its file records (item E5a): a command that makes a design
    is that design's first line (S41 (e)), and the header says the design began new, so a replay starts from an
    empty design and passes over the line."""
    return line.get("seq") == 1 and line.get("command") == NEW


def _all_steps(line: dict[str, Any]) -> list[dict[str, Any]]:
    return [line, *line.get("steps", [])] if line.get("command") is None and not line.get("untyped") else [line]


def why_not(lines: list[dict[str, Any]], registry: Any = None) -> str:
    """Why a record cannot be replayed whole, in a few words; empty when every step can be: ``untyped`` (a step
    made outside ``execute``) or, with a ``registry`` to read each command's class from, ``file`` (a command that
    writes a file or does what Undo cannot bring back, which a replay leaves out)."""
    for line in lines:
        if "journal" in line or line.get("ok") is False or _made_the_design(line):
            continue
        for part in _all_steps(line):
            if part.get("untyped"):
                return "untyped"
            command = part.get("command")
            if registry is not None and command not in (None, UNDO, REDO) and registry.has_command(command) and registry.command(command).permission != "edit":
                return "file"
    return ""


def _refuse(seq: Any, words: str) -> JournalError:
    return coded(JournalError(f"Step {seq} of the record {words}"), "history.replay.failed")


def _again(session: Any, part: dict[str, Any], seq: Any) -> Any:
    """Run one recorded command on ``session``; its ``Result``."""
    command, registry = part.get("command"), session.registry
    if not isinstance(command, str) or not registry.has_command(command):
        raise _refuse(seq, f"runs {command!r}, and this JJ CAD has no such command.")
    spec = registry.command(command)
    if part.get("version") != spec.version:
        raise _refuse(seq, f"was recorded with version {part.get('version')} of {spec.label}, and this JJ CAD has version {spec.version}.")
    return session.execute(command, part.get("params") or {}, source=part.get("source") or "script")


def replay(session: Any, lines: list[dict[str, Any]]) -> Replayed:
    """Run a record on ``session``, whose design is at the record's start: each command with the values it ran with,
    a transaction as one, an undo and a redo as they were. A step that failed when it was recorded changed nothing
    and is passed over; a command that writes a file or does what Undo cannot bring back is left out (``skipped``).
    A step made outside ``execute`` cannot be run, and a step that fails here, or changes other ids than the record
    says, means the two have parted: each stops the replay with its sentence (``JournalError``), the session left
    as the steps before it made it. A header that says the design began new sets its unit on the session's empty
    design."""
    done, skipped = 0, []
    for line in lines:
        if "journal" in line:
            design = line.get("design") or {}
            if design.get("start") == "new":
                from jjcad.core.units import Unit

                if session.document.features or session.document.parameters or session.undo.can_undo:
                    raise _refuse(0, "starts from a new design, and this design is not empty.")
                session.document.display_unit = Unit(design.get("unit", "mm"))
            continue
        if line.get("ok") is False or _made_the_design(line):
            continue
        seq = line.get("seq")
        if why_not([line]):
            words = f"Step {seq} of the record ({line.get('label') or 'a step'}) was made outside execute, so the record cannot be replayed past it."
            raise coded(JournalError(words), "history.replay.untyped")
        command = line.get("command")
        if command in (UNDO, REDO):
            if (session.do_undo() if command == UNDO else session.do_redo()) is None:
                raise _refuse(seq, f"is {'an undo' if command == UNDO else 'a redo'}, and there is nothing to {'undo' if command == UNDO else 'redo'} here.")
            done += 1
            continue
        if command is None:  # a transaction
            with session.transaction(line.get("label", "")) as step:
                for part in line.get("steps", []):
                    if part.get("command") in (UNDO, REDO):  # an undo made by hand inside the transaction
                        session.do_undo() if part["command"] == UNDO else session.do_redo()
                    elif not _again(session, part, seq).ok:
                        break
            ok, error, changed = step.ok, step.error, step.changed
        else:
            if session.registry.has_command(command) and session.registry.command(command).permission != "edit":
                skipped.append(seq)
                continue
            result = _again(session, line, seq)
            ok, error, changed = result.ok, result.error, result.changed
        if not ok:
            raise _refuse(seq, f"({line.get('label') or command}) was done when it was recorded and failed here: {getattr(error, 'message', '')}")
        if line.get("changed") is not None and _plain(changed) != _plain(line["changed"]):
            raise _refuse(
                seq,
                f"({line.get('label') or command}) changed other ids here than when it was recorded: {_words(changed)} here; {_words(line['changed'])} then.",
            )
        done += 1
    return Replayed(done, tuple(skipped))
