"""Plugin API 1.7 (Phase 2 chunk 2): ``register_sketch_constraint``,
``register_marking_menu_item(..., when=)``, ``Session.sketch_selection``
and ``register_palette_option``. Headless."""

from __future__ import annotations

import types

import pytest

from jjcad.api import API_VERSION, PaletteOptionSpec, Plugin, SketchConstraintSpec
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import Registry, RegistryError
from jjcad.core.session import Session
from jjcad.core.sketch.constraints import ConstraintSpec, spec_by_type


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


def test_api_version_is_at_least_1_7():
    major, minor, _patch = (int(p) for p in API_VERSION.split("."))
    assert (major, minor) >= (1, 7)


def test_register_sketch_constraint_keeps_the_spec_and_its_command(reg):
    manager = PluginManager(reg)
    spec = ConstraintSpec("perpendicular", "Perpendicular", "constraint-perpendicular", "perpendicular", (("line",), ("line",)), tooltip="Make two lines perpendicular")

    def register(ctx):
        ctx.register_command("sketch.constraint.perpendicular", "Perpendicular", lambda session: None, "Sketch", kind="ui", permission="read")
        ctx.register_sketch_constraint("perpendicular", spec, "sketch.constraint.perpendicular")

    manager.load_module(_plugin("constraints", register))
    found = reg.sketch_constraint("perpendicular")
    assert isinstance(found, SketchConstraintSpec) and found.spec is spec and found.command_id == "sketch.constraint.perpendicular" and found.owner == "constraints"
    assert [s.type for s in reg.sketch_constraints()] == ["perpendicular"]
    with pytest.raises(KeyError, match="No sketch constraint"):
        reg.sketch_constraint("tangent")
    # another plugin cannot take the type over; unloading removes it
    other = PluginManager(reg)
    with pytest.raises(Exception, match="perpendicular"):
        other.load_module(_plugin("rival", lambda ctx: ctx.register_sketch_constraint("perpendicular", spec, "x")))
    manager.unload_all()
    assert reg.sketch_constraints() == []


def test_builtin_constraint_specs_are_registered_through_the_api():
    from jjcad.core.registry import registry as global_registry

    global_registry.clear()
    manager = PluginManager(global_registry)
    try:
        manager.load("jjcad.plugins.solid", "builtin")
        manager.load("jjcad.plugins.sketch", "builtin")
        types_ = {s.type for s in global_registry.sketch_constraints()}
        assert {"coincident", "collinear", "concentric", "midpoint", "fix", "parallel", "perpendicular", "horizontal_vertical", "tangent", "equal", "symmetric"} <= types_
        for found in global_registry.sketch_constraints():
            assert found.spec is spec_by_type(found.type) and global_registry.has_command(found.command_id)
            assert global_registry.sketch_tool_for_command(found.command_id) is not None  # each has an interaction
    finally:
        manager.unload_all()
        global_registry.clear()


def test_marking_menu_list_entry_with_when_is_left_out_while_false(reg):
    manager = PluginManager(reg)
    session = Session(reg)
    flags = {"ok": False}

    def register(ctx):
        ctx.register_command("a", "A", lambda s: None, kind="ui", permission="read")
        ctx.register_command("b", "B", lambda s: None, kind="ui", permission="read")
        ctx.register_marking_menu_item("list", "a", context="sketch")
        ctx.register_marking_menu_item("list", "b", context="sketch", when=lambda s: flags["ok"])

    manager.load_module(_plugin("menu", register))

    class Editor:
        tool = None

        def leave(self):
            pass

    session.set_mode("sketch", Editor())
    listed = [i.command_id for i in reg.marking_menu_list(session.contexts(), session)]
    assert listed == ["a"]
    flags["ok"] = True
    assert [i.command_id for i in reg.marking_menu_list(session.contexts(), session)] == ["a", "b"]
    assert [i.command_id for i in reg.marking_menu_list(session.contexts())] == ["a", "b"]  # without a session nothing is filtered
    spec = next(i for i in reg.marking_menu_list(("sketch",)) if i.command_id == "b")
    assert spec.when is not None and spec.context == "sketch" and spec.direction.startswith("list")


