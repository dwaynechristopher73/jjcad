"""Constraints and geometry named in plain English (Phase 2 chunk 3 item 5,
chunk 2 finding 5; no Qt).

A refusal, a status message or a loaded-sketch report never shows an
internal ID such as ``K13``: ``describe_constraints`` turns constraint IDs
into words from each constraint's type and what it sits on, relative to
the entities the user picked ("the Fix constraints on this line's two
ends", "the Horizontal constraint on the other line", "the Coincident
constraint joining this line's end to the circle"). Dimensions keep their
d-names with the value ("d1 (40 mm)"), since the name is what the user
types in expressions.

Naming the entities: a picked entity is "this line" when it is the only
picked one of its kind, else "the first line", "the second line"... in
pick order. An unpicked entity is "the circle" when the sketch has only
one of that kind, "the other line" when it is the only unpicked one of a
kind that was picked, and otherwise "the third line" by its place in the
sketch (the drawing order the Browser shows). With nothing picked (a
loaded sketch's report) every entity is counted in sketch order. A point
is its entity's "start", "end" or "centre" ("this line's end"); a point
entity is "the point".

``report_message`` is the plain-English line of a ``SolveReport``, built
here so the solver module and the editor (which knows the picks and the
document's display unit) word it the same way.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Dimension, Sketch

TYPE_NAMES = {
    "fix": "Fix", "horizontal": "Horizontal", "vertical": "Vertical", "coincident": "Coincident",
    "tangent": "Tangent", "equal": "Equal", "parallel": "Parallel", "perpendicular": "Perpendicular",
    "midpoint": "Midpoint", "concentric": "Concentric", "collinear": "Collinear", "symmetric": "Symmetry",
    # chunk 4: the composites and the ellipse's axis ends (spike C)
    "polygon": "Polygon", "slot_arc": "Slot", "ellipse_major": "Major axis", "ellipse_minor": "Minor axis",
    # chunk 5 item 5: the offset link (core.sketch.offset)
    "offset": "Offset",
    # chunk 5 item 7: the pattern composite (core.sketch.pattern)
    "pattern": "Pattern",
}
ROLE_NAMES = {"start": "start", "end": "end", "center": "centre"}
ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")

FormatLength = Callable[[float], str]


def default_format_length(value_mm: float) -> str:
    return f"{_number(value_mm)} mm"


def _number(value: float) -> str:
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _ordinal(index: int) -> str:
    return ORDINALS[index] if index < len(ORDINALS) else f"{index + 1}th"


def join_words(parts: Sequence[str]) -> str:
    """``"a"``, ``"a and b"``, ``"a, b and c"``."""
    parts = [p for p in parts if p]
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


class Namer:
    """Names the entities of one sketch for one message, relative to the picks."""

    def __init__(self, sketch: Sketch, picked: Sequence[str] = ()) -> None:
        self.sketch = sketch
        self.picked: list[str] = []
        for item in picked:
            entity_id = sketch.entity_of(item)
            if entity_id in sketch.entities and entity_id not in self.picked:
                self.picked.append(entity_id)

    def kind(self, entity_id: str) -> str:
        entity = self.sketch.entities[entity_id]
        return spec_of(entity).noun or entity.type

    def entity(self, entity_id: str) -> str:
        if self.sketch.is_axis(entity_id):
            return f"the {entity_id[-1].upper()} axis"
        if self.sketch.is_origin(entity_id):
            return "the sketch origin"
        if entity_id not in self.sketch.entities:
            return "geometry that is no longer in the sketch"
        kind = self.kind(entity_id)
        picked_of_kind = [p for p in self.picked if self.kind(p) == kind]
        all_of_kind = [e.id for e in self.sketch.entities.values() if self.kind(e.id) == kind]
        if entity_id in self.picked:
            if len(picked_of_kind) == 1:
                return f"this {kind}"
            return f"the {_ordinal(picked_of_kind.index(entity_id))} {kind}"
        if len(all_of_kind) == 1:
            return f"the {kind}"
        unpicked = [e for e in all_of_kind if e not in self.picked]
        if picked_of_kind and len(unpicked) == 1:
            return f"the other {kind}"
        return f"the {_ordinal(all_of_kind.index(entity_id))} {kind}"

    def ref(self, ref: str) -> str:
        """A point reference ("this line's end", "the circle's centre") or an entity."""
        entity_id, sep, role = ref.partition(".")
        if not sep or not role:
            return self.entity(entity_id)
        names = spec_of(self.sketch.entities[entity_id]).role_names if entity_id in self.sketch.entities else {}
        return f"{self.entity(entity_id)}'s {names.get(role) or ROLE_NAMES.get(role, role)}"

    def refs(self, refs: Sequence[str]) -> str:
        return join_words([self.ref(r) for r in refs])


def _type_name(type_name: str) -> str:
    return TYPE_NAMES.get(type_name, type_name.replace("_", " ").capitalize())


def _where(namer: Namer, type_name: str, refs: Sequence[str]) -> str:
    """What one constraint sits on, after "the X constraint"."""
    sketch = namer.sketch
    if type_name == "fix" or len(refs) == 1:
        return f"on {namer.refs(refs)}"
    if type_name in ("horizontal", "vertical"):
        line_id = _two_ends(sketch, list(refs))
        if line_id is not None:
            return f"between {namer.entity(line_id)}'s two ends"
        return f"between {namer.refs(refs)}"
    if type_name == "coincident" and len(refs) == 2:
        a, b = refs
        if not sketch.is_point_ref(a) or sketch.is_origin(a):
            a, b = b, a
        return f"joining {namer.ref(a)} to {namer.ref(b)}"
    if type_name == "midpoint" and len(refs) == 2:
        a, b = refs
        if not sketch.is_point_ref(a):
            a, b = b, a
        return f"putting {namer.ref(a)} at the middle of {namer.ref(b)}"
    if type_name == "offset" and refs:
        return f"between {namer.entity(refs[0])} and its offset copy"
    if type_name == "pattern" and refs:
        constraint = next((c for c in sketch.constraints.values() if c.type == "pattern" and c.refs == list(refs)), None)
        if constraint is not None:
            from jjcad.core.sketch.pattern import members

            seeds, copies, _extras = members(constraint)
            kind = "circular" if constraint.params.get("kind") == "circular" else "rectangular"
            return f"({kind}) tying {len(copies)} cop{'ies' if len(copies) != 1 else 'y'} to {namer.refs(seeds)}"
        return f"on {namer.refs(refs)}"
    if type_name == "symmetric" and len(refs) == 3:
        return f"mirroring {namer.ref(refs[0])} and {namer.ref(refs[1])} about {namer.ref(refs[2])}"
    if len(refs) == 2:
        return f"between {namer.ref(refs[0])} and {namer.ref(refs[1])}"
    return f"on {namer.refs(refs)}"


def _two_ends(sketch: Sketch, refs: list[str]) -> str | None:
    """``L1`` when ``refs`` are exactly the start and the end of one line or arc."""
    if len(refs) != 2 or not all(sketch.is_point_ref(r) for r in refs):
        return None
    entities = {sketch.entity_of(r) for r in refs}
    roles = {r.partition(".")[2] for r in refs}
    if len(entities) == 1 and roles == {"start", "end"}:
        return next(iter(entities))
    return None


def _fix_places(namer: Namer, refs: list[str]) -> str:
    """Where several Fix constraints sit, an entity's start and end folded into "its two ends"."""
    sketch = namer.sketch
    by_entity: dict[str, list[str]] = {}
    for ref in refs:
        by_entity.setdefault(sketch.entity_of(ref), []).append(ref)
    parts: list[str] = []
    for entity_id, group in by_entity.items():
        if _two_ends(sketch, group) is not None:
            parts.append(f"{namer.entity(entity_id)}'s two ends")
        else:
            parts.extend(namer.ref(r) for r in group)
    return join_words(parts)


