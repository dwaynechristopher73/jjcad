"""DXF reading through ezdxf (Phase 2 chunk 6 item X3; decision 159; no Qt).

``read_dxf(path)`` turns a DXF file's model space into an ``ImportedDrawing`` (``core.sketch.imported``) as Fusion's
Insert DXF reads one (the SPEC's X3; ``docs/research/chunk-6-dxf-svg-spec.md`` section 1):

- LINE, ARC, CIRCLE, ELLIPSE, POINT and SPLINE become a line, an arc, a circle, an ellipse or elliptical arc, a point
  (construction, as the Point tool makes one) and a spline; LWPOLYLINE and 2D POLYLINE are exploded into lines and
  arcs, their bulges giving the arcs (ezdxf's ``virtual_entities``); a spline-fit POLYLINE (PEDIT Spline) as AutoCAD
  draws it, straight through its fitted vertices, never its hidden frame; widths and linetypes are ignored.
- A spline with control points becomes a control-point B-spline on exactly the file's curve: clamped at its domain's
  ends when the file's knots are not (OCCT's ``Segment``), and a rational one approximated within 0.000001 mm (taking
  a file with no unit at an inch; the sketch's B-spline has no weights); a spline with fit points only becomes a
  fit-point spline through them, with the file's end tangents (backlog P7 waits for Control Point Frame editing, G7).
- "Any 3D geometry contained in the DXF file is ignored" (the SPEC's [A4]): a 3D face, solid, mesh or surface, and a
  curve or polyline that does not lie flat in a plane parallel to XY (skipped whole), are skipped and counted; a flat
  one is projected onto XY, whichever way its extrusion points (an arc drawn with the extrusion (0, 0, -1) runs the
  other way in XY).
- Blocks (INSERT, MINSERT's array too) are exploded with their insertion point, scale and rotation, nested blocks
  too, as AutoCAD's Explode does (Confirm row DX4); a non-uniform scale turns a circle into an ellipse. Geometry on
  layer 0 inside a block takes the block reference's layer (AutoCAD's display rule), the rest keeps its own.
- TEXT, MTEXT, ATTRIB and ATTDEF, dimensions and hatches are skipped and counted (decision 160); every other entity
  is counted by its DXF name, in a block too (what ezdxf cannot carry through the block's transform).
- ``$INSUNITS`` names the unit (``UNIT_MM``'s exact factors); 0, or a unit JJ CAD does not know, is "no units".
- Geometry on the layer "Construction" (any case: a DXF layer name is the same whatever its case) comes back as
  construction geometry, where JJ CAD's own Export DXF writes it, so its round trip keeps it; every other layer is
  normal geometry (decision 167, a JJ CAD addition: Fusion documents no layer mapping).
- A file ezdxf cannot read even in its recover mode, or in which recover mode finds nothing, is refused in one plain
  sentence; a file only recover mode reads is noted.
- Damage past what recover mode mends (item E20's fuzz, ``tests/unit/test_dxf_fuzz.py``): an entity ezdxf cannot make
  sense of (a damaged name, layer or vertex) is skipped whole and counted as damaged; a piece holding a number no
  drawing has (infinity, not-a-number, or further out than ``imported.LARGEST``) is skipped and counted the same way,
  piece by piece (a polyline with one such vertex keeps its other sides); anything else a damaged file
  makes of the reader is the same one-sentence refusal. ``read_dxf`` gives a drawing or raises ``ImportFileError``,
  nothing else.
- A crafted file (Phase 2.5 item E15). A block reference draws its block again wherever it stands, a block can hold
  references, and MINSERT repeats one in rows and columns, so a file of 28,000 bytes can ask for 65,536 lines (read
  in 3.2 s) and one MINSERT for a million (20 s). What the model space's references would draw is counted from the
  blocks before any is exploded (``drawn_by``: each entity by its size, a spline's points and a hatch's boundary
  with a polyline's vertices, and any entity at least by the DXF tags it writes, a mesh's faces or a hatch's spline
  edge as much as a polyline's vertices; a reference's attributes at each of its copies), and a file whose references repeat more than ``imported.EXPANDED_MOST`` pieces past
  one copy of each block is refused whole in one sentence with its count; so is one whose block holds itself. What
  the model space holds outright is not counted, nor a block's first copy.

Parsing is pure Python in this process: architecture rule 10's worker is for OCCT's reader and checker, which a DXF
never reaches (the SPEC's X3).
"""

