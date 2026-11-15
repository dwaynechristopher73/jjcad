"""Selection helpers shared by core, the viewer and the UI (no Qt).

A selection is a list of IDs: stable element IDs (``F:``, ``E:``, ``V:``
prefixed, see ``core.naming``) or body IDs (``Body1``). The viewer keeps
its OCCT selection in step with ``Session.selection`` in both directions.

``SELECTION_KINDS`` are the kinds a selection filter may allow. The filter
is API for now (``Session.view.set_selection_filter``); a toolbar control
for it comes when a command needs it.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from jjcad.core.handles import EXACT, SUPPRESSED, Handle, resolve
from jjcad.core.naming import EDGE, FACE, VERTEX

SELECTION_KINDS = ("face", "edge", "vertex", "body")
DEFAULT_FILTER = frozenset(("face", "edge", "vertex"))
_PREFIX_KIND = {FACE: "face", EDGE: "edge", VERTEX: "vertex"}
SKETCH_ROW = "sketch:"  # the Browser's row of a sketch (``plugins.shell.browser.SKETCH_PREFIX``)
# A selection's words name each kind as Autodesk's Measure reference names the selection types ("Vertex", "Edge",
# "Face", "Body"; chunk 6b item F7, decision 208); a Browser sketch row is a "Sketch", which no Autodesk page names
# in a readout (Confirm row U94).
TYPE_NAMES = {"face": ("Face", "Faces"), "edge": ("Edge", "Edges"), "vertex": ("Vertex", "Vertices"), "body": ("Body", "Bodies"), "sketch": ("Sketch", "Sketches")}
MIXED = "objects"  # a selection of more than one type (U94)
# Inside a sketch (``SketchEditor.kind_of``): Autodesk's Sketch Point, Sketch Line, Sketch Arc, Sketch Fit Point Spline
# and Sketch Profile; the rest after Fusion's own object names, which no readout of Autodesk's shows (U94).
SKETCH_TYPE_NAMES = {
    "point": ("Sketch Point", "Sketch Points"),
    "line": ("Sketch Line", "Sketch Lines"),
    "arc": ("Sketch Arc", "Sketch Arcs"),
    "circle": ("Sketch Circle", "Sketch Circles"),
    "ellipse": ("Sketch Ellipse", "Sketch Ellipses"),
    "ellipse_arc": ("Sketch Elliptical Arc", "Sketch Elliptical Arcs"),
    "spline": ("Sketch Fit Point Spline", "Sketch Fit Point Splines"),
    "bspline": ("Sketch Control Point Spline", "Sketch Control Point Splines"),
    "text": ("Sketch Text", "Sketch Texts"),
    "profile": ("Sketch Profile", "Sketch Profiles"),
    "dimension": ("Sketch Dimension", "Sketch Dimensions"),
    "constraint": ("Constraint", "Constraints"),
}


def sketch_type_name(kind: str, noun: str = "") -> tuple[str, str]:
    """U94's form for a sketch entity type the table lacks (an add-on's, API 1.9): ``Sketch <Noun>``, from the type's
    own noun when it has one (``slot`` -> ``Sketch Slot``, ``Sketch Slots``)."""
    word = " ".join(part.capitalize() for part in (noun or kind.replace("_", " ")).split())
    return (f"Sketch {word}", f"Sketch {_plural(word)}")


def _plural(word: str) -> str:
    """English's regular plural: Boxes, Arches, Polylines, Bodies (a consonant's y), Keys."""
    lower = word.lower()
    if lower.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    if lower.endswith("y") and len(lower) > 1 and lower[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + "s"


def selection_words(kinds: list[str], names: dict[str, tuple[str, str]]) -> str:
    """Fusion's "<n> <type> selected" for a selection whose items are of ``kinds``: ``1 Face selected``, ``2 Sketch
    Lines selected``, ``3 objects selected`` when the types differ (U94), ``""`` when empty. ``names`` maps a kind to
    its singular and plural type name; a kind it lacks reads as itself."""
    if not kinds:
        return ""
    n = len(kinds)
    if len(set(kinds)) > 1:
        return f"{n} {MIXED} selected"
    one, many = names.get(kinds[0], (kinds[0], kinds[0] + "s"))
    return f"{n} {one if n == 1 else many} selected"


def kind_of_id(element_id: str) -> str:
    """``F:Box1:top`` -> ``face``; an ID without a known prefix is a body."""
    prefix, sep, _rest = element_id.partition(":")
    if sep and prefix in _PREFIX_KIND:
        return _PREFIX_KIND[prefix]
    return "body"


def describe(ids: Iterable[str]) -> str:
    """Status text for a selection in Fusion's words (F7): ``1 Face selected``, ``2 Faces selected``, ``1 Body
    selected``, ``1 Sketch selected`` (a Browser row), ``3 objects selected`` for more than one type, ``""`` when
    empty; never an element's own name such as ``F:Box1:top`` or ``sketch:Sketch1`` (invariant 4)."""
    kinds = ["sketch" if element_id.startswith(SKETCH_ROW) else kind_of_id(element_id) for element_id in ids]
    return selection_words(kinds, TYPE_NAMES)


def _in_document(document: Any, element_id: str) -> bool:
    """Whether the 3D selection keeps ``element_id``, by the handle's lookup (``core.handles.resolve``, item E2): a
    body or a body's face, edge or vertex that resolves to one thing; the Browser's row of a sketch while its
    feature is in the design, suppressed or not (the row is still there)."""
    handle = Handle.parse(element_id)
    if handle is None:
        return ":" in element_id  # a kind this module cannot read is its owner's to answer for; a bare id is a body's
    status = resolve(document, handle).status
    if handle.kind == "sketch":
        return status in (EXACT, SUPPRESSED)
    if handle.kind == "body":
        return status == EXACT
    return status == EXACT and any(element_id in body.names for body in document.bodies.values())  # a body's, not a sketch's own edge


def still_there(document: Any, ids: Iterable[str]) -> list[str]:
    """``ids`` without what ``document`` no longer holds: a step took the face, the body or the sketch away (F5)."""
    return [element_id for element_id in ids if _in_document(document, element_id)]


def check_filter(kinds: Iterable[str]) -> frozenset[str]:
    kinds = frozenset(kinds)
    unknown = kinds - set(SELECTION_KINDS)
    if unknown:
        raise ValueError(f"Unknown selection kinds {sorted(unknown)}; expected a subset of {list(SELECTION_KINDS)}")
    return kinds
