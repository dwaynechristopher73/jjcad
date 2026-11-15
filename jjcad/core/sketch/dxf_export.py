"""DXF writing through ezdxf (Phase 2 chunk 6 item X5; decision 159; no Qt).

``write_dxf(sketch, path, options)`` writes a sketch's geometry as Fusion's Export DXF does (the SPEC's X5; [A8] [A9]
in ``docs/research/chunk-6-dxf-svg-spec.md`` section 1), in the sketch's own X and Y:

- The Unit: every length is divided by the unit's millimetres (``UNIT_MM``'s exact factors, as the reader multiplies
  by them). R2010 names the unit in ``$INSUNITS``; R12 cannot, so its numbers carry none (the dialog says so).
- Points, Projected and Construction, Fusion's "Visible Geometry" boxes: a point is written as a POINT when Points is
  ticked; nothing in a sketch is projected until Phase 4, so Projected changes nothing yet; construction geometry is
  written on its own layer, "Construction" (a JJ CAD addition), when Construction is ticked and left out when not.
  The rest is on layer 0.
- Lines and arcs joined end to end (ends within 0.000001 mm, the reader's join) are written as chains: two or more as
  one LWPOLYLINE, R12's 2D POLYLINE, the arcs as bulges (Confirm row DX13, a JJ CAD addition); a chain stops where
  three or more ends meet; a lone line or arc is a LINE or an ARC.
- Circles are CIRCLEs; ellipses and elliptical arcs ELLIPSEs; fit-point and control-point splines SPLINEs on the same
  curve's clamped control points (``kernel.bspline2d.control_form``). Text is written as its letter outlines (D3 of
  2026-10-27): each straight piece a LINE, each curved one a SPLINE.
- R12 has no ELLIPSE, SPLINE or LWPOLYLINE: ellipses, splines and the letters' curves become 2D POLYLINEs within
  0.1 mm of the curve, Fusion's own polyline tolerance ("Defaults to 0.01 cm.", the SPEC's [A11]).

A sketch with nothing to write under the options chosen is refused in words before any file is written.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from pathlib import Path

from jjcad.core.sketch.curve_types import text_pieces
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.imported import UNIT_MM
from jjcad.core.errors import carry
from jjcad.core.sketch.model import Arc, Ellipse, EllipseArc, Entity, Line, Sketch, SketchError

log = logging.getLogger(__name__)

VERSIONS = ("R2010", "R12")  # the version choice, a JJ CAD addition (Inventor offers versions)
UNITS = ("mm", "cm", "m", "in", "ft")  # Fusion's length units
INSUNITS = {"mm": 4, "cm": 5, "m": 6, "in": 1, "ft": 2}  # the DXF reference's $INSUNITS codes
CONSTRUCTION_LAYER = "Construction"
POLYLINE_MM = 0.1  # R12's polylines for ellipses and splines ([A11]: "Defaults to 0.01 cm.")
JOIN_MM = 1e-6  # ends this close are one point of a chain (the reader's join, P18's rule)
CHAINED = ("line", "arc")


@dataclass(frozen=True)
class DxfExportOptions:
    unit: str = "mm"
    version: str = "R2010"
    points: bool = True
    projected: bool = True  # no projected geometry until Phase 4: shown, changes nothing
    construction: bool = True


def _ends(e: Entity) -> tuple[tuple[float, float], tuple[float, float]]:
    return (e.start, e.end)  # type: ignore[attr-defined]


def chains(sketch: Sketch, ids: list[str]) -> list[tuple[list[tuple[str, bool]], bool]]:
    """The lines and arcs ``ids`` as chains joined end to end: each chain a list of (entity ID, forward) in travel
    order (forward: from the entity's start to its end) and whether it closes on itself. A chain runs through a point
    where exactly two ends meet; one, three or more end it. The ends are kept in a grid of ``JOIN_MM`` cells, so a
    large sketch chains in linear time."""
    cells: dict[tuple[int, int], list[int]] = {}
    nodes: list[tuple[tuple[float, float], list[tuple[str, str]]]] = []
    node_of: dict[tuple[str, str], int] = {}
    for entity_id in ids:
        for role, point in zip(("start", "end"), _ends(sketch.entities[entity_id])):
            cx, cy = math.floor(point[0] / JOIN_MM), math.floor(point[1] / JOIN_MM)
            found = next(
                (n for dx in (-1, 0, 1) for dy in (-1, 0, 1) for n in cells.get((cx + dx, cy + dy), ()) if math.dist(nodes[n][0], point) <= JOIN_MM),
                None,
            )
            if found is None:
                found = len(nodes)
                nodes.append((point, []))
                cells.setdefault((cx, cy), []).append(found)
            nodes[found][1].append((entity_id, role))
            node_of[(entity_id, role)] = found
    seen: set[str] = set()
    out: list[tuple[list[tuple[str, bool]], bool]] = []

    def walk(entity_id: str, role: str) -> tuple[list[tuple[str, bool]], bool]:
        chain: list[tuple[str, bool]] = []
        first = entity_id
        while True:
            seen.add(entity_id)
            chain.append((entity_id, role == "start"))
            far = (entity_id, "end" if role == "start" else "start")
            meeting = nodes[node_of[far]][1]
            if len(meeting) != 2:
                return chain, False
            entity_id, role = meeting[0] if meeting[1] == far else meeting[1]
            if entity_id in seen:
                return chain, entity_id == first

    for _point, meeting in nodes:  # open chains first, from their loose or branching ends
        if len(meeting) != 2:
            for entity_id, role in meeting:
                if entity_id not in seen:
                    out.append(walk(entity_id, role))
    for entity_id in ids:  # what is left are closed loops
        if entity_id not in seen:
            out.append(walk(entity_id, "start"))
    return out


class _Writer:
    def __init__(self, sketch: Sketch, options: DxfExportOptions) -> None:
        from ezdxf.filemanagement import new

        if options.unit not in UNIT_MM:
            raise SketchError(f"{options.unit!r} is not a unit JJ CAD knows")
        if options.version not in VERSIONS:
            raise SketchError(f"DXF {options.version} is not a version JJ CAD writes: choose R2010 or R12")
        self.sketch, self.options = sketch, options
        self.r12 = options.version == "R12"
        self.scale = 1.0 / UNIT_MM[options.unit]
        quiet = logging.getLogger("ezdxf")
        level = quiet.level
        if self.r12:  # ezdxf.new sets the units even to 0 and warns that R12 cannot hold them, which the dialog says
            quiet.setLevel(logging.ERROR)
        try:
            self.doc = new(options.version, units=0 if self.r12 else INSUNITS.get(options.unit, 0))
        finally:
            quiet.setLevel(level)
        if not self.r12:
            self.doc.header["$INSUNITS"] = INSUNITS.get(options.unit, 0)
        self.msp = self.doc.modelspace()
        self.count = 0

    def xy(self, point: tuple[float, float]) -> tuple[float, float]:
        return (point[0] * self.scale, point[1] * self.scale)

    def attribs(self, entity: Entity) -> dict:
        if entity.linetype == "construction" and entity.type != "point":
            if CONSTRUCTION_LAYER not in self.doc.layers:
                self.doc.layers.add(CONSTRUCTION_LAYER, color=8)  # grey, as construction geometry is drawn
            return {"layer": CONSTRUCTION_LAYER}
        return {"layer": "0"}

    def written(self, entity: Entity) -> bool:
        if entity.type == "point":
            return self.options.points
        return entity.linetype != "construction" or self.options.construction

    # -- the entities ------------------------------------------------------------------------------------------------
    def write(self) -> int:
        entities = [e for e in self.sketch.entities.values() if self.written(e)]
        for layer_construction in (False, True):  # chains never cross layers
            ids = [e.id for e in entities if e.type in CHAINED and (e.linetype == "construction") == layer_construction]
            for chain, closed in chains(self.sketch, ids):
                self.chain(chain, closed)
        for e in entities:
            if e.type not in CHAINED:
                self.entity(e)
        return self.count

    def chain(self, chain: list[tuple[str, bool]], closed: bool) -> None:
        entities = [self.sketch.entities[entity_id] for entity_id, _forward in chain]
        if len(chain) == 1 and not closed:
            self.single(entities[0])
            return
        vertices = []
        for (_entity_id, forward), e in zip(chain, entities):
            start = _ends(e)[0 if forward else 1]
            bulge = math.tan((e.sweep if isinstance(e, Arc) else 0.0) / 4) * (1 if forward else -1)
            vertices.append((*self.xy(start), bulge))
        if not closed:  # the open chain's last point: the far end of its last piece
            vertices.append((*self.xy(_ends(entities[-1])[1 if chain[-1][1] else 0]), 0.0))
        attribs = self.attribs(entities[0])
        if self.r12:
            self.msp.add_polyline2d(vertices, format="xyb", close=closed, dxfattribs=attribs)
        else:
            self.msp.add_lwpolyline(vertices, format="xyb", close=closed, dxfattribs=attribs)
        self.count += 1

    def single(self, e: Entity) -> None:
        attribs = self.attribs(e)
        if isinstance(e, Line):
            self.msp.add_line(self.xy(e.start), self.xy(e.end), dxfattribs=attribs)
        elif isinstance(e, Arc):
            lo, hi = e.span  # a DXF arc runs counter-clockwise
            self.msp.add_arc(self.xy(e.center), e.radius * self.scale, math.degrees(lo), math.degrees(hi), dxfattribs=attribs)
        self.count += 1

    def entity(self, e: Entity) -> None:
        attribs = self.attribs(e)
        if e.type == "point":
            self.msp.add_point(self.xy(e.at), dxfattribs=attribs)  # type: ignore[attr-defined]
            self.count += 1
        elif e.type == "circle":
            self.msp.add_circle(self.xy(e.center), e.radius * self.scale, dxfattribs=attribs)  # type: ignore[attr-defined]
            self.count += 1
        elif isinstance(e, (Ellipse, EllipseArc)) and not self.r12:
            self.ellipse(e, attribs)
        elif e.type == "text":
            try:
                pieces = text_pieces(e)  # type: ignore[arg-type]
            except SketchError as exc:
                raise SketchError(f"{e.id}'s text cannot be written: {exc}") from None
            for piece in pieces:
                self.curve(piece, attribs, e.id, straight_ok=True)
        else:
            curve = spec_of(e).curve2d
            if curve is None:
                log.warning("%s (%s) has no curve to write; left out", e.id, e.type)
                return
            self.curve(curve(e), attribs, e.id)

    def ellipse(self, e: Ellipse | EllipseArc, attribs: dict) -> None:
        major, minor, angle = e.major, e.minor, e.angle
        t0, t1 = (e.start_param, e.end_param) if isinstance(e, EllipseArc) else (0.0, 2 * math.pi)
        if minor > major:  # DXF's ratio is at most 1: the longer axis is the major one, the parameter a quarter turn back
            major, minor, angle, t0, t1 = minor, major, angle + math.pi / 2, t0 - math.pi / 2, t1 - math.pi / 2
        if t1 < t0:
            t1 += 2 * math.pi
        axis = (major * math.cos(angle) * self.scale, major * math.sin(angle) * self.scale)
        self.msp.add_ellipse(self.xy(e.center), (*axis, 0.0), minor / major, t0, t1, dxfattribs=attribs)
        self.count += 1

    def curve(self, curve, attribs: dict, entity_id: str, straight_ok: bool = False) -> None:
        """A ``Geom2d`` curve of the entity ``entity_id``: a LINE when straight (a letter's piece), else a SPLINE, or
        R12's polyline within 0.1 mm. A curve the kernel cannot turn into a spline is refused by the entity's id, the
        kernel's own words kept for the log (item E6a)."""
        from jjcad.kernel.bspline2d import control_form, ends, is_straight, polyline_within

        if straight_ok and is_straight(curve):
            a, b = ends(curve)
            self.msp.add_line(self.xy(a), self.xy(b), dxfattribs=attribs)
        elif self.r12:
            points = [self.xy(p) for p in polyline_within(curve, POLYLINE_MM)]
            closed = len(points) > 2 and math.dist(points[0], points[-1]) <= JOIN_MM * self.scale
            self.msp.add_polyline2d(points[:-1] if closed else points, close=closed, dxfattribs=attribs)
        else:
            try:
                form = control_form(curve)
            except ValueError as exc:
                raise carry(SketchError(f"{entity_id} cannot be written: {exc}"), exc) from None
            poles = [self.xy(p) for p in form.poles]
            if form.weights is None:
                self.msp.add_open_spline(poles, form.degree, form.flat_knots, dxfattribs=attribs)
            else:
                self.msp.add_rational_spline(poles, form.weights, form.degree, form.flat_knots, dxfattribs=attribs)
        self.count += 1


def dxf_drawing(sketch: Sketch, options: DxfExportOptions | None = None, name: str = "The sketch"):
    """``sketch`` as an ezdxf document in memory (see the module) and the number of DXF entities in it, so a refusal
    comes before a file is asked for. ``SketchError`` in words for nothing to write or a letter that cannot be built."""
    writer = _Writer(sketch, options or DxfExportOptions())
    count = writer.write()
    if not count:
        raise SketchError(f"{name} has nothing to export with these settings")
    return writer.doc, count


def save_dxf(doc, path) -> None:
    """Save ``doc`` to ``path``; ``SketchError`` naming the file and the reason when it cannot be written."""
    path = Path(path)
    try:
        doc.saveas(path)
    except OSError as exc:
        raise SketchError(f"{path.name} could not be written: {exc.strerror or exc}") from None
    log.info("%s: written (%s)", path.name, doc.dxfversion)


def write_dxf(sketch: Sketch, path, options: DxfExportOptions | None = None, name: str = "The sketch") -> int:
    """Write ``sketch`` to the DXF file at ``path`` (see the module); returns the number of DXF entities written."""
    doc, count = dxf_drawing(sketch, options, name)
    save_dxf(doc, path)
    return count
