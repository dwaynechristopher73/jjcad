"""DXF reading through ezdxf (Phase 2 chunk 6 item X3; decision 159; no Qt).

``read_dxf(path)`` turns a DXF file's model space into an ``ImportedDrawing`` (``core.sketch.imported``) as Fusion's
Insert DXF reads one (the SPEC's X3; ``docs/research/chunk-6-dxf-svg-spec.md`` section 1):

- LINE, ARC, CIRCLE, ELLIPSE, POINT and SPLINE become a line, an arc, a circle, an ellipse or elliptical arc, a point
  (construction, as the Point tool makes one) and a spline; LWPOLYLINE and 2D POLYLINE are exploded into lines and
  arcs, their bulges giving the arcs (ezdxf's ``virtual_entities``); a spline-fit POLYLINE (PEDIT Spline) as AutoCAD
  draws it, straight through its fitted vertices, never its hidden frame; widths and linetypes are ignored.
- A spline with control points becomes a control-point B-spline on exactly the file's curve: clamped at its domain's
  ends when the file's knots are not (OCCT's ``Segment``), and a rational one approximated within 0.000001 mm (taking
  a file with no unit at an inch; the sketch's B-spline has no weights), or within what a double can tell at the
  curve's own size where that is more, which the drawing's notes then say; a spline with fit points only becomes a
  fit-point spline through them, with the file's end tangents (backlog P7 waits for Control Point Frame editing, G7).
- "Any 3D geometry contained in the DXF file is ignored" (the SPEC's [A4]): a 3D face, solid, mesh or surface, and a
  curve or polyline that does not lie flat in a plane parallel to XY (skipped whole), are skipped and counted; a flat
  one is projected onto XY, whichever way its extrusion points (an arc drawn with the extrusion (0, 0, -1) runs the
  other way in XY).
- Blocks (INSERT, MINSERT's array too) are exploded with their insertion point, scale and rotation, nested blocks
  too, as AutoCAD's Explode does (Confirm row DX4); a non-uniform scale turns a circle into an ellipse. Geometry on
  layer 0 inside a block takes the block reference's layer (AutoCAD's display rule), the rest keeps its own.
- TEXT, MTEXT, ATTRIB and ATTDEF, dimensions and hatches are skipped and counted (decision 160); every other entity
  is counted by its DXF name, in a block too (what ezdxf cannot carry through the block's transform), one of a type
  ezdxf does not know among them (it has no layer to ask for, and was once counted as damaged for it; item E15).
- ``$INSUNITS`` names the unit (``UNIT_MM``'s exact factors); 0, or a unit JJ CAD does not know, is "no units".
- Geometry on the layer "Construction" (any case: a DXF layer name is the same whatever its case) comes back as
  construction geometry, where JJ CAD's own Export DXF writes it, so its round trip keeps it; every other layer is
  normal geometry (decision 167, a JJ CAD addition: Fusion documents no layer mapping). Each distinct layer is
  folded once, and each entity's layer is the drawing's one string for its name (item E15b; decision 617): a
  block's lines on layer 0 take the reference's layer, so a name the file holds once stands at every copy.
- A file ezdxf cannot read even in its recover mode, or in which recover mode finds nothing, is refused in one plain
  sentence; a file only recover mode reads is noted.
- Damage past what recover mode mends (item E20's fuzz, ``tests/unit/test_dxf_fuzz.py``): an entity ezdxf cannot make
  sense of (a damaged name, layer or vertex) is skipped whole and counted as damaged (a layer name AutoCAD would
  not allow, "CUT/OUTER", is no damage: every kind on it is read on it, as a line always was; item E15b, S347); a piece holding a number no
  drawing has (infinity, not-a-number, or further out than ``imported.LARGEST``) is skipped and counted the same way,
  piece by piece (a polyline with one such vertex keeps its other sides); anything else a damaged file
  makes of the reader is the same one-sentence refusal. ``read_dxf`` gives a drawing or raises ``ImportFileError``,
  nothing else.
- A crafted file (Phase 2.5 item E15; decisions 615 (c) and 616 (b)). A block reference draws its block again wherever it
  stands, a block can hold references, and MINSERT repeats one in rows and columns, so a file of 28,000 bytes can ask
  for 65,536 lines (read in 3.2 s) and one MINSERT for a million (20 s). The reader explodes a reference by its own
  walk (``_Reader.insert``) and counts its work as it does it (``spend``): it copies an entity of a block only when it
  is of a kind it reads (``READ``), bare of all but its geometry (no extension dictionary, XDATA or application data,
  and none of its strings: its layer, linetype, colour name and handles, ``_nameless``; item E15b),
  and never a reference, its attributes, a dimension, a hatch, a proxy or any other kind it skips, which it counts
  where it stands. So one entity of a block costs one piece for reaching it and, for a kind that is read, one more for
  each point its copy holds (``_cost``), and each place of a reference one. What is then done with a copy grows with
  those points and no faster: a fit spline is interpolated again in a time that grows with its fit points (a closed
  one's seam solved so, ``splines.periodic_tangent``; S345 (1)), and a rational spline of a block is approximated once
  for the block, each place copying the curve without weights that came of it and costing that curve's points
  (``_Sums.rational``; S345 (2)). What a reference reaches for the first time is the file's own, bounded by the file's size; what it
  reaches again is counted, and past ``imported.EXPANDED_MOST``, whatever the file's size, the file is refused whole in one
  sentence: before anything is read, with the file's own count, by the same costs summed from the blocks
  (``drawn_by``, each block counted once), and by the walk itself should it ever spend more. A block that holds
  itself, and blocks nested past ``imported.NESTED_MOST``, are refused the same way; a count past what a number
  holds, from blocks nested with no cycle, is too many pieces, never a block that holds itself (item E15b).

Parsing is pure Python in this process: architecture rule 10's worker is for OCCT's reader and checker, which a DXF
never reaches (the SPEC's X3).
"""

from __future__ import annotations

import dataclasses
import logging
import math
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any, NamedTuple

