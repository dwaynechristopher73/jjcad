"""Shapes and 2D curves carried from one process to another in files (Phase 2.5 item E28; architecture rule 12).

A sketch built in a worker comes back to the app as files: its shapes in OCCT's binary form (``BinTools``, by file
name: OCP refuses a Python stream), its 2D curves each as the curve of an edge on a plane, the rest pickled by
``core.sketch.carry``. Every OCP call holds Python's lock, so the app reads them in parts, a part a short call, and the
window's thread has its turn between them.

Two shapes stay one where the build made them share a piece (a face's edge is the same edge the names map gives, its
vertices the ones the next face takes), and OCCT keeps that sharing only inside one file. ``groups`` therefore puts
the shapes in files by the pieces they share: shapes that share a vertex or an edge go in one file, every other cut
is free. ``ShapeTable`` gives each shape its index once (OCCT's own sameness: the same piece, place and orientation).

A 2D curve (``Geom2d``) has no file form of its own in OCP: it goes as the curve an edge has on a plane
(``BRepBuilderAPI_MakeEdge(curve, surface, first, last)``), which OCCT writes as it is. The edge keeps a trimmed
curve's basis, so a ``Geom2d_TrimmedCurve`` goes as its basis and its trims, and is trimmed again on arrival.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from typing import Any

from OCP.BinTools import BinTools
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace
from OCP.Geom2d import Geom2d_Curve, Geom2d_TrimmedCurve
from OCP.gp import gp_Pln
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_VERTEX, TopAbs_WIRE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Iterator, TopoDS_Shape
from OCP.TopTools import TopTools_IndexedMapOfShape

from jjcad.core.errors import coded

_KINDS = {TopAbs_VERTEX: TopoDS.Vertex_s, TopAbs_EDGE: TopoDS.Edge_s, TopAbs_WIRE: TopoDS.Wire_s, TopAbs_FACE: TopoDS.Face_s}
GROUP_SHAPES = 2_000  # shapes a file holds, about: one file is one read on the app's side, a few milliseconds
GROUP_CURVES = 2_000


class CarryError(RuntimeError):
    """A shape or a curve could not be written or read back: a fault of JJ CAD's own, never the drawing's."""

    code = "job.carry"


def is_shape(value: Any) -> bool:
    return isinstance(value, TopoDS_Shape)


def is_curve2d(value: Any) -> bool:
    return isinstance(value, Geom2d_Curve)


class ShapeTable:
    """Shapes each given an index once: two handles of one shape (the same piece, place and orientation, OCCT's
    ``IsEqual``) share it. Python's ``==`` on OCP shapes is identity, and their hash leaves the orientation out."""

    def __init__(self) -> None:
        self.shapes: list[TopoDS_Shape] = []
        self._buckets: dict[tuple[int, int], list[int]] = {}

    def index(self, shape: TopoDS_Shape) -> int:
        bucket = self._buckets.setdefault((hash(shape), int(shape.Orientation())), [])
        for i in bucket:
            if self.shapes[i].IsEqual(shape):
                return i
        self.shapes.append(shape)
        bucket.append(len(self.shapes) - 1)
        return len(self.shapes) - 1


class CurveTable:
    """2D curves each given an index once, by the object: the pieces of one curve share it on arrival too."""

    def __init__(self) -> None:
        self.curves: list[Any] = []
        self._at: dict[int, int] = {}

    def index(self, curve: Any) -> int:
        at = self._at.get(id(curve))
        if at is None:
            at = self._at[id(curve)] = len(self.curves)
            self.curves.append(curve)
        return at


