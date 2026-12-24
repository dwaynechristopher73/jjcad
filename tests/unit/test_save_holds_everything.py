"""Nothing in the design is left out of the save (Phase 2.5 item E24, decision 356).

Two tests:

- (a) ``test_every_field_of_the_model_is_written_by_the_save_and_read_back_by_the_open`` reads the model's own fields
  (the document, each feature type, the sketch, each sketch entity kind, each constraint kind and each dimension kind)
  from a made object of each, changes one field at a time, saves the design with ``fileformat.save``, opens it with
  ``fileformat.load`` and reads the field back. A field the save does not write, or the open does not read back, fails
  the test by its name, unless ``NOT_SAVED`` lists it with its reason (a cache, a value made again on open). A kind with
  no made object here fails too, so a new feature type, entity, constraint or dimension kind cannot go unchecked.
- (b) ``test_a_design_made_with_every_kind_has_the_state_dump_it_was_saved_with`` makes a design with every command
  the registry holds (its example, from the example's own start, as the hostile walk of E23 starts it) and with the
  few kinds no example makes (``RECIPES``), saves it, opens it in a new session and compares the state dump, the model's
  bodies and each sketch as its editor shows it. Every feature type, entity, constraint and dimension kind must be made
  by one of them.

Every file is written inside the test's own temporary folder (invariant 7).
"""

from __future__ import annotations

import enum
import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from jjcad.core import fileformat
from jjcad.core.document import BaseGroup, Body, Document, Feature, missing_feature
from jjcad.core.naming import name_imported_body
from jjcad.core.sketch.check import CONSTRAINT_COUNTS, DIMENSION_COUNTS
from jjcad.core.sketch import splines
from jjcad.core.sketch.curve_types import make_spline
from jjcad.core.sketch.entity_types import known_types
from jjcad.core.sketch.model import DIMENSION_TYPES, LINETYPES, Entity, Sketch
from jjcad.kernel.topo import volume
from jjcad.solver.backend import GEOMETRIC_TYPES

# ---------------------------------------------------------------------------------------------------------------------
# (a) every field of the model
# ---------------------------------------------------------------------------------------------------------------------

# The fields the save does not write, each with its reason: (holder, field) for every kind of the holder, or
# (holder, field, kinds) for those kinds only. Anything else that is not written or not read back fails the test, and
# an entry here that no longer needs to be (the field is gone, or saved after all) fails it too.
NOT_SAVED: dict[tuple, str] = {
    ("document", "path"): "where the design's file is: the open sets it from the file it reads",
    ("document", "open_message"): "what opening the file changed, for the status bar: made by the open (decision 176, item E12)",
    ("document", "parameter_errors"): "why an expression did not evaluate: made again by the regeneration the open runs",
    ("document", "waiting"): "the features a placeholder keeps unbuilt: made again by the regeneration the open runs (item E12)",
    ("document", "bodies"): "the built bodies: made again by the regeneration the open runs; the BREP members are only their cache",
    ("document", "sketches"): "each sketch's built result: made again by the regeneration the open runs",
    ("document", "source"): "the file an unsaved design was made from by opening it, its title until it has a file of its own: a saved design's name is its file's (item E19)",
    ("feature:Sketch", "_solve_cache"): "the last good solve, kept to skip the probe on a value-only change: a cache, made again at the first solve",
    ("feature:Sketch", "last_solve_was_value_only"): "how the last solve ran, for its tests: made again at every solve",
    ("feature:Sketch", "proven"): "each piece's last proven solve (item E14b): a cache, made again by the solves after the open",
    ("feature:Sketch", "_built"): "the last regeneration's result, whose faces the next keeps where nothing changed (item E14b): a cache",
    ("feature:Sketch", "_built_from"): "the params and the plane the last build was made from (item E14e's round 1): a cache, made again by the open's build",
    ("feature:Sketch", "_before"): "a large sketch's build before its last, so an undo or a redo of the step between builds nothing (item E28): a cache",
    ("feature:Sketch", "given"): "the window's hand-over for one parameter command's run (item E14e): None at every other time, a save's included",
    ("sketch", "length_unit"): "the design's unit while the sketch is edited: the editor sets it from the design's own, which is saved",
    ("dimension", "quadrant", tuple(t for t in DIMENSION_TYPES if t != "angle")): (
        "which of the four angles between two lines an angle measures: only an angle has them, so only an angle's is written"
    ),
}

