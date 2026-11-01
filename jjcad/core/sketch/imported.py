"""Geometry read from an outside 2D file, and its placement in a sketch (Phase 2 chunk 6 items X3 and X6; no Qt).

A reader (``core.sketch.dxf``, later the SVG reader) turns a file into an ``ImportedDrawing``: sketch entities in the
file's own units with placeholder IDs, each with the layer it came from, the file's unit when it names one, and a
count of what was skipped by kind. ``place`` puts a drawing into a sketch as Fusion's Insert DXF does ("inserts a DXF
file as a fixed sketch objects", the SPEC's [A1]): each entity mapped by a ``Similarity`` (the unit's scale, the X
and Y Distance), given the sketch's next ID and a Fix, and the ends that meet within 0.000001 mm joined by badge-less
coincidents (``join_piece_ends``, P18's rule; Confirm rows DX2 and DX3).

The units are the exact factors to millimetres, not ``ezdxf.units``' (its inch is 25.400000000101603 mm, which a
round trip within 0.000001 mm would feel on a large part).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from jjcad.core.sketch.curve_types import join_piece_ends
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Entity, SketchError
from jjcad.core.sketch.transform import Similarity, transformed

# millimetres per unit; the first five are Insert DXF's Units choices (Fusion's length units)
UNIT_MM: dict[str, float] = {
    "mm": 1.0,
    "cm": 10.0,
    "m": 1000.0,
    "in": 25.4,
    "ft": 304.8,
    "yd": 914.4,
    "mi": 1609344.0,
    "km": 1.0e6,
    "uin": 25.4e-6,
    "mil": 0.0254,
    "um": 1.0e-3,
    "nm": 1.0e-6,
    "angstrom": 1.0e-7,
    "dm": 100.0,
    "dam": 1.0e4,
    "hm": 1.0e5,
    "us_ft": 1200.0 / 3937.0 * 1000.0,
}
UNIT_NAMES: dict[str, str] = {
    "mm": "millimetres",
    "cm": "centimetres",
    "m": "metres",
    "in": "inches",
    "ft": "feet",
    "yd": "yards",
    "mi": "miles",
    "km": "kilometres",
    "uin": "microinches",
    "mil": "mils",
    "um": "microns",
    "nm": "nanometres",
    "angstrom": "angstroms",
    "dm": "decimetres",
    "dam": "decametres",
    "hm": "hectometres",
    "us_ft": "US survey feet",
}

# what a skipped kind is called in the message: (one, many)
SKIPPED_NOUNS: dict[str, tuple[str, str]] = {
    "text": ("text", "texts"),
    "dimension": ("dimension", "dimensions"),
    "hatch": ("hatch", "hatches"),
    "3d": ("3D object", "3D objects"),
    "small": ("piece too small to draw", "pieces too small to draw"),
    "spline": ("spline that could not be read", "splines that could not be read"),
    "image": ("image", "images"),
    "unreadable": ("element that could not be read", "elements that could not be read"),
}


class ImportFileError(SketchError):
    """A file that cannot be imported, said in one plain-English sentence."""


@dataclass
class ImportedDrawing:
    name: str  # the file's name, for messages
    entities: list[Entity] = field(default_factory=list)  # in the file's units, placeholder IDs
    layers: list[str] = field(default_factory=list)  # the layer of each entity
    unit: str | None = None  # a key of UNIT_MM; None when the file names no unit
    skipped: Counter = field(default_factory=Counter)  # kind -> count (SKIPPED_NOUNS, or an entity's own type name)
    notes: list[str] = field(default_factory=list)  # what was changed to read it (a repaired file, an approximated spline)
    noun: tuple[str, str] = ("entity", "entities")  # what the file's items are called: a DXF's entities, an SVG's elements

    def add(self, entity: Entity, layer: str) -> None:
        self.entities.append(entity)
        self.layers.append(layer)

    def layer_names(self) -> list[str]:
        """The layers that hold geometry, in the order they first appear."""
        return list(dict.fromkeys(self.layers))

    def count(self, layers: list[str] | None = None) -> int:
        return sum(1 for layer in self.layers if layers is None or layer in layers)

    def skipped_message(self) -> str:
        """One plain-English sentence naming what was skipped and how many, or ``""`` (a JJ CAD addition: Fusion
        documents no message)."""
        counted = {kind: n for kind, n in self.skipped.items() if n > 0}  # a count of nothing is never named
        if not counted:
            return ""
        parts = []
        for kind, n in sorted(counted.items(), key=lambda kv: (-kv[1], kv[0] not in SKIPPED_NOUNS, kv[0])):
            one, many = SKIPPED_NOUNS.get(kind, (f"{kind} {self.noun[0]}", f"{kind} {self.noun[1]}"))
            parts.append(f"{n} {one if n == 1 else many}")
        listed = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
        return f"Skipped {listed} in {self.name}: only sketch geometry is inserted."


def unit_scale(unit: str) -> float:
    try:
        return UNIT_MM[unit]
    except KeyError:
        raise SketchError(f"{unit!r} is not a unit JJ CAD knows") from None


def place(sketch, drawing: ImportedDrawing, sim: Similarity, layers: list[str] | None = None) -> list[str]:
    """Add the drawing's entities on ``layers`` (all when None) to ``sketch``, each mapped by ``sim`` into sketch
    millimetres, with a Fix; join the ends that meet. Returns the new entity IDs in the file's order. A refusal
    (``SketchError``) can leave the entities placed before it in ``sketch``: a command places into its working copy and
    reverts that copy on a refusal (``SketchEditor``'s edits)."""
    made: list[str] = []
    for entity, layer in zip(drawing.entities, drawing.layers):
        if layers is not None and layer not in layers:
            continue
        image = transformed(entity, sim, sketch.new_id(entity.type))
        spec_of(image)  # a type the sketch cannot hold is refused before this entity is added
        sketch._add(image)
        sketch.add_constraint("fix", [image.id])
        made.append(image.id)
    join_piece_ends(sketch, made)
    return made
