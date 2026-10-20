"""API 1.9 ``register_tool_subtype`` (Phase 2 chunk 4 item 8): the sketch
plugin puts its rectangles and circles in groups through the public API, an
add-on's tool joins a group in its order and leaves with its plugin, and a
call without a group is refused."""

from __future__ import annotations

import pytest

from jjcad.api import Plugin, PluginContext
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry


class HexRectanglePlugin(Plugin):
    name = "hexrect"

    def activate(self, ctx: PluginContext) -> None:
        ctx.register_tool_subtype("rectangle", "rectangle.rounded", "Rounded Rectangle", order=50)


def test_the_sketch_plugin_groups_its_rectangles_and_circles_and_an_add_on_joins_and_leaves():
    reg = Registry()
    manager = PluginManager(reg)
    manager.load("jjcad.plugins.sketch", "builtin")
    assert [s.label for s in reg.tool_subtypes("rectangle")] == ["2-Point Rectangle", "3-Point Rectangle", "Center Rectangle"]
    assert [s.tool_id for s in reg.tool_subtypes("circle")] == ["circle", "circle.2point", "circle.3point", "circle.2tangent", "circle.3tangent"]
    assert reg.subtype_group("rectangle.center") == "rectangle" and reg.subtype_group("line") is None
    assert all(reg.has_command(f"sketch.{t.tool_id}") or t.tool_id in ("rectangle", "circle") for t in reg.tool_subtypes("circle"))
    HexRectanglePlugin().activate(PluginContext(reg, "hexrect"))
    assert [s.tool_id for s in reg.tool_subtypes("rectangle")][-1] == "rectangle.rounded"
    reg.unregister_owner("hexrect")
    assert "rectangle.rounded" not in [s.tool_id for s in reg.tool_subtypes("rectangle")]
    with pytest.raises(ValueError, match="needs a group"):
        PluginContext(reg, "hexrect").register_tool_subtype("", "x", "X")
    manager.unload_all()
    assert reg.tool_subtypes("rectangle") == []