SUFFIX = "_e24"
CHOICES: dict[str, tuple[str, ...]] = {  # a string field read against a list: the next one in it
    "linetype": LINETYPES,
    "kind": ("origin", "face"),
    "unit": ("mm", "in", "deg"),
}


def changed(value: Any, key: str = "") -> Any:
    """``value`` changed so that it can be told from what it was and from its default, the way its key reads it: a
    flag turned over, a number moved, a text lengthened (an expression put in brackets, so it names nothing new), a
    point moved, each member of a list or a mapping changed, an empty mapping given a key, a choice moved to the next."""
    if key == "refs":  # references must name what the sketch holds: the same ones the other way round, or the other line
        return list(reversed(value)) if len(value) > 1 else [value[0].replace("L1", "L2") if "L1" in value[0] else value[0].replace("L2", "L1")]
    if key == "expr":
        return f"({value})"
    if key == "params" and isinstance(value, dict):  # a feature's or a constraint's settings, kept whole: given a key
        return {**value, "e24": [1.5, "two", True]}  # (a changed kind or count would make a design E25's check refuses)
    if key == "saved":  # a placeholder's record as read: what its add-on wrote and no loaded type reads must come back
        return {**value, "from_its_addon_e24": [1, "two"]}  # (its name, params, flag and bodies are fields of their own)
    if value is None:  # a field the made object leaves unset (a design's path before its first save): given a text
        return "e24"
    if isinstance(value, BaseGroup):  # the file that gave the base bodies (item E19): another name, the same bodies
        return BaseGroup(value.source + SUFFIX, list(value.body_ids))
    if isinstance(value, Body):  # a base body: another shape under another label, healed turned over
        return base_body(value.id, 7.0, value.label + SUFFIX, not value.healed, value.created_by)
    if isinstance(value, bool):
        return not value
    if isinstance(value, enum.Enum):
        members = list(type(value))
        return members[(members.index(value) + 1) % len(members)]
    if isinstance(value, int):
        return value + 3
    if isinstance(value, float):
        return value + 0.375
    if isinstance(value, str):
        if key in CHOICES:
            choices = CHOICES[key]
            return choices[(choices.index(value) + 1) % len(choices)] if value in choices else choices[0]
        return value + SUFFIX
    if isinstance(value, tuple):
        return tuple(changed(v, key) for v in value)
    if isinstance(value, list):
        if not value:
            raise AssertionError(f"{key} is an empty list in the made object: make it with a member so a change shows")
        return [changed(v, key) for v in value]
    if isinstance(value, dict):
        if not value:
            return {"e24": 1}
        inner = {k: v if v == [] else changed(v, k) for k, v in value.items()}  # a member that is an empty list stays so
        return inner if type(value) is dict else type(value)(inner)
    from jjcad.core.sketch.solve import ProvenPieces, _Proof

    if isinstance(value, ProvenPieces):  # a sketch feature's proven pieces (item E14b): given one proof more
        out = ProvenPieces()
        out.put(b"e24", _Proof(3, (), (), None, True, {}, False))
        return out
    raise AssertionError(f"{key} holds a {type(value).__name__}, which this test cannot change: teach changed() its kind")


