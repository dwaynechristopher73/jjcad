"""Plugin API 1.5 (chunk 5): ``enabled``, ``hidden``, ``repeatable`` and
``dynamic_label`` on commands, marking menu wedges, ``Session.last_command``
and ``CommandDisabled``. Headless."""

from __future__ import annotations

import types

import pytest

from jjcad.api import API_VERSION, MARKING_MENU_DIRECTIONS, Plugin
from jjcad.core.command_search import rank
from jjcad.core.plugins import PluginManager
from jjcad.core.registry import CommandSpec, Registry
from jjcad.core.session import CommandDisabled, Session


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


def test_api_version_is_1_5():
    assert API_VERSION.split(".")[0] == "1" and tuple(int(p) for p in API_VERSION.split(".")) >= (1, 5, 0)
    assert MARKING_MENU_DIRECTIONS == ("n", "ne", "e", "se", "s", "sw", "w", "nw")


def test_marking_menu_items_are_owned_and_ordered_clockwise_from_the_top(reg):
    manager = PluginManager(reg)

    def register(ctx):
        for cid in ("a.n", "a.e", "a.w"):
            ctx.register_command(cid, cid, lambda s: None, kind="ui", permission="read")
        ctx.register_marking_menu_item("w", "a.w")
        ctx.register_marking_menu_item("n", "a.n")
        ctx.register_marking_menu_item("e", "a.e")

    manager.load_module(_plugin("ring", register))
    assert [(i.direction, i.command_id, i.owner) for i in reg.marking_menu_items()] == [
        ("n", "a.n", "ring"), ("e", "a.e", "ring"), ("w", "a.w", "ring"),
    ]
    with pytest.raises(ValueError, match="Unknown marking menu direction"):
        from jjcad.core.registry import MarkingMenuItemSpec

        reg.register_marking_menu_item(MarkingMenuItemSpec("north", "a.n", "ring"))
    manager.unload("ring")
    assert reg.marking_menu_items() == [] and "ring" not in reg.owners()


def test_a_later_registration_replaces_a_wedge(reg):
    from jjcad.core.registry import MarkingMenuItemSpec

    reg.register_marking_menu_item(MarkingMenuItemSpec("s", "one", "p"))
    reg.register_marking_menu_item(MarkingMenuItemSpec("s", "two", "q"))
    assert [i.command_id for i in reg.marking_menu_items()] == ["two"]


def test_availability_from_the_enabled_callback():
    always = CommandSpec("x", "X", lambda s: None)
    assert always.availability(None) == (True, "")
    off = CommandSpec("x", "X", lambda s: None, enabled=lambda s: False)
    assert off.availability(None) == (False, "X is not available right now")
    reason = CommandSpec("x", "Look At", lambda s: None, enabled=lambda s: "Look At needs one flat face selected")
    assert reason.availability(None) == (False, "Look At needs one flat face selected")
    broken = CommandSpec("x", "X", lambda s: None, enabled=lambda s: 1 / 0)
    enabled, why = broken.availability(None)
    assert not enabled and why.startswith("X cannot be checked")


def test_dynamic_label_falls_back_to_the_static_one():
    spec = CommandSpec("x", "Isolate", lambda s: None, dynamic_label=lambda s: "Unisolate")
    assert spec.label_for(None) == "Unisolate"
    broken = CommandSpec("x", "Isolate", lambda s: None, dynamic_label=lambda s: 1 / 0)
    assert broken.label_for(None) == "Isolate"
    assert CommandSpec("x", "Isolate", lambda s: None).label_for(None) == "Isolate"


def test_invoke_refuses_a_disabled_command_and_records_repeatable_ones(reg):
    session = Session(reg)
    calls: list[str] = []
    manager = PluginManager(reg)

    def register(ctx):
        ctx.register_command("t.fit", "Fit", lambda s: calls.append("fit"), kind="ui", permission="read")
        ctx.register_command("t.undo", "Undo", lambda s: calls.append("undo"), repeatable=False, kind="ui", permission="read")
        ctx.register_command("t.off", "Off", lambda s: calls.append("off"), enabled=lambda s: "Off is off", kind="ui", permission="read")
        ctx.register_command("t.menu", "Menu", lambda s: calls.append("menu"), hidden=True, kind="ui", permission="read")

    manager.load_module(_plugin("cmds", register))
    assert session.last_command is None
    session.invoke("t.fit")
    assert session.last_command == "t.fit" and calls == ["fit"]
    session.invoke("t.undo")
    assert session.last_command == "t.fit" and calls == ["fit", "undo"]  # not repeatable: not remembered
    with pytest.raises(CommandDisabled, match="Off is off"):
        session.invoke("t.off")
    assert calls == ["fit", "undo"] and session.last_command == "t.fit"
    assert reg.command("t.menu").hidden
    assert [s.id for s in rank(reg.commands(), "")] == ["t.fit", "t.off", "t.undo"]  # hidden left out, by label


def test_rank_orders_label_prefix_then_word_then_contains_then_id_then_category():
    specs = [
        CommandSpec("view.front", "Front", lambda s: None, "View"),
        CommandSpec("view.fps", "Frame rate", lambda s: None, "View"),
        CommandSpec("file.save_as", "Save As", lambda s: None, "File"),
        CommandSpec("view.fit", "Fit", lambda s: None, "View"),
        CommandSpec("file.new", "New", lambda s: None, "File"),
        CommandSpec("edit.redo", "Redo", lambda s: None, "Edit"),
    ]
    assert [s.id for s in rank(specs, "fr")] == ["view.fps", "view.front"]
    assert [s.id for s in rank(specs, "as")] == ["file.save_as"]  # word prefix ("As")
    assert [s.id for s in rank(specs, "ont")] == ["view.front"]  # contains
    assert [s.id for s in rank(specs, "fps")] == ["view.fps"]  # by ID
    assert [s.id for s in rank(specs, "edit")] == ["edit.redo"]  # by category
    assert [s.id for s in rank(specs, "view f")] == ["view.fit", "view.fps", "view.front"]  # every word must match; ties by label
    assert [s.id for s in rank(specs, "FIT")] == ["view.fit"]  # case does not matter
    assert rank(specs, "zzz") == []
    assert [s.id for s in rank(specs, "")] == ["view.fit", "view.fps", "view.front", "file.new", "edit.redo", "file.save_as"]
