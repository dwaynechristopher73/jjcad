"""Handles (Phase 2.5 item E2): a typed, saved reference to something in a design, and its lookup.

A ``Handle`` is a kind and an id. Its text is the id as the design already writes it (``Body2``, ``F:Box1:top``,
``sketch:Sketch1``, ``L1``, ``L1.end``, ``d2``, ``profile:L1+L2+L3+L4``), so nothing that holds ids as text changes:
the selection, the state dump, a feature's saved references. What lives inside a sketch (an entity, a point of one, a
constraint, a dimension, a profile) also names its sketch, since ``L1`` is one line in each.

``resolve(document, handle)`` answers with a status and what was found:

* ``exact``: one thing, in ``entities``;
* ``several``: typed now and first answered in Phase 4, when a split face makes one name stand for two;
* ``suppressed``: its feature is in the design and suppressed;
* ``gone``: the design no longer holds it;
* ``invalid``: not a handle (an unknown kind, an id that does not read).

Every status but ``exact`` comes with its error object (``jjcad.core.errors``), coded ``handle.<status>``. As
SolidWorks' persistent reference answers Ok, Invalid, Suppressed or Deleted, and Inventor's key binds to "a specific
object, if there is a unique solution" (the SPEC's sources for item E2).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from jjcad.core.errors import CommandError

EXACT, SEVERAL, SUPPRESSED, GONE, INVALID = "exact", "several", "suppressed", "gone", "invalid"
STATUSES = (EXACT, SEVERAL, SUPPRESSED, GONE, INVALID)
ELEMENT_KINDS = {"F": "face", "E": "edge", "V": "vertex"}  # the prefix of an element's name
SKETCH_KINDS = ("entity", "point", "constraint", "dimension", "profile")  # what lives inside a sketch
KINDS = ("body", "face", "edge", "vertex", "feature", "sketch", *SKETCH_KINDS)
_BODY = re.compile(r"^Body\d+$")
_SKETCH_ID = re.compile(r"^[A-Za-z]+\d+$")


@dataclass(frozen=True)
class Handle:
    kind: str
    id: str
    sketch: str = ""  # the sketch's feature name, for what lives inside a sketch

    def __str__(self) -> str:
        return self.id

    @classmethod
    def parse(cls, text: Any, sketch: str = "") -> Handle | None:
        """The handle ``text`` names, or None when it is not one this module reads. With ``sketch``, the id is read
        as something inside that sketch (``L1``, ``L1.end``, ``K3``, ``d2``, ``profile:...``)."""
        if not isinstance(text, str) or not text or text != text.strip():
            return None
        prefix, sep, rest = text.partition(":")
        if sep and prefix in ELEMENT_KINDS:
            return cls(ELEMENT_KINDS[prefix], text) if rest else None
        if sep and prefix == "sketch":
            return cls("sketch", text) if rest else None
        if sketch:
            if sep and prefix == "profile":
                return cls("profile", text, sketch) if rest else None
            if sep:
                return None
            entity, dot, role = text.partition(".")
            if dot:
                return cls("point", text, sketch) if _SKETCH_ID.match(entity) and role else None
            if not _SKETCH_ID.match(text):
                return None
            return cls("dimension" if text[0] == "d" else "constraint" if text[0] == "K" else "entity", text, sketch)
        if not sep and _BODY.match(text):
            return cls("body", text)
        return None


@dataclass(frozen=True)
class Resolution:
    """What a handle's lookup found: ``entities`` holds one thing when ``status`` is ``exact`` (a body, an OCCT
    sub-shape, a feature, a sketch entity, a constraint, a dimension, a point's place, a profile's face), several in
    Phase 4, none otherwise; ``error`` is None only when the status is ``exact``."""

    status: str
    entities: tuple[Any, ...] = ()
    error: CommandError | None = None

    @property
    def found(self) -> bool:
        return self.status == EXACT


CODES = {SEVERAL: "handle.several", SUPPRESSED: "handle.suppressed", GONE: "handle.gone", INVALID: "handle.invalid"}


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
            return _answer(INVALID, handle, f"{handle!r} is not a handle: it names no body, face, edge, vertex or sketch")
        handle = parsed
    if not isinstance(handle, Handle) or handle.kind not in KINDS or not handle.id:
        return _answer(INVALID, getattr(handle, "id", handle), f"{handle!r} is not a handle")
    text = handle.id
    if handle.kind == "body":
        body = document.bodies.get(text)
        if body is not None:
            return Resolution(EXACT, (body,))
        owner = next((feature for feature in document.features if text in feature.body_ids), None)
        if owner is not None and owner.suppressed:
            return _answer(SUPPRESSED, text, f"{text} is not built: {owner.name} is suppressed")
        return _answer(GONE, text, f"{text} is no longer in the design")
    if handle.kind in ELEMENT_KINDS.values():
        for names in [body.names for body in document.bodies.values()] + [result.names for result in document.sketches.values()]:
            if text in names:
                return Resolution(EXACT, (names.shape_of(text),))
        owner = _feature(document, _owner_name(text))
        if owner is not None and owner.suppressed:
            return _answer(SUPPRESSED, text, f"The {handle.kind} is not built: {owner.name} is suppressed")
        return _answer(GONE, text, f"The {handle.kind} is no longer in the design")
    if handle.kind in ("sketch", "feature"):
        name = text.split(":", 1)[1] if handle.kind == "sketch" else text
        feature = _feature(document, name)
        if feature is None:
            return _answer(GONE, text, f"{name} is no longer in the design")
        if feature.suppressed:
            return _answer(SUPPRESSED, text, f"{name} is suppressed")
        return Resolution(EXACT, (feature,))
    return _in_sketch(document, handle)


def _in_sketch(document: Any, handle: Handle) -> Resolution:
    text, name = handle.id, handle.sketch
    feature = _feature(document, name)
    if not name or feature is None:
        return _answer(GONE, text, f"{text} is no longer in the design: there is no sketch {name or 'named'}")
    if feature.suppressed:
        return _answer(SUPPRESSED, text, f"{text} is not built: {name} is suppressed")
    gone = _answer(GONE, text, f"{text} is no longer in {name}")
    if handle.kind == "profile":
        result = document.sketches.get(name)
        key = text.split(":", 1)[1] if ":" in text else text
        if result is None or key not in result.profile_ids:
            return gone
        return Resolution(EXACT, (result.profiles[result.profile_ids.index(key)],))
    sketch_of = getattr(feature, "sketch", None)
    if not callable(sketch_of):
        return _answer(INVALID, text, f"{name} is not a sketch")
    model: Any = sketch_of()
    if handle.kind == "entity":
        return Resolution(EXACT, (model.entities[text],)) if text in model.entities else gone
    if handle.kind == "constraint":
        return Resolution(EXACT, (model.constraints[text],)) if text in model.constraints else gone
    if handle.kind == "dimension":
        return Resolution(EXACT, (model.dimensions[text],)) if text in model.dimensions else gone
    entity = model.entities.get(text.split(".", 1)[0])
    if entity is None:
        return gone
    place = entity.points().get(text.split(".", 1)[1])
    return Resolution(EXACT, (place,)) if place is not None else gone
