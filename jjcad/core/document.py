"""Document model: an ordered, replayable feature history.

A ``Document`` owns named parameters and a list of ``Feature`` objects.
``regenerate()`` replays the features in order, rebuilding every body from
scratch, starting from the ``base_bodies`` no feature makes (an opened STEP
model, chunk 6b item F9), which it never changes. Features never hold
geometry themselves; geometry lives in bodies that the regeneration produces.
"""

from __future__ import annotations

import json
import logging
import re
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, ClassVar

from OCP.TopoDS import TopoDS_Shape

from jjcad.core.errors import INTERNAL, KERNEL, coded, error_of
from jjcad.core.naming import NameMap, carry_names, name_new_body
from jjcad.core.expressions import TEXT, quote_text, unit_kind
from jjcad.core.parameters import LENGTH, ModelParameter, ParameterTable, Resolved, evaluate_parameters, gone_names_in, resolved_words, used_names, value_expression
from jjcad.core.units import Unit
from jjcad.kernel.shapes import OpResult

if TYPE_CHECKING:
    from jjcad.core.registry import Registry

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
    # A base body's alone (item E19): the label its faces are named under (``naming.name_imported_body``), which the
    # save keeps so the open names them the same again, and whether the import healed it to pass the geometry check.
    label: str = ""
    healed: bool = False
    # Its BREP as it was read (the import worker's file, the design's ``base/<id>.brep`` member): a base body never
    # changes, so a save and a recovery copy, which run on the window's thread, write these bytes again and ask the
    # kernel for none (item E19's review). Empty for a body made any other way, which is serialized when written.
    brep: bytes = field(default=b"", repr=False, compare=False)


@dataclass
class BaseGroup:
    """The bodies one opened file gave the design (item E19, Confirm row U123: a STEP file with several bodies is one
    group holding them all): the file's name and the ids of its bodies, which are in ``Document.base_bodies``."""

    source: str
    body_ids: list[str] = field(default_factory=list)


class RegenContext:
    """What a feature sees while executing."""

    def __init__(self, document: Document) -> None:
        self.document = document
        # The replay starts from the bodies no feature makes (an opened STEP model, F9), so a step keeps them and a
        # sketch finds its face on them; a body a feature makes is numbered after theirs.
        self.bodies: dict[str, Body] = dict(document.base_bodies)
        self._made: dict[int, int] = {}  # the feature (by identity) -> the bodies it has made in this regeneration
        # Sketch results by feature name (``core.sketch.SketchResult``); sketches
        # are not bodies (Phase 2).
        self.sketches: dict[str, Any] = {}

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
        """A body ``feature`` makes. Its id is the feature's own: given once, the first time the feature makes the
        body, saved with the feature and used again at every regeneration, so removing or suppressing an earlier
        feature leaves it as it was (item E2; the bodies were numbered again each time before, S49)."""
        made = self._made.get(id(feature), 0)
        self._made[id(feature)] = made + 1
        if made == len(feature.body_ids):
            feature.body_ids.append(self.document.allocate_body_id())
        body = Body(feature.body_ids[made], result.shape, name_new_body(feature.name, result), feature.name)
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
        self.body_ids: list[str] = []  # the ids of the bodies it makes, given once and saved with it (item E2)

    @abstractmethod
    def execute(self, ctx: RegenContext) -> None:
        """Build geometry into ``ctx.bodies``. Raise on failure."""

    def model_parameters(self) -> list[ModelParameter]:
        """The parameters this feature owns (a sketch's dimensions, reference 10.5); none by default."""
        return []

    def id_counters(self) -> dict[str, int]:
        """The highest number this feature has given to an id of its own, by prefix (a sketch's ``L``, ``K``...);
        none by default. The design keeps each as a mark that never goes back, an undo included
        (``Document.id_marks``, item E2)."""
        return {}

    def set_model_parameter(self, name: str, *, value: float | None = None, expr: str | None = None, comment: str | None = None,
                            new_name: str | None = None) -> None:
        """Write an evaluated value, a new expression, a comment or a new
        name (its ID stays) into one of this feature's model parameters,
        found by its name; ``KeyError`` when it has none by that name."""
        raise KeyError(name)

    def serialize(self) -> dict[str, Any]:
        data = {
            "type": self.type_name,
            "name": self.name,
            "suppressed": self.suppressed,
            "params": dict(self.params),
        }
        if self.body_ids:
            data["bodies"] = list(self.body_ids)
        return data

    @classmethod
    def deserialize(cls, data: dict[str, Any]) -> Feature:
        feature = cls(data["name"], data.get("params", {}))
        feature.suppressed = bool(data.get("suppressed", False))
        feature.body_ids = [str(body_id) for body_id in data.get("bodies", [])]
        return feature

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.name} {self.params}>"


