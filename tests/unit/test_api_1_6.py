"""Plugin API 1.6 (Phase 2 chunk 1): sketch mode on the session, contextual
toolbar tabs, marking-menu contexts and the context list, sketch tools,
canvas overlays, preferences. Headless."""

from __future__ import annotations

import json
import types

import pytest

from jjcad.api import API_VERSION, MARKING_MENU_LIST, Plugin
from jjcad.core.plugins import PluginManager
from jjcad.core.preferences import DEFAULTS, Preferences
from jjcad.core.registry import Registry
from jjcad.core.session import Session


def _plugin(name: str, register):
    module = types.ModuleType(f"plugin_{name}")

    class P(Plugin):
        def activate(self, ctx):
            register(ctx)

    P.name = name
    module.PLUGIN = P()
    return module


@pytest.fixture
def reg():
    return Registry()


def test_api_version_is_at_least_1_6():
    major, minor, _patch = (int(p) for p in API_VERSION.split("."))
    assert (major, minor) >= (1, 6) and MARKING_MENU_LIST == "list"


def test_session_mode_and_contexts(reg):
    session = Session(reg)
    events: list[str] = []
    session.subscribe(events.append)
    assert session.mode == "" and session.active_sketch is None and session.contexts() == ()

    class Editor:
        tool = None

        def leave(self):
            events.append("left")

    editor = Editor()
    with pytest.raises(ValueError, match="needs the sketch"):
        session.set_mode("sketch")
    with pytest.raises(ValueError, match="Unknown editing mode"):
        session.set_mode("paint")
    session.set_mode("sketch", editor)
    assert session.mode == "sketch" and session.active_sketch is editor and events == ["mode"]
    assert session.contexts() == ("sketch",)
    editor.tool = object()
    assert session.contexts() == ("sketch", "sketch_command")
    session.set_mode("sketch", editor)  # no change, no event
    assert events == ["mode"]
    session.new_document()  # opening another document leaves the sketch first
    assert events[1:] == ["left", "mode", "document"] and session.mode == "" and session.active_sketch is None


def test_contextual_toolbar_tabs(reg):
    manager = PluginManager(reg)

    def register(ctx):
        ctx.register_toolbar_tab("solid", "Solid", workspace="design", order=0)
        ctx.register_toolbar_tab("sketch", "Sketch", workspace="design", order=0, context="sketch", finish_command="sketch.finish")

    manager.load_module(_plugin("tabs", register))
    assert [t.id for t in reg.toolbar_tabs("design")] == ["solid"]
    sketch = reg.toolbar_tabs("design", "sketch")
    assert [t.id for t in sketch] == ["sketch"] and sketch[0].finish_command == "sketch.finish" and sketch[0].context == "sketch"
    assert [t.id for t in reg.toolbar_tabs("design", None)] == ["sketch", "solid"]
    assert reg.toolbar_tabs("design", "paint") == []


def test_marking_menu_contexts_override_wedges_and_fill_the_list(reg):
    manager = PluginManager(reg)

    def register(ctx):
        for cid in ("edit.delete", "edit.repeat", "sketch.finish", "sketch.cancel", "sketch.ok", "edit.undo"):
            ctx.register_command(cid, cid.split(".")[1].title(), lambda s: None, kind="ui", permission="read")
        ctx.register_marking_menu_item("s", "edit.delete")
        ctx.register_marking_menu_item("n", "edit.repeat")
        ctx.register_marking_menu_item("w", "edit.undo")
        ctx.register_marking_menu_item("s", "sketch.finish", context="sketch")
        ctx.register_marking_menu_item("list", "edit.delete", context="sketch")
        ctx.register_marking_menu_item("w", "sketch.cancel", context="sketch_command")
        ctx.register_marking_menu_item("e", "sketch.ok", context="sketch_command")

    manager.load_module(_plugin("ring", register))
    default = {i.direction: i.command_id for i in reg.marking_menu_items()}
    assert default == {"n": "edit.repeat", "s": "edit.delete", "w": "edit.undo"}
    assert reg.marking_menu_list() == []
    in_sketch = {i.direction: i.command_id for i in reg.marking_menu_items(("sketch",))}
    assert in_sketch == {"n": "edit.repeat", "s": "sketch.finish", "w": "edit.undo"}
    assert [i.command_id for i in reg.marking_menu_list(("sketch",))] == ["edit.delete"]
    in_tool = {i.direction: i.command_id for i in reg.marking_menu_items(("sketch", "sketch_command"))}
    assert in_tool == {"n": "edit.repeat", "e": "sketch.ok", "s": "sketch.finish", "w": "sketch.cancel"}
    with pytest.raises(ValueError, match="Unknown marking menu direction"):
        from jjcad.core.registry import MarkingMenuItemSpec

        reg.register_marking_menu_item(MarkingMenuItemSpec("centre", "edit.undo", "ring"))
    manager.unload("ring")
    assert reg.marking_menu_items(("sketch",)) == [] and reg.marking_menu_list(("sketch",)) == []