from jjcad.core.errors import coded
from jjcad.core.sketch import splines
from jjcad.core.sketch.dxf_export import CONSTRUCTION_LAYER
from jjcad.core.sketch.imported import (
    DAMAGED,
    EXPANDED_MOST,
    most_again,
    most_while_read,
    NESTED_MOST,
    UNIT_MM,
    ImportedDrawing,
    Spellings,
    ImportFileError,
    Told,
    on_its_own_thread,
    run_nested,
    too_many_drawn,
)
from jjcad.core.sketch.model import Arc, BSpline, Circle, Ellipse, EllipseArc, Line, Point, Spline
from jjcad.kernel.bspline2d import clamped, weighted

log = logging.getLogger(__name__)

TAU = 2 * math.pi
FLAT = 1e-9  # a coordinate along Z or an extrusion's X and Y this small is flat
SMALL = 1e-9  # a curve shorter or smaller than this in the file's units is too small to draw
APPROX_MM = 1e-6  # a rational spline's approximation, in millimetres
# The points an approximation may make for each of its curve's own (control points, knots and weights) as the file's
# own work, bounded by the file's size; the points it makes past that are counted against the most, for they multiply
# what the file holds as a reference does (item E15; item-check's round on session PP72's fix). A real arc's curve
# has under twice its own points, a quarter circle of radius 1e9 nine times; one made hard by its weights (a million
# times apart) twenty-six times.
APPROXIMATED_TIMES = 8

# $INSUNITS codes (the DXF reference's HEADER section) -> UNIT_MM keys; 0 and the astronomical ones are "no units"
INSUNITS: dict[int, str] = {
    1: "in",
    2: "ft",
    3: "mi",
    4: "mm",
    5: "cm",
    6: "m",
    7: "km",
    8: "uin",
    9: "mil",
    10: "yd",
    11: "angstrom",
    12: "nm",
    13: "um",
    14: "dm",
    15: "dam",
    16: "hm",
    21: "us_ft",
}
TEXT_TYPES = frozenset({"TEXT", "MTEXT", "ATTRIB", "ATTDEF"})
DIMENSION_TYPES = frozenset({"DIMENSION", "ARC_DIMENSION", "LARGE_RADIAL_DIMENSION"})
HATCH_TYPES = frozenset({"HATCH", "MPOLYGON"})
SOLID_3D_TYPES = frozenset(
    {
        "3DFACE",
        "3DSOLID",
        "BODY",
        "REGION",
        "MESH",
        "SURFACE",
        "EXTRUDEDSURFACE",
        "LOFTEDSURFACE",
        "NURBSURFACE",
        "PLANESURFACE",
        "REVOLVEDSURFACE",
        "SWEPTSURFACE",
        "POLYFACE",
        "POLYMESH",
    }
)


SPLINE_FIT = 4  # POLYLINE flag 70: spline-fit vertices added (PEDIT Spline)
FRAME_VERTEX = 16  # VERTEX flag 70: a spline frame control point, which AutoCAD hides (SPLFRAME 0)


def _kind_of(dxftype: str) -> str:
    """The skipped kind an entity type is counted under: text, a dimension, a hatch, 3D, or its own DXF name."""
    if dxftype in TEXT_TYPES:
        return "text"
    if dxftype in DIMENSION_TYPES:
        return "dimension"
    if dxftype in HATCH_TYPES:
        return "hatch"
    if dxftype in SOLID_3D_TYPES:
        return "3d"
    return dxftype


def _flat_normal(entity) -> float | None:
    """+1 or -1 for an extrusion along +Z or -Z, None for one that tilts out of XY."""
    ex, ey, ez = entity.dxf.get("extrusion", (0.0, 0.0, 1.0))
    if abs(ex) > FLAT or abs(ey) > FLAT or abs(ez) < FLAT:
        return None
    return 1.0 if ez > 0 else -1.0


READ = frozenset({"LINE", "POINT", "CIRCLE", "ARC", "ELLIPSE", "SPLINE", "LWPOLYLINE", "POLYLINE"})  # the kinds the reader draws: the only ones it copies
WALKED = READ | {"INSERT"}  # and the kinds it walks: those, and a reference to a block of them


def _grid(entity) -> tuple[int, int]:
    """The rows and columns of places a reference stands for: one of each, or a MINSERT's. A count with no spacing
    is one place, drawn once (ezdxf's rule, ``Insert.mcount``); a grid of one place or fewer is the reference alone."""
    dxf = entity.dxf
    try:
        rows = int(dxf.get("row_count", 1)) if dxf.get("row_spacing", 0) else 1
        columns = int(dxf.get("column_count", 1)) if dxf.get("column_spacing", 0) else 1
    except (TypeError, ValueError, OverflowError):
        return 1, 1
    if rows * columns <= 1:
        return 1, 1
    return max(0, rows), max(0, columns)


def _points(part) -> int:
    """The points a copy of a read entity holds beside itself: a polyline's vertices, a spline's control points, fit
    points, knots and weights (each copy is carried through the block's transform and interpolated or clamped again);
    none for a line, a point, a circle, an arc or an ellipse."""
    kind = part.dxftype()
    try:
        if kind == "LWPOLYLINE":
            return len(part)
        if kind == "POLYLINE":
            return len(part.vertices)
        if kind == "SPLINE":
            return len(part.control_points) + len(part.fit_points) + len(part.knots) + len(part.weights)
    except Exception:  # noqa: BLE001 - damaged past counting: its copy fails too, and the place is skipped
        return 0
    return 0


def _cost(part) -> int:
    """What the read spends on one entity of a block each time a reference reaches it, in pieces: one for reaching
    it, whatever it is, and for a kind the reader draws (``READ``) one more for each point its copy holds. An entity
    of any other kind is counted where it stands and never copied, and a copy is bare of all but its geometry
    (``_bare``); what the read does with a copy must grow with its points and no faster, or it is a cost outside the
    count (a closed fit spline's seam once took the square of them in memory, S345 (1)). A rational spline's cost is
    that of what a place copies in its stead (``_Sums.cost``). A reference is not costed here: each of its places is spent as it is
    reached, and its block's entities with it."""
    return 1 + (_points(part) if part.dxftype() in READ else 0)


def _bare():
    """ezdxf's copy of an entity's geometry and nothing else: no extension dictionary, no XDATA, no application
    data (each of which ezdxf's own copy takes along, entry by entry and tag by tag). Made for each read."""
    from ezdxf.entities.copy import CopySettings, CopyStrategy

    return CopyStrategy(CopySettings(copy_extension_dict=False, copy_xdata=False, copy_appdata=False))