from __future__ import annotations

import dataclasses
import logging
import math
from pathlib import Path

from jjcad.core.errors import coded
from jjcad.core.sketch import splines
from jjcad.core.sketch.dxf_export import CONSTRUCTION_LAYER
from jjcad.core.sketch.imported import DAMAGED, EXPANDED_MOST, NESTED_MOST, UNIT_MM, ImportedDrawing, ImportFileError, too_many_drawn
from jjcad.core.sketch.model import Arc, BSpline, Circle, Ellipse, EllipseArc, Line, Point, Spline

log = logging.getLogger(__name__)

TAU = 2 * math.pi
FLAT = 1e-9  # a coordinate along Z or an extrusion's X and Y this small is flat
SMALL = 1e-9  # a curve shorter or smaller than this in the file's units is too small to draw
APPROX_MM = 1e-6  # a rational spline's approximation, in millimetres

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


def _repeats(entity) -> int:
    """How many references an INSERT stands for: one, or a MINSERT's rows times its columns."""
    try:
        return max(1, int(entity.dxf.get("row_count", 1))) * max(1, int(entity.dxf.get("column_count", 1)))
    except (TypeError, ValueError, OverflowError):
        return 1


TAGS_PER_PIECE = 16  # the DXF tags one piece stands for: a line writes 12, a circle 10, a text 12 (ezdxf 1.4.5)


def _written(part) -> int:
    """What an entity holds, whatever its kind: the DXF tags it writes, one piece for every ``TAGS_PER_PIECE``
    (item E15's check, session PP70). ezdxf copies and transforms all an entity holds at each copy of its block (a
    mesh's vertices and faces, a hatch's edges and their control points, an image's boundary, proxy graphics), and
    what it holds is what it writes, so this bounds a copy's cost for every kind, the kinds ``_size`` names and those
    it does not. Nothing for an entity that cannot be written (damaged): ``_size`` counts it one."""
    from ezdxf.lldxf.tagwriter import TagCollector

    try:
        tags = TagCollector()
        part.export_dxf(tags)
    except Exception:  # noqa: BLE001 - damaged past writing, or no entity of ezdxf's
        return 0
    return len(tags.tags) // TAGS_PER_PIECE


def _size(part) -> int:
    """What one entity of a block costs each time the block is drawn, in pieces: a polyline its vertices (each a
    side), a spline its control and fit points (each copy is interpolated or clamped again), a hatch the vertices
    and edges of its boundary (ezdxf copies them for each copy), any other entity one; and any entity, these
    included, at least what it writes (``_written``: a mesh of 5,000 faces 2,500). One for an entity too damaged to
    count: the read skips it."""
    kind = part.dxftype()
    named = 1
    try:
        if kind == "LWPOLYLINE":
            named = max(1, len(part))
        elif kind == "POLYLINE":
            named = max(1, len(part.vertices))
        elif kind == "SPLINE":
            named = max(1, len(part.control_points) + len(part.fit_points))
        elif kind in HATCH_TYPES:
            named = max(1, sum(max(1, len(getattr(path, "vertices", ()) or getattr(path, "edges", ()))) for path in part.paths))
    except Exception:  # noqa: BLE001 - damaged past counting
        named = 1
    return max(named, _written(part))


def _attributes(reference) -> int:
    """What a block reference's own attributes cost each time it is made: each by its size. ezdxf copies them with
    every copy of the reference, a MINSERT's every cell and a nested reference at every copy of its block."""
    return sum(_size(attribute) for attribute in getattr(reference, "attribs", None) or ())


def _too_deep(doc) -> ImportFileError:
    return coded(ImportFileError(f"{doc_name(doc)} was not read: its blocks are nested more than {NESTED_MOST} deep, the most JJ CAD follows."), "import.file.too_much", detail="block nesting")


def doc_name(doc) -> str:
    return str(getattr(doc, "jjcad_name", "The file"))


