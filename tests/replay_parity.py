"""Replay parity over the UI suite (Phase 2.5 item E3b; the SPEC's guard 2 of "every edit goes through execute").

At the end of every UI test that uses the ``session`` fixture, the steps its record of commands holds since the test
began (``jjcad.core.journal``) are replayed on the same starting design with no window, and the two state dumps are
compared, the keys that are the window's left out (the selections, the sketch's message and its running tool), and
then the two designs as a save holds them (the state dump names a feature and not its values). A test
whose record holds a step made outside ``execute`` (``untyped``), a command a replay leaves out (``file``), or whose
start cannot be set up again (``start``: a design with a file, an open sketch, undo steps or changes from before the
test) is counted, not compared; but a design made new in this session whose whole record is typed is replayed from its
start, the steps of the test's fixtures with it (item E5f). The count of compared tests is printed every run and may only rise:
``tests/ui/replay_parity.txt`` lists the tests compared so far, and a listed test that can no longer be compared
fails. Each E5 item moved a family of tools onto ``execute`` and added its tests to the list. The tests a replay cannot
compare are counted by group, each group with its reason (``GROUPS``), and a group's count may only fall (decision 347):
the test that takes a group past its recorded count fails. A test that calls ``Session.save`` directly is its own group
(``save``), apart from the tests on ``tests/ui/untyped_steps.txt`` (``untyped``); item E21 compares past files.

``tests/ui/conftest.py`` calls ``begin`` before each test's body and ``end`` after it, while the window is still
open. ``JJCAD_REPLAY_PARITY=update`` adds a run's compared tests to the list (never removes one); every run writes
what it found to ``test-output/replay_parity.json``. No Qt here: ``tests/unit/test_replay_parity.py`` runs it bare.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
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


class ParityError(AssertionError):
    """A UI test's record of commands, replayed, did not give the state the window gave; or a test compared until
    now can no longer be."""


@dataclass
class Mark:
    """Where a test began: which design the record was on, its last step, and the design itself as a save holds it
    ("" where the start cannot be set up again, with why)."""

    design: int
    seq: int
    saved: str
    settings: dict[str, Any]
    why_not: str
    from_start: bool = False  # the design began new in this session: the replay runs its whole record (item E5f)


def listed() -> set[str]:
    """The tests compared so far (``tests/ui/replay_parity.txt``: one test id a line; ``#`` starts a comment)."""
    if not LIST.exists():
        return set()
    return {line.strip() for line in LIST.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")}


def strip(dump: dict[str, Any], mark_cleared: bool = False) -> dict[str, Any]:
    """A state dump without what is the window's: the selections, the sketch's message and its running tool. With
    ``mark_cleared``, the design's changed mark too: the test cleared the window's mark by hand to close its window
    without the unsaved-changes box (``discard_changes`` says so on the session), which no command does and a replay
    cannot follow (item E5a, its review's note 5: only for that test, so an operation that forgets to mark the design
    changed still fails the rest)."""
    out = {key: value for key, value in dump.items() if key != "selection"}
    if isinstance(out.get("sketch"), dict):
        out["sketch"] = {key: value for key, value in out["sketch"].items() if key not in ("selection", "message", "tool")}
    if mark_cleared and isinstance(out.get("document"), dict):
        out["document"] = {key: value for key, value in out["document"].items() if key != "modified"}
    return out


def begin(session: Any) -> Mark | None:
    """Before a test's body: where its session stands. None when the test has no session to compare."""
    if not isinstance(session, Session):
        return None
    document, why = session.document, ""
    if document.path or document.view_only:
        why = "start"  # a design with a file, or an imported model: not set up again from its saved form alone
    elif session.mode or session.undo.can_undo or session.undo.can_redo or session.dirty:
        why = "start"  # the replay starts with no sketch open, nothing to undo and nothing changed
        header = next((line for line in session.journal.lines() if "journal" in line), {})
        if (header.get("design") or {}).get("start") == "new":
            # made new here: its whole record, the fixtures' steps first, is replayed on a new design (item E5f)
            return Mark(session.journal.design, 0, "", document.settings(), "", from_start=True)
    saved = "" if why else json.dumps(document.serialize(), sort_keys=True)
    return Mark(session.journal.design, session.journal.seq, saved, document.settings(), why)


def _replica(session: Session, mark: Mark, lines: list[dict[str, Any]]) -> Session | None:
    """A session with no window whose design is where the test's record starts; None when that cannot be set up."""
    if session.journal.design != mark.design:  # the test opened another design: its record says how that one began
        header = lines[0] if lines and "journal" in lines[0] else {}
        return Session(session.registry) if (header.get("design") or {}).get("start") == "new" else None
    if mark.from_start:
        return Session(session.registry)
    if mark.why_not:
        return None
    document = Document.deserialize(json.loads(mark.saved), mark.settings)
    document.regenerate()
    return Session(session.registry, document)


def end(session: Any, mark: Mark | None, test: str, known: set[str] | None = None) -> str:
    """After a test's body: replay what its record holds since ``mark`` and compare. Returns ``compared`` or why it
    was not (``untyped``, ``save``, ``file``, ``start``, ``no session``: ``GROUPS``); raises ``ParityError`` with the
    places that differ, when ``test`` is in ``known`` (the list of tests compared so far) and can no longer be compared,
    or when it takes its group past the group's recorded count (decision 347)."""
    why = _judge(session, mark)
    if why == "compared":
        compared.append(test)
    else:
        not_compared[test] = why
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
# compared): 21, 26, 42, and 15 untyped, of which 6 call Session.save directly and 9 are tests/ui/untyped_steps.txt's.
GROUPS: dict[str, tuple[int, str]] = {
    "no session": (21, "it has no session."),
    "file": (26, "its record holds a command that writes a file, which a replay leaves out."),
    "start": (
        42,
        "the design it starts from cannot be set up again (a file, an imported model, an open sketch, undo steps or changes from before the test that are no new design's typed start).",
    ),
    "untyped": (9, "its record of commands holds a step made outside execute (a test on tests/ui/untyped_steps.txt, its reason beside its name)."),
    "save": (6, "it calls Session.save directly, a save outside execute, which a replay leaves out as it leaves file.save."),
}
SAVE = "Save"  # the label of the record's line for a save made outside execute (Session.save)


def _only_saves(lines: list[dict[str, Any]]) -> bool:
    """Whether every step of ``lines`` made outside ``execute`` is a save (``Session.save`` called directly)."""
    labels = [
        part.get("label")
        for line in lines
        if "journal" not in line and line.get("ok") is not False
        for part in (line, *line.get("steps", []))
        if part.get("untyped")
    ]
    return bool(labels) and all(label == SAVE for label in labels)


def _judge(session: Any, mark: Mark | None) -> str:
    if mark is None or not isinstance(session, Session):
        return "no session"
    lines = session.journal.lines()
    steps = lines  # the test opened another design: that design's whole record, its header first
    if session.journal.design == mark.design:
        steps = [line for line in lines if "journal" not in line and line.get("seq", 0) > mark.seq]
    why = journal_module.why_not(steps, session.registry)
    if why == "untyped" and _only_saves(steps):
        return "save"
    if why:
        return why
    replica = _replica(session, mark, lines)
    if replica is None:
        return "start"
    try:
        journal_module.replay(replica, steps)
    except journal_module.JournalError as exc:
        raise ParityError(f"The test's record of commands could not be replayed with no window: {exc}") from exc
    cleared = bool(getattr(session, "parity_mark_cleared", False))
    window, headless = strip(api.state_dump(session), cleared), strip(api.state_dump(replica), cleared)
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
        report = {"compared": sorted(compared), "not_compared": dict(sorted(not_compared.items())), "groups": groups}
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
