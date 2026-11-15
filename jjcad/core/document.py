"""Document model: an ordered, replayable feature history.

A ``Document`` owns named parameters and a list of ``Feature`` objects.
``regenerate()`` replays the features in order, rebuilding every body from
scratch, starting from the ``base_bodies`` no feature makes (an opened STEP
model, chunk 6b item F9), which it never changes. Features never hold
geometry themselves; geometry lives in bodies that the regeneration produces.
"""

from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, ClassVar

from OCP.TopoDS import TopoDS_Shape

from jjcad.core.errors import INTERNAL, KERNEL, coded, error_of
from jjcad.core.naming import NameMap, carry_names, name_new_body
from jjcad.core.expressions import TEXT, quote_text, unit_kind
from jjcad.core.parameters import LENGTH, ModelParameter, ParameterTable, Resolved, evaluate_parameters, gone_names_in, resolved_words, used_names, value_expression
from jjcad.core.units import Unit
from jjcad.kernel.shapes import OpResult

log = logging.getLogger(__name__)
_D_NUMBER = re.compile(r"^d(\d+)$")
_BODY_NUMBER = re.compile(r"^Body(\d+)$")


class RegenError(RuntimeError):
    """A feature could not be rebuilt. The sentence names the feature and gives its cause's own words when the cause
    carries a code (``jjcad.core.errors``); a cause that carries none, the geometry kernel's above all, is said in a
    plain sentence and its text goes to ``detail`` and the log only (item E6a). The error's code, and what is at
    fault, are the cause's, with the feature first among the ids."""

    code = "regen.failed"

    def __init__(self, feature: Feature, cause: Exception) -> None:
        fault = error_of(cause)
        if fault.code == KERNEL:
            message = f"{feature.name} could not be rebuilt: the geometry kernel could not make its shape."
        elif fault.code == INTERNAL:
            message = f"{feature.name} could not be rebuilt: JJ CAD met a fault of its own. The log has the detail."
        else:
            message = f"{feature.name} ({feature.type_name}): {fault.message}"
        super().__init__(message)
        self.feature = feature
        self.cause = cause
        coded(self, fault.code, params=fault.params, ids=(feature.name, *fault.ids), fixes=fault.fixes, detail=fault.detail)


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
        # The replay starts from the bodies no feature makes (an opened STEP model, F9), so a step keeps them and a
        # sketch finds its face on them; a body a feature makes is numbered after theirs.
        self.bodies: dict[str, Body] = dict(document.base_bodies)
        # Sketch results by feature name (``core.sketch.SketchResult``); sketches
        # are not bodies (Phase 2).
        self.sketches: dict[str, Any] = {}
        self._body_counter = max((int(m.group(1)) for body_id in self.bodies if (m := _BODY_NUMBER.match(body_id))), default=0)

    def resolve(self, value: Any) -> float:
        """A feature parameter is a number or the name of a document parameter (its value in millimetres)."""
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return self.document.parameters.value(value)
            except KeyError:
                raise coded(KeyError(f"Unknown parameter {value!r}"), "feature.parameter.unknown", params=[value]) from None
        raise coded(TypeError(f"Cannot resolve {value!r} to a length"), "feature.refused")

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
            raise coded(KeyError(f"No body {body_id!r} exists at this point in the history"), "feature.body.missing", ids=[body_id]) from None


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

    def model_parameters(self) -> list[ModelParameter]:
        """The parameters this feature owns (a sketch's dimensions, reference 10.5); none by default."""
        return []

    def set_model_parameter(self, name: str, *, value: float | None = None, expr: str | None = None, comment: str | None = None,
                            new_name: str | None = None) -> None:
        """Write an evaluated value, a new expression, a comment or a new
        name (its ID stays) into one of this feature's model parameters,
        found by its name; ``KeyError`` when it has none by that name."""
        raise KeyError(name)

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
        self.parameters: ParameterTable = ParameterTable()  # user parameters, v2 records (core.parameters)
        self.parameter_errors: dict[str, str] = {}  # name -> why its expression did not evaluate (last regeneration)
        self.dimension_counter: int = 0  # d-numbers are unique across the document (chunk 3)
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
        # Those bodies: every regeneration starts from them (``RegenContext``), so a sketch on the model, its undo
        # or any other step keeps the model (chunk 6b item F9, decision 217 rule 1).
        self.base_bodies: dict[str, Body] = {}
        self.source: str | None = None  # the file the bodies came from
        self.open_message: str = ""  # what opening the file changed, for the status bar (decision 176; not saved)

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

    # -- parameters (reference 10.4, 10.5) ----------------------------------------
    def model_parameters(self) -> list[ModelParameter]:
        """Every feature's model parameters in history order (sketch dimensions ``d1``...)."""
        out: list[ModelParameter] = []
        for feature in self.features:
            out.extend(feature.model_parameters())
        return out

    def parameter_names(self) -> set[str]:
        return set(self.parameters) | {m.name for m in self.model_parameters()}

    def allocate_dimension_id(self) -> str:
        self.dimension_counter += 1
        return f"d{self.dimension_counter}"

    def note_dimension_ids(self) -> None:
        """Keep the counter ahead of every d-number a feature already carries
        (a loaded or added sketch), as an ID or as a name (a dimension renamed ``d7``)."""
        for m in self.model_parameters():
            for text in (m.dimension_id, m.name):
                match = _D_NUMBER.match(text)
                if match:
                    self.dimension_counter = max(self.dimension_counter, int(match.group(1)))

    def dimension_ids(self) -> set[str]:
        """Every sketch dimension's ID (a renamed one keeps its ID)."""
        return {m.dimension_id for m in self.model_parameters()}

    def evaluate_parameters(self) -> dict[str, str]:
        """Evaluate every expression in dependency order and write the
        values into the user parameters and the features' model parameters.
        Returns the errors by name (also kept in ``parameter_errors``); a
        parameter that fails keeps its last value."""
        model = self.model_parameters()
        values, errors = evaluate_parameters(self.parameters, model, self.display_unit)
        for name, record in self.parameters.items():
            if values[name] != record["value"]:
                record["value"] = values[name]
        by_feature: dict[str, Feature] = {f.name: f for f in self.features}
        for m in model:
            if not m.driven and values[m.name] != m.value:
                by_feature[m.feature].set_model_parameter(m.name, value=values[m.name])
        self.parameter_errors = errors
        return errors

    def resolve_names(self, gone: set[str], skip_feature: str = "") -> Resolved:
        """Decision 176 (item X16): every user parameter and driving dimension whose expression names one of ``gone``
        (dimensions an edit removed, or names a file uses but does not hold) is given its value instead, the
        geometry unchanged. Nothing changes here: the result holds the new params and table for the caller to apply
        (one undoable edit, or the file as it opens), the sketch ``skip_feature`` left out (its editor resolves its
        own working copy)."""
        out = Resolved()
        for name, record in self.parameters.items():
            used = gone_names_in(str(record["expr"]), gone)
            if used and name not in gone:
                kind = unit_kind(record.get("unit", LENGTH))
                if out.parameters is None:
                    out.parameters = self.parameters.copy()
                expr = quote_text(record["value"]) if kind == TEXT else value_expression(record["value"], kind, self.display_unit)
                out.parameters[name] = {**record, "expr": expr}
                out.dependents.append((name, used, record["value"], kind))
        for feature in self.features:
            if feature.name == skip_feature:
                continue
            changed = [(m, used) for m in feature.model_parameters() if not m.driven and m.name not in gone and (used := gone_names_in(m.expr, gone))]
            if not changed:
                continue
            old = feature.params
            for m, used in changed:
                feature.set_model_parameter(m.name, expr=value_expression(m.value, m.unit, self.display_unit))
                out.dependents.append((m.name, used, m.value, m.unit))
            out.features[feature.name] = feature.params
            feature.params = old
        return out

    def resolve_missing_names(self) -> str:
        """A file whose expressions name a dimension or parameter it does not hold (decision 176): each such
        expression takes its stored value as the file opens; the words for the status bar, "" when none was missing."""
        used: set[str] = set()
        for record in self.parameters.values():
            used |= used_names(str(record["expr"]))
        for m in self.model_parameters():
            if not m.driven:
                used |= used_names(m.expr)
        gone = used - self.parameter_names()
        if not gone:
            return ""
        resolved = self.resolve_names(gone)
        by_name = {f.name: f for f in self.features}
        for name, params in resolved.features.items():
            by_name[name].params = params
        if resolved.parameters is not None:
            self.parameters = resolved.parameters
        names = sorted(gone)
        what = f"{', '.join(names[:-1])} and {names[-1]}" if len(names) > 1 else names[0]
        return f"{what} {'are' if len(names) > 1 else 'is'} not in this design: {resolved_words(resolved.dependents, self.display_unit)}"

    # -- regeneration -----------------------------------------------------
    def regenerate(self) -> None:
        self.note_dimension_ids()
        self.evaluate_parameters()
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
            "parameters": {name: dict(record) for name, record in self.parameters.items()},
            "parameter_order": list(self.parameters),  # the file is written with sorted keys (schema 3)
            "dimension_counter": self.dimension_counter,
            "features": [f.serialize() for f in self.features],
        }

    def settings(self) -> dict[str, Any]:
        return {"display_unit": self.display_unit.value, "created": self.created}

    @classmethod
    def deserialize(cls, history: dict[str, Any], settings: dict[str, Any] | None = None) -> Document:
        from jjcad.core.registry import registry

        doc = cls()
        records = history.get("parameters", {})
        order = [name for name in history.get("parameter_order", []) if name in records]
        for name in order + [name for name in records if name not in order]:  # creation order, then anything the order list misses
            doc.parameters[name] = records[name]
        doc.dimension_counter = int(history.get("dimension_counter", 0))
        for data in history.get("features", []):
            feature_cls = registry.feature_type(data["type"])
            doc.features.append(feature_cls.deserialize(data))
        doc.note_dimension_ids()
        settings = settings or {}
        if "display_unit" in settings:
            doc.display_unit = Unit(settings["display_unit"])
        if "created" in settings:
            doc.created = settings["created"]
        return doc