def base_body(body_id: str, side: float, label: str, healed: bool, created_by: str) -> Body:
    """A base body as an opened STEP model's is made (item E19): a box, its faces named from its label."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox

    shape = BRepPrimAPI_MakeBox(side, 2 * side, 3 * side).Shape()
    return Body(body_id, shape, name_imported_body(label, shape), created_by=created_by, label=label, healed=healed)


MADE_AT = "2026-11-22T12:00:00+00:00"  # every made design's creation time: two made a second apart save alike


def new_document() -> Document:
    """An empty design with the made creation time (``Document()`` takes the clock's, to the second)."""
    document = Document()
    document.created = MADE_AT
    return document


def same(a: Any, b: Any) -> bool:
    """Equal as JSON holds them (``jjcad.core.state``'s rule): a flag is not the number 1, while 1 and 1.0 are one number."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(v, b[k]) for k, v in a.items())
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    numbers = isinstance(a, (int, float)) and isinstance(b, (int, float))
    return a == b and (numbers or type(a) is type(b))


def plain(value: Any) -> Any:
    """A value as JSON would hold it, for comparing what was made with what was read back."""
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, BaseGroup):
        return {"source": value.source, "body_ids": list(value.body_ids)}
    if isinstance(value, Body):  # what a base body is: its shape (by its volume and its faces' names) and its record
        return {"id": value.id, "label": value.label, "healed": value.healed, "created_by": value.created_by, "volume": round(volume(value.shape), 6), "faces": value.names.ids("face")}
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value


def fields_of(holder: Any) -> list[str]:
    """The model's own fields of a made object: what it holds as itself (its instance dictionary)."""
    return sorted(vars(holder))


# -- the made objects: one of each kind ---------------------------------------------------------------------------


def made_entity(sketch: Sketch, kind: str) -> Entity:
    """A made entity of ``kind``, its values away from their defaults. A kind with no maker here fails the test."""
    makers: dict[str, Callable[[], Entity]] = {
        "point": lambda: sketch.add_point((1.5, 2.5)),
        "line": lambda: sketch.add_line((1.0, 2.0), (31.0, 7.0)),
        "circle": lambda: sketch.add_circle((4.0, 5.0), 6.5),
        "arc": lambda: sketch.add_arc((4.0, 5.0), 6.5, 0.25, 2.0),
        "ellipse": lambda: sketch.add_ellipse((4.0, 5.0), 9.0, 4.0, 0.3),
        "ellipse_arc": lambda: sketch.add_ellipse_arc((4.0, 5.0), 9.0, 4.0, 0.3, 0.5, 2.5),
        "spline": lambda: make_spline(sketch, [(0.0, 0.0), (10.0, 6.0), (20.0, -3.0), (30.0, 2.0)]),
        "bspline": lambda: sketch.add_bspline([(0.0, 0.0), (5.0, 8.0), (10.0, 0.0)], [0.0, 1.0], [3, 3], 2),
        "text": lambda: sketch.add_text((1.0, 2.0), (21.0, 9.0), "JJ", {"height": 6.0, "bold": True}),
    }
    if kind not in makers:
        raise LookupError(f"the entity kind {kind} has no made example in E24's test (made_entity): add one")
    return makers[kind]()


def two_lines() -> Sketch:
    sketch = Sketch()
    sketch.add_line((0.0, 0.0), (20.0, 0.0))
    sketch.add_line((0.0, 5.0), (20.0, 15.0))
    return sketch


def constraint_members(kind: str) -> tuple[list[str], dict[str, Any]]:
    """Members of ``two_lines`` for a constraint of ``kind``, as many as the kind takes (``Sketch.check``'s counts,
    item E25), and the settings a pattern needs."""
    if kind == "pattern":  # a circular pattern of L1 round L2's end, one copy (L2)
        return ["L1", "L2", "L2.end"], {"kind": "circular", "seeds": 1, "instances": [1], "center": "L2.end"}
    pool = ["L1.start", "L2.end", "L1", "L2", "L1.end"]
    count = 4 if kind == "polygon" else CONSTRAINT_COUNTS.get(kind, (2,))[0]
    return pool[:count], {}


def made_feature(kind: str) -> Feature:
    """A made feature of a registered ``kind`` (or ``MissingFeature``, a placeholder), its values set."""
    from jjcad.core.registry import registry

    if kind == "Missing":
        return missing_feature(
            {
                "type": "Spacer",
                "name": "Spacer1",
                "params": {"gap": 2.0},
                "suppressed": False,
                "bodies": ["Body4"],
                "owner": {"addon": "spacers", "version": "1.0.0"},
            }
        )
    params: dict[str, dict[str, Any]] = {
        "Box": {"length": 40.0, "width": "W", "height": 10.0},
        "Fillet": {"body": "Body1", "edges": ["E:Box1:1", "E:Box1:2"], "radius": 2.0},
        "Sketch": two_lines().to_params(),
    }
    if kind not in params:
        raise LookupError(f"the feature type {kind} has no made example in E24's test (made_feature): add one")
    feature = registry.feature_type(kind)(f"{kind}1", params[kind])
    feature.body_ids = ["Body1"]
    return feature


def made_document() -> Document:
    """A design with a parameter, a box, a sketch, a base body (an opened STEP model's, item E19) and each counter moved
    off its start."""
    document = new_document()
    document.add_base_group("plate.step", [base_body("Body9", 5.0, "plate", False, "import:plate.step")])
    document.parameters["W"] = {"expr": "20 mm", "value": 20.0, "unit": "mm", "comment": "width"}
    document.add_feature(made_feature("Box"))
    sketch = made_feature("Sketch")
    sketch.body_ids = []
    document.add_feature(sketch)
    document.dimension_counter = 4
    document.body_counter = 1
    document.note_ids()
    return document


# -- a probe: one field of one made object, changed, saved and read back ----------------------------------------------


class Probe:
    """One field of one kind: ``make(change)`` makes the design with that field changed (or as made, given None) and
    returns it; ``read(document)`` finds the same object in an opened design."""

    def __init__(self, holder: str, kind: str, field: str, make: Callable[[bool], tuple[Document, Any]], read: Callable[[Document], Any]) -> None:
        self.holder, self.kind, self.field, self.make, self.read = holder, kind, field, make, read

    @property
    def name(self) -> str:
        return f"{self.holder}{':' + self.kind if self.kind else ''}.{self.field}"


def _document_probes() -> list[Probe]:
    probes = []
    for field in fields_of(made_document()):
        if field == "features":
            continue  # each feature is a holder of its own below

        def make(change: bool, field=field):
            document = made_document()
            value = getattr(document, field)
            if change:
                value = changed(value, field)
                setattr(document, field, value)
            return document, value

        probes.append(Probe("document", "", field, make, lambda document, field=field: getattr(document, field)))
    return probes


def _feature_probes(kinds: list[str]) -> list[Probe]:
    probes = []
    for kind in [*kinds, "Missing"]:
        for field in fields_of(made_feature(kind)):

            def make(change: bool, kind=kind, field=field):
                document = new_document()
                feature = made_feature(kind)
                value = getattr(feature, field)
                if change:
                    value = changed(value, field)
                    setattr(feature, field, value)
                document.add_feature(feature)
                return document, value

            probes.append(Probe("feature", kind, field, make, lambda document, field=field: getattr(document.features[0], field)))
    return probes


def _sketch_document(sketch: Sketch) -> Document:
    document = new_document()
    document.add_feature(made_feature("Sketch"))
    document.features[0].params = sketch.to_params()
    document.features[0].body_ids = []
    return document


def _opened_sketch(document: Document) -> Sketch:
    return Sketch.from_params(document.features[0].params)


CURVE_FORM = ("closed", "degree", "knots", "mults", "params")  # a spline's numbers that must fit one another


def another_form(member: Any, field: str) -> Any:
    """A spline's ``field`` changed with the numbers that must fit it: another sound curve's (item E29's rule,
    ``splines.misfit``, has the open refuse a design whose spline has one of them changed alone). ``field``'s new value."""
    from jjcad.core.sketch.curve_types import raise_fit_knot

    if member.type == "bspline":
        member.knots, member.mults, member.degree = [0.0, 1.0, 2.0], [2, 1, 2], 1
    elif field == "closed":
        other = make_spline(Sketch(), member.fit, closed=True)
        member.closed, member.params, member.knots, member.mults, member.poles = True, other.params, other.knots, other.mults, other.poles
    elif field == "degree":
        curve = splines.curve2d(member.poles, member.knots, member.mults, member.degree)
        curve.IncreaseDegree(4)
        member.degree, member.mults = 4, [curve.Multiplicity(i) for i in range(1, curve.NbKnots() + 1)]
        member.poles = [(curve.Pole(i).X(), curve.Pole(i).Y()) for i in range(1, curve.NbPoles() + 1)]
    elif field == "mults":
        assert raise_fit_knot(member, 1)
    else:  # the same curve run through at another speed
        member.knots, member.params = [1.5 * k for k in member.knots], [1.5 * u for u in member.params]
    return getattr(member, field)


def _member_probes() -> list[Probe]:
    """The sketch's own fields, and each entity, constraint and dimension kind's."""
    probes = []
    for field in fields_of(two_lines()):
        if field in ("entities", "constraints", "dimensions"):
            continue  # their members are holders of their own below

        def make(change: bool, field=field):
            sketch = two_lines()
            value = getattr(sketch, field)
            if change:
                value = changed(value, field)
                setattr(sketch, field, value)
            return _sketch_document(sketch), value

        probes.append(Probe("sketch", "", field, make, lambda document, field=field: getattr(_opened_sketch(document), field)))

    def member_probes(holder: str, kind: str, made: Callable[[], tuple[Sketch, Any]], table: str) -> None:
        sketch, member = made()
        for field in fields_of(member):
            if field == "type":
                continue  # the kind itself: read back by every probe of the kind (``test_..._read_back`` compares it)

            def make(change: bool, made=made, field=field):
                sketch, member = made()
                value = getattr(member, field)
                if change and member.type in ("spline", "bspline") and field in CURVE_FORM:
                    before, value = value, another_form(member, field)
                    assert plain(value) != plain(before), field
                elif change:
                    value = changed(value, field)
                    setattr(member, field, value)
                return _sketch_document(sketch), value

            def read(document, table=table, field=field, kind=kind):
                members = list(getattr(_opened_sketch(document), table).values())
                assert members[-1].type == kind, f"a {kind} opened as a {members[-1].type}"
                return getattr(members[-1], field)

            probes.append(Probe(holder, kind, field, make, read))

    for kind in known_types():

        def entity(kind=kind):
            sketch = Sketch()
            return sketch, made_entity(sketch, kind)

        member_probes("entity", kind, entity, "entities")
    for kind in GEOMETRIC_TYPES:

        def constraint(kind=kind):
            sketch = two_lines()
            refs, params = constraint_members(kind)
            return sketch, sketch.add_constraint(kind, refs, params=params)

        member_probes("constraint", kind, constraint, "constraints")
    for kind in DIMENSION_TYPES:

        def dimension(kind=kind):
            sketch = two_lines()
            refs = ["L1"] if DIMENSION_COUNTS[kind][0] == 1 else ["L1.start", "L2.end"]
            return sketch, sketch.add_dimension(kind, refs, 12.5, expr="12.5", comment="made")

        member_probes("dimension", kind, dimension, "dimensions")
    return probes


def _written(document: Document) -> str:
    """What the save writes of a design's history and settings, as text, and of its base bodies (their members)."""
    base = {body_id: fileformat.shape_to_brep(body.shape).hex() for body_id, body in document.base_bodies.items()}
    return json.dumps({"history": document.serialize(), "settings": document.settings(), "base": base}, sort_keys=True, default=repr)


def _listed(probe: Probe) -> str | None:
    for key, reason in NOT_SAVED.items():
        holder = key[0]
        if (holder == probe.holder or holder == f"{probe.holder}:{probe.kind}") and key[1] == probe.field and (len(key) == 2 or probe.kind in key[2]):
            return reason
    return None


@pytest.fixture
def builtins():
    from jjcad.core.plugins import PluginManager
    from jjcad.core.registry import registry

    registry.clear()
    manager = PluginManager(registry)
    manager.discover_builtin()
    yield registry
    manager.unload_all()
    registry.clear()


def check_field(probe: Probe, folder: Path) -> str:
    """ "" when the field is saved and read back; else the sentence saying which step loses it."""
    as_made, _ = probe.make(False)
    document, value = probe.make(True)
    path = folder / f"{probe.name.replace(':', '-')}.jjcad"
    try:
        fileformat.save(document, path)
    except Exception as exc:  # noqa: BLE001 - a listed cache given a value it never holds may not save at all
        return f"{probe.name}: the save fails on it ({type(exc).__name__}: {exc})"
    if _written(document) == _written(as_made):
        return f"{probe.name}: the save does not write it"
    try:
        opened = fileformat.load(path, regenerate=False)
        back = probe.read(opened)
    except Exception as exc:  # noqa: BLE001 - an open that fails on the changed field is this test's finding
        return f"{probe.name}: the open fails on it ({type(exc).__name__}: {exc})"
    if not same(plain(back), plain(value)):
        return f"{probe.name}: the open does not read it back ({plain(value)!r} saved, {plain(back)!r} read)"
    return ""


def all_probes(registry: Any) -> list[Probe]:
    return [*_document_probes(), *_feature_probes(registry.feature_types()), *_member_probes()]


def test_every_field_of_the_model_is_written_by_the_save_and_read_back_by_the_open(builtins, tmp_path):
    probes = all_probes(builtins)
    lost, unneeded = [], []
    for probe in probes:
        words = check_field(probe, tmp_path)
        reason = _listed(probe)
        if words and reason is None:
            lost.append(words)
        elif words and reason is not None and not (words.endswith("the save does not write it") or ": the save fails on it (" in words):
            lost.append(f"{words}; it is listed as not saved ({reason}), yet the save writes it")
        elif not words and reason is not None:
            unneeded.append(f"{probe.name} is listed as not saved ({reason}), yet it is saved and read back: take it off NOT_SAVED")
    named = {(p.holder, p.field) for p in probes} | {(f"{p.holder}:{p.kind}", p.field) for p in probes}
    gone = [f"{key[0]}.{key[1]} is listed in NOT_SAVED but the model has no such field" for key in NOT_SAVED if (key[0], key[1]) not in named]
    print(f"E24 (a): {len(probes)} fields of {len({(p.holder, p.kind) for p in probes})} kinds checked; {len(NOT_SAVED)} listed as not saved")
    assert not lost + unneeded + gone, "\n".join(lost + unneeded + gone)


def test_every_kind_the_registry_holds_has_a_made_example(builtins):
    """A feature type, an entity kind (an add-on's too) or a constraint or dimension kind with no made object here
    would go unchecked by the test above: it fails here by its name."""
    missing = []
    for kind in builtins.feature_types():
        try:
            made_feature(kind)
        except LookupError as exc:
            missing.append(str(exc))
    for kind in known_types():
        try:
            made_entity(Sketch(), kind)
        except LookupError as exc:
            missing.append(str(exc))
    assert not missing, "\n".join(missing)
    assert set(GEOMETRIC_TYPES) >= {"coincident", "pattern", "offset"} and len(DIMENSION_TYPES) == 8


def test_a_new_field_on_a_made_entity_that_the_save_does_not_write_is_named(builtins, tmp_path, monkeypatch):
    """The check itself (E24's failing test first, kept): a line given a field its ``to_dict`` does not write is named
    as not written, and one its reader drops as not read back."""
    from jjcad.core.sketch import model

    original = model.Line.__init__

    def with_weight(self, *args, **kwargs):
        original(self, *args, **kwargs)
        self.weight = 1.0

    monkeypatch.setattr(model.Line, "__init__", with_weight)
    words = [check_field(p, tmp_path) for p in _member_probes() if p.holder == "entity" and p.kind == "line" and p.field == "weight"]
    assert words == ["entity:line.weight: the save does not write it"]
    monkeypatch.setattr(
        model.Line, "to_dict", lambda self: {**model.Entity.to_dict(self), "start": list(self.start), "end": list(self.end), "weight": self.weight}
    )
    words = [check_field(p, tmp_path) for p in _member_probes() if p.holder == "entity" and p.kind == "line" and p.field == "weight"]
    assert words and words[0].startswith("entity:line.weight: the open does not read it back (1.375 saved, 1.0 read)"), words


def test_the_changes_the_probes_make_are_changes():
    for value, key in (
        (True, ""),
        (2, ""),
        (0.5, ""),
        ("a", ""),
        ("mm", "unit"),
        ("normal", "linetype"),
        ((1.0, 2.0), ""),
        ([1, 2], ""),
        ({}, ""),
        ({"a": 1.0}, ""),
        (["L1.start", "L2.end"], "refs"),
        ("40", "expr"),
    ):
        assert plain(changed(value, key)) != plain(value), (value, key)
    assert math.isfinite(changed(1e300, ""))


# ---------------------------------------------------------------------------------------------------------------------
# (b) every kind made, saved and reopened: the same state dump
# ---------------------------------------------------------------------------------------------------------------------

SKETCH = [["sketch.create", {"plane": "XY"}]]
LINE = ["sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, 10.0]}]}]
# The kinds no command's example makes, each made by the commands a user would run.
RECIPES: dict[str, list[list[Any]]] = {
    "an elliptical arc (an ellipse broken by a line)": [
        *SKETCH,
        ["sketch.ellipse", {"points": [{"at": [0.0, 0.0]}, {"at": [10.0, 0.0]}, {"at": [0.0, 5.0]}]}],
        ["sketch.line", {"points": [{"at": [0.0, -10.0]}, {"at": [0.0, 10.0]}]}],
        ["sketch.break", {"curves": ["E1"]}],
    ],
    "a horizontal and a vertical dimension": [
        *SKETCH,
        LINE,
        ["sketch.dimension", {"type": "distance_x", "refs": ["L1.start", "L1.end"]}],
        ["sketch.dimension", {"type": "distance_y", "refs": ["L1.start", "L1.end"], "value": "12"}],
    ],
    "an angle dimension": [
        *SKETCH,
        LINE,
        ["sketch.line", {"points": [{"at": [0.0, 0.0]}, {"at": [20.0, -4.0]}]}],
        ["sketch.dimension", {"type": "angle", "refs": ["L1", "L2"], "quadrant": 2}],
    ],
    "a diameter dimension": [
        *SKETCH,
        ["sketch.circle", {"points": [{"at": [0.0, 0.0]}, {"at": [5.0, 0.0]}]}],
        ["sketch.dimension", {"type": "diameter", "refs": ["C1"], "driven": True}],
    ],
    "an arc's angle typed as it is drawn (a sweep dimension)": [
        *SKETCH,
        ["sketch.arc.center", {"points": [{"at": [0.0, 0.0]}, {"at": [10.0, 0.0]}], "sweep": 90.0, "values": {"angle": "75"}}],
    ],
}


def comparable(session: Any) -> dict[str, Any]:
    """The state dump with the model's bodies, each sketch's part as its editor shows it and the design as a save holds
    it, less what a save and an open change by design: the path, the changed mark and the undo list."""
    from jjcad.api import state_dump

    dump = state_dump(session, model=True)
    dump["document"].pop("path")
    dump["document"].pop("modified")
    dump.pop("undo")
    history = session.document.serialize()
    sketches = {}
    for feature in list(session.document.features):
        if feature.type_name == "Sketch":
            done = session.execute("sketch.edit", {"sketch": feature.name})
            assert done.ok, done.error
            sketches[feature.name] = state_dump(session)["sketch"]
            assert session.execute("sketch.finish", {}).ok
    dump["sketches"] = sketches
    dump["saved"] = json.loads(json.dumps(history, sort_keys=True, default=repr))
    return dump


def designs(registry: Any, folder: Path):
    """Each design to save: (what made it, its session), from every command's example that runs with no window and
    from each of ``RECIPES``."""
    from jjcad.core.session import Session
    from tests import hostile

    for spec in registry.commands():
        example = spec.example if isinstance(spec.example, dict) else None
        if not example:
            continue
        here = folder / spec.id.replace(".", "_")
        here.mkdir()
        session = hostile.start(registry, spec, str(here))
        # every example that runs is saved, whatever it changed: a change judged by the saved form would hide the very
        # field the save leaves out (a suppressed flag not written left Suppress's design looking unchanged)
        if session.execute(spec.id, hostile.filled(example.get("params") or {}, str(here))).ok:
            yield spec.id, session
    for words, steps in RECIPES.items():
        session = Session(registry)
        for step, values in steps:
            done = session.execute(step, values)
            assert done.ok, f"{words}: {step} {values} was refused: {done.error}"
        yield words, session


def kinds_of(document: Document) -> set[str]:
    out = set()
    for feature in document.features:
        out.add(f"feature {feature.type_name}")
        if feature.type_name == "Sketch":
            out |= {f"entity {e['type']}" for e in feature.params.get("entities", [])}
            out |= {f"constraint {c['type']}" for c in feature.params.get("constraints", [])}
            out |= {f"dimension {d['type']}" for d in feature.params.get("dimensions", [])}
    return out


def test_a_design_made_with_every_kind_has_the_state_dump_it_was_saved_with(builtins, tmp_path):
    from jjcad.core.session import Session
    from jjcad.core.state import diff

    made: set[str] = set()
    differ, count = [], 0
    for words, session in designs(builtins, tmp_path):
        if session.mode == "sketch":
            assert session.execute("sketch.finish", {}).ok
        made |= kinds_of(session.document)
        before = comparable(session)
        path = tmp_path / f"design{count}.jjcad"
        count += 1
        session.save(path)
        opened = Session(builtins)
        opened.open(path)
        after = comparable(opened)
        places = diff(before, after)  # ``jjcad.core.state``'s comparison: a flag is not the number 1
        if any(places.values()):
            differ.append(f"{words}: {', '.join(places['changed'] + places['added'] + places['removed'])[:600]}")
    wanted = {f"feature {kind}" for kind in builtins.feature_types()} | {f"entity {kind}" for kind in known_types()}
    wanted |= {f"constraint {kind}" for kind in GEOMETRIC_TYPES} | {f"dimension {kind}" for kind in DIMENSION_TYPES}
    print(f"E24 (b): {count} designs saved and reopened; {len(made & wanted)} of {len(wanted)} kinds made")
    assert not differ, "a reopened design's dump differs from the one saved:\n" + "\n".join(differ)
    assert not wanted - made, f"no design here makes {', '.join(sorted(wanted - made))}: add a recipe to RECIPES"