def describe_dimension(dimension: Dimension, format_length: FormatLength | None = None) -> str:
    """``d1 (40 mm)``, ``d3 (90 deg)`` (an angle or an arc's sweep); a renamed dimension by its name (``side (40 mm)``)."""
    if dimension.unit == "deg":
        return f"{dimension.parameter_name} ({_number(dimension.value)} deg)"
    return f"{dimension.parameter_name} ({(format_length or default_format_length)(dimension.value)})"


def describe_constraints(sketch: Sketch, ids: Sequence[str], picked: Sequence[str] = (), format_length: FormatLength | None = None) -> str:
    """The constraints and dimensions ``ids`` in words, as one phrase.
    Constraints of one type are grouped ("the Fix constraints on this
    line's two ends"); dimensions keep their names with the value."""
    namer = Namer(sketch, picked)
    groups: dict[str, list[str]] = {}
    phrases: list[str] = []
    order: list[str] = []
    for cid in ids:
        if cid in sketch.constraints:
            type_name = sketch.constraints[cid].type
            if type_name not in groups:
                groups[type_name] = []
                order.append(type_name)
            groups[type_name].append(cid)
        elif cid in sketch.dimensions:
            order.append(cid)
    for key in order:
        if key in sketch.dimensions:
            phrases.append(describe_dimension(sketch.dimensions[key], format_length))
            continue
        members = groups[key]
        name = _type_name(key)
        if len(members) == 1:
            phrases.append(f"the {name} constraint {_where(namer, key, sketch.constraints[members[0]].refs)}")
            continue
        all_refs = [r for cid in members for r in sketch.constraints[cid].refs]
        if key == "fix":
            phrases.append(f"the {name} constraints on {_fix_places(namer, all_refs)}")
            continue
        places = [_where(namer, key, sketch.constraints[cid].refs) for cid in members]
        phrases.append(f"the {name} constraints {' and '.join(places)}")
    return join_words(phrases)


