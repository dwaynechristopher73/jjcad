"""Built-in solid-modelling plugin. Phase 0 provides Box and Fillet; Phase 4
adds the rest. Registered through the public API like any third-party add-on.
"""

from __future__ import annotations

from jjcad.api import AddFeature, Document, Plugin, PluginContext, UndoStack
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


class SolidPlugin(Plugin):
    name = "solid"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_feature(BoxFeature)
        ctx.register_feature(FilletFeature)
        ctx.register_command("solid.box", "Box", add_box, category="Create")
        ctx.register_command("solid.fillet", "Fillet", add_fillet, category="Modify")
        ctx.describe_commands(RECORDS)  # every command's typed record (API 1.18)
