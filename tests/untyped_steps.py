"""Edits made outside a command's ``execute`` fail the UI tests (Phase 2.5 item E5f; the SPEC: "From here an edit
outside ``execute`` raises in the tests").

While a UI test runs (its fixtures, its body and its teardown), ``Session.push`` and ``Session.mark_dirty`` are watched:
a step pushed, or the design marked changed, when the record of commands says no operation is running
(``Journal.within_operation``: inside a command's ``execute``, a preview, or a held command's kept-back lines) is an
edit made outside ``execute``, and raises ``UntypedStep`` naming it. The app itself makes none (the counted list of
``tests/unit/test_one_way_through.py`` is empty); what is left is the tests' own setups that build geometry on the
sketch editor or push a step by hand. Those tests are listed in ``tests/ui/untyped_steps.txt``: there the edit is
counted, not raised, and the list may only shrink: a listed test that makes no such edit any more fails, so it is taken
off. Each listed test carries its reason in one line beside its name (decision 346: its setup cannot go through typed
commands without changing what the test checks, or it tests the untyped path itself), as ``<test id>  # <reason>``.
``JJCAD_UNTYPED_STEPS=update`` writes the list from a run instead (only ever removing, the reasons kept, unless a run is
meant to start it: ``=start``). Every run writes what each test made outside ``execute`` to
``test-output/untyped_steps.json``. No Qt here."""

from __future__ import annotations

import contextlib
import json
import os
import traceback
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from jjcad.core.session import Session

LIST = Path(__file__).resolve().parent / "ui" / "untyped_steps.txt"
REPORT = Path(__file__).resolve().parents[1] / "test-output" / "untyped_steps.json"
REASON = "  # "  # between a listed test's id and its reason
seen: dict[str, list[str]] = {}  # this run's: test -> the edits it made outside execute
ran: set[str] = set()  # this run's tests, so a part of the suite takes off the list only what it ran
places: dict[str, list[str]] = {}  # this run's: test -> the test's own line that made each edit (the report's)


def _test_line() -> str:
    """The innermost line of a test file (or a test's conftest) in the stack: where the test made the edit."""
    for frame in reversed(traceback.extract_stack()[:-3]):
        path = frame.filename.replace("\\", "/")
        if "/tests/" in path and not path.endswith("/tests/untyped_steps.py"):
            return f"{path.split('/tests/', 1)[1]}:{frame.lineno}"
    return "?"


class UntypedStep(AssertionError):
    """A UI test made an edit of a design outside a command's ``execute`` and is not on the list."""


def entries() -> dict[str, str]:
    """The listed tests, each with its reason ("" where the line has none)."""
    if not LIST.exists():
        return {}
    out: dict[str, str] = {}
    for line in LIST.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        test, _, reason = line.partition(REASON)
        out[test.strip()] = reason.strip()
    return out


def listed() -> set[str]:
    return set(entries())


def working_copy_edited(session: Session) -> str:
    """What the open sketch's working copy holds that its feature's saved form does not, when no tool or drag is
    running (E5f's review, major 3): geometry added on the editor and not committed is taken into the next typed
    command's commit as its own, a step the record names for one thing while it makes more. "" when they agree."""
    editor = session.active_sketch if session.mode == "sketch" else None
    if editor is None or getattr(editor, "tool", None) is not None or getattr(editor, "drag", None) is not None:
        return ""
    # which entities, constraints and dimensions there are, by id: their values may lag or run ahead with no edit (a
    # dimension's text being dragged, a solve the parameters table started, the id counters an undo leaves), the ids not
    saved, working = editor.feature.params, editor.sketch.to_params()
    differ = []
    for kind in ("entities", "constraints", "dimensions"):
        ids = [{str(item.get("id")) for item in (params.get(kind) or []) if isinstance(item, dict)} for params in (saved, working)]
        added, removed = sorted(ids[1] - ids[0]), sorted(ids[0] - ids[1])
        if added or removed:
            differ.append(f"{kind}: {', '.join(added) or 'none'} added, {', '.join(removed) or 'none'} removed")
    return "; ".join(differ)


def _mode() -> str:
    return os.environ.get("JJCAD_UNTYPED_STEPS", "")


@contextlib.contextmanager
def watching(test: str, monkeypatch: Any, allowed: set[str] | None = None) -> Iterator[list[str]]:
    """Watch ``Session.push`` and ``Session.mark_dirty`` while ``test`` runs; raise for an edit outside ``execute``
    unless ``test`` is listed (``allowed``: the list, read from the file when None)."""
    allowed = listed() if allowed is None else allowed
    on_list, recording = test in allowed, _mode() in ("update", "start")
    made: list[str] = []
    push, mark_dirty, execute = Session.push, Session.mark_dirty, Session.execute

    def outside(session: Session, what: str) -> None:
        if session.journal.within_operation():
            return
        made.append(what)
        places.setdefault(test, []).append(_test_line())
        if not on_list and not recording:
            raise UntypedStep(
                f"{test} made an edit outside a command's execute ({what}): run it through Session.execute (the tests' typed "
                "helpers, tests/ui/sketch/conftest.py typed) so the record of commands holds it; item E5f"
            )

    def watched_execute(self: Session, command_id: Any, *args: Any, **kwargs: Any) -> Any:
        edited = "" if self.journal.within_operation() else working_copy_edited(self)
        if edited:  # the open sketch changed on the editor and not committed: the command would commit it as its own
            outside(self, f"the open sketch edited outside a command before {command_id} ({edited})")
        return execute(self, command_id, *args, **kwargs)

    def watched_push(self: Session, command: Any) -> None:
        outside(self, f"a step pushed: {getattr(command, 'label', '') or type(command).__name__}")
        return push(self, command)

    def watched_mark_dirty(self: Session) -> None:
        outside(self, "the design marked changed with no step")
        return mark_dirty(self)

    monkeypatch.setattr(Session, "execute", watched_execute)
    monkeypatch.setattr(Session, "push", watched_push)
    monkeypatch.setattr(Session, "mark_dirty", watched_mark_dirty)
    yield made
    ran.add(test)
    if made:
        seen[test] = made
    elif on_list and not recording:
        raise UntypedStep(f"{test} is on tests/ui/untyped_steps.txt and made no edit outside execute: take it off the list (it may only shrink)")


def summary() -> str:
    """The run's line, and what each test made outside ``execute`` written to ``test-output/untyped_steps.json``;
    with ``JJCAD_UNTYPED_STEPS=update`` the list loses the tests that made no such edit (the others keep their
    reasons), with ``=start`` it is written from this run alone."""
    try:
        REPORT.parent.mkdir(exist_ok=True)
        report = {test: {"edits": made, "lines": sorted(set(places.get(test, [])))} for test, made in sorted(seen.items())}
        REPORT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    except OSError:
        pass
    mode, reasons = _mode(), entries()
    before = set(reasons)
    if mode == "start":
        after = set(seen)
    elif mode == "update":
        after = before - (ran - set(seen))  # a listed test that ran and made none goes; one not run stays
    elif seen:
        return f"untyped steps: {len(seen)} UI test(s) on tests/ui/untyped_steps.txt made an edit outside execute"
    else:
        return ""
    head = [line for line in LIST.read_text(encoding="utf-8").splitlines() if line.startswith("#")] if LIST.exists() else []
    rows = [test + (REASON + reasons[test] if reasons.get(test) else "") for test in sorted(after)]
    LIST.write_text("\n".join([*head, *rows]) + "\n", encoding="utf-8", newline="\n")
    return f"untyped steps: {len(after)} UI test(s) listed (was {len(before)}); {len(seen)} made an edit outside execute this run"
