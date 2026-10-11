"""JJ CAD public plugin API, version 1.1.0.

This is the only module plugins import. Built-in modules use it too, which
keeps the API honest: if a built-in tool needs something this module lacks,
the API is extended rather than bypassed.

A plugin is a package (or module) that defines a ``Plugin`` subclass, or a
module-level ``PLUGIN`` instance. The loader calls ``activate`` with a
``PluginContext`` through which the plugin registers feature types,
commands and UI contributions (workspaces, toolbar tabs and panels, regions,
command dialogs); ``deactivate`` is called before unload and everything the
plugin registered is removed automatically.

UI-invoked commands (anything placed in a panel, menu or shortcut) take the
``Session`` as their first argument. Region and dialog factories are called
as ``factory(session, parent)`` and return a Qt widget.

Version history:
    1.0.0  features, commands
    1.1.0  Session; icon, tooltip and shortcut on commands; workspaces,
           toolbar tabs, panels, panel items, regions, command dialogs

Semantic versioning applies to ``API_VERSION``. Anything removed is first
deprecated for one major version.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from jjcad.core.commands import (
    AddFeature,
    Command,
    RemoveFeature,
    SetFeatureParams,
    SetParameter,
    SetSuppressed,
    UndoStack,
)
from jjcad.core.document import Body, Document, Feature, RegenContext, RegenError
from jjcad.core.registry import (
    SLOTS,
    CommandDialogSpec,
    CommandSpec,
    PanelItemSpec,
    PanelSpec,
    RegionSpec,
    Registry,
    ToolbarTabSpec,
    WorkspaceSpec,
)
from jjcad.core.session import Session
from jjcad.core.units import Unit, format_length, from_mm, parse_length, to_mm
from jjcad.kernel import shapes
from jjcad.kernel.shapes import OpResult
from jjcad.kernel.validate import InvalidGeometryError, validate

API_VERSION = "1.1.0"
API_MAJOR = 1

__all__ = [
    "API_VERSION",
    "API_MAJOR",
    "Plugin",
    "PluginContext",
    "Feature",
    "RegenContext",
    "RegenError",
    "Document",
    "Body",
    "Command",
    "UndoStack",
    "AddFeature",
    "RemoveFeature",
    "SetParameter",
    "SetFeatureParams",
    "SetSuppressed",
    "Session",
    "CommandSpec",
    "WorkspaceSpec",
    "ToolbarTabSpec",
    "PanelSpec",
    "PanelItemSpec",
    "RegionSpec",
    "CommandDialogSpec",
    "SLOTS",
    "OpResult",
    "shapes",
    "validate",
    "InvalidGeometryError",
    "Unit",
    "to_mm",
    "from_mm",
    "format_length",
    "parse_length",
]


class PluginContext:
    """Handed to ``Plugin.activate``; records ownership of every registration."""

    def __init__(self, registry: Registry, plugin_name: str) -> None:
        self._registry = registry
        self.plugin_name = plugin_name

    def register_feature(self, feature_cls: type[Feature]) -> None:
        self._registry.register_feature(feature_cls, owner=self.plugin_name)

    def register_command(
        self,
        command_id: str,
        label: str,
        callback: Callable[..., Any],
        category: str = "General",
        icon: str = "",
        tooltip: str = "",
        shortcut: str = "",
    ) -> None:
        self._registry.register_command(
            CommandSpec(
                command_id, label, callback, category, owner=self.plugin_name,
                icon=icon, tooltip=tooltip, shortcut=shortcut,
            )
        )

    # -- UI contributions (API 1.1) ----------------------------------------
    def register_workspace(self, workspace_id: str, label: str, enabled: bool = True, order: int = 0) -> None:
        self._registry.register_workspace(WorkspaceSpec(workspace_id, label, self.plugin_name, enabled, order))

    def register_toolbar_tab(self, tab_id: str, label: str, workspace: str, order: int = 0) -> None:
        self._registry.register_toolbar_tab(ToolbarTabSpec(tab_id, label, workspace, self.plugin_name, order))

    def register_panel(self, panel_id: str, label: str, tab: str, order: int = 0) -> None:
        self._registry.register_panel(PanelSpec(panel_id, label, tab, self.plugin_name, order))

    def add_to_panel(self, panel_id: str, command_id: str, order: int = 0) -> None:
        self._registry.add_panel_item(PanelItemSpec(panel_id, command_id, self.plugin_name, order))

    def register_region(
        self, region_id: str, slot: str, factory: Callable[..., Any], label: str = "", order: int = 0
    ) -> None:
        """Add a UI region. ``slot`` is one of ``SLOTS``; ``factory(session, parent)`` returns a widget."""
        self._registry.register_region(RegionSpec(region_id, slot, factory, label, self.plugin_name, order))

    def register_command_dialog(self, command_id: str, factory: Callable[..., Any]) -> None:
        """Attach a right-docked dialog to a command. ``factory(session, parent)`` returns a widget."""
        self._registry.register_command_dialog(CommandDialogSpec(command_id, factory, self.plugin_name))


class Plugin:
    """Base class for plugins. Override ``activate``; ``deactivate`` is optional."""

    name: str = ""
    version: str = "0.0.0"
    api_major: int = API_MAJOR  # the API major version the plugin was written for

    def activate(self, ctx: PluginContext) -> None:
        raise NotImplementedError

    def deactivate(self, ctx: PluginContext) -> None:  # noqa: B027 - optional hook
        pass