def drawn_by(
    doc,
    entity,
    counted: dict[str, float] | None = None,
    inside: tuple[str, ...] = (),
    held: dict[str, float] | None = None,
    heights: dict[str, int] | None = None,
) -> float:
    """How many pieces the block reference ``entity`` would draw once exploded, its nested references and a
    MINSERT's rows and columns counted through, without exploding any (item E15): each entity by its size
    (``_size``), the reference's attributes at each copy. Infinity for a block that holds itself. ``counted`` keeps
    each block's count, so a block named a thousand times is counted once, and ``heights`` how deep its blocks go
    below it, so a block reached deeper than where it was counted still counts its depth; ``held`` gathers what each
    block reached holds itself, its references apart. A reference counts one piece at the least (an empty block's,
    or a block the file does not define: the read still makes each copy), and blocks nested past ``NESTED_MOST`` are
    refused, wherever the nest is reached."""
    counted = {} if counted is None else counted
    heights = {} if heights is None else heights
    name = str(entity.dxf.get("name", ""))
    if name in inside:
        return math.inf
    if name not in counted:
        if len(inside) >= NESTED_MOST:
            raise _too_deep(doc)
        block = doc.blocks.get(name)
        total, own, kept, height = 0.0, 0.0, 0.0, 0
        for part in block if block is not None else ():
            if part.dxftype() == "INSERT":
                total += drawn_by(doc, part, counted, (*inside, name), held, heights)
                height = max(height, 1 + heights.get(str(part.dxf.get("name", "")), 0))
                kept += _attributes(part)  # counted in the reference's own count, and held by this block once
            else:
                own += _size(part)
        counted[name], heights[name] = total + own, height
        if held is not None:
            held[name] = own + kept
    elif len(inside) + heights.get(name, 0) >= NESTED_MOST:  # counted where it was reached shallower: its depth from here
        raise _too_deep(doc)
    # a reference to an empty block, or to none, is still made: one piece; its attributes are copied with each copy
    return _repeats(entity) * (max(1.0, counted[name]) + _attributes(entity))


def refuse_past_the_most(doc, name: str) -> None:
    """Refuse a file whose model space's block references would repeat more than ``EXPANDED_MOST`` pieces, or name
    a block that holds itself, before anything of it is read. What is counted is what the references draw past one
    copy of each block they reach: a block drawn once, however large, is geometry the file holds outright, bounded
    by its size, and is read (a traced outline kept in one block); the copies after it are what multiply."""
    counted: dict[str, float] = {}
    held: dict[str, float] = {}
    heights: dict[str, int] = {}
    total = outright = 0.0
    doc.jjcad_name = name  # for the count's own refusal (``doc_name``)
    for entity in doc.modelspace():
        if entity.dxftype() == "INSERT":
            total += drawn_by(doc, entity, counted, (), held, heights)
            outright += _attributes(entity)  # a model-space reference's own attributes, one copy: what the file holds
    if math.isinf(total):
        raise coded(ImportFileError(f"{name} was not read: a block in it holds itself, so its drawing has no end."), "import.file.too_much", detail="a block reference cycle")
    if total - sum(held.values()) - outright > EXPANDED_MOST:
        raise too_many_drawn(name, "block references", int(total))