def groups(shapes: list[TopoDS_Shape], most: int = GROUP_SHAPES) -> list[list[int]]:
    """The shapes' indices in groups no two of which share a vertex or an edge, small groups packed together up to
    about ``most`` shapes; each group keeps the shapes' own order."""
    parent = list(range(len(shapes)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: dict[int, int] = {}  # a sub-shape's index in ``seen`` -> the first shape found holding it
    seen = TopTools_IndexedMapOfShape()
    for i, shape in enumerate(shapes):
        for kind in (TopAbs_VERTEX, TopAbs_EDGE):
            explorer = TopExp_Explorer(shape, kind)
            while explorer.More():
                sub = seen.Add(explorer.Current())
                first = owner.setdefault(sub, i)
                if first != i:
                    a, b = root(first), root(i)
                    if a != b:
                        parent[max(a, b)] = min(a, b)
                explorer.Next()
    members: dict[int, list[int]] = {}
    for i in range(len(shapes)):
        members.setdefault(root(i), []).append(i)
    out: list[list[int]] = []
    for group in members.values():  # in the order of each group's first shape
        if out and len(out[-1]) + len(group) <= most:
            out[-1].extend(group)
        else:
            out.append(list(group))
    for group in out:
        group.sort()
    return out


def _compound(shapes: list[TopoDS_Shape]) -> TopoDS_Compound:
    builder = BRep_Builder()
    compound = TopoDS_Compound()
    builder.MakeCompound(compound)
    for shape in shapes:
        builder.Add(compound, shape)
    return compound


def compound_of(shapes: list[TopoDS_Shape]) -> TopoDS_Compound:
    """One compound holding ``shapes`` as they are (a sketch's every edge, made again on arrival)."""
    return _compound(shapes)


def write_shapes(shapes: list[TopoDS_Shape], path: str | os.PathLike[str]) -> None:
    """``shapes`` written to one file, every piece they share written once."""
    if not BinTools.Write_s(_compound(shapes), str(path)):
        raise coded(CarryError(f"the shapes could not be written to {path}"), "job.carry.write")


def read_shapes(path: str | os.PathLike[str]) -> list[TopoDS_Shape]:
    """The shapes ``write_shapes`` wrote, in their order, sharing what they shared, each of its own kind: OCCT gives a
    compound's children back as shapes of none, and a maker asked for an edge between two vertices takes no such."""
    whole = TopoDS_Shape()
    if not BinTools.Read_s(whole, str(path)):
        raise coded(CarryError(f"the shapes could not be read from {path}"), "job.carry.read")
    out: list[TopoDS_Shape] = []
    children = TopoDS_Iterator(whole)
    while children.More():
        child = children.Value()
        kind = _KINDS.get(child.ShapeType())
        out.append(child if kind is None else kind(child))
        children.Next()
    return out


def _bounds(curve: Any, trims: list[tuple[float, float]]) -> tuple[float, float]:
    first, last = curve.FirstParameter(), curve.LastParameter()
    if abs(first) < 1e100 and abs(last) < 1e100 and first < last:
        return first, last
    if trims:  # an unbounded basis (a line): the range its trim gave it
        return trims[-1]
    return 0.0, 1.0


def write_curves(curves: list[Any], path: str | os.PathLike[str]) -> list[list[tuple[float, float]]]:
    """``curves`` written to one file as edges on one plane; each curve's trims, outermost first, which
    ``read_curves`` needs to give a trimmed curve back as it was."""
    face = BRepBuilderAPI_MakeFace(gp_Pln()).Face()
    surface = BRep_Tool.Surface_s(face)
    carriers: list[TopoDS_Shape] = [face]
    all_trims: list[list[tuple[float, float]]] = []
    for curve in curves:
        trims: list[tuple[float, float]] = []
        basis = curve
        while isinstance(basis, Geom2d_TrimmedCurve):
            trims.append((basis.FirstParameter(), basis.LastParameter()))
            basis = basis.BasisCurve()
        first, last = _bounds(basis, trims)
        maker = BRepBuilderAPI_MakeEdge(basis, surface, first, last)
        if not maker.IsDone():
            raise coded(CarryError(f"a {basis.DynamicType().Name()} could not be carried"), "job.carry.write")
        carriers.append(maker.Edge())
        all_trims.append(trims)
    write_shapes(carriers, path)
    return all_trims


def read_curves(path: str | os.PathLike[str], trims: list[list[tuple[float, float]]]) -> list[Any]:
    """The curves ``write_curves`` wrote, each its own type and numbers, trimmed again as it was."""
    shapes = read_shapes(path)
    face = TopoDS.Face_s(shapes[0])
    out: list[Any] = []
    for carrier, cuts in zip(shapes[1:], trims, strict=True):
        curve = BRep_Tool.CurveOnSurface_s(TopoDS.Edge_s(carrier), face, 0.0, 0.0)
        for first, last in reversed(cuts):
            curve = Geom2d_TrimmedCurve(curve, first, last)
        out.append(curve)
    return out


def in_parts(items: list[Any], most: int) -> Iterator[list[Any]]:
    for start in range(0, len(items), most):
        yield items[start : start + most]


Step = Callable[[], None]
