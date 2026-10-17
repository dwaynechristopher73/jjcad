"""The sketch document model (no Qt): entities, constraints and dimensions
in sketch-plane millimetres, the solver bridge and the OCCT geometry built
from a solved sketch. See docs/PHASE2-PLAN.md, section 2.1."""

from jjcad.core.sketch.model import (
    LINETYPES,
    Arc,
    Circle,
    Constraint,
    Dimension,
    Entity,
    Line,
    Point,
    Sketch,
    SketchError,
)
from jjcad.core.sketch.profiles import SketchPlane, SketchResult, build_result, origin_plane
from jjcad.core.sketch.solve import SolveReport, solve_sketch

__all__ = [
    "LINETYPES",
    "Arc",
    "Circle",
    "Constraint",
    "Dimension",
    "Entity",
    "Line",
    "Point",
    "Sketch",
    "SketchError",
    "SketchPlane",
    "SketchResult",
    "SolveReport",
    "build_result",
    "origin_plane",
    "solve_sketch",
]
