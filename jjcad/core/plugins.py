"""Plugin discovery and lifecycle.

Plugins come from three places, in this order:

1. built-in packages under ``jjcad.plugins``
2. the user folder ``<app data>/plugins/<name>/__init__.py``
3. pip packages exposing an entry point in the ``jjcad.plugins`` group

Loading imports the module, finds its ``Plugin`` subclass (or ``PLUGIN``
instance), checks the API major version, and calls ``activate``. Unloading
calls ``deactivate`` and strips every registration the plugin made.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import importlib.util
import inspect
import logging
import pkgutil
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

from jjcad.api import API_MAJOR, Plugin, PluginContext
from jjcad.core.errors import coded
from jjcad.core.registry import Registry, registry as default_registry

log = logging.getLogger(__name__)


class PluginError(RuntimeError):
    """A plugin that cannot be loaded, and why."""

    code = "plugin.load"


@dataclass
class LoadedPlugin:
    name: str
    plugin: Plugin
    module: ModuleType
    context: PluginContext
    source: str  # "builtin", "user", "entry_point" or "module"


def _find_plugin(module: ModuleType) -> Plugin:
    instance = getattr(module, "PLUGIN", None)
    if isinstance(instance, Plugin):
        return instance
    candidates = [
        obj
        for _, obj in inspect.getmembers(module, inspect.isclass)
        if issubclass(obj, Plugin) and obj is not Plugin and obj.__module__ == module.__name__
    ]
    if len(candidates) != 1:
        raise PluginError(
            f"{module.__name__} must define exactly one Plugin subclass or a PLUGIN instance "
            f"(found {len(candidates)})"
        )
    return candidates[0]()


class PluginManager:
    def __init__(self, registry: Registry | None = None) -> None:
        self.registry = registry or default_registry
        self.loaded: dict[str, LoadedPlugin] = {}

    # -- lifecycle --------------------------------------------------------
    def load_module(self, module: ModuleType, source: str = "module") -> LoadedPlugin:
        plugin = _find_plugin(module)
        name = plugin.name or module.__name__
        if name in self.loaded:
            raise PluginError(f"Plugin {name!r} is already loaded")
        if plugin.api_major != API_MAJOR:
            raise PluginError(
                f"Plugin {name!r} targets API major {plugin.api_major}, this build provides {API_MAJOR}"
            )
        ctx = PluginContext(self.registry, name)
        try:
            plugin.activate(ctx)
        except Exception as exc:
            self.registry.unregister_owner(name)
            raise PluginError(f"Plugin {name!r} failed to activate: {exc}") from exc
        # a command cannot be registered without a permission class (item E4): the whole plugin is refused
        unclassed = [problem for spec in self.registry.commands() if spec.owner == name and (problem := spec.class_problem())]
        if unclassed:
            self.registry.unregister_owner(name)
            raise coded(PluginError(f"Plugin {name!r} failed to activate: {'; '.join(unclassed)}"), "plugin.command.unclassed")
        loaded = LoadedPlugin(name, plugin, module, ctx, source)
        self.loaded[name] = loaded
        log.info("Loaded plugin %s %s (%s)", name, plugin.version, source)
        return loaded

    def load(self, module_name: str, source: str = "module") -> LoadedPlugin:
        return self.load_module(importlib.import_module(module_name), source)

    def load_path(self, init_file: Path, source: str = "user") -> LoadedPlugin:
        module_name = f"jjcad_user_plugin_{init_file.parent.name}"
        spec = importlib.util.spec_from_file_location(
            module_name, init_file, submodule_search_locations=[str(init_file.parent)]
        )
        if spec is None or spec.loader is None:
            raise PluginError(f"Cannot import plugin at {init_file}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
            return self.load_module(module, source)
        except Exception:
            sys.modules.pop(module_name, None)
            raise

    def unload(self, name: str) -> None:
        try:
            loaded = self.loaded.pop(name)
        except KeyError:
            raise PluginError(f"Plugin {name!r} is not loaded") from None
        try:
            loaded.plugin.deactivate(loaded.context)
        finally:
            self.registry.unregister_owner(name)
        log.info("Unloaded plugin %s", name)

    def unload_all(self) -> None:
        for name in list(self.loaded):
            self.unload(name)

    # -- discovery --------------------------------------------------------
    def discover_builtin(self) -> list[LoadedPlugin]:
        import jjcad.plugins as builtin_pkg

        out = []
        for info in sorted(pkgutil.iter_modules(builtin_pkg.__path__), key=lambda m: m.name):
            if not info.ispkg:
                continue
            out.append(self._try(lambda: self.load(f"jjcad.plugins.{info.name}", "builtin"), info.name))
        return [p for p in out if p]

    def discover_user(self, folder: Path) -> list[LoadedPlugin]:
        out = []
        if folder.is_dir():
            for init_file in sorted(folder.glob("*/__init__.py")):
                out.append(self._try(lambda: self.load_path(init_file, "user"), str(init_file)))
        return [p for p in out if p]

    def discover_entry_points(self) -> list[LoadedPlugin]:
        out = []
        for ep in importlib.metadata.entry_points(group="jjcad.plugins"):
            out.append(self._try(lambda: self.load_module(ep.load(), "entry_point"), ep.name))
        return [p for p in out if p]

    def load_all(self, user_folder: Path | None = None) -> list[LoadedPlugin]:
        loaded = self.discover_builtin()
        if user_folder is not None:
            loaded += self.discover_user(user_folder)
        loaded += self.discover_entry_points()
        return loaded

    def _try(self, fn, label: str) -> LoadedPlugin | None:
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - one bad plugin must not stop the app
            log.error("Could not load plugin %s: %s", label, exc)
            return None


plugin_manager = PluginManager()