def describe_entities(sketch: Sketch, ids: Sequence[str], picked: Sequence[str] = ()) -> str:
    """Entities (or point references) in words: "this line and the circle"."""
    namer = Namer(sketch, picked)
    return join_words([namer.ref(i) for i in ids])


def describe_ref(sketch: Sketch, ref: str, picked: Sequence[str] = ()) -> str:
    return Namer(sketch, picked).ref(ref)


def conflict_words(sketch: Sketch, conflicting: Sequence[str], picked: Sequence[str] = (), format_length: FormatLength | None = None) -> str:
    """``d2 (45 mm) conflicts with d1 (40 mm)``; one culprit "cannot be satisfied"."""
    ids = list(conflicting)
    if len(ids) == 1:
        return f"{describe_constraints(sketch, ids, picked, format_length)} cannot be satisfied"
    *others, last = ids
    return f"{describe_constraints(sketch, [last], picked, format_length)} conflicts with {describe_constraints(sketch, others, picked, format_length)}"


def collapse_words(sketch: Sketch, degenerate: Sequence[str], closed: Sequence[str] = (), picked: Sequence[str] = ()) -> str:
    """What a degenerate solution does to its curves, after "would": "collapse this line to nothing", "close the arc
    into a full circle" for an arc whose two ends met (``SolveResult.closed``; item E27, S190 (2)), or both."""
    gone = [e for e in degenerate if e not in closed]
    shut = [e for e in degenerate if e in closed]
    parts = []
    if gone:
        parts.append(f"collapse {describe_entities(sketch, gone, picked)} to nothing")
    if shut:
        parts.append(f"close {describe_entities(sketch, shut, picked)} into {'a full circle' if len(shut) == 1 else 'full circles'}")
    return " and ".join(parts)


def report_message(
    sketch: Sketch, status: str, conflicting: Sequence[str], degenerate: Sequence[str], redundant: Sequence[str],
    picked: Sequence[str] = (), format_length: FormatLength | None = None, closed: Sequence[str] = (),
) -> str:
    """The plain-English line of a solve report (empty when nothing is wrong); ``closed`` the arcs among ``degenerate``
    whose ends met."""
    if status == "failed":
        if conflicting:
            return f"The sketch cannot be solved: {conflict_words(sketch, conflicting, picked, format_length)}. Delete or change one of them."
        return "The sketch cannot be solved from its current position."
    if status == "degenerate":
        return f"The solution would {collapse_words(sketch, degenerate, closed, picked)}; the change was not applied."
    if redundant:
        verb = "is" if len(redundant) == 1 else "are"
        words = describe_constraints(sketch, redundant, picked, format_length)
        return f"{words[:1].upper()}{words[1:]} {verb} already satisfied by the other constraints."
    return ""
