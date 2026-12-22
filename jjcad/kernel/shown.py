"""A large drawing shown as plain vertex arrays (Phase 2.5 item E28; architecture rule 12).

OCCT shows a shape by working out its curves' points and its faces' triangles as it is displayed, all of it in one call
on the window's thread: a text of 2,000 characters (55,929 curves) stood there 3.9 s. The points are the cost, not the
drawing: the same curves as ready arrays go on the screen in milliseconds, and the arrays can be made beforehand, on
another thread, a block at a time (every call holds Python's lock, so a block is kept to a few milliseconds).

``line_arrays`` and ``fill_arrays`` make them, by the very calls a shape's own display makes (``StdPrs_WFShape``,
``StdPrs_ShadedShape``), so a sketch looks the same shown either way. ``Drawn`` shows arrays as one structure of the
viewer, on a Z layer and at a priority as a shape is shown, and can place it by a map without making anything again (a
preview dragged). Nothing here needs a window but ``Drawn``.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from typing import Any

from OCP.Aspect import Aspect_TOD_ABSOLUTE
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.Graphic3d import Graphic3d_ArrayOfPoints, Graphic3d_Structure
from OCP.Prs3d import Prs3d_Drawer
from OCP.StdPrs import StdPrs_ShadedShape, StdPrs_WFShape
from OCP.TopAbs import TopAbs_VERTEX
from OCP.TopLoc import TopLoc_Datum3D
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Shape
from OCP.gp import gp_Trsf

BLOCK_CURVES = 1_000  # curves in one array: 3 to 5 ms to make
BLOCK_FACES = 100  # faces in one array of triangles
OF_THE_WHOLE = 1e-4  # how far a drawn curve may stand off its own line, as a part of the drawing's larger side: a tenth of a pixel with all of it in view
FINEST = 1e-7  # and never nearer than this, for a drawing of next to no size: the kernel refuses to mesh or draw one finer
TURN = math.pi / 18  # radians a drawn curve turns at most between two of its points: a circle has 36 sides at least

Step = Callable[[], None]
Point3 = tuple[float, float, float]


def _compound(shapes: Iterable[TopoDS_Shape]) -> TopoDS_Compound:
    builder, compound = BRep_Builder(), TopoDS_Compound()
    builder.MakeCompound(compound)
    for shape in shapes:
        builder.Add(compound, shape)
    return compound


def deviation(size: float) -> float:
    """How far a drawn curve may stand off its own line, in a drawing whose larger side is ``size``, in its own unit."""
    return max(FINEST, size * OF_THE_WHOLE)


def line_arrays(edges: Sequence[TopoDS_Shape], size: float, step: Step | None = None) -> list[Any]:
    """The curves of ``edges`` as arrays of segments, ``BLOCK_CURVES`` in each, every curve's own points as near its
    line as ``deviation`` asks of a drawing of ``size`` and turning no more than ``TURN`` from one to the next, however
    small the curve beside the others. ``step`` is called after each block (it may raise to stop: a cancel)."""
    out: list[Any] = []
    for start in range(0, len(edges), BLOCK_CURVES):
        out += block_arrays(_compound(edges[start : start + BLOCK_CURVES]), size)
        if step is not None:
            step()
    return out


def block_arrays(block: TopoDS_Shape, size: float) -> list[Any]:
    """One compound of curves as its array, or none for nothing to draw: ``line_arrays``' own step, for a block another
    process put together."""
    drawer = Prs3d_Drawer()
    drawer.SetTypeOfDeflection(Aspect_TOD_ABSOLUTE)
    drawer.SetMaximalChordialDeviation(deviation(size))
    drawer.SetDeviationAngle(TURN)
    array = StdPrs_WFShape.AddAllEdges_s(block, drawer)
    return [] if array is None else [array]


def mesh_faces(faces: Sequence[TopoDS_Shape], size: float, step: Step | None = None) -> None:
    """The triangles of ``faces`` made and kept in them, ``BLOCK_FACES`` at a time (65 to 75 ms a block: a worker's
    work, or the window's where no worker made them). A face that holds triangles this fine keeps them."""
    for start in range(0, len(faces), BLOCK_FACES):
        BRepMesh_IncrementalMesh(_compound(faces[start : start + BLOCK_FACES]), deviation(size), False, TURN, True)
        if step is not None:
            step()


def fill_arrays(faces: Sequence[TopoDS_Shape], step: Step | None = None) -> list[Any]:
    """The triangles ``mesh_faces`` made, as arrays, ``BLOCK_FACES`` in each."""
    out: list[Any] = []
    for start in range(0, len(faces), BLOCK_FACES):
        array = StdPrs_ShadedShape.FillTriangles_s(_compound(faces[start : start + BLOCK_FACES]))
        if array is not None:
            out.append(array)
        if step is not None:
            step()
    return out


def point_array(points: Sequence[Point3]) -> Any:
    """Points as one array, each drawn as the marker its aspect names; None for none."""
    if not points:
        return None
    array = Graphic3d_ArrayOfPoints(len(points))
    for x, y, z in points:
        array.AddVertex(x, y, z)
    return array


def is_vertex(shape: TopoDS_Shape) -> bool:
    return shape.ShapeType() == TopAbs_VERTEX


def vertex_place(vertex: TopoDS_Shape) -> Point3:
    place = BRep_Tool.Pnt_s(TopoDS.Vertex_s(vertex))
    return (place.X(), place.Y(), place.Z())


class Drawn:
    """Arrays on the screen: one structure of ``viewer``, each part's arrays under its aspect (a line's, a marker's or
    a fill's, as a shape's own attributes hold them), on ``layer`` at ``priority``. ``remove`` takes it off; it must be
    gone before the viewer's GL context is."""

    def __init__(self, viewer: Any, parts: Iterable[tuple[Any, Sequence[Any]]], layer: int, priority: int) -> None:
        self.structure: Any = Graphic3d_Structure(viewer.StructureManager())
        for aspect, arrays in parts:
            if not arrays:
                continue
            group = self.structure.NewGroup()
            group.SetGroupPrimitivesAspect(aspect)
            for array in arrays:
                group.AddPrimitiveArray(array.Type(), array.Indices(), array.Attributes(), array.Bounds(), True)
        self.structure.SetDisplayPriority(priority)
        self.structure.SetZLayer(layer)
        self.structure.Display()

    def set_layer(self, layer: int) -> None:
        self.structure.SetZLayer(layer)

    def place(self, origin: Point3, x_image: Point3, y_image: Point3) -> None:
        """Drawn where the map puts it that takes the arrays' own origin to ``origin`` and the ends of their X and Y
        unit vectors to ``x_image`` and ``y_image`` (one length, square to each other). Nothing is made again. A
        drawing flat on Z = 0 turned over by the map is the same drawing turned in space, which is what is asked of
        OCCT, so its triangles and lines keep their sense."""
        u = tuple(x_image[i] - origin[i] for i in range(3))
        v = tuple(y_image[i] - origin[i] for i in range(3))
        scale = math.sqrt(sum(c * c for c in u))
        w = (
            (u[1] * v[2] - u[2] * v[1]) / scale,
            (u[2] * v[0] - u[0] * v[2]) / scale,
            (u[0] * v[1] - u[1] * v[0]) / scale,
        )
        move = gp_Trsf()
        move.SetValues(u[0], v[0], w[0], origin[0], u[1], v[1], w[1], origin[1], u[2], v[2], w[2], origin[2])
        self.structure.SetTransformation(TopLoc_Datum3D(move))

    def remove(self) -> None:
        if self.structure is not None:
            self.structure.Erase()
            self.structure.Clear(True)
            self.structure = None
