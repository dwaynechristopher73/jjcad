"""The permission classes, enforced by who asks (Phase 2.5 item E4; decisions 198 and 307).

A command's class is fixed in its record (``jjcad.core.registry.PERMISSIONS``); what the class asks for is judged
each time the command runs, by ``check``, on every way in: ``Session.execute`` (the typed way), ``Session.invoke``
(a button, a key, a menu, the marking menu, the search, an alias) and ``Session.run`` (the old name). A command that
starts another (Repeat Last, the search, an alias) starts it through one of those, so the started command is judged
by its own class at the moment it starts (decision 307 (a)).

* ``read`` and ``edit`` run: Undo brings back whatever an edit did.
* A record with no class, or with one that is not a class, runs on no way in (``command.record.invalid``).
* ``machine`` moves a machine. It runs only when the person at the window of a program that moves machines starts
  it (``session.ui.moves_machines``; JJ Control's window, never JJ CAD's, which moves none): refused with
  ``permission.machine_refused`` from a script, the MCP server or the assistant, with no window, and in JJ CAD's own
  window. Nothing allows it, and it is judged before every other check (``machine``), so its refusal is never
  hidden behind another's.
* ``destructive`` does what Undo cannot bring back. What it would destroy this time is its ``at_risk(session,
  params)``: a few words, or nothing when this run destroys nothing (New on a design with no unsaved changes); a
  command with no ``at_risk`` is always taken to destroy. With something at risk, the person at the window is asked
  first: by the command's own question when it has one and the person asks (``confirm(session)``: the
  unsaved-changes box of New and Open), otherwise by the window's box, which names who asks
  (``session.ui.confirm_command(spec, risk, who)``). A no is ``permission.declined``. With no window it is refused
  with ``permission.needs_person``, unless the person who started that path allowed destructive commands
  (``Session(allow_destructive=True)``; item E8's start option). A collector that hands its values to ``invoke`` with
  ``asked`` (the person was asked already: at the ``invoke`` that started it, or by a file dialog's own "replace
  it?") is not asked again (item E5a, S54).
* ``external`` writes outside the design and runs, except that a write over a file that is already there, and is not
  the open design's own, is handled as destructive (decision 307 (b)): the command says so through ``at_risk``
  (``overwrites("path")``).

This module imports nothing of Qt: the window is reached through the session.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jjcad.core.errors import CommandError, error_of

log = logging.getLogger(__name__)

NEEDS_PERSON = "permission.needs_person"
MACHINE_REFUSED = "permission.machine_refused"
DECLINED = "permission.declined"
ALWAYS = "Undo cannot bring back what it does"  # what a destructive command with no ``at_risk`` of its own destroys
UNKNOWN = "what it would destroy could not be worked out"  # an ``at_risk`` that failed: taken to be at risk


def who_asks(source: str) -> str:
    """Who asks, as a question's first words; empty for the person at the window."""
    if source == "user":
        return ""
    if source == "script":
        return "A script"
    if source == "assistant":
        return "The assistant"
    return f"The MCP client {source[4:]}" if source.startswith("mcp:") else str(source)


def overwrites(name: str = "path") -> Callable[[Any, dict[str, Any]], str]:
    """An ``at_risk`` for a command that writes the file its parameter ``name`` names: the words when that file is
    already there and is not the open design's own file, else nothing (decision 307 (b))."""

    def at_risk(session: Any, params: dict[str, Any]) -> str:
        path = params.get(name) if isinstance(params, dict) else None
        if not isinstance(path, (str, os.PathLike)) or not str(path):
            return ""
        target = Path(path)
        try:
            target.stat()
        except FileNotFoundError:
            return ""
        except (OSError, ValueError):  # a folder that may not be read, a name Windows cannot take: not known to be free
            return f"the file {target.name} could not be looked at and may be there to be written over"
        own = getattr(session.document, "path", None)
        if own:
            try:
                if os.path.samefile(own, target):
                    return ""
            except OSError:  # the design's own file is gone: the target is another file
                pass
        return f"the file {target.name} is already there and would be written over"

    at_risk.param = name  # type: ignore[attr-defined]  # the parameter at fault, named in the refusal
    return at_risk


def risk_of(spec: Any, session: Any, params: dict[str, Any]) -> str:
    """What running ``spec`` with ``params`` would destroy, in a few words; empty when nothing. An ``at_risk`` that
    fails is written to the log and taken to be at risk: the command never runs unasked on the strength of a fault."""
    if spec.at_risk is not None:
        try:
            return str(spec.at_risk(session, params) or "")
        except Exception:  # noqa: BLE001 - whatever an add-on's function raises
            log.exception("The at_risk of %s failed; the command is taken to destroy", spec.id)
            return UNKNOWN
    return ALWAYS if spec.permission == "destructive" else ""


def machine(session: Any, spec: Any, source: str) -> CommandError | None:
    """A machine command's own answer: None for the person at the window of a program that moves machines, else its
    refusal. ``Session.execute`` and ``invoke`` ask this before any other check, so that a machine command is always
    told this reason and never one that reads as something to mend (what it needs, its values, a preview)."""
    window = session.ui
    if window is not None and not getattr(window, "moves_machines", False):
        return CommandError(MACHINE_REFUSED, f"{spec.label} moves a machine, and JJ CAD moves none: it runs from JJ Control's own window.")
    if window is None or source != "user":
        return CommandError(
            MACHINE_REFUSED,
            f"{spec.label} moves a machine, so it runs only when the person at the machine's own window starts it; nothing here may start it.",
        )
    return None


def check(session: Any, spec: Any, params: dict[str, Any] | None, source: str) -> CommandError | None:
    """Whether ``spec`` may run now for ``source`` (the module's rules): None when it may, else the refusal. A
    question to the person at the window is asked here, before anything of the command runs. Nothing is raised: a
    question that fails is a fault in the log and its error object, and the command does not run."""
    permission = spec.permission
    if permission == "machine":
        return machine(session, spec, source)
    if permission in ("read", "edit"):
        return None
    if permission not in ("destructive", "external"):  # no class, or one that is not a class: nothing runs it
        return CommandError("command.record.invalid", f"{spec.label} cannot be run: its record is not whole ({spec.class_problem()}).")
    if source == "user" and getattr(session, "_asked_for", None) == spec.id:
        return None  # the collector that hands in these values says the person was asked already (``Session.invoke``'s ``asked``, item E5a)
    window = session.ui
    risk = risk_of(spec, session, {} if params is None else params)
    if not risk:
        return None
    named = getattr(spec.at_risk, "param", None)
    at_fault = (named,) if isinstance(named, str) else ()
    ask = getattr(window, "confirm_command", None)
    if callable(ask):
        try:
            if source == "user" and spec.confirm is not None:
                agreed = spec.confirm(session)
            else:
                agreed = ask(spec, risk, who_asks(source))
        except Exception as exc:  # noqa: BLE001 - a question that could not be asked was not answered yes
            log.exception("The question before %s failed; the command was not run", spec.id)
            return error_of(exc)
        return None if agreed else CommandError(DECLINED, f"{spec.label} was not run: the person at JJ CAD's window said no.", params=at_fault)
    if session.allow_destructive:
        return None
    return CommandError(
        NEEDS_PERSON,
        f"{spec.label} was not run: {risk}, and nobody is at JJ CAD's window to ask. It runs when the person who starts this path allows destructive commands.",
        params=at_fault,
    )
