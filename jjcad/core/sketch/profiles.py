"""The 3D side of a sketch: its plane, its OCCT edges, closed profiles and
stable element names.

``SketchPlane`` is a right-handed frame (origin, X, Y, normal) in world
millimetres: the three origin planes, or the plane of a planar body face
(outward normal; the sketch origin is the world origin projected onto the
face's plane, so a face that moves along its normal when a dimension
changes keeps the same sketch coordinates in its plane).

``build_result`` turns a solved ``Sketch`` into a ``SketchResult``: one
``TopoDS_Edge`` per curve (points become vertices), the closed profiles as
faces with holes, the open chains as wires, and a ``NameMap`` giving every
edge the stable name ``E:<sketch>:<entity>`` and every endpoint
``V:<sketch>:<entity>.<role>`` (rule 4 applied to sketches: Phase 4's
Extrude names its faces after these). The profiles are the regions of the
planar split (``core.sketch.regions``, chunk 2): every closed region the
profile curves bound, crossing curves included, so a centerline across a
rectangle gives two faces. The faces' edges are built on vertices shared
at the split's nodes (``BRepBuilderAPI_MakeWire`` copies an edge whose
vertex is not the wire's own, measured in chunk 2, so edges with their own
vertices would not be the ones in the face) and are named in
``SketchResult.profile_names``: ``E:Sketch1:L1`` for an entity that is
whole in the split, ``E:Sketch1:L1#k`` for the k-th piece (from 1 along
the entity) of one that is cut; one edge per piece, shared by the regions
on both sides. ``names`` keeps the stand-alone entity edges with their
named endpoints (``E:Sketch1:L1``, ``V:Sketch1:L1.start``) and the piece
edges (``E:Sketch1:L1#k``), so Phase 4 names an extruded side face from
``profile_names.id_of(edge)``. Construction geometry never bounds a
profile; a centerline does (reference section 2.1). ``find_loops`` still
gives the open chains (and the simple loops) for the wires.
"""

from __future__ import annotations

import logging
import math
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeVertex, BRepBuilderAPI_MakeWire
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.GC import GC_MakeArcOfCircle
from OCP.ShapeFix import ShapeFix_Face
from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pln, gp_Pnt, gp_Vec
from OCP.TopAbs import TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_VERTEX
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Edge, TopoDS_Face, TopoDS_Shape, TopoDS_Vertex, TopoDS_Wire

from jjcad.core.naming import NameMap
from jjcad.core.sketch.entity_types import spec_of
from jjcad.core.sketch.model import Arc, Circle, Line, Point, Sketch, SketchError
from jjcad.core.sketch.passes import walked
from jjcad.core.sketch.regions import Cycle, Region, SubEdge, assemble, cell, cycles, cycles_keeping, profile_keys
from jjcad.core.sketch.solve import SolveReport

log = logging.getLogger(__name__)

JOIN_TOLERANCE = 1e-6  # mm: endpoints this close are one node of the profile graph
ORIGIN_PLANES = ("XY", "XZ", "YZ")
Step = Callable[[str, float], None]


@dataclass(frozen=True)
class SketchPlane:
    origin: tuple[float, float, float]
    x_dir: tuple[float, float, float]
    y_dir: tuple[float, float, float]

    @property
    def normal(self) -> tuple[float, float, float]:
        ax, ay, az = self.x_dir
        bx, by, bz = self.y_dir
        return (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)

    def to_3d(self, x: float, y: float) -> tuple[float, float, float]:
        ox, oy, oz = self.origin
        return (
            ox + x * self.x_dir[0] + y * self.y_dir[0],
            oy + x * self.x_dir[1] + y * self.y_dir[1],
            oz + x * self.x_dir[2] + y * self.y_dir[2],
        )

    def to_2d(self, point: tuple[float, float, float]) -> tuple[float, float]:
        dx, dy, dz = (point[i] - self.origin[i] for i in range(3))
        return (dx * self.x_dir[0] + dy * self.x_dir[1] + dz * self.x_dir[2], dx * self.y_dir[0] + dy * self.y_dir[1] + dz * self.y_dir[2])

    def pnt(self, x: float, y: float) -> gp_Pnt:
        return gp_Pnt(*self.to_3d(x, y))

    def gp_plane(self) -> gp_Pln:
        return gp_Pln(gp_Ax3_from(self))

    def ray_hit(self, eye: tuple[float, float, float], direction: tuple[float, float, float]) -> tuple[float, float] | None:
        """Where a ray from ``eye`` along ``direction`` meets the plane, in
        sketch coordinates; None when the ray is parallel to the plane."""
        n = self.normal
        denom = sum(d * c for d, c in zip(direction, n))
        if abs(denom) < 1e-12:
            return None
        t = sum((o - e) * c for o, e, c in zip(self.origin, eye, n)) / denom
        hit = tuple(e + t * d for e, d in zip(eye, direction))
        return self.to_2d(hit)  # type: ignore[arg-type]