def _nameless(entity):
    """``entity``, the read's own copy, with none of its strings: its layer, linetype, colour name and handles (item
    E15b). ezdxf copies every attribute of an entity into each line, arc or ellipse it makes of it (a polyline's sides,
    ``virtual_entities``; a circle under a stretch, ``Ellipse.from_arc``) and checks each string as it sets it, so a
    long layer name cost its length at every piece made, outside every count: one model-space polyline of 20,000
    sides on a layer of 200,000 characters took 12.1 s. The walk gives each piece its layer itself (``_places``,
    ``polyline``)."""
    for key, value in entity.dxf.all_existing_dxf_attribs().items():
        if isinstance(value, str):
            entity.dxf.discard(key)
    return entity


def _moved(entity, m, dropped):
    """The copy ``entity`` carried through the transform ``m``, by ezdxf's own rules for what a transform cannot
    keep (``ezdxf.explode``): under a scale that differs between X and Y a circle or an arc becomes an ellipse and a
    polyline with arcs its lines and arcs, each carried through; what cannot be carried is given to ``dropped``."""
    from ezdxf.entities.ellipse import Ellipse
    from ezdxf.math.transformtools import NonUniformScalingError

    try:
        entity.transform(m)
    except NotImplementedError:
        dropped(entity, "non transformable")
    except NonUniformScalingError:
        kind = entity.dxftype()
        if kind in ("ARC", "CIRCLE"):
            if abs(entity.dxf.radius) > SMALL:
                yield Ellipse.from_arc(entity).transform(m)
            else:
                dropped(entity, "a radius of nothing")
        elif kind in ("LWPOLYLINE", "POLYLINE"):  # it has arcs
            for piece in entity.virtual_entities():
                yield from _moved(piece, m, dropped)
        else:
            dropped(entity, "unsupported non-uniform scaling")
    else:
        yield entity


def _too_deep(name: str) -> ImportFileError:
    return coded(ImportFileError(f"{name} was not read: its blocks are nested more than {NESTED_MOST} deep, the most JJ CAD follows."), "import.file.too_much", detail="block nesting")


def _holds_itself(name: str) -> ImportFileError:
    return coded(ImportFileError(f"{name} was not read: a block in it holds itself, so its drawing has no end."), "import.file.too_much", detail="a block reference cycle")


def doc_name(doc) -> str:
    return str(getattr(doc, "jjcad_name", "The file"))


class _Stood(NamedTuple):
    """What every place copies in the stead of a block's rational spline (``_Sums.rational``)."""

    spline: Any  # the curve without weights, in the block's own frame; None where it could not be approximated
    error: float = 0.0  # how far that curve is from the file's at most, in the file's units


def _stretch(m) -> float:
    """The most the transform ``m`` (ezdxf's ``Matrix44``) lengthens anything in the XY plane: the larger singular
    value of its two by two part, in closed form."""
    (a, b, _z), (c, d, _w) = m.ux, m.uy
    squares, cross = a * a + b * b + c * c + d * d, a * d - b * c
    return math.sqrt((squares + math.sqrt(max(0.0, squares * squares - 4.0 * cross * cross))) / 2.0)


def _plain(value: float) -> str:
    """``value`` to two figures, written out in full: 0.000025, never 2.5e-05."""
    return f"{Decimal(f'{value:.2g}'):f}"


class _Sums:
    """What one file's blocks cost, summed once each (``drawn_by``), and what stands in at every place for each
    rational spline in them (``rational``): the count before the read and the walk share one, so both cost a block
    alike and each rational spline is approximated once for the two. A block is known by itself, never by how a
    reference spells its name: ezdxf finds a block whatever the case of the name, so a thousand spellings of one name
    are one block, summed once."""

    def __init__(self, doc, tolerance: float = APPROX_MM / UNIT_MM["in"], told: Told | None = None) -> None:
        self.doc = doc
        self.most: int | None = None  # what the read's caller takes drawn again at most (``read_dxf``)
        self.told = Told(log, "entities") if told is None else told  # the read's lines to the log, the reader's own when it gives them
        self.tolerance = tolerance  # a rational spline's approximation, in the file's units; a file with no unit's when not given
        self.rationals: dict[int, _Stood | None] = {}  # an entity's id -> what a place copies in its stead (``rational``)
        self.bare = _bare()
        self.found: dict[str, Any] = {}  # a spelling -> its block, or None
        self.names: dict[int, str] = {}  # a block's id -> the first spelling that found it
        self.counted: dict[int, float] = {}  # a block's id -> what one place of it costs
        self.heights: dict[int, int] = {}  # a block's id -> how deep its blocks go below it
        self.held: dict[int, float] = {}  # a block's id -> what it holds itself, the file's own
        self.cycle = False  # a block that holds itself was found, where it was found (item E15b; Mr. Hamilton's J2)

    def block(self, name: str):
        if name not in self.found:
            block = self.found[name] = self.doc.blocks.get(name)
            if block is not None:
                self.names.setdefault(id(block), name)
        return self.found[name]

    def held_by_name(self) -> dict[str, float]:
        return {self.names[key]: own for key, own in self.held.items()}

    def rational(self, part) -> _Stood | None:
        """What every place of a reference copies in the stead of ``part``, a rational spline that lies flat in its
        block, worked out once however many places the block has (item E15; S345 (2)). The sketch's B-spline has no
        weights, so a rational spline is drawn as a curve without them that stays within the tolerance of it
        (``kernel.bspline2d.clamped``); that curve carried through a place's transform is the place's curve, as near
        to it as the transform stretches the error. So one approximation serves every place, and a place copies and
        costs the points of the curve that came of it, not the approximating again (16,384 places of one quarter
        circle took 4 ms each, which no count saw). None for any other entity, and for a rational spline that does
        not lie flat in its block: whether a place lays it flat is the place's to tell, so it is approximated there,
        and that work spent there (``_Reader._control_spline``)."""
        key = id(part)
        if key not in self.rationals:
            self.rationals[key] = self._approximated(part)
        return self.rationals[key]

    def _approximated(self, part) -> _Stood | None:
        if part.dxftype() != "SPLINE":
            return None
        try:
            points = [tuple(p) for p in part.control_points]
            weights = [float(w) for w in part.weights]
            if not weighted(weights, len(points)) or any(abs(p[2] - points[0][2]) > FLAT for p in points):
                return None
            made = clamped([(float(p[0]), float(p[1])) for p in points], [float(k) for k in part.knots], int(part.dxf.degree), weights, self.tolerance)
            spline = part.copy(copy_strategy=self.bare)
            spline.control_points = [(x, y, points[0][2]) for x, y in made.poles]
            spline.knots = splines.flat_knots(made.knots, made.mults)
            spline.weights, spline.fit_points, spline.dxf.degree = [], [], made.degree
        except Exception as exc:  # noqa: BLE001 - a curve OCCT refuses to approximate, or a spline damaged past reading
            self.told(logging.WARNING, "SPLINE %.60s of a block skipped at each place: %.200s", part.dxf.get("handle", "?"), exc)  # once for the block
            return _Stood(None)
        return _Stood(spline, made.error)

    def cost(self, part) -> int:
        """What the read spends on ``part``, an entity of a block, each time a reference reaches it: ``_cost`` of what
        a place copies (``rational``), and its reach alone for a rational spline no place can draw."""
        stood = self.rational(part)
        if stood is None:
            return _cost(part)
        return 1 if stood.spline is None else _cost(stood.spline)

    def own(self, part) -> int:
        """What of ``cost(part)`` is the file's own the first time a reference reaches ``part``: all of it, but for
        what a rational spline's approximation added past ``APPROXIMATED_TIMES`` points for each of the spline's own."""
        cost = self.cost(part)
        return cost if self.rational(part) is None else min(cost, APPROXIMATED_TIMES * _cost(part))


