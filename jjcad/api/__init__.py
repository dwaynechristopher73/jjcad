"""JJ CAD public plugin API, version 1.0.0.

This is the only module plugins import. Built-in modules use it too, which
keeps the API honest: if a built-in tool needs something this module lacks,
the API is extended rather than bypassed.

A plugin is a package (or module) that defines a ``Plugin`` subclass, or a
module-level ``PLUGIN`` instance. The loader calls ``activate`` with a
``PluginContext`` through which the plugin registers feature types and
commands; ``deactivate`` is called before unload and everything the plugin
registered is removed automatically.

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
from jjcad.core.registry import CommandSpec, Registry
from jjcad.core.units import Unit, format_length, from_mm, parse_length, to_mm
from jjcad.kernel import shapes
from jjcad.kernel.shapes import OpResult
from jjcad.kernel.validate import InvalidGeometryError, validate

API_VERSION = "1.0.0"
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
    "CommandSpec",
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
    ) -> None:
        self._registry.register_command(
            CommandSpec(command_id, label, callback, category, owner=self.plugin_name)
        )


class Plugin:
    """Base class for plugins. Override ``activate``; ``deactivate`` is optional."""

    name: str = ""
    version: str = "0.0.0"
    api_major: int = API_MAJOR  # the API major version the plugin was written for

    def activate(self, ctx: PluginContext) -> None:
        raise NotImplementedError

    def deactivate(self, ctx: PluginContext) -> None:  # noqa: B027 - optional hook
        pass
