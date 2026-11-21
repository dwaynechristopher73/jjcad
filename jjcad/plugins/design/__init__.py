"""Built-in design plugin (Phase 2.5): the operations on a design itself that need no window. Item E3a registered the
first, ``parameters.set``; item E5a adds the parameters' other operations and a feature's removal and suppression.

``parameters.set`` sets, or creates, a user parameter, or sets a dimension's expression (a model parameter): from
text, a value, a unit, an expression over other parameters and dimensions; or from a number in database units, which
leaves the equivalent expression in the row's own unit (P66, decision 274). It is what a row of Change Parameters does
(``SetParameterExpression``, ``SetModelParameterExpression``), as one undo step. ``parameters.rename`` and
``parameters.delete`` are the table's Name cell and its Delete. ``feature.delete`` and ``feature.suppress`` remove a
feature from the history or leave it out of the build (``RemoveFeature``, ``SetSuppressed``); the window has no
control for them before Phase 4's timeline (S57). Each is hidden from the command search: its window is a dialog or
none, and it takes values the search cannot give.
"""

from __future__ import annotations

from typing import Any

from jjcad.api import (
    DeleteParameter,
    ExecuteContext,
    Plugin,
    PluginContext,
    RemoveFeature,
    RenameParameter,
    Session,
    SetModelParameterExpression,
    SetParameterExpression,
    SetSuppressed,
    coded,
)
from jjcad.core.parameters import number_expression
from jjcad.plugins.design.help import HELP
from jjcad.plugins.design.records import RECORDS


def _answer(document: Any, name: str) -> dict[str, Any]:
    """What a parameter holds now, user or model, as the commands answer it."""
    record = document.parameters.get(name)
    if record is not None:
        value = record["value"]
        answer = {"name": name, "expression": str(record["expr"]), "unit": str(record["unit"])}
        answer["text" if isinstance(value, str) else "value"] = value  # a Text parameter's value is its text
        return answer
    model = next(m for m in document.model_parameters() if m.name == name)
    return {"name": name, "expression": str(model.expr), "unit": str(model.unit), "value": float(model.value)}


def set_parameter(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """One row of Change Parameters set: an expression or a value, at most one of the two; with neither, only the
    comment (a driven dimension's comment is set so)."""
    document = ctx.document
    name, comment = params["name"], params.get("comment")
    if "expression" in params and "value" in params:
        raise coded(ValueError(f"Set Parameter takes an expression or a value for {name}, not both."), "command.params.invalid", params=("expression", "value"))
    model = next((m for m in document.model_parameters() if m.name == name), None)
    record = document.parameters.get(name)
    if "expression" not in params and "value" not in params and (comment is None or (model is None and record is None)):
        what = "a new parameter needs an expression or a value" if comment is not None else "give an expression, a value or a comment"
        raise coded(ValueError(f"Set Parameter has nothing to set for {name}: {what}."), "command.params.invalid", params=("expression", "value"))
    if model is not None:  # a dimension: its unit comes from the sketch, a length's written in the design's unit
        if params.get("unit") is not None:
            raise coded(ValueError(f"{name} is a dimension: its unit comes from the sketch"), "command.params.invalid", params=("unit",))
        own = document.display_unit.value if model.unit == "mm" else model.unit
        expr = params.get("expression") if "value" not in params else number_expression(params["value"], own)
        ctx.session.push(SetModelParameterExpression(document, name, expr=None if expr is None else str(expr), comment=comment))
        return _answer(document, name)
    unit = params.get("unit")
    if "value" in params:  # the number in the row's own unit (P66): the unit given, else the row's, else the design's
        own = unit if unit is not None else (record["unit"] if record is not None else document.display_unit.value)
        expr = number_expression(params["value"], own)
    else:
        expr = str(params["expression"]) if "expression" in params else str(record["expr"])
    ctx.session.push(SetParameterExpression(document, name, expr, unit, comment))
    return _answer(document, name)


def rename_parameter(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """A user parameter or a dimension given a new name; every expression that reads it follows."""
    document, new_name = ctx.document, params["new_name"]
    ctx.session.push(RenameParameter(document, params["name"], new_name))
    return _answer(document, new_name)


def delete_parameter(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """A user parameter deleted; refused while an expression or a feature reads it."""
    ctx.session.push(DeleteParameter(ctx.document, params["name"]))
    return {"name": params["name"]}


def _feature(session: Session, name: str, what: str) -> Any:
    feature = next((f for f in session.document.features if f.name == name), None)
    if feature is None:
        raise coded(KeyError(f"There is no feature called {name}"), "handle.gone", params=("name",))
    editor = session.active_sketch if session.mode == "sketch" else None
    if editor is not None and getattr(editor, "feature", None) is feature:
        raise coded(ValueError(f"{name} is the sketch being edited: finish it before it is {what}"), "command.unavailable", params=("name",))
    return feature


def delete_feature(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """A feature taken out of the history; the rest rebuilt without it, or nothing changed when one cannot be."""
    session = ctx.session
    session.push(RemoveFeature(session.document, _feature(session, params["name"], "deleted")))
    return {"name": params["name"]}


def suppress_feature(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    """A feature left out of the build (``suppressed``), or put back in; nothing done when it is so already."""
    session, suppressed = ctx.session, bool(params["suppressed"])
    feature = _feature(session, params["name"], "suppressed")
    if bool(feature.suppressed) != suppressed:
        session.push(SetSuppressed(session.document, feature, suppressed))
    return {"name": params["name"], "suppressed": suppressed}


def _typed(command_id: str):
    """A command's callback: the typed run with the values given by keyword, its value handed back; a refusal is
    raised as ``CommandRefused`` with the error."""

    def callback(session: Session, **params: Any) -> Any:
        return session.execute(command_id, params).unwrap()

    return callback


OPERATIONS = (
    ("parameters.set", "Set Parameter", "Modify", set_parameter),
    ("parameters.rename", "Rename Parameter", "Modify", rename_parameter),
    ("parameters.delete", "Delete Parameter", "Modify", delete_parameter),
    ("feature.delete", "Delete Feature", "Modify", delete_feature),
    ("feature.suppress", "Suppress Feature", "Modify", suppress_feature),
)


class DesignPlugin(Plugin):
    name = "design"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        for command_id, label, category, execute in OPERATIONS:
            ctx.register_command(command_id, label, _typed(command_id), category=category, hidden=True, execute=execute)
        ctx.describe_commands(RECORDS)  # every command's typed record (API 1.18)
        ctx.describe_commands(HELP)  # every command's help record (item E17, decision 238; API 1.33)