def drawn_by(doc, entity, sums: _Sums | None = None, inside: tuple[int, ...] = ()) -> float:
    """What the read would spend on the block reference ``entity``, its nested references and a MINSERT's rows and
    columns counted through, without reading any (item E15): the walk's own costs summed, one piece for each place
    of the reference and, at each place, each entity of its block by its cost (``_Sums.cost``) and each reference in
    it by this count. The walk spends the same but in two cases: a place that cannot be built is skipped where the
    count took it as built (the count is then the larger), and a rational spline tilted in its block that a place lays
    flat is approximated there, which only the walk can know (``_Reader._control_spline``: the walk then refuses by
    itself). Infinity for a block that holds itself, marked so in ``sums.cycle`` (a count past what a number holds
    is infinity too, and is not one: item E15b). ``sums`` keeps each block's sum, so a block named a
    thousand times is summed once, how deep its blocks go below it, so a block reached deeper than where it was
    summed still counts its depth, and what each block reached holds itself, the file's own: its entities' costs and
    one place of each reference in it. A reference to an empty block, or to a block the file does not define, costs
    its places, and blocks nested past ``NESTED_MOST`` are refused, wherever the nest is reached."""
    sums = _Sums(doc) if sums is None else sums
    block = sums.block(str(entity.dxf.get("name", "")))
    key = id(block)
    if block is not None and key in inside:
        sums.cycle = True
        return math.inf
    rows, columns = _grid(entity)
    if rows * columns == 0:  # a grid of no places: the reference is reached, and nothing of its block
        return 1.0
    if block is None:  # a block the file does not define: each place is reached, and nothing more
        return float(rows * columns)
    if key not in sums.counted:
        if len(inside) >= NESTED_MOST:
            raise _too_deep(doc_name(doc))
        total, own, height = 0.0, 0.0, 0
        for part in block:
            if part.dxftype() == "INSERT":
                total += drawn_by(doc, part, sums, (*inside, key))
                height = max(height, 1 + sums.heights.get(id(sums.block(str(part.dxf.get("name", "")))), 0))
                own += 1  # the first place of a reference the block holds is the file's own
            else:
                total += sums.cost(part)
                own += sums.own(part)
        sums.counted[key], sums.heights[key], sums.held[key] = total, height, own
    elif len(inside) + sums.heights.get(key, 0) >= NESTED_MOST:  # summed where it was reached shallower: its depth from here
        raise _too_deep(doc_name(doc))
    return rows * columns * (1.0 + sums.counted[key])


def repeated_by(doc, sums: _Sums | None = None) -> float:
    """What the model space's block references would make the read spend again, past the first reach of each thing
    they reach (``drawn_by``; infinity for a block that holds itself): a block reached once, however large, is
    geometry the file holds outright, bounded by its size, and is read (a traced outline kept in one block); the
    reaches after it are what multiply."""
    sums = _Sums(doc) if sums is None else sums
    total = 0.0
    references = 0
    for entity in doc.modelspace():
        if entity.dxftype() == "INSERT":
            total += drawn_by(doc, entity, sums)
            references += 1  # its first place is the file's own
    return total - sum(sums.held.values()) - references


def outright(doc) -> int:
    """What the model space draws with no block reference, in the pieces a block's entities are counted in (``_cost``): of the
    kinds the reader draws alone, so a text or a hatch raises nothing. With what the references reach the first time it is what
    the file draws once (``imported.most_again``), as an SVG's shapes outside every ``use`` are (item E28)."""
    return sum(_cost(entity) for entity in doc.modelspace() if entity.dxftype() in READ)


def refuse_past_the_most(doc, name: str, sums: _Sums | None = None) -> None:
    """Refuse a file whose model space's block references would spend again more than ``EXPANDED_MOST``, or name a
    block that holds itself, before anything of it is read; ``sums`` is the reader's own, kept for its walk. A block
    that holds itself is told as one where the count found it (``_Sums.cycle``); any other count past what a number
    holds (forty MINSERTs of 32,767 by 32,767, nested with no cycle) is too many pieces (item E15b; Mr. Hamilton's
    J2, decision 617 (b))."""
    doc.jjcad_name = name  # for the count's own refusal (``doc_name``)
    sums = _Sums(doc) if sums is None else sums
    again = repeated_by(doc, sums)
    if sums.cycle:
        raise _holds_itself(name)
    # what the file draws once: each block reached, whole, each reference's first place (``repeated_by``'s own part) and
    # what stands outside every block
    own = sum(sums.held.values()) + sum(1 for entity in doc.modelspace() if entity.dxftype() == "INSERT") + outright(doc) if again > EXPANDED_MOST else 0
    if not math.isfinite(again):
        raise too_many_drawn(name, "block references", own=own if math.isfinite(own) else 0)
    if again > most_again(own, sums.most):
        raise too_many_drawn(name, "block references", again, own)


