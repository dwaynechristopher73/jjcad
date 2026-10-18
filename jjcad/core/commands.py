"""Undoable document edits (command pattern, rule 8).

Every change to a document goes through ``UndoStack.push`` so it can be
undone and redone. Each command regenerates the document after applying or
reverting itself.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from jjcad.core.document import Document, Feature


class Command(ABC):
    label: str = "Edit"

    @abstractmethod
    def do(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...


class UndoStack:
    def __init__(self, limit: int = 200) -> None:
        self._undo: list[Command] = []
        self._redo: list[Command] = []
        self.limit = limit

    def push(self, command: Command) -> None:
        command.do()
        self._undo.append(command)
        del self._undo[: -self.limit]
        self._redo.clear()

    def undo(self) -> Command | None:
        if not self._undo:
            return None
        command = self._undo.pop()
        command.undo()
        self._redo.append(command)
        return command

    def redo(self) -> Command | None:
        if not self._redo:
            return None
        command = self._redo.pop()
        command.do()
        self._undo.append(command)
        return command

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo_label(self) -> str | None:
        return self._undo[-1].label if self._undo else None

    def labels(self) -> tuple[list[str], list[str]]:
        """The undo and redo stacks' labels, oldest first (the hands-on probe and tests)."""
        return [c.label for c in self._undo], [c.label for c in self._redo]

    def redo_label(self) -> str | None:
        return self._redo[-1].label if self._redo else None

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()


# ---------------------------------------------------------------------------
# Document commands
# ---------------------------------------------------------------------------


class AddFeature(Command):
    def __init__(self, document: Document, feature: Feature, index: int | None = None) -> None:
        self.document = document
        self.feature = feature
        self.index = index
        self.label = f"Add {feature.name}"

    def do(self) -> None:
        self.document.add_feature(self.feature, self.index)
        try:
            self.document.regenerate()
        except Exception:
            self.document.remove_feature(self.feature)
            self.document.regenerate()
            raise

    def undo(self) -> None:
        self.index = self.document.remove_feature(self.feature)
        self.document.regenerate()


class RemoveFeature(Command):
    def __init__(self, document: Document, feature: Feature) -> None:
        self.document = document
        self.feature = feature
        self.index = 0
        self.label = f"Remove {feature.name}"

    def do(self) -> None:
        self.index = self.document.remove_feature(self.feature)
        self.document.regenerate()

    def undo(self) -> None:
        self.document.add_feature(self.feature, self.index)
        self.document.regenerate()


class SetParameter(Command):
    """Set (or create) a named document parameter. ``value`` is in millimetres."""

    def __init__(self, document: Document, name: str, value: float) -> None:
        self.document = document
        self.name = name
        self.value = float(value)
        self.old: float | None = None
        self.label = f"Set {name}"

    def do(self) -> None:
        self.old = self.document.parameters.get(self.name)
        self.document.parameters[self.name] = self.value
        self.document.regenerate()

    def undo(self) -> None:
        if self.old is None:
            del self.document.parameters[self.name]
        else:
            self.document.parameters[self.name] = self.old
        self.document.regenerate()


class SetFeatureParams(Command):
    def __init__(self, document: Document, feature: Feature, params: dict[str, Any]) -> None:
        self.document = document
        self.feature = feature
        self.new = dict(params)
        self.old = dict(feature.params)
        self.label = f"Edit {feature.name}"

    def do(self) -> None:
        self.feature.params.update(self.new)
        self.document.regenerate()

    def undo(self) -> None:
        self.feature.params = dict(self.old)
        self.document.regenerate()


class SetSuppressed(Command):
    def __init__(self, document: Document, feature: Feature, suppressed: bool) -> None:
        self.document = document
        self.feature = feature
        self.new = suppressed
        self.old = feature.suppressed
        self.label = ("Suppress " if suppressed else "Unsuppress ") + feature.name

    def do(self) -> None:
        self.feature.suppressed = self.new
        self.document.regenerate()

    def undo(self) -> None:
        self.feature.suppressed = self.old
        self.document.regenerate()
