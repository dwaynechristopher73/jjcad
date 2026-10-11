"""Topology helpers over OCP: sub-shape enumeration, adjacency, identity."""

from __future__ import annotations

from collections.abc import Iterator

from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_SurfaceType
from OCP.gp import gp_Dir, gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_ShapeEnum, TopAbs_VERTEX
from OCP.TopExp import TopExp
from OCP.TopoDS import TopoDS, TopoDS_Face, TopoDS_Shape
from OCP.TopTools import (
    TopTools_IndexedDataMapOfShapeListOfShape,
    TopTools_IndexedMapOfShape,
)

KINDS: dict[str, TopAbs_ShapeEnum] = {
    "face": TopAbs_FACE,
    "edge": TopAbs_EDGE,
    "vertex": TopAbs_VERTEX,
}


class ShapeIndex:
    """An ordered set of sub-shapes keyed by OCCT identity (``IsSame``)."""

    def __init__(self, shape: TopoDS_Shape | None = None, kind: str | None = None) -> None:
        self._map = TopTools_IndexedMapOfShape()
        if shape is not None and kind is not None:
            TopExp.MapShapes_s(shape, KINDS[kind], self._map)

    def add(self, sub: TopoDS_Shape) -> int:
        return self._map.Add(sub)

    def index_of(self, sub: TopoDS_Shape) -> int:
        """1-based index, or 0 when absent."""
        return self._map.FindIndex(sub)

    def __contains__(self, sub: TopoDS_Shape) -> bool:
        return self._map.FindIndex(sub) > 0

    def canonical(self, sub: TopoDS_Shape) -> TopoDS_Shape:
        """The stored copy of ``sub``, carrying the orientation it has inside
        the indexed shape. OCCT history lists hand back sub-shapes with their
        own orientation, which is not necessarily the one used in the solid."""
        idx = self._map.FindIndex(sub)
        return self._map.FindKey(idx) if idx else sub

    def __len__(self) -> int:
        return self._map.Extent()

    def __iter__(self) -> Iterator[TopoDS_Shape]:
        for i in range(1, self._map.Extent() + 1):
            yield self._map.FindKey(i)


def sub_shapes(shape: TopoDS_Shape, kind: str) -> list[TopoDS_Shape]:
    return list(ShapeIndex(shape, kind))


def ancestors(shape: TopoDS_Shape, child_kind: str, parent_kind: str) -> list[tuple[TopoDS_Shape, list[TopoDS_Shape]]]:
    """Each child sub-shape paired with the parent sub-shapes that contain it."""
    amap = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(shape, KINDS[child_kind], KINDS[parent_kind], amap)
    out = []
    for i in range(1, amap.Extent() + 1):
        out.append((amap.FindKey(i), list(amap.FindFromIndex(i))))
    return out


def volume(shape: TopoDS_Shape) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return props.Mass()


def area(shape: TopoDS_Shape) -> float:
    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(shape, props)
    return props.Mass()


def centre_of_mass(shape: TopoDS_Shape) -> tuple[float, float, float]:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    p: gp_Pnt = props.CentreOfMass()
    return (p.X(), p.Y(), p.Z())


def face_surface_type(face: TopoDS_Shape) -> GeomAbs_SurfaceType:
    return BRepAdaptor_Surface(TopoDS.Face_s(face)).GetType()


def face_centroid(face: TopoDS_Shape) -> tuple[float, float, float]:
    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face, props)
    p = props.CentreOfMass()
    return (p.X(), p.Y(), p.Z())


def plane_normal(face: TopoDS_Shape) -> tuple[float, float, float]:
    """Outward normal of a planar face, accounting for face orientation."""
    from OCP.TopAbs import TopAbs_REVERSED

    f: TopoDS_Face = TopoDS.Face_s(face)
    adaptor = BRepAdaptor_Surface(f)
    d: gp_Dir = adaptor.Plane().Axis().Direction()
    sign = -1.0 if f.Orientation() == TopAbs_REVERSED else 1.0
    return (sign * d.X(), sign * d.Y(), sign * d.Z())
