"""UI contributions in the registry: owner tracking, slots, listeners."""

import pytest

from jjcad.core.registry import (
    SLOTS,
    CloseCheckSpec,
    CommandDialogSpec,
    CommandSpec,
    PanelItemSpec,
    PanelSpec,
    RegionSpec,
    Registry,
    RegistryError,
    ToolbarTabSpec,
    ViewDecorationSpec,
    WorkspaceSpec,
)


def _fill(reg: Registry, owner: str) -> None:
    reg.register_command(CommandSpec(f"{owner}.cmd", "Cmd", lambda s: None, owner=owner, icon="cube", shortcut="Ctrl+1"))
    reg.register_workspace(WorkspaceSpec(f"{owner}.ws", "WS", owner, enabled=False, order=5))
    reg.register_toolbar_tab(ToolbarTabSpec(f"{owner}.tab", "Tab", f"{owner}.ws", owner))
    reg.register_panel(PanelSpec(f"{owner}.panel", "Panel", f"{owner}.tab", owner))
    reg.add_panel_item(PanelItemSpec(f"{owner}.panel", f"{owner}.cmd", owner))
    reg.register_region(RegionSpec(f"{owner}.region", "left_dock", lambda s, p: None, "R", owner))
    reg.register_command_dialog(CommandDialogSpec(f"{owner}.cmd", lambda s, p: None, owner))
    reg.register_view_decoration(ViewDecorationSpec(f"{owner}.deco", lambda s, scene: None, owner, order=3))
    reg.register_close_check(CloseCheckSpec(lambda s: True, owner))


def test_register_and_query_each_kind():
    reg = Registry()
    _fill(reg, "a")
    assert reg.command("a.cmd").icon == "cube" and reg.command("a.cmd").shortcut == "Ctrl+1"
    assert [w.id for w in reg.workspaces()] == ["a.ws"] and reg.workspace("a.ws").enabled is False
    assert [t.id for t in reg.toolbar_tabs("a.ws")] == ["a.tab"] and reg.toolbar_tabs("other") == []
    assert [p.id for p in reg.panels("a.tab")] == ["a.panel"]
    assert [i.command_id for i in reg.panel_items("a.panel")] == ["a.cmd"]
    assert reg.region("a.region").slot == "left_dock" and [r.id for r in reg.regions("left_dock")] == ["a.region"]
    assert reg.command_dialog("a.cmd").owner == "a" and reg.command_dialog("nope") is None
    assert [d.id for d in reg.view_decorations()] == ["a.deco"] and reg.view_decorations()[0].order == 3
    assert [c.owner for c in reg.close_checks()] == ["a"]
    assert reg.owners() == {"a"}


def test_commands_in_registration_order_and_toggle_flag():
    """The host binds shortcuts in registration order (first owner of a key
    wins); ``checked`` marks a toggle for menus (API 1.4)."""
    reg = Registry()
    reg.register_command(CommandSpec("z.last", "Z", lambda s: None, owner="a", shortcut="F9"))
    reg.register_command(CommandSpec("a.first", "A", lambda s: None, owner="a", shortcut="F9", checked=lambda s: True))
    assert [c.id for c in reg.commands()] == ["a.first", "z.last"]
    assert [c.id for c in reg.commands(registration_order=True)] == ["z.last", "a.first"]
    assert reg.command("a.first").checked(None) is True and reg.command("z.last").checked is None
    reg.add_panel_item(PanelItemSpec("p", "a.first", "a", dropdown=("z.last",), menu_only=True))
    assert reg.panel_items("p")[0].menu_only is True


def test_unregister_owner_strips_exactly_that_owner():
    reg = Registry()
    _fill(reg, "a")
    _fill(reg, "b")
    reg.unregister_owner("a")
    assert reg.owners() == {"b"}
    assert [d.id for d in reg.view_decorations()] == ["b.deco"]
    assert [c.owner for c in reg.close_checks()] == ["b"]
    assert reg.regions() and all(r.owner == "b" for r in reg.regions())
    assert reg.panel_items("a.panel") == [] and reg.panel_items("b.panel")
    with pytest.raises(RegistryError):
        reg.workspace("a.ws")
    with pytest.raises(RegistryError):
        reg.region("a.region")


def test_other_owner_cannot_overwrite():
    reg = Registry()
    _fill(reg, "a")
    with pytest.raises(ValueError):
        reg.register_workspace(WorkspaceSpec("a.ws", "Stolen", "b"))
    with pytest.raises(ValueError):
        reg.register_region(RegionSpec("a.region", "left_dock", lambda s, p: None, owner="b"))
    with pytest.raises(ValueError):
        reg.register_command_dialog(CommandDialogSpec("a.cmd", lambda s, p: None, "b"))
    with pytest.raises(ValueError):
        reg.register_view_decoration(ViewDecorationSpec("a.deco", lambda s, scene: None, "b"))
    # the same owner may re-register (hot reload)
    reg.register_workspace(WorkspaceSpec("a.ws", "Renamed", "a"))
    assert reg.workspace("a.ws").label == "Renamed"


def test_unknown_slot_rejected():
    reg = Registry()
    with pytest.raises(ValueError, match="Unknown slot"):
        reg.register_region(RegionSpec("x", "sidebar", lambda s, p: None, owner="a"))
    assert "center" in SLOTS and "right_dock" in SLOTS


def test_panel_item_ordering_and_replacement():
    reg = Registry()
    reg.add_panel_item(PanelItemSpec("p", "z", "a", order=1))
    reg.add_panel_item(PanelItemSpec("p", "y", "a", order=0))
    reg.add_panel_item(PanelItemSpec("p", "z", "a", order=-1))  # same item again moves it
    assert [i.command_id for i in reg.panel_items("p")] == ["z", "y"]


def test_listener_fires_on_change_and_can_unsubscribe():
    reg = Registry()
    calls = []
    reg.subscribe(lambda: calls.append(1))
    reg.register_command(CommandSpec("c", "C", lambda: None, owner="a"))
    reg.unregister_owner("a")
    assert len(calls) == 2
    reg.clear()
    assert len(calls) == 3