class MissingFeature(Feature):
    """A saved feature of a type no loaded add-on provides (item E12): a placeholder that names the add-on it needs,
    is skipped by regeneration and is saved back as it was read, where before the whole open failed. Each type gets a
    class of its own (``missing_feature``), so ``type_name`` reads as the saved type everywhere."""

    type_name: ClassVar[str] = ""

    def __init__(self, name: str, params: dict[str, Any] | None = None, saved: dict[str, Any] | None = None) -> None:
        super().__init__(name, params)
        self.saved: dict[str, Any] = dict(saved or {})

    def execute(self, ctx: RegenContext) -> None:  # never called: ``Document.regenerate`` skips it
        return None

    def needs(self) -> str:
        """The add-on it needs, in words: its id and version as the feature was saved with them, or, from a file of
        schema 11 or before, the type it provides."""
        owner = self.saved.get("owner")
        if isinstance(owner, dict) and owner.get("addon"):
            version = str(owner.get("version", "")).strip()
            return f"the add-on {owner['addon']}{' ' + version if version else ''}"
        return f"the add-on that provides the feature type {self.type_name}"

    def serialize(self) -> dict[str, Any]:
        data = dict(self.saved)  # as it was read: only a change made to it here is written
        if self.name != data.get("name"):  # its own fields over the record's (item E24: a field the save did not write)
            data["name"] = self.name
        if self.body_ids != [str(body_id) for body_id in data.get("bodies", [])]:
            data["bodies"] = list(self.body_ids)
        if self.suppressed != bool(data.get("suppressed", False)):
            data["suppressed"] = self.suppressed
        if self.params != data.get("params", {}):  # values set through the API (SetFeatureParams) are kept, not lost
            data["params"] = dict(self.params)
        return data

    @classmethod
    def deserialize(cls, data: dict[str, Any]) -> Feature:
        feature = cls(str(data["name"]), data.get("params", {}), data)
        feature.suppressed = bool(data.get("suppressed", False))
        feature.body_ids = [str(body_id) for body_id in data.get("bodies", [])]
        return feature


_MISSING: dict[str, type[MissingFeature]] = {}


def missing_feature(data: dict[str, Any]) -> MissingFeature:
    """The placeholder for a saved feature whose type no loaded add-on provides (item E12)."""
    type_name = str(data.get("type", ""))
    cls = _MISSING.get(type_name)
    if cls is None:
        cls = _MISSING[type_name] = type(f"Missing{re.sub(r'[^0-9A-Za-z_]', '_', type_name)}Feature", (MissingFeature,), {"type_name": type_name})
    feature = cls.deserialize(data)
    assert isinstance(feature, MissingFeature)
    return feature


def _and(names: list[str]) -> str:
    return f"{', '.join(names[:-1])} and {names[-1]}" if len(names) > 1 else names[0]


def mentions(feature: Feature, tokens: set[str]) -> list[str]:
    """Which of ``tokens`` (feature names, body ids, parameter names) ``feature``'s values name, as whole words."""
    text = json.dumps(feature.params, default=str)  # no sorted keys: values of mixed key types would raise
    return sorted(token for token in tokens if re.search(rf"(?<![0-9A-Za-z_]){re.escape(token)}(?![0-9A-Za-z_])", text))


