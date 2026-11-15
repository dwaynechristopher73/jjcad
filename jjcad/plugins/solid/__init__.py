"""Built-in solid-modelling plugin. Phase 0 provides Box and Fillet; Phase 4
adds the rest. Registered through the public API like any third-party add-on.

Since Phase 2.5 item E3a each command has an ``execute``: ``session.execute("solid.box", {"length": 40, "width": 20,
"height": 10})`` adds the feature as one undo step and answers with its name and its body. ``add_box`` and
``add_fillet`` stay as the commands' callbacks, the Phase 0 calls on a document and an undo stack
(``registry.run_command("solid.box", document, undo, 40, 20, 10)``, API 1.0); the window, which gives a command only the
session, reaches the ``execute`` through ``Session.invoke``.
"""

from __future__ import annotations

from typing import Any

from jjcad.api import AddFeature, Document, ExecuteContext, Plugin, PluginContext, UndoStack, coded, linked_length, resolve
from jjcad.plugins.solid.features import BoxFeature, FilletFeature
from jjcad.plugins.solid.records import RECORDS


def add_box(document: Document, undo: UndoStack, length: float, width: float, height: float) -> BoxFeature:
    feature = BoxFeature(document.next_feature_name("Box"), {"length": length, "width": width, "height": height})
    undo.push(AddFeature(document, feature))
    return feature


def add_fillet(document: Document, undo: UndoStack, body: str, edges: list[str], radius: float) -> FilletFeature:
    feature = FilletFeature(document.next_feature_name("Fillet"), {"body": body, "edges": list(edges), "radius": radius})
    undo.push(AddFeature(document, feature))
    return feature


def _outside_a_sketch(ctx: ExecuteContext, label: str) -> None:
    """Refuse a solid command while a sketch is being edited: it would add a feature in the middle of the edit
    (before item E3a the command search could not run Box or Fillet at all)."""
    if ctx.session.mode == "sketch":
        raise coded(ValueError(f"{label} is not available while a sketch is being edited. Finish the sketch first."), "command.unavailable")


def box(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    _outside_a_sketch(ctx, "Box")
    document = ctx.document
    sizes = {name: linked_length(document, params[name], name) for name in ("length", "width", "height")}
    feature = BoxFeature(document.next_feature_name("Box"), sizes)
    ctx.session.push(AddFeature(document, feature))
    return {"feature": feature.name, "bodies": list(feature.body_ids)}


def fillet(ctx: ExecuteContext, params: dict[str, Any]) -> dict[str, Any]:
    _outside_a_sketch(ctx, "Fillet")
    document = ctx.document
    for name, handles in (("body", [params["body"]]), ("edges", params["edges"])):
        for handle in handles:
            found = resolve(document, handle)
            if found.error is not None:
                raise coded(ValueError(found.error.message), found.error.code, params=(name,), ids=found.error.ids)
    feature = FilletFeature(
        document.next_feature_name("Fillet"),
        {"body": params["body"], "edges": list(params["edges"]), "radius": linked_length(document, params["radius"], "radius")},
    )
    ctx.session.push(AddFeature(document, feature))
    return {"feature": feature.name, "bodies": [params["body"]]}


class SolidPlugin(Plugin):
    name = "solid"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_feature(BoxFeature)
        ctx.register_feature(FilletFeature)
        ctx.register_command("solid.box", "Box", add_box, category="Create", execute=box)
        ctx.register_command("solid.fillet", "Fillet", add_fillet, category="Modify", execute=fillet)
        ctx.describe_commands(RECORDS)  # every command's typed record (API 1.18)
