"""What a shape measures (Phase 2.5 item E7): volume, area, the centre of mass and the bounding box, in millimetres.

OCCT's own behaviour, measured before the tests were written (the item's spike, 2026-11-15, cadquery-ocp 7.8.1):

* ``BRepGProp.VolumeProperties_s(shape, props, eps, ...)`` and ``SurfaceProperties_s(shape, props, eps, ...)``
  integrate adaptively and return the relative error they reached. At ``eps`` 1e-6 a box, a filleted box, a sphere
  and a cylinder each came back within 2e-12 of the analytic value in under a millisecond, the returned estimate
  between 0 and 7e-16; at 1e-3 the call returns ``eps`` itself. ``EPS`` is therefore 1e-6 and the estimate is
  reported beside it.
* ``BRepBndLib.AddOptimal_s(shape, box, useTriangulation=False, useShapeTolerance=False)`` is OCCT's exact method:
  the box of the surfaces themselves, with no mesh and no tolerance added (a 40 x 20 x 10 box reads 0 to 40, 0 to 20,
  0 to 10 exactly, where ``Add_s`` reads -1e-7 to 40.0000001). For a free-form surface OCCT finds the extremes
  numerically, so the box is stated to ``BOX_TOLERANCE``, OCCT's own confusion distance.

Fusion's ``PhysicalProperties`` and SolidWorks' body box are each documented as approximate; this module states what
it was computed to instead (the audit's b.6).
"""

from __future__ import annotations

from dataclasses import dataclass

from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Tool
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Shape

from jjcad.kernel import topo

EPS = 1e-6  # the relative accuracy asked of the volume and the area
BOX_TOLERANCE = 1e-7  # millimetres: the box is exact for planes, cylinders, cones and spheres, and within this otherwise

Point = tuple[float, float, float]


@dataclass(frozen=True)
class Measure:
    """A shape's measure. ``volume`` is None for what encloses nothing (a face, a shell, loose faces), and
    ``volume_error`` with it; ``centre`` is the centre of mass of the volume, or of the surface when there is no
    volume. The two ``*_error`` figures are OCCT's own estimates of the relative error it reached."""

    volume: float | None
    area: float
    centre: Point
    box_min: Point
    box_max: Point
    volume_error: float | None
    area_error: float


def has_solid(shape: TopoDS_Shape) -> bool:
    """Whether ``shape`` holds a solid. An opened STEP model's body can be a shell or a compound of faces
    (``jjcad.kernel.step``): it has no volume, and integrating its open boundary would give a figure that moves
    with the origin."""
    return TopExp_Explorer(shape, TopAbs_SOLID).More()


def measure(shape: TopoDS_Shape) -> Measure:
    """Measure ``shape``: with a volume and the volume's centre when it holds a solid, as a surface otherwise."""
    surface = GProp_GProps()
    area_error = float(BRepGProp.SurfaceProperties_s(shape, surface, EPS, False))
    volume, volume_error, at = None, None, surface.CentreOfMass()
    if has_solid(shape):
        props = GProp_GProps()
        volume_error = float(BRepGProp.VolumeProperties_s(shape, props, EPS, False, False))
        volume, at = float(props.Mass()), props.CentreOfMass()
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    x0, y0, z0, x1, y1, z1 = (0.0,) * 6 if box.IsVoid() else box.Get()  # a shape that holds nothing has no box
    return Measure(volume, float(surface.Mass()), (at.X(), at.Y(), at.Z()), (x0, y0, z0), (x1, y1, z1), volume_error, area_error)


def fingerprint(shape: TopoDS_Shape) -> list[float]:
    """A cheap key that moves when the shape does, for telling whether a command changed a body (item E3a): how
    many faces, edges and vertices it has, its box as OCCT's quick method gives it, and the sums of its corners'
    coordinates and of their squares. Nothing is integrated and nothing is meshed, so it costs a walk over the
    shape's corners where ``measure`` costs an adaptive integration of every face. It is no measure: two shapes
    with one fingerprint are only very likely the same."""
    corners = topo.sub_shapes(shape, "vertex")
    sums = [0.0] * 6
    for corner in corners:
        at = BRep_Tool.Pnt_s(TopoDS.Vertex_s(corner))
        for i, value in enumerate((at.X(), at.Y(), at.Z())):
            sums[i] += value
            sums[i + 3] += value * value
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box, False)
    extent = [0.0] * 6 if box.IsVoid() else list(box.Get())
    return [float(len(topo.sub_shapes(shape, "face"))), float(len(topo.sub_shapes(shape, "edge"))), float(len(corners)), *extent, *sums]