def gp_Ax3_from(plane: SketchPlane):
    from OCP.gp import gp_Ax3

    return gp_Ax3(gp_Pnt(*plane.origin), gp_Dir(*plane.normal), gp_Dir(*plane.x_dir))


def origin_plane(name: str) -> SketchPlane:
    """The three origin planes, each with Z (or Y for XY) as the sketch's up."""
    if name == "XY":
        return SketchPlane((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    if name == "XZ":
        return SketchPlane((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))  # normal -Y
    if name == "YZ":
        return SketchPlane((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))  # normal +X
    raise SketchError(f"{name!r} is not an origin plane; choose XY, XZ or YZ")


def _unit(v: tuple[float, float, float]) -> tuple[float, float, float]:
    length = math.sqrt(sum(c * c for c in v))
    if length == 0:
        raise SketchError("A sketch plane direction has no length")
    return (v[0] / length, v[1] / length, v[2] / length)


def _cross(a, b) -> tuple[float, float, float]:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def face_plane(face: TopoDS_Shape) -> SketchPlane:
    """The plane of a planar face: outward normal, X along the face plane's
    own X axis, origin at the world origin projected onto the plane."""
    f: TopoDS_Face = TopoDS.Face_s(face)
    adaptor = BRepAdaptor_Surface(f)
    try:
        pln = adaptor.Plane()
    except Exception as exc:  # OCCT raises Standard_NoSuchObject for non-planes
        raise SketchError("A sketch needs a flat face") from exc
    d = pln.Axis().Direction()
    sign = -1.0 if f.Orientation() == TopAbs_REVERSED else 1.0
    normal = _unit((sign * d.X(), sign * d.Y(), sign * d.Z()))
    xd = pln.XAxis().Direction()
    x_dir = _unit((xd.X(), xd.Y(), xd.Z()))
    y_dir = _unit(_cross(normal, x_dir))
    loc = pln.Location()
    # the world origin projected onto the plane
    distance = sum((0.0 - c) * n for c, n in zip((loc.X(), loc.Y(), loc.Z()), normal))
    origin = tuple(-distance * n for n in normal)
    return SketchPlane(origin, x_dir, y_dir)  # type: ignore[arg-type]


def plane_from_params(plane: dict[str, Any], bodies: dict[str, Any] | None = None, sketch_name: str = "the sketch") -> SketchPlane:
    """Resolve a sketch's ``plane`` parameter against the bodies that exist
    at this point in the history. A missing face is a plain-English error."""
    kind = plane.get("kind")
    if kind == "origin":
        return origin_plane(str(plane.get("name", "XY")))
    if kind == "face":
        face_id = str(plane.get("id", ""))
        for body in (bodies or {}).values():
            if face_id in body.names:
                return face_plane(body.names.shape_of(face_id))
        raise SketchError(f"{sketch_name} was drawn on face {face_id}, which no longer exists")
    raise SketchError(f"{sketch_name} has an unknown plane {plane!r}")


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------


@dataclass
class SketchResult:
    name: str
    plane: SketchPlane
    sketch: Sketch  # the solved copy
    report: SolveReport
    edges: dict[str, TopoDS_Shape] = field(default_factory=dict)  # entity ID -> edge (or vertex for a point)
    compound: TopoDS_Shape = field(default_factory=TopoDS_Compound)  # every entity's shape
    profiles: list[TopoDS_Shape] = field(default_factory=list)  # one face per region of the split (holes included), smallest first
    profile_loops: list[list[str]] = field(default_factory=list)  # entity IDs round each profile's outer boundary
    regions: list[Region] = field(default_factory=list)  # the regions the faces were built from, in the same order
    profile_ids: list[str] = field(default_factory=list)  # each profile's id, made from its boundary (``regions.profile_keys``, item E2)
    profile_names: NameMap = field(default_factory=NameMap)  # the faces' edges: E:<sketch>:<entity> when whole, E:<sketch>:<entity>#k per piece
    open_wires: list[TopoDS_Shape] = field(default_factory=list)
    names: NameMap = field(default_factory=NameMap)
    # what the next build may keep where nothing changed (item E14b): the faces' piece edges by (entity, piece) with the
    # piece as split, their vertices by place, and each face built with the pieces round it
    piece_shapes: dict[tuple[str, int], tuple[tuple, TopoDS_Shape]] = field(default_factory=dict)
    piece_vertices: dict[tuple[float, float], TopoDS_Vertex] = field(default_factory=dict)
    faces: dict[str, tuple[tuple, TopoDS_Shape]] = field(default_factory=dict)
    cycles: list[Cycle] = field(default_factory=list)  # the region split's cycles: the next build keeps the untouched curves' (item E14c)
    chains: list[tuple[list[str], list[TopoDS_Shape]]] = field(default_factory=list)  # each open chain with the wires made of it (item E14c)
    shown: Any = None  # a large sketch ready to draw (``core.sketch.shown.SketchArrays``, item E28), made by a job's thread or at its first showing

    def edge(self, entity_id: str) -> TopoDS_Shape:
        return self.edges[entity_id]


def make_edge(entity, plane: SketchPlane) -> TopoDS_Shape:
    """The entity's edge on the plane (a vertex for a point), from its spec (API 1.9)."""
    return spec_of(entity).make_edge(entity, plane)


def _node_groups(sketch: Sketch) -> dict[str, int]:
    """Point reference -> node of the profile graph: coincident constraints
    first, then endpoints lying on top of each other. The places read so far
    stand in cells of ``JOIN_TOLERANCE``, so an end is compared with those
    beside it and not with every end before it (item E28: 4,000 lines that
    touch nothing took 1.3 s); of several, the earliest read is taken, as
    before."""
    groups = dict(sketch.joined_points())
    next_group = max(groups.values(), default=-1) + 1
    positions: dict[tuple[float, float], list[tuple[int, int, tuple[float, float]]]] = {}  # cell -> (when read, group, place)
    read = 0
    for ref in sketch.point_refs():
        entity = sketch.entities[sketch.entity_of(ref)]
        spec = spec_of(entity)
        if not spec.is_curve or ref.partition(".")[2] not in spec.end_roles_of(entity):
            continue
        xy = sketch.point(ref)
        cx, cy = cell(xy[0], JOIN_TOLERANCE), cell(xy[1], JOIN_TOLERANCE)
        if ref not in groups:
            near = [held for i in (-1, 0, 1) for j in (-1, 0, 1) for held in positions.get((cx + i, cy + j), ()) if math.dist(xy, held[2]) <= JOIN_TOLERANCE]
            if near:
                groups[ref] = min(near)[1]
                continue
            groups[ref] = next_group
            next_group += 1
        positions.setdefault((cx, cy), []).append((read, groups[ref], xy))
        read += 1
    return groups


def find_loops(sketch: Sketch) -> tuple[list[list[str]], list[list[str]]]:
    """Closed loops and open chains among the profile edges (entity IDs in
    walking order). Circles are loops of one."""
    loops: list[list[str]] = []
    chains: list[list[str]] = []
    walked("find_loops", len(sketch.entities))
    groups = _node_groups(sketch)
    ends: dict[str, tuple[int, int]] = {}
    at_node: dict[int, list[str]] = {}
    for entity in sketch.entities.values():
        if not entity.is_profile_edge:
            continue
        spec = spec_of(entity)
        if spec.closed_of(entity):
            loops.append([entity.id])
            continue
        roles = spec.end_roles_of(entity)
        if not roles:
            continue  # a curve with no ends that is not closed joins no chain
        a, b = groups[f"{entity.id}.{roles[0]}"], groups[f"{entity.id}.{roles[-1]}"]
        if a == b:
            loops.append([entity.id])  # its two ends are one node (a spline's ends joined to each other, F17): a loop of one
            continue
        ends[entity.id] = (a, b)
        at_node.setdefault(a, []).append(entity.id)
        at_node.setdefault(b, []).append(entity.id)
    seen: set[str] = set()

    def walk(start_edge: str, from_node: int) -> tuple[list[str], bool]:
        """Follow degree-2 nodes from ``start_edge`` leaving ``from_node``;
        returns the edges and whether the walk came back to its start."""
        path = [start_edge]
        seen.add(start_edge)
        a, b = ends[start_edge]
        node = b if a == from_node else a
        while True:
            edges_here = at_node[node]
            if len(edges_here) != 2:
                return path, False
            nxt = edges_here[0] if edges_here[1] == path[-1] else edges_here[1]
            if nxt == start_edge:
                return path, True
            if nxt in seen:
                return path, False
            path.append(nxt)
            seen.add(nxt)
            a, b = ends[nxt]
            node = b if a == node else a

    for entity_id, (a, b) in ends.items():
        if entity_id in seen:
            continue
        # start from an end of the chain if there is one (a node that is not degree 2)
        if len(at_node[a]) != 2:
            path, closed = walk(entity_id, a)
        elif len(at_node[b]) != 2:
            path, closed = walk(entity_id, b)
        else:
            path, closed = walk(entity_id, a)
        (loops if closed and len(path) >= 2 else chains).append(path)
    return loops, chains


def _wire(result_edges: dict[str, TopoDS_Shape], loop: list[str]) -> TopoDS_Wire:
    maker = BRepBuilderAPI_MakeWire()
    for entity_id in loop:
        maker.Add(TopoDS.Edge_s(result_edges[entity_id]))
    if not maker.IsDone():
        raise SketchError(f"The edges {', '.join(loop)} do not join into a wire")
    return maker.Wire()


def _loop_area_and_point(sketch: Sketch, loop: list[str]) -> tuple[float, tuple[float, float]]:
    """Signed area (shoelace over sampled points) and one point on the loop."""
    pts: list[tuple[float, float]] = []
    for entity_id in loop:
        entity = sketch.entities[entity_id]
        if isinstance(entity, Circle):
            for i in range(32):
                a = 2 * math.pi * i / 32
                pts.append((entity.center[0] + entity.radius * math.cos(a), entity.center[1] + entity.radius * math.sin(a)))
        elif isinstance(entity, Arc):
            for i in range(9):
                a = entity.start_angle + entity.sweep * i / 8
                pts.append((entity.center[0] + entity.radius * math.cos(a), entity.center[1] + entity.radius * math.sin(a)))
        elif isinstance(entity, Line):
            pts.extend([entity.start, entity.end])
    area = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        area += x0 * y1 - x1 * y0
    return abs(area) / 2, pts[0]


def _point_in_loop(sketch: Sketch, loop: list[str], point: tuple[float, float]) -> bool:
    """Even-odd test against the sampled polygon of a loop."""
    pts: list[tuple[float, float]] = []
    for entity_id in loop:
        entity = sketch.entities[entity_id]
        if isinstance(entity, Circle):
            return math.dist(point, entity.center) < entity.radius
        if isinstance(entity, Arc):
            for i in range(9):
                a = entity.start_angle + entity.sweep * i / 8
                pts.append((entity.center[0] + entity.radius * math.cos(a), entity.center[1] + entity.radius * math.sin(a)))
        elif isinstance(entity, Line):
            pts.append(entity.start)
    inside = False
    px, py = point
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        if (y0 > py) != (y1 > py):
            x = x0 + (py - y0) * (x1 - x0) / (y1 - y0)
            if x > px:
                inside = not inside
    return inside


class _PieceEdges:
    """The faces' edges, one per (entity, piece) and shared by every region
    that uses the piece, built on one vertex per node so ``MakeWire`` keeps
    them as they are. Named ``E:<sketch>:<entity>`` when the entity is
    whole, ``E:<sketch>:<entity>#k`` for its k-th piece."""

    def __init__(self, result: SketchResult, found: list[Region], kept: SketchResult | None = None, unchanged: frozenset[str] = frozenset()) -> None:
        self.result = result
        self.pieces: dict[str, int] = {}
        for region in found:
            for edge in list(region.boundary) + [e for hole in region.holes for e in hole]:
                self.pieces[edge.entity_id] = max(self.pieces.get(edge.entity_id, 0), edge.index + 1)
        self.shapes: dict[tuple[str, int], TopoDS_Shape] = {}
        self.vertices: dict[tuple[float, float], TopoDS_Vertex] = result.piece_vertices  # this build's, which the next may keep
        # the last build's pieces and vertices, kept for an entity whose geometry is the same and a piece split the same
        # (item E14b): a new piece meeting a kept one at a node takes the kept vertex, so the faces still share it
        self.kept = kept.piece_shapes if kept is not None else {}
        self.kept_vertices = kept.piece_vertices if kept is not None else {}
        self.unchanged = unchanged

    def vertex(self, point: tuple[float, float]) -> TopoDS_Vertex:
        vertex = self.vertices.get(point)
        if vertex is None:
            vertex = self.kept_vertices.get(point) or BRepBuilderAPI_MakeVertex(self.result.plane.pnt(*point)).Vertex()
            self.vertices[point] = vertex
        return vertex

    def signature(self, edge: SubEdge) -> tuple:
        """A piece as split: equal for the same entity's geometry split at the same places (the curve itself is the
        entity's, unchanged where ``unchanged`` holds the entity)."""
        return (edge.kind, edge.start, edge.end, edge.center, edge.radius, edge.a0, edge.a1, edge.u0, edge.u1)

    def keeps(self, edge: SubEdge) -> bool:
        """The last build's piece serves: its entity unchanged and the piece split the same."""
        kept = self.kept.get((edge.entity_id, edge.index))
        return kept is not None and edge.entity_id in self.unchanged and kept[0] == self.signature(edge)

    def _build(self, edge: SubEdge) -> TopoDS_Shape:
        plane = self.result.plane
        v0, v1 = self.vertex(edge.start), self.vertex(edge.end)
        if edge.kind == "line":
            return BRepBuilderAPI_MakeEdge(v0, v1).Edge()
        if edge.kind == "curve":
            from OCP.Geom2d import Geom2d_TrimmedCurve
            from OCP.GeomAPI import GeomAPI

            lo, hi = min(edge.u0, edge.u1), max(edge.u0, edge.u1)
            curve = GeomAPI.To3d_s(Geom2d_TrimmedCurve(edge.curve, lo, hi), plane.gp_plane())
            if edge.is_loop:
                maker = BRepBuilderAPI_MakeEdge(curve, v0, v0)
                if not maker.IsDone():
                    # An open curve whose ends meet (F17): with no period OCCT finds both ends at the first parameter
                    # and refuses ("line through identic points", measured 2026-11-12), so the ends are given.
                    maker = BRepBuilderAPI_MakeEdge(curve, v0, v0, curve.FirstParameter(), curve.LastParameter())
                return maker.Edge()
            first, last = (v0, v1) if edge.u0 <= edge.u1 else (v1, v0)  # the vertex at the lower parameter first
            return BRepBuilderAPI_MakeEdge(curve, first, last).Edge()
        cx, cy = edge.center
        if edge.is_full_circle:
            axis = gp_Ax2(plane.pnt(cx, cy), gp_Dir(*plane.normal), gp_Dir(*plane.x_dir))
            return BRepBuilderAPI_MakeEdge(gp_Circ(axis, edge.radius), v0, v0).Edge()
        mid_angle = (edge.a0 + edge.a1) / 2
        mid = (cx + edge.radius * math.cos(mid_angle), cy + edge.radius * math.sin(mid_angle))
        curve = GC_MakeArcOfCircle(plane.pnt(*edge.start), plane.pnt(*mid), plane.pnt(*edge.end)).Value()
        return BRepBuilderAPI_MakeEdge(curve, v0, v1).Edge()

    def shape(self, edge: SubEdge) -> TopoDS_Shape:
        key = (edge.entity_id, edge.index)
        shape = self.shapes.get(key)
        if shape is None:
            if self.keeps(edge):
                shape = self.kept[key][1]
                for end in (edge.start, edge.end):  # its own vertices, which a new piece at its ends takes
                    self.vertex(end)
            else:
                shape = self._build(edge)
            self.result.piece_shapes[key] = (self.signature(edge), shape)
            if self.pieces.get(edge.entity_id, 1) == 1:
                name = f"E:{self.result.name}:{edge.entity_id}"
            else:
                name = f"E:{self.result.name}:{edge.entity_id}#{edge.index + 1}"
                self.result.names.assign(shape, name)
            self.result.profile_names.assign(shape, name)
            self.shapes[key] = shape
        return shape

    def wire(self, sub_edges: list[SubEdge]) -> TopoDS_Wire:
        maker = BRepBuilderAPI_MakeWire()
        for edge in sub_edges:
            maker.Add(TopoDS.Edge_s(self.shape(edge)))
        if not maker.IsDone():
            raise SketchError("The pieces of " + ", ".join(dict.fromkeys(e.entity_id for e in sub_edges)) + " do not join into a wire")
        return maker.Wire()


def _needle(entity: Any) -> bool:
    """An ellipse (or an arc of one) whose shorter half-axis is under the floating-point spacing at its longer one's
    size: a line to the kernel, whose face maker was seen never to return on one 10 mm by 1e40 mm (item E23)."""
    if entity is None or entity.type not in ("ellipse", "ellipse_arc"):
        return False
    small, big = sorted((abs(float(entity.minor)), abs(float(entity.major))))
    return small <= big * sys.float_info.epsilon


def _region_faces(result: SketchResult, found: list[Region], kept: SketchResult | None = None, unchanged: frozenset[str] = frozenset(), step: Step | None = None) -> None:
    """One face per region, holes included; a region whose face OCCT rejects
    is left out with a log line rather than refusing the whole sketch.

    With ``kept`` (the last build's result, item E14b) a region whose pieces are all the last build's, each entity's
    geometry the same and each split at the same places, keeps the face that build made and checked: an edit beside an
    8,000-segment import built the import's face again, 4.4 s of the edit's 9 s (session PP44's root-cause step)."""
    pieces = _PieceEdges(result, found, kept, unchanged)
    for at, (region, key) in enumerate(zip(found, profile_keys(found))):
        if step is not None and at % 200 == 0:
            step("faces", at / len(found))
        needle = next((eid for eid in region.entity_ids if _needle(result.sketch.entities.get(eid))), None)
        if needle is not None:  # item E23: OCCT's face maker never returns on it, so it is not asked
            log.warning("%s: the profile made of %s is left out: %s is an ellipse too thin for the geometry kernel to fill", result.name, ", ".join(region.entity_ids), needle)
            continue
        edges = [*region.boundary, *(e for hole in region.holes for e in hole)]
        shape = (tuple((e.entity_id, e.index, pieces.signature(e)) for e in region.boundary),
                 tuple(tuple((e.entity_id, e.index, pieces.signature(e)) for e in hole) for hole in region.holes))
        before = kept.faces.get(key) if kept is not None else None
        if before is not None and before[0] == shape and all(pieces.keeps(e) for e in edges):
            for edge in edges:  # its pieces kept and named in this build, as a face built here names them
                pieces.shape(edge)
            _take_face(result, region, key, before[1], shape)
            continue
        try:
            face_maker = BRepBuilderAPI_MakeFace(result.plane.gp_plane(), pieces.wire(region.boundary), True)
            for hole in region.holes:
                face_maker.Add(pieces.wire(hole))
            face = face_maker.Face()
            if region.holes:
                fix = ShapeFix_Face(face)  # a hole wire must run against the outer one; the fix orients it
                fix.FixOrientation()
                face = fix.Face()
        except (SketchError, RuntimeError) as exc:
            log.warning("%s: a profile of %s could not be built: %s", result.name, ", ".join(region.entity_ids), exc)
            continue
        if not BRepCheck_Analyzer(face).IsValid():
            log.warning("%s: the profile made of %s is not a valid face and is left out", result.name, ", ".join(region.entity_ids))
            continue
        _take_face(result, region, key, face, shape)


def _take_face(result: SketchResult, region: Region, key: str, face: TopoDS_Shape, shape: tuple) -> None:
    result.profiles.append(face)
    result.profile_loops.append(list(region.entity_ids))
    result.regions.append(region)
    result.profile_ids.append(key)
    result.faces[key] = (shape, face)


def _unchanged(sketch: Sketch, kept: SketchResult | None, plane: SketchPlane, name: str) -> frozenset[str]:
    """The entities whose geometry is the one the last build read (item E14b), on the same plane and sketch; none else."""
    if kept is None or kept.plane != plane or kept.name != name:
        return frozenset()
    before = kept.sketch.entities
    walked("unchanged", len(sketch.entities))
    return frozenset(eid for eid, entity in sketch.entities.items() if eid in before and before[eid].to_dict() == entity.to_dict())


# Item E14c (decision 533): a build of a sketch whose curves are all the last build's, each where it was, keeps that
# build's edges, names, profiles and wires and makes nothing again (an added Fix or a dimension made driven beside an
# 8,000-segment import built 8,000 edges, split the regions and walked the loops, about 0.87 s). False builds everything
# every time, the form this one is proved equal to (tests/unit/sketch/test_edits_beside_an_import.py).
KEEP_BUILD = True
# Item E14c: a build after a curve moved, came or went keeps the region split's cycles of the curves it did not touch,
# where no changed curve comes near them (``regions.cycles_keeping``: 188.5 ms of the split beside an 8,000-segment
# import). False splits the whole sketch at every build, the form this one is proved equal to.
KEEP_SPLIT = True


def _joints(sketch: Sketch) -> list[tuple[str, ...]]:
    """What ``find_loops`` reads of the constraints: the coincident ones, in order (``Sketch.joined_points``)."""
    return [tuple(c.refs) for c in sketch.constraints.values() if c.type == "coincident"]


def _kept_build(result: SketchResult, kept: SketchResult) -> SketchResult:
    """``result`` with everything the last build made, every curve being where that build read it: the same shapes
    under the same names. The open wires follow the joints (``find_loops`` reads the coincident constraints), so they
    are joined again where those changed."""
    sketch = result.sketch
    result.edges, result.compound, result.names = dict(kept.edges), kept.compound, kept.names
    result.profiles, result.profile_loops = list(kept.profiles), [list(loop) for loop in kept.profile_loops]
    result.regions, result.profile_ids, result.profile_names = list(kept.regions), list(kept.profile_ids), kept.profile_names
    result.piece_shapes, result.piece_vertices, result.faces = kept.piece_shapes, kept.piece_vertices, kept.faces
    result.cycles = kept.cycles
    if _joints(sketch) == _joints(kept.sketch):
        result.open_wires, result.chains = list(kept.open_wires), kept.chains
    else:
        _open_wires(result, sketch)
    return result


def _open_wires(result: SketchResult, sketch: Sketch, kept: SketchResult | None = None, unchanged: frozenset[str] = frozenset()) -> None:
    """The open chains' wires. With ``kept`` (the last build, where the split kept its cycles: no changed curve comes
    near an unchanged one, item E14c) a chain of unchanged curves keeps its wires, made of the edges this build kept
    too, and the changed curves are walked among themselves; unless the kept chains may not stand (``_chains_stand``),
    when every chain is walked again."""
    made: list[tuple[list[str], list[TopoDS_Shape]]] | None = None
    if kept is not None:
        entity_of = sketch.entity_of
        if _chains_stand(sketch, kept, unchanged):
            part = Sketch(dict(sketch.plane))
            part.entities.update((e.id, e) for e in sketch.entities.values() if e.id not in unchanged)
            part.constraints.update((c.id, c) for c in sketch.constraints.values() if c.type == "coincident" and all(entity_of(r) in part.entities for r in c.refs))
            made = [(chain, wires) for chain, wires in kept.chains if unchanged.issuperset(chain)]
            made += [(chain, _wires(result, chain)) for chain in find_loops(part)[1]]
            place = {entity_id: i for i, entity_id in enumerate(sketch.entities)}
            made.sort(key=lambda item: place[item[0][0]])  # the walk starts each chain at its first curve in the sketch's order
    if made is None:
        made = [(chain, _wires(result, chain)) for chain in find_loops(sketch)[1]]
    result.chains = made
    result.open_wires = [wire for _chain, wires in made for wire in wires]


def _chains_stand(sketch: Sketch, kept: SketchResult, unchanged: frozenset[str]) -> bool:
    """Whether the last build's chains of unchanged curves are this build's, the changed curves walked among themselves
    (``find_loops`` joins ends by the coincident constraints first, then by place). Not where:

    - a joint that names an unchanged curve came or went;
    - a joint stands between an unchanged curve and a changed one (ends a Coincident joins though they lie apart, in a
      sketch not yet solved): the chain through it is neither a kept one nor the changed curves' own. The origin and
      the axes name no curve, so a joint to one is the other curve's alone;
    - a curve that bounds nothing (a construction line, a point) changed: the split gives it no box, yet its ends join
      the profile curves' by place and its joints carry a chain across;
    - a chain that held a changed curve also held an unchanged one, which would be left in no chain."""
    entity_of = sketch.entity_of
    here, there = sketch.entities, kept.sketch.entities
    now, then = set(_joints(sketch)), set(_joints(kept.sketch))
    walked("joints", len(now | then))

    def held(ref: str) -> bool:
        owner = entity_of(ref)
        return owner in unchanged or (owner not in here and owner not in there)  # the origin: no curve of either build

    if any(entity_of(ref) in unchanged for joint in now ^ then for ref in joint):
        return False
    for joint in now | then:
        marks = [held(ref) for ref in joint]
        if any(marks) and not all(marks):
            return False
    if any(not e.is_profile_edge for entities in (here, there) for e in entities.values() if e.id not in unchanged):
        return False
    return not any(e in unchanged for chain, _wires in kept.chains if not unchanged.issuperset(chain) for e in chain)


def _wires(result: SketchResult, chain: list[str]) -> list[TopoDS_Shape]:
    try:
        return [_wire(result.edges, chain)]
    except SketchError:
        return [_wire(result.edges, [entity_id]) for entity_id in chain]  # keep single edges when the chain will not join


def build_result(name: str, sketch: Sketch, plane: SketchPlane, report: SolveReport, previous: SketchResult | None = None, step: Step | None = None) -> SketchResult:
    """Edges, profiles, wires and names for a solved sketch. With ``previous`` (the same sketch's last build, item E14b)
    a profile whose pieces did not change keeps the face that build made and checked, and a sketch none of whose curves
    changed keeps all of that build (item E14c, ``KEEP_BUILD``). ``step`` is told the stage (``edges``, ``split``,
    ``faces``) and how far through it the build is (a job's progress, item E28)."""
    result = SketchResult(name, plane, sketch, report)
    kept = previous if previous is not None and previous.plane == plane and previous.name == name else None  # a plane moved: nothing kept
    unchanged = _unchanged(sketch, kept, plane, name)
    if KEEP_BUILD and kept is not None and len(unchanged) == len(sketch.entities) and list(sketch.entities) == list(kept.sketch.entities):
        return _kept_build(result, kept)
    builder = BRep_Builder()
    compound = TopoDS_Compound()
    builder.MakeCompound(compound)
    keeps = unchanged if KEEP_SPLIT and kept is not None else frozenset()  # an unchanged curve's edge is the last build's
    walked("edges", len(sketch.entities) - len(keeps))
    walked("named", len(sketch.entities))  # every curve and its ends, named again in this build's own map
    if step is not None:
        step("edges", 0.0)
    for entity in sketch.entities.values():
        shape = kept.edges[entity.id] if entity.id in keeps and kept is not None else make_edge(entity, plane)
        result.edges[entity.id] = shape
        builder.Add(compound, shape)
        spec = spec_of(entity)
        if not spec.is_curve:
            result.names.assign(shape, f"V:{name}:{entity.id}")
            continue
        result.names.assign(shape, f"E:{name}:{entity.id}")
        ends = spec.end_roles_of(entity)
        if ends and not spec.closed_of(entity):
            start_role, end_role = ends[0], ends[-1]
            first, last = TopoDS.Vertex_s(_first_vertex(shape)), TopoDS.Vertex_s(_last_vertex(shape))
            if first.IsSame(last):
                # The curve's two ends are one place (a spline whose ends are joined to each other, F17): OCCT gives
                # the closed edge one vertex for both, so it is named once and the end's name resolves to it too.
                result.names.assign(first, f"V:{name}:{entity.id}.{start_role}")
                result.names.alias(first, f"V:{name}:{entity.id}.{end_role}")
                continue
            start_pnt = plane.pnt(*entity.points()[start_role])
            # orient the names by geometry, not by OCCT's edge parameter direction
            if BRep_Tool.Pnt_s(first).Distance(start_pnt) <= BRep_Tool.Pnt_s(last).Distance(start_pnt):
                start_vertex, end_vertex = first, last
            else:
                start_vertex, end_vertex = last, first
            result.names.assign(start_vertex, f"V:{name}:{entity.id}.{start_role}")
            result.names.assign(end_vertex, f"V:{name}:{entity.id}.{end_role}")
    result.compound = compound
    if step is not None:
        step("split", 0.0)
    found = cycles_keeping(sketch, kept.sketch, kept.cycles, unchanged) if KEEP_SPLIT and kept is not None else None
    result.cycles = cycles(sketch) if found is None else found
    _region_faces(result, assemble(result.cycles), kept, unchanged, step)
    _open_wires(result, sketch, kept if found is not None else None, unchanged)
    return result


def _first_vertex(edge: TopoDS_Shape) -> TopoDS_Vertex:
    explorer = TopExp_Explorer(edge, TopAbs_VERTEX)
    return explorer.Current()


def _last_vertex(edge: TopoDS_Shape) -> TopoDS_Vertex:
    explorer = TopExp_Explorer(edge, TopAbs_VERTEX)
    last = explorer.Current()
    while explorer.More():
        last = explorer.Current()
        explorer.Next()
    return last


def edge_count(shape: TopoDS_Shape) -> int:
    from OCP.TopAbs import TopAbs_EDGE

    explorer = TopExp_Explorer(shape, TopAbs_EDGE)
    n = 0
    while explorer.More():
        n += 1
        explorer.Next()
    return n


def vertex_point(vertex: TopoDS_Shape) -> tuple[float, float, float]:
    p = BRep_Tool.Pnt_s(TopoDS.Vertex_s(vertex))
    return (p.X(), p.Y(), p.Z())


def edge_length(edge: TopoDS_Shape) -> float:
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    props = GProp_GProps()
    BRepGProp.LinearProperties_s(edge, props)
    return props.Mass()


__all__ = [
    "JOIN_TOLERANCE", "ORIGIN_PLANES", "SketchPlane", "SketchResult", "build_result", "edge_count",
    "edge_length", "face_plane", "find_loops", "make_edge", "origin_plane", "plane_from_params", "vertex_point",
]
_ = (TopoDS_Edge, TopoDS_Shape, gp_Vec)  # names kept for type readers
