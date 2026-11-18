"""Edits made outside a command's ``execute`` fail the UI tests (Phase 2.5 item E5f; the SPEC: "From here an edit
outside ``execute`` raises in the tests").

While a UI test runs (its fixtures, its body and its teardown), ``Session.push`` and ``Session.mark_dirty`` are watched:
a step pushed, or the design marked changed, when the record of commands says no operation is running
(``Journal.within_operation``: inside a command's ``execute``, a preview, or a held command's kept-back lines) is an
edit made outside ``execute``, and raises ``UntypedStep`` naming it. The app itself makes none (the counted list of
``tests/unit/test_one_way_through.py`` is empty); what is left is the tests' own setups that build geometry on the
sketch editor or push a step by hand. Those tests are listed in ``tests/ui/untyped_steps.txt``: there the edit is
counted, not raised, and the list may only shrink: a listed test that makes no such edit any more fails, so it is taken
off. ``JJCAD_UNTYPED_STEPS=update`` writes the list from a run instead (only ever removing, unless a run is meant to
start it: ``=start``). No Qt here."""

from __future__ import annotations

import contextlib
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from jjcad.core.session import Session

LIST = Path(__file__).resolve().parent / "ui" / "untyped_steps.txt"
seen: dict[str, list[str]] = {}  # this run's: test -> the edits it made outside execute
ran: set[str] = set()  # this run's tests, so a part of the suite takes off the list only what it ran


class UntypedStep(AssertionError):
    """A UI test made an edit of a design outside a command's ``execute`` and is not on the list."""


def listed() -> set[str]:
    if not LIST.exists():
        return set()
    return {line.strip() for line in LIST.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")}


def _mode() -> str:
    return os.environ.get("JJCAD_UNTYPED_STEPS", "")


@contextlib.contextmanager
def watching(test: str, monkeypatch: Any, allowed: set[str] | None = None) -> Iterator[list[str]]:
    """Watch ``Session.push`` and ``Session.mark_dirty`` while ``test`` runs; raise for an edit outside ``execute``
    unless ``test`` is listed (``allowed``: the list, read from the file when None)."""
    allowed = listed() if allowed is None else allowed
    on_list, recording = test in allowed, _mode() in ("update", "start")
    made: list[str] = []
    push, mark_dirty = Session.push, Session.mark_dirty

    def outside(session: Session, what: str) -> None:
        if session.journal.within_operation():
            return
        made.append(what)
        if not on_list and not recording:
            raise UntypedStep(
                f"{test} made an edit outside a command's execute ({what}): run it through Session.execute (the tests' typed "
                "helpers, tests/ui/sketch/conftest.py typed) so the record of commands holds it; item E5f"
            )

    def watched_push(self: Session, command: Any) -> None:
        outside(self, f"a step pushed: {getattr(command, 'label', '') or type(command).__name__}")
        return push(self, command)

    def watched_mark_dirty(self: Session) -> None:
        outside(self, "the design marked changed with no step")
        return mark_dirty(self)

    monkeypatch.setattr(Session, "push", watched_push)
    monkeypatch.setattr(Session, "mark_dirty", watched_mark_dirty)
    yield made
    ran.add(test)
    if made:
        seen[test] = made
    elif on_list and not recording:
        raise UntypedStep(f"{test} is on tests/ui/untyped_steps.txt and made no edit outside execute: take it off the list (it may only shrink)")


def summary() -> str:
    """The run's line; with ``JJCAD_UNTYPED_STEPS=update`` the list loses the tests that made no such edit, with
    ``=start`` it is written from this run alone."""
    mode, before = _mode(), listed()
    if mode == "start":
        after = set(seen)
    elif mode == "update":
        after = before - (ran - set(seen))  # a listed test that ran and made none goes; one not run stays
    elif seen:
        return f"untyped steps: {len(seen)} UI test(s) on tests/ui/untyped_steps.txt made an edit outside execute"
    else:
        return ""
    head = [line for line in LIST.read_text(encoding="utf-8").splitlines() if line.startswith("#")] if LIST.exists() else []
    LIST.write_text("\n".join([*head, *sorted(after)]) + "\n", encoding="utf-8", newline="\n")
    return f"untyped steps: {len(after)} UI test(s) listed (was {len(before)}); {len(seen)} made an edit outside execute this run"