class _Reader:
    def __init__(self, name: str, doc: Any = None, unit: str | None = None, most: int | None = None) -> None:
        self.most = most  # what the caller takes drawn again at most (``read_dxf``), and the count from which the rule is asked
        self.at_once = EXPANDED_MOST if most is None else min(most, EXPANDED_MOST)
        self.drawing = ImportedDrawing(name, unit=unit, stated_unit=unit)
        # millimetres per file unit; a file with no unit is taken at an inch, the larger of the design's two units, so
        # the approximation holds whichever of them the insert uses (Insert DXF's other units are rare for such a file)
        self.per_unit = UNIT_MM[unit] if unit else UNIT_MM["in"]
        self.approximated: list[float] = []  # each rational spline's approximation error in millimetres
        self.doc = doc  # ezdxf's document, for a reference's block
        self.told = Told(log, "entities")  # the log's lines about single entities, a few of them (``imported.Told``)
        self.sums = _Sums(doc, APPROX_MM / self.per_unit, self.told)  # the blocks' costs and their rational splines, the count's and the walk's
        self.sums.most = most
        # The work counted as it is done (item E15; decision 615 (c)): what the references reach again, in pieces,
        # against the most any file may ask for; ``reached`` marks each thing reached, once.
        self.again = 0
        self.own = 0  # what the references reach the first time, in pieces: with ``outright``, what the file draws once (decision 615 (e))
        self.reached: set[int] = set()
        self.blocks: dict[int, tuple] = {}  # a reference's id -> its block, its transform and its grid, worked out once (``_known``)
        self.open: set[int] = set()  # the ids of the blocks being walked now
        self.warned: set[int] = set()  # the references whose block could not be exploded, said once each
        self.bare = self.sums.bare  # how the read copies: an entity's geometry and nothing else
        self.kinds = Spellings()  # one string for each skipped kind's name, however often the file spells it (item E15b)

    def spend(self, thing, amount: int, own: int | None = None, through: str = "block references") -> None:
        """``amount`` pieces of work on ``thing`` (an entity of a block, or the places of a reference), counted as it
        is done. The first time ``thing`` is reached, ``own`` of it is the file's own (all of it when not given: an
        entity; one place of a reference), bounded by the file's size; the rest, and every reach after, is counted
        against the most."""
        key = id(thing)  # the document keeps every entity alive for the read, so an id is one entity's
        if key in self.reached:
            self.again += amount
        else:
            self.reached.add(key)
            first = amount if own is None else own
            self.own += first
            self.again += amount - first
        if self.again > self.at_once and self.again > most_while_read(self.most):
            raise too_many_drawn(self.drawing.name, through, own=math.inf)

    def skip(self, kind: str) -> None:
        self.drawing.skipped[self.kinds(kind)] += 1  # each entity of an unknown kind spells its name for itself (ezdxf)

    # -- the walk ------------------------------------------------------------------------------------------------
    def whole(self, entity) -> None:
        """One of the model space's entities, read whole or not at all: where ezdxf cannot make sense of it (a name,
        a layer or a vertex damaged past what its recover mode mends) it is skipped and counted as damaged, with
        nothing of it kept (a polyline is never left as some of its sides; item E20's fuzz)."""
        drawing = self.drawing
        mark, kept, approximated = len(drawing.entities), drawing.skipped, len(self.approximated)
        # This entity's skips are counted apart and added to the file's when it is read whole, so a damaged one takes
        # its own back and nothing is copied: a copy of the file's whole count for each entity cost the square of
        # the kinds in a file where each entity is of a kind of its own (S345 (3)).
        own = drawing.skipped = Counter()
        try:
            self.walk(entity)
        except ImportFileError:  # the whole file's refusal (``spend``), not this entity's
            raise
        except Exception as exc:  # noqa: BLE001 - ezdxf raises its own errors, AttributeError and more on damaged data
            self.told(logging.WARNING, "a damaged entity skipped: %s: %.200s", type(exc).__name__, exc, exc_info=True)  # the traceback: a fault of the reader's own shows here too
            del drawing.entities[mark:], drawing.layers[mark:], self.approximated[approximated:]
            own = Counter({DAMAGED: 1})
        finally:
            drawing.skipped = kept
        kept.update(own)

    def walk(self, entity, block_layer: str | None = None) -> None:
        kind = entity.dxftype()
        if kind not in WALKED:  # counted where it stands, by its kind or its own name, with nothing of it asked for: a type ezdxf does not know has no layer
            self.skip(_kind_of(kind))
            return
        layer = entity.dxf.get("layer", "0")
        if block_layer is not None and layer == "0":
            layer = block_layer
        if kind == "INSERT":
            self.insert(entity, layer)
        elif kind in ("LWPOLYLINE", "POLYLINE"):
            self.polyline(entity, layer)
        else:
            try:
                HANDLERS[kind](self, entity, layer)
            except ImportFileError:  # the whole file's refusal (``spend``, for what a spline's approximation adds), not this entity's
                raise
            except (ValueError, ArithmeticError) as exc:  # a degenerate entity (a zero axis, a bad knot vector)
                self.told(logging.WARNING, "%s %.60s skipped: %.200s", kind, entity.dxf.get("handle", "?"), exc)
                self.skip("spline" if kind == "SPLINE" else "small")

    def insert(self, entity, layer: str) -> None:
        """A block reference of the model space exploded by this reader's own walk (item E15; decision 615 (c)), as
        AutoCAD's Explode places its block, and every reference nested in that block with it. The nesting is followed
        from a list of the references still open (``imported.run_nested``), never by a call within a call: a read's
        calls stand no deeper for blocks nested two hundred deep than for one."""
        run_nested(self._inserted(entity, layer, None))

    def _inserted(self, entity, layer: str, outer):
        """One reference's walk, a generator for ``run_nested`` that yields the walk of each reference its block
        holds: at each place of the reference (one, or a MINSERT's rows and columns) every entity of the block in
        turn, a kind the reader draws copied bare and carried through the reference's transform (``outer`` after it,
        for a reference inside a block), and anything else counted where it stands, never copied. Neither the
        reference nor its attributes are copied. Each place and each entity reached is spent as it is reached
        (``spend``). A place whose block cannot be carried through is skipped whole and counted as an INSERT. A block
        that holds itself and blocks nested past ``NESTED_MOST`` are refused here as the count before the read
        refuses them, and in its order: a reference with no place or no block opens no block, however deep it stands."""
        drawing = self.drawing
        if entity.attribs:  # a block reference's attributes are text, stored once for a whole MINSERT array
            drawing.skipped["text"] += len(entity.attribs)
        known = self.blocks.get(id(entity))
        if known is None:
            known = self.blocks[id(entity)] = self._known(entity)
        block, placed, (rows, columns) = known
        if block is not None and id(block) in self.open:
            raise _holds_itself(drawing.name)
        if rows * columns == 0:  # a grid of no places
            self.spend(entity, 1, 1)
            return
        if block is None or placed is None:  # no block of that name, or no place for it: each place is skipped and counted, none walked
            self.spend(entity, rows * columns, 1)
            drawing.skipped["INSERT"] += rows * columns
            return
        if len(self.open) >= NESTED_MOST:
            raise _too_deep(drawing.name)
        self.open.add(id(block))
        try:
            yield from self._places(entity, block, layer, outer, placed[0], (rows, columns), placed[1])
        finally:
            self.open.discard(id(block))

    def _known(self, entity) -> tuple:
        """What a reference is, worked out the first time it is reached and kept, so that a block drawn sixteen
        thousand times finds, places and measures each reference in it once: its block (ezdxf's lookup reads the
        whole name), its transform with its grid's steps (None when it cannot be placed), and its grid."""
        rows, columns = grid = _grid(entity)
        block = self.doc.blocks.get(str(entity.dxf.get("name", "")))
        placed = None
        if block is None:
            self._not_exploded(entity, "the file defines no block of that name")
        elif rows * columns:
            try:
                dxf = entity.dxf
                row_step, column_step = (dxf.get("row_spacing", 0.0), dxf.get("column_spacing", 0.0)) if rows * columns > 1 else (0.0, 0.0)
                placed = (entity.matrix44(), (row_step, column_step, dxf.get("rotation", 0.0), entity.ocs()))
            except Exception as exc:  # noqa: BLE001 - a reference damaged past placing
                self._not_exploded(entity, exc)
        return block, placed, grid

    def _not_exploded(self, entity, why: object) -> None:
        """Told once for a reference, however many places it has and however often a block that holds it is drawn."""
        if id(entity) not in self.warned:
            self.warned.add(id(entity))
            self.told(logging.WARNING, "block %.60s not exploded: %.200s", entity.dxf.get("name", "?"), why)

    def _places(self, entity, block, layer: str, outer, base, grid: tuple[int, int], steps: tuple):
        from ezdxf.math import Matrix44, Vec3

        (rows, columns), (row_step, column_step, turn, ocs) = grid, steps
        for row in range(rows):
            for column in range(columns):
                self.spend(entity, 1, 1)  # this place: a reference costs a piece wherever it stands, whatever its block holds
                try:
                    m = base
                    if row or column:  # the grid's step in the reference's own plane, turned with it, never scaled (ezdxf's ``multi_insert``)
                        step = Vec3(column * column_step, row * row_step)
                        m = m * Matrix44.translate(*ocs.to_wcs(step.rotate_deg(turn) if turn else step).xyz)
                    if outer is not None:
                        m = m * outer
                    made = self._exploded(block, m)
                except ImportFileError:  # the file's refusal, not this place's
                    raise
                except Exception as exc:  # noqa: BLE001 - ezdxf refuses a transform it cannot do, or an entity damaged past copying
                    self._not_exploded(entity, exc)
                    self.skip("INSERT")
                    continue
                for part, pieces, stood in made:
                    if pieces is not None:  # a kind the reader draws: its copy, carried through
                        own = part.dxf.get("layer", "0")  # the copy holds no layer (``_nameless``): its block entity's, or on layer 0 the reference's
                        here = layer if own == "0" else own
                        for piece in pieces:
                            drawn = len(self.drawing.entities)
                            self.walk(piece, here)
                            if stood is not None and len(self.drawing.entities) > drawn:  # a rational spline's curve, drawn here: its error here
                                self.approximated.append(stood.error * _stretch(m) * self.per_unit)
                        if stood is not None and stood.spline is None:
                            self.skip("spline")
                        continue
                    kind = part.dxftype()
                    if kind == "INSERT":
                        inner = part.dxf.get("layer", "0")
                        yield self._inserted(part, layer if inner == "0" else inner, m)  # walked next, before this place's next entity
                    elif kind == "POLYLINE":  # a polyface or polygon mesh, told before any copy
                        self.skip("3d")
                    elif kind != "ATTDEF":  # an attribute's definition is no geometry; AutoCAD's Explode drops it
                        self.skip(_kind_of(kind))

    def _exploded(self, block, m) -> list:
        """The entities of ``block`` at one place of a reference, in the block's order: each with the pieces its bare
        copy becomes under ``m`` when it is of a kind the reader draws, else None (a reference, walked by the caller;
        any other kind, counted by the caller where it stands, never copied), and with what stands in for it when it
        is a rational spline (``_Sums.rational``: the curve copied in its stead; no piece where it has none). Each
        entity but a reference is spent here by its cost, before its copy is made."""
        made = []
        for part in block:
            kind = part.dxftype()
            if kind == "INSERT":
                made.append((part, None, None))  # its places are spent as each is reached
                continue
            self.spend(part, self.sums.cost(part), self.sums.own(part))
            stood = self.sums.rational(part)
            if stood is not None:
                made.append((part, [] if stood.spline is None else list(_moved(self._copied(stood.spline), m, self._dropped)), stood))
            elif kind in READ and not (kind == "POLYLINE" and (part.is_poly_face_mesh or part.is_polygon_mesh)):
                made.append((part, list(_moved(self._copied(part), m, self._dropped)), None))
            else:
                made.append((part, None, None))
        return made

    def _copied(self, part):
        """The one copy the read makes: of an entity of a block it draws, or of a polyline it explodes, bare of all
        but its geometry: no strings (``_nameless``), whose layer the walk carries."""
        return _nameless(part.copy(copy_strategy=self.bare))

    def _dropped(self, entity, reason: str) -> None:
        self.told(logging.INFO, "%s in a block not exploded: %s", entity.dxftype(), reason)
        self.skip(_kind_of(entity.dxftype()))

    def polyline(self, entity, layer: str) -> None:
        kind = entity.dxftype()
        if kind == "POLYLINE" and (entity.is_poly_face_mesh or entity.is_polygon_mesh):
            self.skip("3d")
            return
        if kind == "LWPOLYLINE" or entity.is_2d_polyline:
            if _flat_normal(entity) is None:  # a polyline in a tilted plane: skipped whole, never its level sides alone
                self.skip("3d")
                return
        else:
            heights = [v.dxf.location.z for v in entity.vertices]
            if heights and max(heights) - min(heights) > FLAT:  # a 3D polyline not flat in Z: skipped whole
                self.skip("3d")
                return
        if kind == "POLYLINE" and entity.dxf.flags & SPLINE_FIT:
            self._fitted(entity, layer)
            return
        for part in self._unnamed(entity).virtual_entities():  # LINE and ARC, the arcs from the bulges, in the polyline's OCS
            self.walk(part, layer)

    def _unnamed(self, entity):
        """``entity`` as ezdxf is to explode it, with no strings (``_nameless``): the walk's own copy of a block's
        polyline as it is, never copied twice (decision 615 (c)); a model-space polyline copied, always, for it holds
        its handle and layer, in a time that grows with its vertices as its explode does (an R12 POLYLINE's VERTEX
        entities with it), the document's own entity never changed."""
        held = entity.dxf.all_existing_dxf_attribs().values()
        return self._copied(entity) if any(isinstance(value, str) for value in held) else entity

    def _fitted(self, entity, layer: str) -> None:
        """A spline-fit polyline as AutoCAD draws it: straight segments through the fitted vertices, never the frame's
        control points (flag 16), which AutoCAD hides (SPLFRAME 0)."""
        from ezdxf.math import Vec3

        ocs, z = entity.ocs(), entity.dxf.elevation.z
        points = [ocs.to_wcs(Vec3(v.dxf.location.x, v.dxf.location.y, z)) for v in entity.vertices if not v.dxf.flags & FRAME_VERTEX]
        if entity.is_closed and len(points) > 2:
            points.append(points[0])
        for a, b in zip(points, points[1:]):
            if math.dist(a.vec2, b.vec2) < SMALL:
                self.skip("small")
            else:
                self.drawing.add(Line("", start=(a.x, a.y), end=(b.x, b.y)), layer)

    # -- the entities --------------------------------------------------------------------------------------------
    def line(self, entity, layer: str) -> None:
        start, end = entity.dxf.start, entity.dxf.end
        if abs(start.z - end.z) > FLAT:
            self.skip("3d")
            return
        if math.dist(start.vec2, end.vec2) < SMALL:
            self.skip("small")
            return
        self.drawing.add(Line("", start=(start.x, start.y), end=(end.x, end.y)), layer)

    def point(self, entity, layer: str) -> None:
        at = entity.dxf.location
        self.drawing.add(Point("", "construction", at=(at.x, at.y)), layer)

    def circle(self, entity, layer: str) -> None:
        if _flat_normal(entity) is None:
            self.skip("3d")
            return
        radius = float(entity.dxf.radius)
        if radius < SMALL:
            self.skip("small")
            return
        centre = entity.ocs().to_wcs(entity.dxf.center)
        self.drawing.add(Circle("", center=(centre.x, centre.y), radius=radius), layer)

    def arc(self, entity, layer: str) -> None:
        normal = _flat_normal(entity)
        if normal is None:
            self.skip("3d")
            return
        radius = float(entity.dxf.radius)
        sweep = math.radians((entity.dxf.end_angle - entity.dxf.start_angle) % 360.0) or TAU
        if radius < SMALL or radius * sweep < SMALL:
            self.skip("small")
            return
        centre = entity.ocs().to_wcs(entity.dxf.center)
        first = entity.start_point if normal > 0 else entity.end_point  # counter-clockwise seen from +Z
        a0 = math.atan2(first.y - centre.y, first.x - centre.x)
        self.drawing.add(Arc("", center=(centre.x, centre.y), radius=radius, start_angle=a0, end_angle=a0 + sweep), layer)

    def ellipse(self, entity, layer: str) -> None:
        if _flat_normal(entity) is None:
            self.skip("3d")
            return
        centre, major_axis, minor_axis = entity.dxf.center, entity.dxf.major_axis, entity.minor_axis
        if major_axis.magnitude < minor_axis.magnitude:  # a ratio above 1: the "minor" axis is the longer
            major_axis, minor_axis = minor_axis, -major_axis
            t0, t1 = entity.dxf.start_param - math.pi / 2, entity.dxf.end_param - math.pi / 2
        else:
            t0, t1 = entity.dxf.start_param, entity.dxf.end_param
        major, minor = major_axis.magnitude, minor_axis.magnitude
        if minor < SMALL:
            self.skip("small")
            return
        angle = math.atan2(major_axis.y, major_axis.x)
        sweep = (t1 - t0) % TAU
        if sweep < 1e-12 or abs(sweep - TAU) < 1e-12:
            self.drawing.add(Ellipse("", center=(centre.x, centre.y), major=major, minor=minor, angle=angle), layer)
            return
        if major_axis.x * minor_axis.y - major_axis.y * minor_axis.x < 0:  # the minor axis turned clockwise: t runs the other way
            t0 = -t1
        self.drawing.add(EllipseArc("", center=(centre.x, centre.y), major=major, minor=minor, angle=angle, start_param=t0, end_param=t0 + sweep), layer)

    def spline(self, entity, layer: str) -> None:
        controlled = len(entity.control_points) > 0
        points = [tuple(p) for p in (entity.control_points if controlled else entity.fit_points)]
        if len(points) < 2:
            self.skip("spline")
            return
        if any(abs(p[2] - points[0][2]) > FLAT for p in points):
            self.skip("3d")
            return
        if controlled:
            self.drawing.add(self._control_spline(entity), layer)
        else:
            self.drawing.add(self._fit_spline(entity), layer)

    def _fit_spline(self, entity) -> Spline:
        fit = [(float(p[0]), float(p[1])) for p in entity.fit_points]
        closed = bool(entity.closed) and len(fit) >= 3
        if closed and math.dist(fit[0], fit[-1]) < SMALL:
            fit = fit[:-1]
        tangents = [entity.dxf.get(name) for name in ("start_tangent", "end_tangent")]
        made = splines.interpolate(fit, closed, *(None if t is None else (float(t[0]), float(t[1])) for t in tangents))
        return Spline("", fit=fit, closed=closed, params=made.params, knots=made.knots, mults=made.mults, poles=made.poles, degree=made.degree)

    def _control_spline(self, entity) -> BSpline:
        poles = [(float(p[0]), float(p[1])) for p in entity.control_points]
        made = clamped(poles, [float(k) for k in entity.knots], int(entity.dxf.degree), [float(w) for w in entity.weights], self.sums.tolerance)
        if made.approximated:
            points = len(made.poles) + len(made.knots)
            if self.open:  # at a place of a reference: a rational spline its block does not hold flat and this place does, so
                self.spend(self, points, 0)  # approximated here: this place's work, past its copy's points
            else:  # in model space: the file's own work, but for the points made past ``APPROXIMATED_TIMES`` for each of the spline's own
                past = points - APPROXIMATED_TIMES * (len(poles) + len(entity.knots) + len(entity.weights))
                if past > 0:
                    self.spend(self, past, 0, "rational splines")
            self.approximated.append(made.error * self.per_unit)
        return BSpline("", poles=made.poles, knots=made.knots, mults=made.mults, degree=made.degree)