def reading_registry() -> Registry:
    """The registry a design file is read and written with: the process's own, where the launch loads the plug-ins
    (``jjcad.core.launch``). A session on another one would open every feature as a placeholder, so it refuses to open
    a file (``Session.open``, item E8d)."""
    from jjcad.core.registry import registry

    return registry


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
        self._feature_counter: dict[str, int] = {}  # the highest number given to a name of each type: saved, never lowered (item E2)
        self.body_counter: int = 0  # the highest number given to a body: saved, never lowered
        # The highest number each sketch has given to an id, by prefix (``{"Sketch1": {"L": 4}}``): kept here, outside the
        # params an undo puts back, and saved, so an id is never used twice in a design's life (item E2).
        self.id_marks: dict[str, dict[str, int]] = {}
        # The bodies no feature makes (an opened STEP model's): every regeneration starts from them (``RegenContext``),
        # so a sketch on the model, its undo or any other step keeps the model (chunk 6b item F9, decision 217 rule
        # 1). They are saved as members of their own with their record in the history, and are the truth for those
        # bodies, as a Fusion base feature's contents are not parametric (item E19, schema 13).
        self.base_bodies: dict[str, Body] = {}
        self.base_groups: list[BaseGroup] = []  # which opened file gave which of them, in the order they came
        # The file an unsaved design was made from by opening it (a STEP file): its name is the title until the
        # design has a file of its own. Not saved: a saved design's name is its file's.
        self.source: str | None = None
        self.open_message: str = ""  # what opening the file changed, for the status bar (decision 176; not saved)
        # The features the last regeneration left unbuilt because they are built on a placeholder's result (item E12):
        # name -> the names they wait on. Made again at every regeneration; not saved.
        self.waiting: dict[str, list[str]] = {}

    @property
    def view_only(self) -> bool:
        """Deprecated since API 1.39, removed at API 2 (architecture rule 7): always False. It was True for a STEP
        file opened for viewing, which could not be saved; since item E19 an opened STEP model is a design."""
        return False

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

    def note_feature_name(self, feature: Feature) -> None:
        """Keep the name counter ahead of a name given elsewhere (a feature added under a name of its own, a file)."""
        match = re.fullmatch(re.escape(feature.type_name) + r"(\d+)", feature.name)
        if match:
            self._feature_counter[feature.type_name] = max(self._feature_counter.get(feature.type_name, 0), int(match.group(1)))

    def allocate_body_id(self) -> str:
        """The next body id, never one given before: after every body no feature makes (an opened STEP model's)."""
        taken = [int(m.group(1)) for body_id in self.base_bodies if (m := _BODY_NUMBER.match(body_id))]
        self.body_counter = max([self.body_counter, *taken]) + 1
        return f"Body{self.body_counter}"

    def note_ids(self) -> None:
        """Raise each sketch's marks to the counters its params hold now; a mark never goes back."""
        for feature in self.features:
            counters = feature.id_counters()
            if counters:
                marks = self.id_marks.setdefault(feature.name, {})
                for prefix, number in counters.items():
                    marks[prefix] = max(marks.get(prefix, 0), int(number))

    def counters(self) -> dict[str, Any]:
        """The counters ids and names are given from, as a copy: for a preview or a failed transaction to put back
        (``restore_counters``), so what was never kept leaves no mark and the commit that follows a preview names
        what the preview named (item E3a)."""
        return {
            "feature": dict(self._feature_counter),
            "body": self.body_counter,
            "dimension": self.dimension_counter,
            "marks": {name: dict(marks) for name, marks in self.id_marks.items()},
        }

    def restore_counters(self, held: dict[str, Any]) -> None:
        """The counters as ``counters()`` held them. Only for steps that were taken back whole and never shown:
        an id a kept step has given is never given again (item E2)."""
        self._feature_counter = dict(held["feature"])
        self.body_counter = int(held["body"])
        self.dimension_counter = int(held["dimension"])
        self.id_marks = {name: dict(marks) for name, marks in held["marks"].items()}

    def add_feature(self, feature: Feature, index: int | None = None) -> None:
        self.note_feature_name(feature)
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
        """Replay the history. A placeholder (``MissingFeature``, item E12) is skipped; a later feature that fails and
        names a placeholder or its bodies, or a feature already waiting, in its values waits too (``waiting``): it is
        kept as it is and not built, so the design opens with what can be built. Any other failure raises
        ``RegenError`` as before."""
        self.note_dimension_ids()
        self.note_ids()
        self.evaluate_parameters()
        ctx = RegenContext(self)
        absent: dict[str, str] = {}  # a skipped feature's name or body id -> the skipped feature's name
        self.waiting = {}
        for feature in self.features:
            if feature.suppressed:
                continue
            if isinstance(feature, MissingFeature):
                absent.update({token: feature.name for token in (feature.name, *feature.body_ids)})
                continue
            try:
                feature.execute(ctx)
            except Exception as exc:  # noqa: BLE001 - every failure must be reported
                named = mentions(feature, set(absent)) if absent else []
                if named:
                    self.waiting[feature.name] = sorted({absent[token] for token in named})
                    absent.update({token: feature.name for token in (feature.name, *feature.body_ids)})
                    log.info("%s is not rebuilt: it is built on %s, which is not built (%s)", feature.name, ", ".join(self.waiting[feature.name]), exc)
                    continue
                log.error("Regeneration failed at %s: %s", feature.name, exc)
                self.bodies = ctx.bodies
                self.sketches = ctx.sketches
                raise RegenError(feature, exc) from exc
        self.bodies = ctx.bodies
        self.sketches = ctx.sketches

    def placeholders(self) -> list[MissingFeature]:
        """The features whose type no loaded add-on provides (item E12), in history order."""
        return [feature for feature in self.features if isinstance(feature, MissingFeature)]

    def unbuilt_readers(self, name: str) -> list[str]:
        """The placeholders and waiting features whose saved values read ``name`` (item E12's review, major 2): no
        regeneration runs them, so a parameter they read must not be deleted or renamed under them. Only the names an
        expression among the values uses count, never a key, and never a record's own ``id`` or ``name`` (a sketch's
        dimension renamed keeps its id; round 2's major 1)."""

        def reads(value: Any) -> bool:
            if isinstance(value, dict):
                return any(reads(v) for k, v in value.items() if k not in ("id", "name"))
            if isinstance(value, (list, tuple)):
                return any(reads(v) for v in value)
            return isinstance(value, str) and name in used_names(value)

        return [f.name for f in self.features if (isinstance(f, MissingFeature) or f.name in self.waiting) and reads(f.params)]

    def missing_words(self) -> str:
        """What the status bar says of the placeholders as a file opens (item E12): each, the add-on it needs and the
        features waiting on it; "" when there are none."""
        sentences = []
        for feature in self.placeholders():
            reached, waiting = {feature.name}, []
            for name, on in self.waiting.items():  # in history order: a feature waiting on one that waits on it too
                if reached & set(on):
                    reached.add(name)
                    waiting.append(name)
            one = len(waiting) == 1
            tail = f", and so {'is' if one else 'are'} {_and(waiting)}, which {'is' if one else 'are'} built on it" if waiting else ""
            sentences.append(f"{feature.name} needs {feature.needs()}, which is not loaded: it is kept as it was saved and not rebuilt{tail}.")
        return " ".join(sentences)

    # -- the design's own check (item E25) ------------------------------------------------------------------------------
    def check(self, built: bool = True) -> list[str]:
        """What is wrong inside the design, one plain sentence each; empty when nothing is (item E25, decision 358):
        each sketch's own check (``Sketch.check``, its sentences after the sketch's name), a feature name given twice,
        a body id or a d-number given twice or numbered past the counter it is given from (a sketch's own counts past the
        design's marks for it too), a number that is not finite among the
        parameters and the features' values, and, with ``built`` (after a regeneration), a feature that made a body
        the rebuilt design does not have. It changes nothing. The open calls it after its migrations, before the
        regeneration with ``built`` False and after it (``fileformat.load``); the property and deep tests after every
        step; the switch ``JJCAD_CHECKS`` after each commit, undo and redo (``Session``)."""
        from jjcad.core.sketch.check import not_finite
        from jjcad.core.sketch.model import Sketch

        out: list[str] = []
        names: set[str] = set()
        bodies: dict[str, str] = {}
        d_numbers: dict[str, str] = {}
        for feature in self.features:
            if feature.name in names:
                out.append(f"Two features are named {feature.name}.")
            names.add(feature.name)  # (a name past its type's counter is no fault: ``next_feature_name`` skips the names in use)
            for body_id in feature.body_ids:
                if body_id in bodies:
                    out.append(f"{body_id} is made by both {bodies[body_id]} and {feature.name}.")
                bodies.setdefault(body_id, feature.name)
                number = _BODY_NUMBER.match(body_id)
                if number and int(number.group(1)) > self.body_counter:
                    out.append(f"{feature.name}'s {body_id} is numbered past the highest body number the design has given ({self.body_counter}).")
            if isinstance(feature, MissingFeature):
                continue  # a placeholder's values are its add-on's: kept as read, never read here
            if feature.type_name != "Sketch":
                out += not_finite(feature.name, feature.params)
                continue
            try:
                sketch = Sketch.from_params(feature.params)
                said = [f"{feature.name}: {words}" for words in sketch.check()]
            except Exception as exc:  # noqa: BLE001 - whatever a malformed value raises: the sketch is named, not the design lost
                out.append(f"{feature.name} does not read: {exc}")
                continue
            out += said
            marks = self.id_marks.get(feature.name, {})
            for prefix, number in sketch.next_ids.items():
                if int(number) > int(marks.get(prefix, 0)):
                    out.append(f"{feature.name} has given {prefix} numbers up to {int(number)}, past the design's mark for it ({int(marks.get(prefix, 0))}), which an undo could then give again.")
            for dimension_id in sketch.dimensions:
                number = _D_NUMBER.match(dimension_id)
                if number is None:
                    continue
                if dimension_id in d_numbers:
                    out.append(f"{dimension_id} is a dimension of both {d_numbers[dimension_id]} and {feature.name}.")
                d_numbers.setdefault(dimension_id, feature.name)
                if int(number.group(1)) > self.dimension_counter:
                    out.append(f"{feature.name}'s {dimension_id} is numbered past the highest d-number the design has given ({self.dimension_counter}).")
        grouped = [body_id for group in self.base_groups for body_id in group.body_ids]  # the base bodies (item E19)
        for body_id in sorted(set(grouped)):
            if grouped.count(body_id) > 1:
                out.append(f"{body_id} is recorded twice among the bodies of the opened model.")
            if body_id in bodies:
                out.append(f"{body_id} is both a body of the opened model and made by {bodies[body_id]}.")
        if set(grouped) != set(self.base_bodies):
            out.append("The record of the opened model's bodies does not name the bodies the design holds.")
        for name, record in self.parameters.items():  # (a Text parameter's value is text, which holds no number)
            out += not_finite(f"The parameter {name}", {"value": record.get("value")})
        if built:
            for feature in self.features:
                if feature.suppressed or isinstance(feature, MissingFeature) or feature.name in self.waiting:
                    continue
                for body_id in feature.body_ids:
                    if body_id not in self.bodies:
                        out.append(f"{feature.name} makes {body_id}, which the rebuilt design does not have.")
        return out

    # -- serialization ----------------------------------------------------
    def serialize(self) -> dict[str, Any]:
        registry = reading_registry()
        for feature in self.features:  # a feature put in the list by hand: the counters are read as a load reads them,
            self.note_feature_name(feature)  # so a save of the loaded design is byte for byte the first save
        self.note_ids()
        features = []
        for feature in self.features:
            data = feature.serialize()
            owner = None if isinstance(feature, MissingFeature) else registry.feature_owner(feature.type_name)
            if owner is not None:  # the add-on and version that wrote it (schema 12, item E12); a placeholder keeps its own
                data["owner"] = owner
            features.append(data)
        return {
            "parameters": {name: dict(record) for name, record in self.parameters.items()},
            "parameter_order": list(self.parameters),  # the file is written with sorted keys (schema 3)
            "dimension_counter": self.dimension_counter,
            "features": features,
            # the bodies no feature makes, by the file that gave them (schema 13, item E19); their shapes are the
            # file's ``base/<id>.brep`` members
            "base": [
                {"source": group.source, "bodies": [{"id": body_id, "label": self.base_bodies[body_id].label, "healed": self.base_bodies[body_id].healed} for body_id in group.body_ids]}
                for group in self.base_groups
            ],
            # the counters that never go back (schema 11, item E2)
            "feature_counter": dict(self._feature_counter),
            "body_counter": self.body_counter,
            "id_marks": {name: dict(marks) for name, marks in self.id_marks.items()},
        }

    def settings(self) -> dict[str, Any]:
        return {"display_unit": self.display_unit.value, "created": self.created}

    def add_base_group(self, source: str, bodies: list[Body]) -> BaseGroup:
        """The bodies an opened file gave, as one group of base bodies (item E19). Each carries its label."""
        group = BaseGroup(str(source), [body.id for body in bodies])
        for body in bodies:
            self.base_bodies[body.id] = body
        self.base_groups.append(group)
        return group

    @classmethod
    def deserialize(cls, history: dict[str, Any], settings: dict[str, Any] | None = None, base: Callable[[str, str, str, bool], Body] | None = None) -> Document:
        """A design from its history. A feature whose type no loaded add-on provides becomes a placeholder
        (``missing_feature``, item E12) that keeps what was saved, where before the whole open failed. ``base``
        gives a base body from its record (the source's name, the id, the label, healed): the file's reader, which
        holds the shapes (``fileformat.load``); without it a history that records base bodies is refused, since
        nothing here can make them."""
        registry = reading_registry()
        doc = cls()
        groups = history.get("base", [])
        if groups and base is None:
            raise coded(ValueError("This design holds the bodies of an opened model, which are read from its file."), "file.format")
        unread = coded(ValueError("The record of the opened model's bodies does not read."), "file.check")  # a damaged file's, said plainly
        if not isinstance(groups, list):
            raise unread
        for group in groups:
            assert base is not None  # refused above when there is a group to read
            records = group.get("bodies", []) if isinstance(group, dict) else None
            if not isinstance(records, list) or not all(isinstance(record, dict) and isinstance(record.get("id"), str) for record in records):
                raise unread
            source = str(group.get("source", ""))
            doc.add_base_group(source, [base(source, record["id"], str(record.get("label", "")), bool(record.get("healed", False))) for record in records])
        records = history.get("parameters", {})
        order = [name for name in history.get("parameter_order", []) if name in records]
        for name in order + [name for name in records if name not in order]:  # creation order, then anything the order list misses
            doc.parameters[name] = records[name]
        doc.dimension_counter = int(history.get("dimension_counter", 0))
        doc._feature_counter = {str(k): int(v) for k, v in history.get("feature_counter", {}).items()}
        doc.body_counter = int(history.get("body_counter", 0))
        doc.id_marks = {str(name): {str(k): int(v) for k, v in marks.items()} for name, marks in history.get("id_marks", {}).items()}
        types = set(registry.feature_types())
        for data in history.get("features", []):
            if data["type"] in types:
                doc.features.append(registry.feature_type(data["type"]).deserialize(data))
            else:
                doc.features.append(missing_feature(data))
            doc.note_feature_name(doc.features[-1])
            for body_id in doc.features[-1].body_ids:  # a file whose counter is behind its bodies' ids
                if match := _BODY_NUMBER.match(body_id):
                    doc.body_counter = max(doc.body_counter, int(match.group(1)))
        doc.note_ids()
        doc.note_dimension_ids()
        settings = settings or {}
        if "display_unit" in settings:
            doc.display_unit = Unit(settings["display_unit"])
        if "created" in settings:
            doc.created = settings["created"]
        return doc