def test_sketch_tools_and_canvas_overlays_are_owned(reg):
    manager = PluginManager(reg)
    made: list = []

    def register(ctx):
        ctx.register_command("sketch.line", "Line", lambda s: None, shortcut="L", kind="ui", permission="read")
        ctx.register_sketch_tool("line", "sketch.line", lambda session, editor: made.append((session, editor)) or "handler")
        ctx.register_sketch_tool("point", "sketch.point", lambda session, editor: None, repeats=False)
        ctx.register_canvas_overlay("sketch", lambda session, canvas: "painter", order=5)
        ctx.register_canvas_overlay("badges", lambda session, canvas: "badges", order=1)

    manager.load_module(_plugin("tools", register))
    spec = reg.sketch_tool("line")
    assert spec.command_id == "sketch.line" and spec.repeats and spec.owner == "tools"
    assert reg.sketch_tool_for_command("sketch.line") is spec and reg.sketch_tool_for_command("other") is None
    assert not reg.sketch_tool("point").repeats
    assert spec.handler_factory("S", "E") == "handler" and made == [("S", "E")]
    assert [o.id for o in reg.canvas_overlays()] == ["badges", "sketch"]
    from jjcad.core.registry import RegistryError

    with pytest.raises(RegistryError, match="Unknown sketch tool"):
        reg.sketch_tool("arc")
    manager.unload("tools")
    assert reg.sketch_tools() == [] and reg.canvas_overlays() == [] and "tools" not in reg.owners()


def test_preferences_file_defaults_atomic_write_and_bad_files(tmp_path):
    path = tmp_path / "preferences.json"
    prefs = Preferences(path)
    assert prefs.get("auto_look_at_sketch") is True and prefs.problem == "" and not path.exists()
    prefs.set("auto_look_at_sketch", False)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {
        "schema_version": 1, "auto_look_at_sketch": False, "edit_dimension_when_created": True, "show_command_line": False,
        "grid_mode": "adaptive", "grid_major_mm": 10.0, "grid_subdivisions": 5, "default_design_unit": "mm",
        "show_tooltips": True, "tooltip_delay_s": 0.5, "show_second_level_tooltips": True, "second_level_tooltip_delay_s": 1.5,
        "recovery_minutes": 5,
    }  # chunk 3 added the second preference, chunk 4 the third, chunk 6b item N20 Grid Settings' three, N26 the default unit, E17 the tooltips' four, E13 the recovery interval
    assert not list(tmp_path.glob("*.tmp"))  # the temporary file was replaced, not left behind
    assert Preferences(path).get("auto_look_at_sketch") is False
    with pytest.raises(KeyError, match="Unknown preference"):
        prefs.get("spacebar_repeats")
    with pytest.raises(TypeError, match="takes a bool"):
        prefs.set("auto_look_at_sketch", "yes")
    path.write_text("{not json", encoding="utf-8")
    bad = Preferences(path)
    assert bad.get("auto_look_at_sketch") is True and "could not be read" in bad.problem
    path.write_text(json.dumps({"schema_version": 9, "auto_look_at_sketch": False}), encoding="utf-8")
    foreign = Preferences(path)
    assert foreign.get("auto_look_at_sketch") is True and "schema 9" in foreign.problem
    path.write_text(json.dumps({"schema_version": 1, "auto_look_at_sketch": "no"}), encoding="utf-8")
    assert Preferences(path).get("auto_look_at_sketch") is True  # a wrong type keeps the default
    assert set(DEFAULTS) == {
        "auto_look_at_sketch", "edit_dimension_when_created", "show_command_line", "grid_mode", "grid_major_mm", "grid_subdivisions",
        "default_design_unit", "show_tooltips", "tooltip_delay_s", "show_second_level_tooltips", "second_level_tooltip_delay_s",
        "recovery_minutes",
    }  # chunk 3 added the second, chunk 4 the command line, chunk 6b item N20 Grid Settings' three, N26 the default unit, E17 the tooltips' four, E13 the recovery interval
    assert Session(Registry()).preferences.get("auto_look_at_sketch") is True  # defaults with no file
