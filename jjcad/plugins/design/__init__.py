"""Built-in design plugin (Phase 2.5): the operations on a design itself that need no window. Item E3a registers
the first, ``parameters.set``; item E5a adds the design's, the file's and the parameters' other operations.

``parameters.set`` sets, or creates, a user parameter from text: a value, a unit, an expression over other
parameters and dimensions. It is what a row of Change Parameters does (``SetParameterExpression``), as one undo step.
It is hidden from the command search: Change Parameters is its window, and it takes values the search cannot give.
"""

from __future__ import annotations

from typing import Any

from jjcad.api import ExecuteContext, Plugin, PluginContext, Session, SetParameterExpression
from jjcad.plugins.design.records import RECORDS


def set_parameter(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    document = ctx.document
    name = params["name"]
    ctx.session.push(SetParameterExpression(document, name, str(params["expression"]), params.get("unit"), params.get("comment")))
    record = document.parameters[name]
    value = record["value"]
    answer = {"name": name, "expression": str(record["expr"]), "unit": str(record["unit"])}
    answer["text" if isinstance(value, str) else "value"] = value  # a Text parameter's value is its text
    return answer


def _typed(command_id: str):
    """A command's callback: the typed run with the values given by keyword, its value handed back; a refusal is
    raised as ``CommandRefused`` with the error."""

    def callback(session: Session, **params: Any) -> Any:
        return session.execute(command_id, params).unwrap()

    return callback


class DesignPlugin(Plugin):
    name = "design"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_command("parameters.set", "Set Parameter", _typed("parameters.set"), category="Modify", hidden=True, execute=set_parameter)
        ctx.describe_commands(RECORDS)  # every command's typed record (API 1.18)
