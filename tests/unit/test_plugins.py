"""Plugin load, register a command, unload (Phase 0 roadmap test)."""

import textwrap
import types

import pytest

from jjcad.api import API_MAJOR, Plugin
from jjcad.core.plugins import PluginError, PluginManager
from jjcad.core.registry import Registry, RegistryError

SAMPLE_PLUGIN = textwrap.dedent(
    '''
    """Sample third-party plugin."""
    from jjcad.api import Feature, Plugin

    CALLS = []

    class HelloFeature(Feature):
        type_name = "Hello"
        def execute(self, ctx):
            CALLS.append(("execute", self.name))

    class HelloPlugin(Plugin):
        name = "hello"
        version = "1.2.3"

        def activate(self, ctx):
            ctx.register_feature(HelloFeature)
            ctx.register_command("hello.say", "Say hello", lambda who="world": f"hello {who}", category="Test", kind="ui", permission="read")

        def deactivate(self, ctx):
            CALLS.append("deactivated")
    '''
)


def _module_from_source(name, source):
    module = types.ModuleType(name)
    exec(source, module.__dict__)
    return module


def test_load_register_run_unload():
    registry = Registry()
    manager = PluginManager(registry)
    module = _module_from_source("sample_plugin", SAMPLE_PLUGIN)

    loaded = manager.load_module(module)
    assert loaded.name == "hello" and loaded.plugin.version == "1.2.3"
    assert "hello" in manager.loaded
    assert registry.command("hello.say").category == "Test"
    assert registry.run_command("hello.say", "Dwayne") == "hello Dwayne"
    assert registry.feature_type("Hello") is module.HelloFeature
    assert registry.owners() == {"hello"}

    manager.unload("hello")
    assert "deactivated" in module.CALLS
    assert "hello" not in manager.loaded
    with pytest.raises(RegistryError):
        registry.command("hello.say")
    with pytest.raises(RegistryError):
        registry.feature_type("Hello")
    assert registry.owners() == set()


def test_user_folder_discovery(tmp_path):
    folder = tmp_path / "plugins"
    (folder / "hello").mkdir(parents=True)
    (folder / "hello" / "__init__.py").write_text(SAMPLE_PLUGIN)
    (folder / "broken").mkdir()
    (folder / "broken" / "__init__.py").write_text("raise RuntimeError('boom')")

    registry = Registry()
    manager = PluginManager(registry)
    loaded = manager.discover_user(folder)
    assert [p.name for p in loaded] == ["hello"]
    assert loaded[0].source == "user"
    assert registry.run_command("hello.say") == "hello world"
    manager.unload_all()
    assert not manager.loaded


def test_builtin_discovery_loads_solid():
    registry = Registry()
    manager = PluginManager(registry)
    loaded = manager.discover_builtin()
    assert "solid" in [p.name for p in loaded]
    assert {"Box", "Fillet"} <= set(registry.feature_types())
    assert {c.id for c in registry.commands()} >= {"solid.box", "solid.fillet"}
    manager.unload_all()
    assert registry.feature_types() == []


def test_entry_point_discovery(monkeypatch):
    import importlib.metadata

    module = _module_from_source("ep_plugin", SAMPLE_PLUGIN)

    class FakeEP:
        name = "hello"

        def load(self):
            return module

    monkeypatch.setattr(importlib.metadata, "entry_points", lambda group=None: [FakeEP()] if group == "jjcad.plugins" else [])
    registry = Registry()
    manager = PluginManager(registry)
    loaded = manager.discover_entry_points()
    assert [p.source for p in loaded] == ["entry_point"]
    manager.unload_all()


def test_api_version_mismatch_is_refused():
    class Old(Plugin):
        name = "old"
        api_major = API_MAJOR + 1

        def activate(self, ctx):
            pass

    module = types.ModuleType("old_plugin")
    module.PLUGIN = Old()
    with pytest.raises(PluginError, match="API major"):
        PluginManager(Registry()).load_module(module)


def test_failed_activation_rolls_back_registrations():
    class Half(Plugin):
        name = "half"

        def activate(self, ctx):
            ctx.register_command("half.a", "A", lambda: None)
            raise RuntimeError("boom")

    module = types.ModuleType("half_plugin")
    module.PLUGIN = Half()
    registry = Registry()
    manager = PluginManager(registry)
    with pytest.raises(PluginError, match="failed to activate"):
        manager.load_module(module)
    assert "half" not in manager.loaded
    assert registry.commands() == []


def test_duplicate_command_from_another_plugin_is_refused():
    def make(name):
        class P(Plugin):
            def activate(self, ctx):
                ctx.register_command("shared.cmd", "x", lambda: None, kind="ui", permission="read")

        P.name = name
        m = types.ModuleType(name)
        m.PLUGIN = P()
        return m

    manager = PluginManager(Registry())
    manager.load_module(make("one"))
    with pytest.raises(PluginError, match="already registered"):
        manager.load_module(make("two"))


def test_solid_commands_drive_a_document(registry):
    from jjcad.core.commands import UndoStack
    from jjcad.core.document import Document
    from jjcad.kernel import topo

    doc, undo = Document(), UndoStack()
    registry.run_command("solid.box", doc, undo, 10, 10, 10)
    registry.run_command("solid.fillet", doc, undo, "Body1", ["E:Box1:front|Box1:top"], 1)
    assert [f.name for f in doc.features] == ["Box1", "Fillet1"]
    assert topo.volume(doc.bodies["Body1"].shape) < 1000
    undo.undo()
    undo.undo()
    assert doc.features == [] and doc.bodies == {}
