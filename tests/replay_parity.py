"""Replay parity over the UI suite (Phase 2.5 item E3b; the SPEC's guard 2 of "every edit goes through execute").

At the end of every UI test that uses the ``session`` fixture, the steps its record of commands holds since the test
began (``jjcad.core.journal``) are replayed on the same starting design with no window, and the two state dumps are
compared, the keys that are the window's left out (the selections, the sketch's message and its running tool), and
then the two designs as a save holds them (the state dump names a feature and not its values). A test
whose record holds a step made outside ``execute`` (``untyped``), a command a replay leaves out (``file``), or whose
start cannot be set up again (``start``: an open sketch, undo steps or changes from before the test) is counted, not
compared; but a design made new in this session whose whole record is typed is replayed from its start, the steps of
the test's fixtures with it (item E5f). The count of compared tests is printed every run and may only rise:
``tests/ui/replay_parity.txt`` lists the tests compared so far, and a listed test that can no longer be compared
fails. Each E5 item moved a family of tools onto ``execute`` and added its tests to the list. The tests a replay cannot
compare are counted by group, each group with its reason (``GROUPS``) and each test with its own words in the run's
report, and a group's count may only fall (decision 347): the test that takes a group past its recorded count fails.

Item E21 compares past files. A command that writes a file and changes no design (class ``external``: Save, Save As,
Export DXF and SVG) and a save made outside ``execute`` (``Session.save``'s line) are passed over, as the replay passes
them over, and where the record holds one the design's path and its changed mark are left out of the comparison: a
save gives the design a path and clears the mark, which a replay that writes no file cannot do. A design that began
with a file is set up by opening that file again (an imported model by importing it again), when the file is as it
was at the design's start; a design begun during the test (opened, imported, made new or handed to the session) is
watched as it begins (``Journal.start``), so it is set up as it began, whichever way that was. A replay reads files
and never writes one.

``tests/ui/conftest.py`` calls ``begin`` before each test's body and ``end`` after it, while the window is still
open. ``JJCAD_REPLAY_PARITY=update`` adds a run's compared tests to the list (never removes one); every run writes
what it found to ``test-output/replay_parity.json``. No Qt here: ``tests/unit/test_replay_parity.py`` runs it bare.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jjcad import api
from jjcad.core import journal as journal_module
from jjcad.core.document import Document
from jjcad.core.session import Session

LIST = Path(__file__).resolve().parent / "ui" / "replay_parity.txt"
REPORT = Path(__file__).resolve().parents[1] / "test-output" / "replay_parity.json"

compared: list[str] = []  # this run's
not_compared: dict[str, str] = {}  # this run's: test -> why
details: dict[str, str] = {}  # this run's: test -> its own words, where its group's reason is not the whole of it


class ParityError(AssertionError):
    """A UI test's record of commands, replayed, did not give the state the window gave; or a test compared until
    now can no longer be."""


@dataclass
class Start:
    """How a design began, enough to set it up again (item E21): its form as a save holds it, its file when it was
    opened from one (with the file's digest then, to tell the file was not written since) or the model's file when it
    was imported for viewing; ``why_not`` in words where it cannot be set up again."""

    how: str  # new, open, import or given (``Journal.start``'s words), or "begin" for the design a test began on
    saved: str
    settings: dict[str, Any]
    path: str | None = None
    digest: str = ""
    source: str | None = None
    why_not: str = ""
    base: dict[str, Any] = field(default_factory=dict)  # the design's base bodies as it began (item E19): never changed


@dataclass
class Mark:
    """Where a test began: which design the record was on, its last step, and the design itself as a save holds it
    ("" where the start cannot be set up again, with why); and each design begun during the test, as it began."""

    design: int
    seq: int
    saved: str
    settings: dict[str, Any]
    why_not: str
    from_start: bool = False  # the design began new in this session: the replay runs its whole record (item E5f)
    start: Start | None = None  # the design the test began on, when it is set up from its start (item E21)
    starts: dict[int, Start] = field(default_factory=dict)  # the designs begun during the test, by their number
    detail: str = ""  # why_not's own words


def _digest(path: str | None) -> str:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest() if path else ""
    except OSError:
        return ""


def _start_of(how: str, document: Document) -> Start:
    """A design as it begins: its form as a save holds it and, for one opened or imported, the file it came from."""
    path = document.path
    source = str(document.source) if path is None and document.source else None  # a model opened and not yet saved
    try:
        saved = json.dumps(document.serialize(), sort_keys=True)
    except Exception as exc:  # noqa: BLE001 - whatever the design holds: the test is then counted, not failed here
        return Start(how, "", {}, path, why_not=f"its form at its start could not be read ({type(exc).__name__}: {exc})")
    return Start(how, saved, document.settings(), path, _digest(path), source, "", dict(document.base_bodies))


def _watch(session: Session, mark: Mark) -> None:
    """Keep each design begun during the test, as it begins (``Journal.start``, called once the session holds it)."""
    journal = session.journal
    journal.__dict__.pop("start", None)  # a watcher a failed test left on a session the next test shares
    begin_design = journal.start

    def start(how: str, document: Any) -> None:
        begin_design(how, document)
        mark.starts[journal.design] = _start_of(how, document)

    journal.start = start  # type: ignore[method-assign]


def _unwatch(session: Any) -> None:
    if isinstance(session, Session):
        session.journal.__dict__.pop("start", None)


def listed() -> set[str]:
    """The tests compared so far (``tests/ui/replay_parity.txt``: one test id a line; ``#`` starts a comment)."""
    if not LIST.exists():
        return set()
    return {line.strip() for line in LIST.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")}


def strip(dump: dict[str, Any], mark_cleared: bool = False, files: bool = False) -> dict[str, Any]:
    """A state dump without what is the window's: the selections, the sketch's message and its running tool; and
    without whether the sketch's constrained probe finished inside its time budget (``probe_complete``), which says how
    fast the machine was, not what the design is (run 992: the slower runner hit the budget in one of the two). With
    ``mark_cleared``, the design's changed mark too: the test cleared the window's mark by hand to close its window
    without the unsaved-changes box (``discard_changes`` says so on the session), which no command does and a replay
    cannot follow (item E5a, its review's note 5: only for that test, so an operation that forgets to mark the design
    changed still fails the rest). With ``files``, the design's path and its changed mark: the record holds a step
    that wrote a file, which gives the design a path and clears its mark and which the replay passes over (item E21:
    only for such a record, so a forgotten mark still fails the rest)."""
    out = {key: value for key, value in dump.items() if key != "selection"}
    if isinstance(out.get("sketch"), dict):
        out["sketch"] = {key: value for key, value in out["sketch"].items() if key not in ("selection", "message", "tool")}
        if isinstance(out["sketch"].get("solve"), dict):  # whether the probe finished in its time budget: the machine's speed (run 992)
            out["sketch"]["solve"] = {key: value for key, value in out["sketch"]["solve"].items() if key != "probe_complete"}
    left_out = ({"modified"} if mark_cleared or files else set()) | ({"path"} if files else set())
    if left_out and isinstance(out.get("document"), dict):
        out["document"] = {key: value for key, value in out["document"].items() if key not in left_out}
    return out


COUNT_FIELDS = ("dof", "fully_constrained", "constrained", "label")  # what a count of the open sketch changes in its dump


def uncounted(dump: dict[str, Any]) -> dict[str, Any]:
    """A stripped state dump without the open sketch's freedoms, colours and label: what Count Freedoms changes."""
    solve = dump.get("sketch", {}).get("solve") if isinstance(dump.get("sketch"), dict) else None
    if not isinstance(solve, dict):
        return dump
    return {**dump, "sketch": {**dump["sketch"], "solve": {key: value for key, value in solve.items() if key not in COUNT_FIELDS}}}


def begin(session: Any) -> Mark | None:
    """Before a test's body: where its session stands, and a watch on the designs begun during the test. None when
    the test has no session to compare."""
    if not isinstance(session, Session):
        return None
    document = session.document
    if session.mode or session.undo.can_undo or session.undo.can_redo or session.dirty:
        # the replay starts with no sketch open, nothing to undo and nothing changed
        header = next((line for line in session.journal.lines() if "journal" in line), {})
        if (header.get("design") or {}).get("start") == "new":
            # made new here: its whole record, the fixtures' steps first, is replayed on a new design (item E5f)
            mark = Mark(session.journal.design, 0, "", document.settings(), "", from_start=True)
        else:
            held = [words for flag, words in ((session.mode, "a sketch open"), (session.undo.can_undo or session.undo.can_redo, "undo steps"), (session.dirty, "changes"))
                    if flag]  # fmt: skip
            mark = Mark(session.journal.design, session.journal.seq, "", document.settings(), "start", detail=" and ".join(held) + " from before the test")
    else:
        # a design with a file is set up by opening it again, an imported model by importing it again (item E21)
        start = _start_of("begin", document)
        mark = Mark(session.journal.design, session.journal.seq, start.saved, start.settings, "start" if start.why_not else "", start=start, detail=start.why_not)
    _watch(session, mark)
    return mark


def _set_up(registry: Any, start: Start) -> Session:
    """A session with no window whose design is as ``start`` began: a model opened and not yet saved imported again from its file; a design
    opened again from its file, when the file is as it was then; else its form as a save held it then, with its path."""
    if start.source:
        replica = Session(registry)
        replica.open_step(start.source)
        return replica
    if start.path and start.digest and _digest(start.path) == start.digest:
        replica = Session(registry)
        replica.open(start.path)
        return replica
    document = Document.deserialize(json.loads(start.saved), start.settings, lambda source, body_id, label, healed: start.base[body_id])
    document.path = start.path  # a file written since the design began: the design is set up as it began
    document.regenerate()
    return Session(registry, document)


def _replica(session: Session, mark: Mark, lines: list[dict[str, Any]]) -> Session | None:
    """A session with no window whose design is where the test's record starts; None when that cannot be set up."""
    if session.journal.design != mark.design:  # the test began another design: set up as it began (item E21)
        start = mark.starts.get(session.journal.design)
        if start is None or start.why_not:
            mark.detail = start.why_not if start is not None else "a design begun during the test where the check did not see it begin"
            return None
    elif mark.from_start:
        return Session(session.registry)
    elif mark.why_not or mark.start is None:
        return None
    else:
        start = mark.start
    try:
        return _set_up(session.registry, start)  # a new design too: its form then is an empty design in its unit
    except Exception as exc:  # noqa: BLE001 - counted in its group with these words; the group's count may only fall
        mark.detail = f"its start could not be set up again ({type(exc).__name__}: {exc})"
        return None


def end(session: Any, mark: Mark | None, test: str, known: set[str] | None = None) -> str:
    """After a test's body: replay what its record holds since ``mark`` and compare. Returns ``compared`` or why it
    was not (``untyped``, ``save``, ``file``, ``start``, ``no session``: ``GROUPS``); raises ``ParityError`` with the
    places that differ, when ``test`` is in ``known`` (the list of tests compared so far) and can no longer be compared,
    or when it takes its group past the group's recorded count (decision 347)."""
    _unwatch(session)
    why = _judge(session, mark)
    if why == "compared":
        compared.append(test)
    else:
        not_compared[test] = why
        if mark is not None and mark.detail:
            details[test] = mark.detail
        if test in (listed() if known is None else known):
            raise ParityError(
                f"{test} was replayed and compared until now (tests/ui/replay_parity.txt) and cannot be any more: {GROUPS[why][1]} "
                "A step that ran through execute now runs outside it; the count of compared tests may only rise."
            )
        count, most = sum(1 for group in not_compared.values() if group == why), GROUPS[why][0]
        if count > most:
            raise ParityError(
                f"{test} cannot be compared with a replay ({why}: {GROUPS[why][1]}) and makes {count} UI tests of this run in that group, "
                f"whose count is recorded as {most} and may only fall (decision 347, tests/replay_parity.py GROUPS). "
                "Compare it (its session, a typed setup, a new design's start), or lower another group's count first; "
                "test-output/replay_parity.json names each group's tests."
            )
    return why


# Decision 347: the groups of UI tests a replay cannot compare, each with its reason and its count in a whole UI run,
# which may only fall: lowered with a run's figures, never raised. As at dc5edc1 (session PP18's full gate, 104 not
# compared): 21, 26, 42, and 15 untyped, of which 6 called Session.save directly (the group "save", gone with item
# E21, which passes a save over) and 9 are tests/ui/untyped_steps.txt's. Item E21 (session PP22) compared 72 of the
# file, start and save groups' 74: left are a planted destructive command's test (file) and a test whose start holds
# a feature type no plugin registers (start), each with its own words in the run's report.
GROUPS: dict[str, tuple[int, str]] = {
    "no session": (21, "it has no session."),
    "file": (
        1,
        "its record holds a command a replay does not run: one of class destructive or machine that is not the start of the design compared, or one that writes a file and changes the design.",
    ),
    "start": (
        1,
        "the design it starts from cannot be set up again (an open sketch, undo steps or changes from before the test that are no new design's typed start, or a start that does not read back; the run's report gives each test's own words).",
    ),
    "untyped": (9, "its record of commands holds a step made outside execute (a test on tests/ui/untyped_steps.txt, its reason beside its name)."),
}
SAVE = "Save"  # the label of the record's line for a save made outside execute (Session.save)
OPEN = "file.open"  # the line that opened (or imported) a design is that design's first
RECOVER = "recovery.open"  # as is the line that opened a recovery copy, whose design begins unsaved (item E13)
RECOVERY_DELETE = "recovery.delete"  # takes a recovery copy away: nothing of a design, and nothing a replay may do again


def _changed_nothing(changed: Any) -> bool:
    return isinstance(changed, dict) and not any(changed.get(key) for key in ("added", "removed", "modified"))


def _writes_a_file(line: dict[str, Any], registry: Any) -> bool:
    """Whether a line of the record wrote a file and changed no design, which a replay passes over (item E21): a
    command of class external that was done and changed nothing (Save, Save As, Export DXF and SVG), or a save made
    outside ``execute`` (``Session.save``'s line)."""
    if "journal" in line or line.get("ok") is False or not _changed_nothing(line.get("changed")):
        return False
    if line.get("untyped"):
        return line.get("label") == SAVE
    command = line.get("command")
    return isinstance(command, str) and registry.has_command(command) and registry.command(command).permission == "external"


def _deletes_a_copy(line: dict[str, Any]) -> bool:
    """A line that deleted a recovery copy and changed no design, which a replay passes over (item E13)."""
    return "journal" not in line and line.get("ok") is not False and line.get("command") == RECOVERY_DELETE and _changed_nothing(line.get("changed"))


def _judge(session: Any, mark: Mark | None) -> str:
    if mark is None or not isinstance(session, Session):
        return "no session"
    lines = session.journal.lines()
    steps = lines  # the test began another design: that design's whole record, its header first
    recovered = False
    if session.journal.design == mark.design:
        steps = [line for line in lines if "journal" not in line and line.get("seq", 0) > mark.seq]
    else:
        start = mark.starts.get(session.journal.design)
        if start is not None and start.how in ("open", "import"):
            # Open's own line, the design's first: the replay starts from the design it opened
            steps = [line for line in steps if not (line.get("seq") == 1 and line.get("command") == OPEN)]
        elif start is not None and start.how == "given":
            recovered = any(line.get("seq") == 1 and line.get("command") == RECOVER for line in steps)
            steps = [line for line in steps if not (line.get("seq") == 1 and line.get("command") == RECOVER)]
    written = [line for line in steps if _writes_a_file(line, session.registry)]
    steps = [line for line in steps if not any(line is wrote for wrote in written) and not _deletes_a_copy(line)]
    why = journal_module.why_not(steps, session.registry)
    if why == "file":  # the command, in the run's report: the group's reason does not name it
        mark.detail = next(
            (
                f"its record runs {part['command']} (class {session.registry.command(part['command']).permission}), which a replay does not run"
                for line in steps
                if "journal" not in line and line.get("ok") is not False
                for part in (line, *line.get("steps", []))
                if part.get("command") not in (None, journal_module.UNDO, journal_module.REDO)
                and session.registry.has_command(part["command"])
                and session.registry.command(part["command"]).permission != "edit"
            ),
            "",
        )
    if why:
        return why
    replica = _replica(session, mark, lines)
    if replica is None:
        return "start"
    replica.dirty = replica.dirty or recovered
    try:
        journal_module.replay(replica, steps)
    except journal_module.JournalError as exc:
        raise ParityError(f"The test's record of commands could not be replayed with no window: {exc}") from exc
    cleared, files = bool(getattr(session, "parity_mark_cleared", False)), bool(written)
    window, headless = strip(api.state_dump(session), cleared, files), strip(api.state_dump(replica), cleared, files)
    if getattr(getattr(getattr(session, "active_sketch", None), "report", None), "counted", False):
        # Count Freedoms (item E14) is a read: it changes no design and writes no line in the record of commands
        # (``Journal.begin_command``), so a replay never counts. What a count changes is the person's view of the open
        # sketch, its freedoms and the colours: left out of both (Mr. Hamilton's row 2 of session PP38), the rest held
        window, headless = uncounted(window), uncounted(headless)
    if window != headless:
        places = api.state_diff(headless, window)
        raise ParityError(
            "The test's record of commands, replayed with no window, does not give the state the window gave. "
            f"Only the window has: {places['added'] or 'nothing'}; only the replay has: {places['removed'] or 'nothing'}; they differ at: {places['changed'] or 'nothing'}. "
            "Either a step changed the design with no line in the record, or a command does one thing from the window and another from execute."
        )
    # the designs themselves, as a save holds them: every feature's values, each sketch's geometry, the id counters
    saved_window = json.loads(json.dumps(session.document.serialize(), sort_keys=True))
    saved_replay = json.loads(json.dumps(replica.document.serialize(), sort_keys=True))
    if saved_window != saved_replay:
        places = api.state_diff(saved_replay, saved_window)
        raise ParityError(
            "The test's record of commands, replayed with no window, does not give the design the window gave: the two differ as a save holds them. "
            f"Only the window has: {places['added'] or 'nothing'}; only the replay has: {places['removed'] or 'nothing'}; they differ at: {places['changed'] or 'nothing'}. "
            "Either a step changed the design with no line in the record, or a command does one thing from the window and another from execute."
        )
    return "compared"


def summary() -> str:
    """The run's line, and its findings written to ``test-output/replay_parity.json``; with
    ``JJCAD_REPLAY_PARITY=update`` the compared tests are added to the list."""
    reasons: dict[str, int] = {}
    for why in not_compared.values():
        reasons[why] = reasons.get(why, 0) + 1
    try:
        REPORT.parent.mkdir(exist_ok=True)
        groups = {why: {"count": reasons.get(why, 0), "at most": most, "reason": words} for why, (most, words) in sorted(GROUPS.items())}
        report = {"compared": sorted(compared), "not_compared": dict(sorted(not_compared.items())), "details": dict(sorted(details.items())), "groups": groups}
        REPORT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    except OSError:
        pass
    added = 0
    if os.environ.get("JJCAD_REPLAY_PARITY") == "update":
        before = listed()
        after = before | set(compared)
        added = len(after) - len(before)
        head = [line for line in LIST.read_text(encoding="utf-8").splitlines() if line.startswith("#")] if LIST.exists() else []
        LIST.write_text("\n".join([*head, *sorted(after)]) + "\n", encoding="utf-8", newline="\n")
    parts = ", ".join(f"{count} {why}" for why, count in sorted(reasons.items()))
    return (
        f"replay parity: {len(compared)} UI test(s) compared with a replay of their record of commands, {len(not_compared)} not compared"
        + (f" ({parts})" if parts else "")
        + (f"; {added} added to tests/ui/replay_parity.txt" if added else "")
    )