HANDLERS = {"LINE": _Reader.line, "POINT": _Reader.point, "CIRCLE": _Reader.circle, "ARC": _Reader.arc, "ELLIPSE": _Reader.ellipse, "SPLINE": _Reader.spline}


def _open(path: Path):
    """ezdxf's document, from the strict reader or else its recover mode; a plain sentence when neither reads it."""
    from ezdxf import recover
    from ezdxf.filemanagement import readfile

    try:
        return readfile(path), False
    except Exception as strict:  # noqa: BLE001 - ezdxf raises OSError, DXFStructureError, even StopIteration
        log.info("%s: the strict DXF reader failed (%s: %s); trying recover mode", path.name, type(strict).__name__, strict)
    try:
        doc, auditor = recover.readfile(path)
        errors, found = len(auditor.errors) if auditor.has_errors else 0, len(doc.modelspace())
    except Exception as exc:  # noqa: BLE001
        log.warning("%s: not readable as DXF: %s: %s", path.name, type(exc).__name__, exc)
        doc, errors, found = None, 0, 0
    if doc is not None and (errors or not found):  # an error left, or nothing found: damaged, not an empty drawing
        log.warning("%s: recover mode left %d errors and found %d entities", path.name, errors, found)
        doc = None
    if doc is None:
        raise ImportFileError(f"{path.name} could not be read: it is not a DXF file, or it is damaged.")
    return doc, True


