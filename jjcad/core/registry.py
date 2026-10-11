"""Registry of feature types and commands.

Everything that can appear in a history or a toolbar is registered here,
always by an *owner* (a plugin name), so unloading a plugin removes exactly
what it added. Built-in tools go through this registry too (rule 2).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from jjcad.core.document import Feature


@dataclass(frozen=True)
class CommandSpec:
    id: str
    label: str
    callback: Callable[..., Any]
    category: str = "General"
    owner: str = ""


class RegistryError(KeyError):
    pass


class Registry:
    def __init__(self) -> None:
        self._features: dict[str, tuple[type[Feature], str]] = {}
        self._commands: dict[str, CommandSpec] = {}

    # -- features ---------------------------------------------------------
    def register_feature(self, feature_cls: type[Feature], owner: str) -> None:
        type_name = getattr(feature_cls, "type_name", None)
        if not type_name:
            raise ValueError(f"{feature_cls.__name__} has no type_name")
        if type_name in self._features and self._features[type_name][1] != owner:
            raise ValueError(
                f"Feature type {type_name!r} already registered by {self._features[type_name][1]!r}"
            )
        self._features[type_name] = (feature_cls, owner)

    def feature_type(self, type_name: str) -> type[Feature]:
        try:
            return self._features[type_name][0]
        except KeyError:
            raise RegistryError(
                f"Unknown feature type {type_name!r}; is the plugin that provides it loaded?"
            ) from None

    def feature_types(self) -> list[str]:
        return sorted(self._features)

    # -- commands ---------------------------------------------------------
    def register_command(self, spec: CommandSpec) -> None:
        if spec.id in self._commands and self._commands[spec.id].owner != spec.owner:
            raise ValueError(
                f"Command {spec.id!r} already registered by {self._commands[spec.id].owner!r}"
            )
        self._commands[spec.id] = spec

    def command(self, command_id: str) -> CommandSpec:
        try:
            return self._commands[command_id]
        except KeyError:
            raise RegistryError(f"Unknown command {command_id!r}") from None

    def commands(self, category: str | None = None) -> list[CommandSpec]:
        specs = sorted(self._commands.values(), key=lambda s: s.id)
        return [s for s in specs if category is None or s.category == category]

    def run_command(self, command_id: str, *args: Any, **kwargs: Any) -> Any:
        return self.command(command_id).callback(*args, **kwargs)

    # -- ownership --------------------------------------------------------
    def unregister_owner(self, owner: str) -> None:
        self._features = {k: v for k, v in self._features.items() if v[1] != owner}
        self._commands = {k: v for k, v in self._commands.items() if v.owner != owner}

    def owners(self) -> set[str]:
        return {v[1] for v in self._features.values()} | {c.owner for c in self._commands.values()}

    def clear(self) -> None:
        self._features.clear()
        self._commands.clear()


registry = Registry()
