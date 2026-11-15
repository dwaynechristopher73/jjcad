"""Built-in query plugin (Phase 2.5 item E7): four commands of class ``read`` that answer with data and need no
window. A script, a test and the MCP add-on (item E8) run them through ``Session.execute``:

* ``query.summary``: the design in one small answer;
* ``query.measure``: volume, area, bounding box and centre of mass of bodies and faces;
* ``query.snapshot``: the state dump (``jjcad.state/1``), with the bodies' measures when asked;
* ``query.diff``: what changed between two snapshots.

They are hidden from the command search: each answers with data, which the search box has no place to show.
"""

from __future__ import annotations

from typing import Any

from jjcad.api import STATE_SCHEMA, ExecuteContext, Plugin, PluginContext, Session, coded, state_diff, state_dump
from jjcad.core import query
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


EXECUTES = {"query.summary": summary, "query.measure": measure, "query.snapshot": snapshot, "query.diff": diff}
LABELS = {"query.summary": "Design Summary", "query.measure": "Measure", "query.snapshot": "State Snapshot", "query.diff": "Compare Snapshots"}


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
