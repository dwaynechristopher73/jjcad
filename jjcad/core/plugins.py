"""Plugin discovery and lifecycle.

Plugins come from three places, in this order:

1. built-in packages under ``jjcad.plugins``
2. the user folder: each ``<app data>/plugins/<name>/`` with its ``addon.json`` (item E12)
3. pip packages exposing an entry point in the ``jjcad.plugins`` group, whose package folder holds its ``addon.json``

A third-party add-on (2 and 3) is read before it is imported (``jjcad.core.addons``, item E12): its manifest is
checked (the API range against ``API_VERSION``, the licence against the run mode, the permissions with their reasons,
its source's imports), an ``external`` one is only checked, never imported (it runs as its own process, decision 196),
and after ``activate`` its commands are held to the manifest. Its name and version are the manifest's. A built-in, or a
module handed to ``load_module`` by a script or a test, has no manifest: its ``Plugin``'s name and version stand.

Loading imports the module, finds its ``Plugin`` subclass (or ``PLUGIN``
instance), checks the API major version, and calls ``activate``. Unloading
calls ``deactivate`` and strips every registration the plugin made. An add-on
refused is logged and kept in ``PluginManager.refused`` with its sentence; the
app carries on.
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

from jjcad.api import API_MAJOR, API_VERSION, Plugin, PluginContext
from jjcad.core.addons import MANIFEST_NAME, AddonError, Manifest, check_before_import, check_imports, check_registered, read_manifest, refuse
from jjcad.core.errors import coded, error_of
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
    version: str = ""  # the manifest's for an add-on, else the Plugin's own (saved with each feature of its types, E12)
    manifest: Manifest | None = None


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
        self.refused: dict[str, str] = {}  # what was looked at (a folder, an entry point) -> the sentence that refused it
        self.external: dict[str, Manifest] = {}  # add-ons checked to run as their own process: never imported (E12)
        self.deprecated: dict[str, str] = {}  # add-ons loaded without a manifest, as under API 1.35, and the warning (E12)

    # -- lifecycle --------------------------------------------------------
    def load_module(self, module: ModuleType, source: str = "module", manifest: Manifest | None = None) -> LoadedPlugin:
        plugin = _find_plugin(module)
        name = manifest.id if manifest is not None else plugin.name or module.__name__
        version = manifest.version if manifest is not None else str(plugin.version)
        if name in self.loaded:
            raise PluginError(f"Plugin {name!r} is already loaded")
        if plugin.api_major != API_MAJOR:
            raise PluginError(
                f"Plugin {name!r} targets API major {plugin.api_major}, this build provides {API_MAJOR}"
            )
        if manifest is not None and plugin.name and plugin.name != manifest.id:
            log.warning("The add-on %s calls itself %r in its code; its manifest's id stands", manifest.id, plugin.name)
        ctx = PluginContext(self.registry, name)
        self.registry.note_owner(name, version)
        try:
            plugin.activate(ctx)
        except Exception as exc:
            self.registry.unregister_owner(name)
            raise PluginError(f"Plugin {name!r} failed to activate: {exc}") from exc
        # a command cannot be registered without a permission class (item E4): the whole plugin is refused
        unclassed = [problem for spec in self.registry.commands() if spec.owner == name and (problem := spec.class_problem())]
        if unclassed:
            self._take_back(plugin, ctx, name)
            raise coded(PluginError(f"Plugin {name!r} failed to activate: {'; '.join(unclassed)}"), "plugin.command.unclassed")
        if manifest is not None:  # its commands against its manifest (item E12): the whole add-on is taken back
            try:
                check_registered(manifest, self.registry)
            except Exception as exc:  # any failure here, not only a refusal, leaves nothing of it behind (E12's review)
                self._take_back(plugin, ctx, name)
                if isinstance(exc, AddonError):
                    raise
                raise refuse(name, "its commands could not be held to its manifest (the log has the detail)") from exc
        loaded = LoadedPlugin(name, plugin, module, ctx, source, version, manifest)
        self.loaded[name] = loaded
        log.info("Loaded plugin %s %s (%s)", name, version, source)
        return loaded

    def _take_back(self, plugin: Plugin, ctx: PluginContext, name: str) -> None:
        """A plugin refused after its ``activate``: its ``deactivate`` asked to stop what it started, then everything it
        registered removed, even when ``deactivate`` raises (item E12's review)."""
        try:
            plugin.deactivate(ctx)
        except Exception:  # noqa: BLE001 - its own teardown failing must not keep its registrations
            log.exception("The add-on %s failed to deactivate after it was refused", name)
        finally:
            self.registry.unregister_owner(name)

    def load(self, module_name: str, source: str = "module") -> LoadedPlugin:
        return self.load_module(importlib.import_module(module_name), source)

    def load_folder(self, folder: Path, source: str = "user") -> LoadedPlugin | None:
        """A third-party add-on from its folder (item E12): its ``addon.json`` read and checked, then, for an
        ``in_process`` add-on, its bundled wheels put on the import path and its entry file imported as the module
        ``jjcad_user_plugin_<folder>``. An ``external`` add-on is checked and kept in ``external``: None."""
        folder = Path(folder)
        deprecation = self._unmanifested(folder, folder.name)
        manifest = None if deprecation else read_manifest(folder)
        if manifest is not None:
            if manifest.id in self.loaded or manifest.id in self.external:
                raise coded(AddonError(f"The add-on {manifest.id} was not loaded: an add-on of that id is loaded already"), "plugin.load")
            check_before_import(manifest, API_VERSION)
            if manifest.run_mode == "external":
                return self._external(manifest)
        wheels = [str(folder / wheel) for wheel in (manifest.wheels if manifest is not None else ()) if str(folder / wheel) not in sys.path]
        sys.path.extend(wheels)  # a pure-Python wheel imports from its archive
        entry = folder / (manifest.entry if manifest is not None else "__init__.py")
        module_name = f"jjcad_user_plugin_{folder.name}"
        spec = importlib.util.spec_from_file_location(module_name, entry, submodule_search_locations=[str(folder)])
        if spec is None or spec.loader is None:
            raise PluginError(f"Cannot import plugin at {entry}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
            loaded = self.load_module(module, source, manifest)
        except Exception:
            sys.modules.pop(module_name, None)
            sys.path[:] = [place for place in sys.path if place not in wheels]  # a refused add-on's wheels leave the path
            raise
        if deprecation:
            self.deprecated[folder.name] = deprecation  # listed once it has loaded, never beside a refusal
        return loaded

    def _unmanifested(self, source: Path, label: str) -> str:
        """An add-on with no ``addon.json`` (item E12's review, major 6; architecture rule 7 and decision 322): it
        loaded under API 1.35, so under API 1 it still loads, as before, with a deprecation warning in the log (and,
        once it has loaded, in ``deprecated``); from API 2 it is refused. Its imports are checked all the same
        (decision 122). The warning's words; "" when the manifest is there (``read_manifest`` reads it, a folder by
        that name included)."""
        if source.is_dir() and (source / MANIFEST_NAME).exists():
            return ""
        if not (source.is_dir() or source.is_file()):  # inside an archive: nothing of it can be read before the import
            raise refuse(label, "its source is neither a folder nor a file JJ CAD can read before importing it")
        if API_MAJOR >= 2:
            raise refuse(label, f"its folder has no {MANIFEST_NAME}, which every add-on needs from API 2 (architecture rule 7)")
        check_imports(label, source)
        words = (
            f"The add-on {label} has no {MANIFEST_NAME}: it loads as before, without the manifest's checks, and from API 2 an add-on "
            "without one is refused (architecture rule 7)"
        )
        log.warning(words)
        return words

    def load_path(self, init_file: Path, source: str = "user") -> LoadedPlugin | None:
        """The add-on whose folder holds ``init_file`` (``load_folder``; before item E12 the file alone)."""
        return self.load_folder(Path(init_file).parent, source)

    def load_entry_point(self, ep: importlib.metadata.EntryPoint) -> LoadedPlugin | None:
        """An installed package's add-on (item E12): its package folder found without importing it, its
        ``addon.json`` there read and checked, and only then the entry point loaded."""
        top = ep.module.split(".")[0]
        spec = importlib.util.find_spec(top)  # a top-level name: found, not run
        locations = list(spec.submodule_search_locations or []) if spec is not None else []
        origin = Path(spec.origin) if spec is not None and spec.origin and spec.origin.endswith(".py") else None
        place = Path(locations[0]) if locations else origin
        if place is None or not (place.is_dir() or place.is_file()):  # none, or inside an archive: unreadable before the import
            raise refuse(ep.name, f"its entry point names {top}, which is neither a package folder nor a module JJ CAD can read before importing it")
        deprecation = self._unmanifested(place, ep.name)
        if deprecation:
            loaded = self.load_module(ep.load(), "entry_point")
            self.deprecated[ep.name] = deprecation
            return loaded
        manifest = read_manifest(place, label=ep.name)
        if manifest.id in self.loaded or manifest.id in self.external:
            raise coded(AddonError(f"The add-on {manifest.id} was not loaded: an add-on of that id is loaded already"), "plugin.load")
        check_before_import(manifest, API_VERSION)
        if manifest.run_mode == "external":
            return self._external(manifest)
        return self.load_module(ep.load(), "entry_point", manifest)

    def _external(self, manifest: Manifest) -> None:
        self.external[manifest.id] = manifest
        log.info("Checked add-on %s %s: it runs as its own process (run_mode external), which this build does not start", manifest.id, manifest.version)
        return None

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
        """Each folder in ``folder`` that holds an ``addon.json`` or an ``__init__.py`` (one with no manifest loads with
        a deprecation warning until API 2, item E12); anything else there is left alone."""
        out = []
        if folder.is_dir():
            for addon in sorted(p for p in folder.iterdir() if p.is_dir() and ((p / MANIFEST_NAME).is_file() or (p / "__init__.py").is_file())):
                out.append(self._try(lambda: self.load_folder(addon, "user"), str(addon)))
        return [p for p in out if p]

    def discover_entry_points(self) -> list[LoadedPlugin]:
        out = []
        for ep in importlib.metadata.entry_points(group="jjcad.plugins"):
            out.append(self._try(lambda: self.load_entry_point(ep), ep.name))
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
            self.refused[label] = error_of(exc).message
            log.error("Could not load plugin %s: %s", label, exc)
            return None


plugin_manager = PluginManager()
