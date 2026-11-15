"""Handles (Phase 2.5 item E2): a typed, saved reference to something in a design, and its lookup.

A ``Handle`` is a kind and an id. Its text is the id as the design already writes it (``Body2``, ``F:Box1:top``,
``sketch:Sketch1``, ``L1``, ``L1.end``, ``d2``, ``origin``, ``axis:x``, ``profile:L1+L2+L3+L4``), so nothing that
holds ids as text changes: the selection, the state dump, a feature's saved references. What lives inside a sketch (an
entity, a point of one, a constraint, a dimension, a profile, the sketch's origin and its two axes) also names its
sketch, since ``L1`` is one line in each.

``resolve(document, handle)`` answers with a status and what was found:

* ``exact``: one thing, in ``entities``;
* ``several``: typed now and first answered in Phase 4, when a split face makes one name stand for two;
* ``suppressed``: its feature is in the design and suppressed;
* ``gone``: the design no longer holds it;
* ``invalid``: not a handle (an unknown kind, an id that does not read, something inside a sketch with no sketch
  named).

Every status but ``exact`` comes with its error object (``jjcad.core.errors``), coded ``handle.<status>``. As
SolidWorks' persistent reference answers Ok, Invalid, Suppressed or Deleted, and Inventor's key binds to "a specific
object, if there is a unique solution" (the SPEC's sources for item E2).

Inside a sketch an id's kind is what the sketch holds under it, never its spelling: ``Handle.parse`` can only guess
entity, constraint or dimension from the text (an add-on's entity type may take any prefix), so ``resolve`` looks the
id up in all three and ``Resolution.kind`` says which it found.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from jjcad.core.errors import CommandError

EXACT, SEVERAL, SUPPRESSED, GONE, INVALID = "exact", "several", "suppressed", "gone", "invalid"
STATUSES = (EXACT, SEVERAL, SUPPRESSED, GONE, INVALID)
CODES = {SEVERAL: "handle.several", SUPPRESSED: "handle.suppressed", GONE: "handle.gone", INVALID: "handle.invalid"}
ELEMENT_KINDS = {"F": "face", "E": "edge", "V": "vertex"}  # the prefix of an element's name
MEMBER_KINDS = ("entity", "constraint", "dimension")  # found by what the sketch holds under the id
SKETCH_KINDS = (*MEMBER_KINDS, "point", "profile", "origin", "axis")  # what lives inside a sketch
KINDS = ("body", "face", "edge", "vertex", "feature", "sketch", *SKETCH_KINDS)
ORIGIN = "origin"  # the sketch origin's reference (P20)
AXES = ("axis:x", "axis:y")  # the sketch's two axes, as constraints and dimensions refer to them
_BODY = re.compile(r"^Body\d+$")
_PLAIN = re.compile(r"^[^\s:.]+$")  # an id inside a sketch: no space, no colon, no dot


@dataclass(frozen=True)
class Handle:
    kind: str
    id: str
    sketch: str = ""  # the sketch's feature name, for what lives inside a sketch

    def __str__(self) -> str:
        return self.id

    @classmethod
    def parse(cls, text: Any, sketch: str = "") -> Handle | None:
        """The handle ``text`` names, or None when it is not one this module reads. With ``sketch``, an id that is
        no body's and no element's is read as something inside that sketch (``L1``, ``L1.end``, ``K3``, ``d2``,
        ``origin``, ``axis:x``, ``profile:...``); entity, constraint or dimension is a guess from the spelling, which
        ``resolve`` does not rely on."""
        if not isinstance(text, str) or not text or text != text.strip():
            return None
        prefix, sep, rest = text.partition(":")
        if sep and prefix in ELEMENT_KINDS:
            return cls(ELEMENT_KINDS[prefix], text) if rest else None
        if sep and prefix == "sketch":
            return cls("sketch", text) if rest else None
        if not sep and _BODY.match(text):
            return cls("body", text)
        if not sketch:
            return None
        if text == ORIGIN:
            return cls("origin", text, sketch)
        if sep and prefix == "axis":
            return cls("axis", text, sketch) if text in AXES else None
        if sep and prefix == "profile":
            return cls("profile", text, sketch) if rest else None
        if sep:
            return None
        entity, dot, role = text.partition(".")
        if dot:
            return cls("point", text, sketch) if _PLAIN.match(entity) and role else None
        if not _PLAIN.match(text):
            return None
        guess = "dimension" if re.fullmatch(r"d\d+", text) else "constraint" if re.fullmatch(r"K\d+", text) else "entity"
        return cls(guess, text, sketch)


@dataclass(frozen=True)
class Resolution:
    """What a handle's lookup found: ``entities`` holds one thing when ``status`` is ``exact`` (a body, an OCCT
    sub-shape, a feature, a sketch entity, a constraint, a dimension, a point's place, a profile's face, the sketch
    for its origin or an axis), several in Phase 4, none otherwise; ``kind`` is the kind of what was found (the
    handle's own, or the one the sketch holds the id under); ``error`` is None only when the status is ``exact``."""

    status: str
    entities: tuple[Any, ...] = ()
    error: CommandError | None = None
    kind: str = ""

    @property
    def found(self) -> bool:
        return self.status == EXACT


def _answer(status: str, handle: Any, words: str) -> Resolution:
    return Resolution(status, (), CommandError(CODES[status], words, ids=(str(handle),)))


def _feature(document: Any, name: str) -> Any:
    return next((feature for feature in document.features if feature.name == name), None)


def _owner_name(element_id: str) -> str:
    """The feature an element's name starts with: ``Box1`` of ``F:Box1:top`` and of ``E:Box1:front|Box1:top``."""
    return element_id.split(":", 2)[1] if element_id.count(":") >= 1 else ""


def resolve(document: Any, handle: Handle | str, sketch: str = "") -> Resolution:
    """Look ``handle`` up in ``document`` (the module's five answers). Text is parsed first, as something inside
    ``sketch`` when one is named."""
    if isinstance(handle, str):
        parsed = Handle.parse(handle, sketch)
        if parsed is None:
            return _answer(
                INVALID,
                handle,
                f"{handle or 'An empty id'} is not a handle: it names no body, face, edge, vertex or sketch"
                + ("" if sketch else ", and no sketch is named for it to be inside"),
            )
        handle = parsed
    if not isinstance(handle, Handle) or not isinstance(handle.id, str) or not handle.id:
        return _answer(INVALID, getattr(handle, "id", handle), "That is not a handle: a handle is a kind and an id")
    text, kind = handle.id, handle.kind
    if kind not in KINDS:
        return _answer(INVALID, text, f"{text} is not a handle: {kind} is not a kind of thing a design holds")
    if kind == "body":
        body = document.bodies.get(text)
        if body is not None:
            return Resolution(EXACT, (body,), None, kind)
        owner = next((feature for feature in document.features if text in feature.body_ids), None)
        if owner is not None and owner.suppressed:
            return _answer(SUPPRESSED, text, f"{text} is not built: {owner.name} is suppressed")
        return _answer(GONE, text, f"{text} is no longer in the design")
    if kind in ELEMENT_KINDS.values():
        for names in [body.names for body in document.bodies.values()] + [result.names for result in document.sketches.values()]:
            if text in names:
                return Resolution(EXACT, (names.shape_of(text),), None, kind)
        owner = _feature(document, _owner_name(text))
        if owner is not None and owner.suppressed:
            return _answer(SUPPRESSED, text, f"The {kind} is not built: {owner.name} is suppressed")
        return _answer(GONE, text, f"The {kind} is no longer in the design")
    if kind in ("sketch", "feature"):
        name = text.split(":", 1)[1] if kind == "sketch" else text
        feature = _feature(document, name)
        if feature is None:
            return _answer(GONE, text, f"{name} is no longer in the design")
        if feature.suppressed:
            return _answer(SUPPRESSED, text, f"{name} is suppressed")
        return Resolution(EXACT, (feature,), None, kind)
    return _in_sketch(document, handle)


def _in_sketch(document: Any, handle: Handle) -> Resolution:
    text, name, kind = handle.id, handle.sketch, handle.kind
    if not name:
        return _answer(INVALID, text, f"{text} is not a handle: what is inside a sketch must name its sketch")
    feature = _feature(document, name)
    if feature is None:
        return _answer(GONE, text, f"{text} is no longer in the design: there is no sketch {name}")
    if feature.suppressed:
        return _answer(SUPPRESSED, text, f"{text} is not built: {name} is suppressed")
    sketch_of = getattr(feature, "sketch", None)
    if not callable(sketch_of):
        return _answer(INVALID, text, f"{text} is not a handle: {name} is not a sketch")
    gone = _answer(GONE, text, f"{text} is no longer in {name}")
    if kind == "profile":
        result = document.sketches.get(name)
        key = text.split(":", 1)[1] if ":" in text else text
        if result is None or key not in result.profile_ids:
            return gone
        return Resolution(EXACT, (result.profiles[result.profile_ids.index(key)],), None, kind)
    if kind in ("origin", "axis"):
        if text != ORIGIN and text not in AXES:
            return _answer(INVALID, text, f"{text} is not a handle: a sketch has an origin and the axes x and y")
        return Resolution(EXACT, (feature,), None, kind)  # every sketch has them: the sketch itself is what is found
    model: Any = sketch_of()
    if kind in MEMBER_KINDS:
        for found, table in (("entity", model.entities), ("constraint", model.constraints), ("dimension", model.dimensions)):
            if text in table:
                return Resolution(EXACT, (table[text],), None, found)
        return gone
    entity = model.entities.get(text.split(".", 1)[0])
    if entity is None:
        return gone
    place = entity.points().get(text.split(".", 1)[1])
    return Resolution(EXACT, (place,), None, kind) if place is not None else gone
