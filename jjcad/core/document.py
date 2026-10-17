"""Document model: an ordered, replayable feature history.

A ``Document`` owns named parameters and a list of ``Feature`` objects.
``regenerate()`` replays the features in order, rebuilding every body from
scratch. Features never hold geometry themselves; geometry lives in bodies
that the regeneration produces.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, ClassVar

from OCP.TopoDS import TopoDS_Shape

from jjcad.core.naming import NameMap, carry_names, name_new_body
from jjcad.core.units import Unit
from jjcad.kernel.shapes import OpResult

log = logging.getLogger(__name__)


class RegenError(RuntimeError):
    def __init__(self, feature: Feature, cause: Exception) -> None:
        super().__init__(f"{feature.name} ({feature.type_name}): {cause}")
        self.feature = feature
        self.cause = cause


@dataclass
class Body:
    id: str
    shape: TopoDS_Shape
    names: NameMap = field(default_factory=NameMap)
    created_by: str = ""


class RegenContext:
    """What a feature sees while executing."""

    def __init__(self, document: Document) -> None:
        self.document = document
        self.bodies: dict[str, Body] = {}
        # Sketch results by feature name (``core.sketch.SketchResult``); sketches
        # are not bodies (Phase 2).
        self.sketches: dict[str, Any] = {}
        self._body_counter = 0

    def resolve(self, value: Any) -> float:
        """A feature parameter is a number or the name of a document parameter."""
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(self.document.parameters[value])
            except KeyError:
                raise KeyError(f"Unknown parameter {value!r}") from None
        raise TypeError(f"Cannot resolve {value!r} to a length")

    def new_body(self, feature: Feature, result: OpResult) -> Body:
        self._body_counter += 1
        body = Body(f"Body{self._body_counter}", result.shape, name_new_body(feature.name, result), feature.name)
        self.bodies[body.id] = body
        return body

    def replace_body(self, body_id: str, feature: Feature, result: OpResult, consumed: list[str]) -> Body:
        old = self.body(body_id)
        names = carry_names(feature.name, old.shape, old.names, result, consumed)
        new = Body(old.id, result.shape, names, old.created_by)
        self.bodies[body_id] = new
        return new

    def body(self, body_id: str) -> Body:
        try:
            return self.bodies[body_id]
        except KeyError:
            raise KeyError(f"No body {body_id!r} exists at this point in the history") from None


class Feature(ABC):
    """One step in the history. Subclasses are registered through the plugin API."""

    type_name: ClassVar[str]

    def __init__(self, name: str, params: dict[str, Any] | None = None) -> None:
        self.name = name
        self.params: dict[str, Any] = dict(params or {})
        self.suppressed = False

    @abstractmethod
    def execute(self, ctx: RegenContext) -> None:
        """Build geometry into ``ctx.bodies``. Raise on failure."""

    def serialize(self) -> dict[str, Any]:
        return {
            "type": self.type_name,
            "name": self.name,
            "suppressed": self.suppressed,
            "params": dict(self.params),
        }

    @classmethod
    def deserialize(cls, data: dict[str, Any]) -> Feature:
        feature = cls(data["name"], data.get("params", {}))
        feature.suppressed = bool(data.get("suppressed", False))
        return feature

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.name} {self.params}>"


class Document:
    def __init__(self) -> None:
        self.parameters: dict[str, float] = {}
        self.features: list[Feature] = []
        self.display_unit: Unit = Unit.MM
        self.created: str = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        self.path: str | None = None
        self.bodies: dict[str, Body] = {}
        self.sketches: dict[str, Any] = {}  # feature name -> SketchResult after regeneration
        self._feature_counter: dict[str, int] = {}
        # A view-only document shows imported bodies that are not in the
        # history (a STEP opened for viewing). It cannot be saved: its
        # bodies would not survive a reload, which regenerates the history.
        self.view_only: bool = False
        self.source: str | None = None  # the file the bodies came from

    # -- editing (prefer going through core.commands so it is undoable) -----
    def next_feature_name(self, type_name: str) -> str:
        used = {f.name for f in self.features}
        n = self._feature_counter.get(type_name, 0)
        while True:
            n += 1
            name = f"{type_name}{n}"
            if name not in used:
                self._feature_counter[type_name] = n
                return name

    def add_feature(self, feature: Feature, index: int | None = None) -> None:
        if index is None:
            self.features.append(feature)
        else:
            self.features.insert(index, feature)

    def remove_feature(self, feature: Feature) -> int:
        index = self.features.index(feature)
        del self.features[index]
        return index

    # -- regeneration -----------------------------------------------------
    def regenerate(self) -> None:
        ctx = RegenContext(self)
        for feature in self.features:
            if feature.suppressed:
                continue
            try:
                feature.execute(ctx)
            except Exception as exc:  # noqa: BLE001 - every failure must be reported
                log.error("Regeneration failed at %s: %s", feature.name, exc)
                self.bodies = ctx.bodies
                self.sketches = ctx.sketches
                raise RegenError(feature, exc) from exc
        self.bodies = ctx.bodies
        self.sketches = ctx.sketches

    # -- serialization ----------------------------------------------------
    def serialize(self) -> dict[str, Any]:
        return {
            "parameters": dict(self.parameters),
            "features": [f.serialize() for f in self.features],
        }

    def settings(self) -> dict[str, Any]:
        return {"display_unit": self.display_unit.value, "created": self.created}

    @classmethod
    def deserialize(cls, history: dict[str, Any], settings: dict[str, Any] | None = None) -> Document:
        from jjcad.core.registry import registry

        doc = cls()
        doc.parameters = {k: float(v) for k, v in history.get("parameters", {}).items()}
        for data in history.get("features", []):
            feature_cls = registry.feature_type(data["type"])
            doc.features.append(feature_cls.deserialize(data))
        settings = settings or {}
        if "display_unit" in settings:
            doc.display_unit = Unit(settings["display_unit"])
        if "created" in settings:
            doc.created = settings["created"]
        return doc
