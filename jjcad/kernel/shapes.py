"""Primitive and modifying operations, each returning the shape plus the
OCCT history needed for stable naming.

Every operation here validates its result (see ``validate``). The history
object is the ``BRepBuilderAPI_MakeShape`` instance, which exposes
``Modified``, ``Generated`` and ``IsDeleted`` for the inputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeShape
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.Precision import Precision
from OCP.StdFail import StdFail_NotDone
from OCP.TopoDS import TopoDS, TopoDS_Shape

from jjcad.core.errors import coded
from jjcad.kernel.validate import InvalidGeometryError, validate


@dataclass
class OpResult:
    shape: TopoDS_Shape
    history: BRepBuilderAPI_MakeShape | None = None
    # Role name -> face, for operations that know what their faces mean.
    named_faces: dict[str, TopoDS_Shape] = field(default_factory=dict)

    def modified(self, sub: TopoDS_Shape) -> list[TopoDS_Shape]:
        if self.history is None:
            return []
        return list(self.history.Modified(sub))

    def generated(self, sub: TopoDS_Shape) -> list[TopoDS_Shape]:
        if self.history is None:
            return []
        return list(self.history.Generated(sub))

    def is_deleted(self, sub: TopoDS_Shape) -> bool:
        if self.history is None:
            return False
        return self.history.IsDeleted(sub)


def make_box(length: float, width: float, height: float) -> OpResult:
    """Axis-aligned box with its corner at the origin.

    ``length`` runs along X, ``width`` along Y, ``height`` along Z.
    """
    for name, value in (("length", length), ("width", width), ("height", height)):
        if value <= 0:
            raise coded(ValueError(f"Box {name} must be positive, got {value}"), "feature.refused", params=[name])
        # item E23: OCCT's own limits for a box (BRepPrimAPI_MakeBox refuses a side within its confusion, and a size
        # it takes as infinite), said in words before it raises its own
        if value <= Precision.Confusion_s():
            raise coded(ValueError(f"Box {name} must be more than {Precision.Confusion_s():g} mm, the smallest length the geometry kernel tells apart; got {value:g}"), "feature.refused", params=[name])
        infinite = 0.5 * Precision.Infinite_s()  # Precision::IsPositiveInfinite: R >= Infinite() / 2 (the review's blocker)
        if not value < infinite:
            raise coded(ValueError(f"Box {name} must be less than {infinite:g} mm, which the geometry kernel takes as infinite; got {value:g}"), "feature.refused", params=[name])
    maker = BRepPrimAPI_MakeBox(length, width, height)
    maker.Build()
    shape = validate(maker.Shape(), "box")
    named = {
        "top": maker.TopFace(),  # +Z
        "bottom": maker.BottomFace(),  # -Z
        "front": maker.FrontFace(),  # +X (OCCT naming)
        "back": maker.BackFace(),  # -X
        "left": maker.LeftFace(),  # -Y
        "right": maker.RightFace(),  # +Y
    }
    return OpResult(shape, maker, named)


def fillet(shape: TopoDS_Shape, edges: list[TopoDS_Shape], radius: float) -> OpResult:
    if radius <= 0:
        raise coded(ValueError(f"Fillet radius must be positive, got {radius}"), "feature.refused", params=["radius"])
    if not edges:
        raise coded(ValueError("Fillet needs at least one edge"), "feature.refused", params=["edges"])
    maker = BRepFilletAPI_MakeFillet(shape)
    for edge in edges:
        maker.Add(radius, TopoDS.Edge_s(edge))
    try:
        maker.Build()
        done = maker.IsDone()
    except (StdFail_NotDone, RuntimeError):
        done = False
    if not done:
        raise InvalidGeometryError(
            f"Fillet of radius {radius} failed; the radius is probably too large "
            "for the adjacent faces"
        )
    result = validate(maker.Shape(), "fillet")
    return OpResult(result, maker)
