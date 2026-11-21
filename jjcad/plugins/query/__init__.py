"""Built-in query plugin (Phase 2.5 items E7 and E3b): six commands of class ``read`` that answer with data and need
no window. A script, a test and the MCP add-on (item E8) run them through ``Session.execute``:

* ``query.summary``: the design in one small answer;
* ``query.measure``: volume, area, bounding box and centre of mass of bodies and faces;
* ``query.snapshot``: the state dump (``jjcad.state/1``), with the bodies' measures when asked;
* ``query.diff``: what changed between two snapshots;
* ``history.list``: the steps of the record of commands between two points (item E3b, ``jjcad.core.journal``);
* ``history.diff``: the ids changed between two points of it, net of what was added and then removed.

They are hidden from the command search: each answers with data, which the search box has no place to show.
"""

from __future__ import annotations

from typing import Any

from jjcad.api import STATE_SCHEMA, ExecuteContext, Plugin, PluginContext, Session, coded, net_changed, state_diff, state_dump
from jjcad.core import query
from jjcad.plugins.query.help import HELP
from jjcad.plugins.query.records import RECORDS


def summary(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    return query.summary(ctx.session)


def measure(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    return query.measure(ctx.document, params.get("handles"))


def snapshot(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    return state_dump(ctx.session, model=bool(params.get("model", False)))


def diff(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    for name in ("before", "after"):
        if params[name].get("schema") != STATE_SCHEMA:
            raise coded(
                ValueError(f"{name} is not a snapshot: its schema is {params[name].get('schema')!r}, not {STATE_SCHEMA}."),
                "command.params.invalid",
                params=(name,),
            )
    return state_diff(params["before"], params["after"])


def _points(ctx: ExecuteContext, params: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    """The record's lines and the two points asked for: steps above ``after`` up to ``upto`` (the last step when
    left out). A record that could not be written answers with its fault."""
    journal = ctx.session.journal
    if journal.fault:
        raise coded(OSError(journal.fault), "history.unavailable")
    after, upto = int(params.get("after", 0)), params.get("upto")
    # with no upto: the last step, or the point asked for when that is past it (no step is after it, and nothing is refused)
    upto = max(journal.seq, after) if upto is None else min(int(upto), journal.seq)
    if upto < after:
        raise coded(ValueError(f"upto ({upto}) is before after ({after}): the steps between two points run forward."), "command.params.invalid", params=("after", "upto"))
    return journal.lines(), after, upto


def history_list(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    lines, after, upto = _points(ctx, params)
    steps = [line for line in lines if "journal" not in line and after < line.get("seq", 0) <= upto]
    return {"steps": steps, "after": after, "upto": upto, "last": ctx.session.journal.seq, "file": str(ctx.session.journal.path or "")}


def history_diff(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    lines, after, upto = _points(ctx, params)
    return {**net_changed(lines, after, upto), "after": after, "upto": upto}


EXECUTES = {
    "query.summary": summary,
    "query.measure": measure,
    "query.snapshot": snapshot,
    "query.diff": diff,
    "history.list": history_list,
    "history.diff": history_diff,
}
LABELS = {
    "query.summary": "Design Summary",
    "query.measure": "Measure",
    "query.snapshot": "State Snapshot",
    "query.diff": "Compare Snapshots",
    "history.list": "Record of Commands",
    "history.diff": "Changes Between Steps",
}


def _typed(command_id: str):
    """A command's callback: the typed run with the values given by keyword, its value handed back; a refusal is
    raised as ``CommandRefused`` with the error."""

    def callback(session: Session, **params: Any) -> Any:
        return session.execute(command_id, params).unwrap()

    return callback


class QueryPlugin(Plugin):
    name = "query"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        for command_id, execute in EXECUTES.items():
            ctx.register_command(command_id, LABELS[command_id], _typed(command_id), category="Inspect", hidden=True, repeatable=False, execute=execute)
        ctx.describe_commands(RECORDS)  # every command's typed record (API 1.18)
        ctx.describe_commands(HELP)  # every command's help record (item E17, decision 238; API 1.33)
