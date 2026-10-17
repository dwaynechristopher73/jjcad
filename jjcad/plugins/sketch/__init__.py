"""Built-in sketch plugin (Phase 2). Chunk 1: the ``Sketch`` feature with
regeneration, profiles and stable edge names. Registered through the public
API like any add-on (rule 2); the sketch tools and UI follow in this chunk.
"""

from __future__ import annotations

from jjcad.api import Plugin, PluginContext
from jjcad.plugins.sketch.feature import SketchFeature


class SketchPlugin(Plugin):
    name = "sketch"
    version = "0.1.0"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_feature(SketchFeature)