def test_session_sketch_selection_reads_the_editor_and_is_empty_outside_a_sketch(reg):
    session = Session(reg)
    assert session.sketch_selection == []

    class Editor:
        tool = None
        selection = ["L1", "L2.end", "K3", "profile:0"]

        def leave(self):
            pass

    session.set_mode("sketch", Editor())
    assert session.sketch_selection == ["L1", "L2.end", "K3", "profile:0"]
    session.sketch_selection.append("X")  # a copy, not the editor's list
    assert session.sketch_selection == ["L1", "L2.end", "K3", "profile:0"]
    session.set_mode("")
    assert session.sketch_selection == []


def test_register_palette_option_orders_reads_and_applies(reg):
    manager = PluginManager(reg)
    session = Session(reg)
    state = {"value": True}

    def register(ctx):
        ctx.register_palette_option("my.second", "Second", lambda s: False, lambda s, v: None, order=5)
        ctx.register_palette_option("my.first", "First", lambda s: state["value"], lambda s, v: state.__setitem__("value", v), order=1, tooltip="The first one")

    manager.load_module(_plugin("palette", register))
    specs = reg.palette_options()
    assert [s.id for s in specs] == ["my.first", "my.second"] and all(isinstance(s, PaletteOptionSpec) for s in specs)
    first = reg.palette_option("my.first")
    assert first.label == "First" and first.tooltip == "The first one" and first.owner == "palette"
    assert first.getter(session) is True
    first.setter(session, False)
    assert state["value"] is False and first.getter(session) is False
    with pytest.raises(RegistryError, match="Unknown palette option"):
        reg.palette_option("my.third")
    rival = PluginManager(reg)
    with pytest.raises(Exception, match="my.first"):
        rival.load_module(_plugin("rival", lambda ctx: ctx.register_palette_option("my.first", "Mine", lambda s: True, lambda s, v: None)))
    manager.unload_all()
    assert reg.palette_options() == []


def test_builtin_palette_options_cover_the_reference_row_with_the_u6_defaults():
    from jjcad.core.registry import registry as global_registry
    from jjcad.core.sketch.model import DEFAULT_OPTIONS

    global_registry.clear()
    manager = PluginManager(global_registry)
    try:
        manager.load("jjcad.plugins.solid", "builtin")
        manager.load("jjcad.plugins.sketch", "builtin")
        ids = [s.id for s in global_registry.palette_options()]
        assert ids == ["auto_look_at_sketch", "edit_dimension_when_created", "grid", "snap_grid", "show_profile", "show_points", "show_dimensions", "show_constraints", "show_construction"]  # two preferences first (chunk 3 added the second), then the sketch options
        assert {k: DEFAULT_OPTIONS[k] for k in ids[2:]} == {"grid": True, "snap_grid": False, "show_profile": True, "show_points": True, "show_dimensions": True, "show_constraints": True, "show_construction": True}
        session = Session(global_registry)
        session.set_document(session.new_document())
        assert global_registry.palette_option("show_profile").getter(session) is False  # no sketch open
        with pytest.raises(Exception, match="Create or edit a sketch first"):
            global_registry.palette_option("show_profile").setter(session, False)
        assert global_registry.palette_option("auto_look_at_sketch").getter(session) is True
        assert global_registry.region("sketch_palette").slot == "right_dock"
    finally:
        manager.unload_all()
        global_registry.clear()


def test_the_palette_tooltips_say_what_each_option_does_with_no_build_notes():
    """The Show Dimensions tooltip read "nothing to show until chunk 3" long
    after chunk 3 (found by the KB build's on-screen spot checks)."""
    from jjcad.core.registry import registry as global_registry

    global_registry.clear()
    manager = PluginManager(global_registry)
    try:
        manager.load("jjcad.plugins.solid", "builtin")
        manager.load("jjcad.plugins.sketch", "builtin")
        assert global_registry.palette_option("show_dimensions").tooltip == "Show sketch dimensions"
        assert [s.id for s in global_registry.palette_options() if "chunk" in s.tooltip.lower()] == []
    finally:
        manager.unload_all()
        global_registry.clear()