def read_dxf(path, most: int | None = None) -> ImportedDrawing:
    """The model space of the DXF file at ``path`` as sketch geometry in the file's units (see the module), read on a
    thread of its own (``imported.on_its_own_thread``): the caller waits for it, as before. ``most``: refused past this
    many pieces drawn again, whatever the rule allows the file (``imported.most_again``)."""
    return on_its_own_thread(_read_dxf, path, most)


def _read_dxf(path, most: int | None = None) -> ImportedDrawing:
    path = Path(path)
    if not path.is_file():
        raise ImportFileError(f"{path} does not exist.")
    doc, repaired = _open(path)
    try:
        code = int(doc.header.get("$INSUNITS", 0) or 0)
        reader = _Reader(path.name, doc, INSUNITS.get(code), most)
        try:
            refuse_past_the_most(doc, path.name, reader.sums)
            for entity in doc.modelspace():
                reader.whole(entity)
            if reader.again > reader.at_once:  # the rule, on all it drew once
                own = reader.own + outright(doc)
                if reader.again > most_again(own, most):
                    raise too_many_drawn(path.name, "block references", own=own)
        finally:
            reader.told.close(path.name)  # how many lines were kept back, said of a read that is refused too
    except ImportFileError:
        raise
    except Exception as exc:  # noqa: BLE001 - whatever a damaged file makes of ezdxf outside one entity is the file's fault (item E20)
        log.warning("%s: the DXF reader failed: %s: %s", path.name, type(exc).__name__, exc, exc_info=True)
        words = f"{path.name} could not be read: it is not a DXF file, or it is damaged."
        raise coded(ImportFileError(words), "import.file.invalid", detail=f"{type(exc).__name__}: {exc}") from None
    drawing = reader.drawing
    # Each distinct layer folded once (item E15b; decision 617, Mr. Hamilton's J1), never each drawn entity's: a
    # block's lines on layer 0 take the reference's layer, so a long name on one MINSERT was folded at each of its
    # copies, outside every count (19,800 lines on a layer of 200,000 characters: 12.4 s). Each entity's layer is the
    # drawing's one string for its name (``ImportedDrawing.add``), so it is found in the set at once.
    folded = CONSTRUCTION_LAYER.casefold()
    construction = {name for name in drawing.layer_names() if name.casefold() == folded}
    if construction:
        drawing.entities = [dataclasses.replace(e, linetype="construction") if layer in construction else e for e, layer in zip(drawing.entities, drawing.layers)]
    if repaired:
        reader.drawing.notes.append(f"{path.name} is damaged; it was read in recover mode, which repairs what it can.")
    if reader.approximated:
        n, worst = len(reader.approximated), max(reader.approximated)
        within = "0.000001 mm" if worst <= APPROX_MM else f"{_plain(worst)} mm"  # what was reached, when it is more than was asked
        reader.drawing.notes.append(f"{n} rational spline{'s' if n > 1 else ''} approximated within {within}.")
    skipped = drawing.skipped
    log.info(
        "%s: %d entities read, %d skipped of %d kind%s, unit %s", path.name, len(drawing.entities), sum(skipped.values()), len(skipped), "" if len(skipped) == 1 else "s", drawing.unit
    )
    return reader.drawing
