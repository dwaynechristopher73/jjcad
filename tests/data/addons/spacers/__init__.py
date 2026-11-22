"""A test add-on (Phase 2.5 item E12): a third-party add-on as JJ CAD loads one, from a folder with its ``addon.json``.

It adds a feature type, ``Spacer`` (a block of a given size, at the origin), the command that adds one
(``spacers.add``, class edit) and a machine-class stub (``spacers.home_spindle``, typed as ``HOME``) that stands in
for a command that moves a machine: JJ CAD refuses it with ``permission.machine_refused`` on every way in. It imports
only ``jjcad.api``, as a third-party add-on must. The tests load it from this folder; ``make_addon_v11.py`` saved a
design holding a Spacer before schema 12; hands-on step 3 of ``tools/handson/p25c1.py`` copies the folder into the
run's own data folder and types its alias."""

from __future__ import annotations

from typing import Any

from jjcad.api import AddFeature, ExecuteContext, Feature, Plugin, PluginContext, RegenContext, command_record, linked_length, shapes


class SpacerFeature(Feature):
    """A block at the origin: ``length`` (X), ``width`` (Y), ``height`` (Z), each in mm or an expression."""

    type_name = "Spacer"

    def execute(self, ctx: RegenContext) -> None:
        sizes = [ctx.resolve(self.params[name]) for name in ("length", "width", "height")]
        ctx.new_body(self, shapes.make_box(*sizes))


def add_spacer(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    document = ctx.document
    sizes = {name: linked_length(document, params[name], name) for name in ("length", "width", "height")}
    feature = SpacerFeature(document.next_feature_name("Spacer"), sizes)
    ctx.session.push(AddFeature(document, feature))
    return {"feature": feature.name, "bodies": list(feature.body_ids)}


def home_spindle(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    return {"homed": True}  # never reached in JJ CAD: the machine class refuses it first


def start_spacer(session: Any) -> Any:
    """The command's callback (the API 1.0 call): the typed command on its defaults."""
    return session.execute("spacers.add", {})


def start_home(session: Any) -> Any:
    return session.execute("spacers.home_spindle", {})


def _length(what: str, default: float) -> dict[str, Any]:
    return {"type": "number", "format": "length", "default": default, "description": f"{what}, in mm or an expression; more than 0."}


SPACER_PARAMS = {
    "type": "object",
    "properties": {"length": _length("The size along X", 30.0), "width": _length("The size along Y", 30.0), "height": _length("The size along Z", 5.0)},
    "additionalProperties": False,
}
MADE = {
    "type": "object",
    "properties": {
        "feature": {"type": "string", "description": "The feature added."},
        "bodies": {"type": "array", "items": {"type": "string"}, "description": "Its body."},
    },
    "required": ["feature", "bodies"],
    "additionalProperties": False,
}
RECORDS = {
    "spacers.add": command_record("operation", "edit", "design", params=SPACER_PARAMS, result=MADE, example={"params": {}}),
    "spacers.home_spindle": command_record("operation", "machine", example={"params": {}}),
}


class SpacersAddon(Plugin):
    name = "spacers"
    version = "1.0.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_feature(SpacerFeature)
        ctx.register_command("spacers.add", "Spacer", start_spacer, category="Create", execute=add_spacer)
        ctx.register_command("spacers.home_spindle", "Home Spindle", start_home, category="Machine", execute=home_spindle)
        ctx.register_command_alias("HOME", "spacers.home_spindle")
        ctx.describe_commands(RECORDS)
