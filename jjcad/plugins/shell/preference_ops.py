"""JJ CAD's preferences as a typed operation (Phase 2.5 item E5e; API 1.30).

``app.preferences.set`` takes one or more of the preferences by name (``jjcad.core.preferences.DEFAULTS``; its schema
is ``records.PREFERENCES_PARAMS``) and sets them together, each written to ``preferences.json`` as before. A preference
is JJ CAD's own, not the design's: Undo never sees it and the design is not marked changed, and a transaction taken
back puts each one back (``Session.outside_undo``). Its collectors are the Sketch Palette's two preferences, the View
menu's Command line, Grid Settings' OK and the Preferences dialog's Apply. A value of the wrong kind or out of range is
refused with ``command.params.invalid``; a file that was not written is no refusal (the value holds for this run,
as before) and is said in ``problem``: one the disk refused, or the person's own on the MCP server's run, which never
writes it (item E8d)."""

from __future__ import annotations

from typing import Any

from jjcad.api import ExecuteContext, coded
from jjcad.core.preferences import DEFAULTS

COMMAND = "app.preferences.set"


def execute_set(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """Set each preference given, together; each put back if the transaction it was set in is taken back."""
    session = ctx.session
    preferences = session.preferences
    if not params:
        raise coded(ValueError("Name at least one preference to set"), "command.params.invalid")
    for key, given in params.items():
        value = float(given) if isinstance(DEFAULTS.get(key), float) and not isinstance(given, bool) else given  # a whole number for a length or a delay
        held = preferences.get(key)
        preferences.set(key, value)  # written each time, an equal value too: a write that failed before is tried again
        if held != value:
            session.outside_undo(lambda key=key, held=held: preferences.set(key, held), design=False)
    return {"values": {key: preferences.get(key) for key in params}, "problem": preferences.save_error}


__all__ = ["COMMAND", "execute_set"]