class _Reader:
    def __init__(self, name: str) -> None:
        self.drawing = ImportedDrawing(name)
        self.approximated: list[float] = []  # each rational spline's approximation error in millimetres

    def skip(self, kind: str) -> None:
        self.drawing.skipped[kind] += 1

    # -- the walk ------------------------------------------------------------------------------------------------
    def whole(self, entity) -> None:
        """One of the model space's entities, read whole or not at all: where ezdxf cannot make sense of it (a name,
        a layer or a vertex damaged past what its recover mode mends) it is skipped and counted as damaged, with
        nothing of it kept (a polyline is never left as some of its sides; item E20's fuzz)."""
        drawing = self.drawing
        mark, skipped, approximated = len(drawing.entities), drawing.skipped.copy(), len(self.approximated)
        try:
            self.walk(entity)
        except Exception as exc:  # noqa: BLE001 - ezdxf raises its own errors, AttributeError and more on damaged data
            log.warning("a damaged entity skipped: %s: %s", type(exc).__name__, exc, exc_info=True)  # the traceback: a fault of the reader's own shows here too
            del drawing.entities[mark:], drawing.layers[mark:], self.approximated[approximated:]
            drawing.skipped = skipped
            drawing.skipped[DAMAGED] += 1

    def walk(self, entity, block_layer: str | None = None) -> None:
        kind = entity.dxftype()
        layer = entity.dxf.get("layer", "0")
        if block_layer is not None and layer == "0":
            layer = block_layer
        if kind in TEXT_TYPES or kind in DIMENSION_TYPES or kind in HATCH_TYPES or kind in SOLID_3D_TYPES:
            self.skip(_kind_of(kind))
        elif kind == "INSERT":
            self.insert(entity, layer)
        elif kind in ("LWPOLYLINE", "POLYLINE"):
            self.polyline(entity, layer)
        elif kind in HANDLERS:
            try:
                HANDLERS[kind](self, entity, layer)
            except (ValueError, ArithmeticError) as exc:  # a degenerate entity (a zero axis, a bad knot vector)
                log.warning("%s %s skipped: %s", kind, entity.dxf.get("handle", "?"), exc)
                self.skip("spline" if kind == "SPLINE" else "small")
        else:
            self.skip(kind)

    def insert(self, entity, layer: str) -> None:
        if entity.attribs:  # a block reference's attributes are text, stored once for a whole MINSERT array
            self.drawing.skipped["text"] += len(entity.attribs)
        arrays = list(entity.multi_insert()) if entity.mcount > 1 else [entity]
        for one in arrays:
            try:  # what ezdxf cannot carry through the block's transform is counted like the same entity in model space
                parts = list(one.virtual_entities(skipped_entity_callback=self._dropped))
            except Exception as exc:  # noqa: BLE001 - ezdxf refuses a transform it cannot do (a sheared block)
                log.warning("block %s not exploded: %s", entity.dxf.get("name", "?"), exc)
                self.skip("INSERT")
                continue
            for part in parts:
                self.walk(part, layer)

    def _dropped(self, entity, reason: str) -> None:
        log.info("%s in a block not exploded: %s", entity.dxftype(), reason)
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
        for part in entity.virtual_entities():  # LINE and ARC, the arcs from the bulges, in the polyline's OCS
            self.walk(part, layer)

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
        from jjcad.kernel.bspline2d import clamped

        # millimetres per file unit; a file with no unit is taken at an inch, the larger of the design's two units, so
        # the approximation holds whichever of them the insert uses (Insert DXF's other units are rare for such a file)
        per_unit = UNIT_MM[self.drawing.unit] if self.drawing.unit else UNIT_MM["in"]
        poles = [(float(p[0]), float(p[1])) for p in entity.control_points]
        made = clamped(poles, [float(k) for k in entity.knots], int(entity.dxf.degree), [float(w) for w in entity.weights], APPROX_MM / per_unit)
        if made.approximated:
            self.approximated.append(made.error * per_unit)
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


def read_dxf(path) -> ImportedDrawing:
    """The model space of the DXF file at ``path`` as sketch geometry in the file's units (see the module)."""
    path = Path(path)
    if not path.is_file():
        raise ImportFileError(f"{path} does not exist.")
    doc, repaired = _open(path)
    reader = _Reader(path.name)
    try:
        code = int(doc.header.get("$INSUNITS", 0) or 0)
        reader.drawing.unit = reader.drawing.stated_unit = INSUNITS.get(code)
        refuse_past_the_most(doc, path.name)
        for entity in doc.modelspace():
            reader.whole(entity)
    except ImportFileError:
        raise
    except Exception as exc:  # noqa: BLE001 - whatever a damaged file makes of ezdxf outside one entity is the file's fault (item E20)
        log.warning("%s: the DXF reader failed: %s: %s", path.name, type(exc).__name__, exc, exc_info=True)
        words = f"{path.name} could not be read: it is not a DXF file, or it is damaged."
        raise coded(ImportFileError(words), "import.file.invalid", detail=f"{type(exc).__name__}: {exc}") from None
    drawing = reader.drawing
    drawing.entities = [
        dataclasses.replace(e, linetype="construction") if layer.casefold() == CONSTRUCTION_LAYER.casefold() else e for e, layer in zip(drawing.entities, drawing.layers)
    ]
    if repaired:
        reader.drawing.notes.append(f"{path.name} is damaged; it was read in recover mode, which repairs what it can.")
    if reader.approximated:
        n, worst = len(reader.approximated), max(reader.approximated)
        within = "0.000001 mm" if worst <= APPROX_MM else f"{worst:.2g} mm"  # what OCCT reached, when it is more than was asked
        reader.drawing.notes.append(f"{n} rational spline{'s' if n > 1 else ''} approximated within {within}.")
    log.info("%s: %d entities read, skipped %s, unit %s", path.name, len(reader.drawing.entities), dict(reader.drawing.skipped), reader.drawing.unit)
    return reader.drawing
