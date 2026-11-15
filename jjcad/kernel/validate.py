"""Shape validation and healing.

Rule 5 in CLAUDE.md: every feature result is checked with ``BRepCheck_Analyzer``.
On failure we retry with ``ShapeFix_Shape`` at an adjusted tolerance, and if
the shape still fails we raise ``InvalidGeometryError`` so the caller can report
it to the user. Invalid geometry never reaches the document.
"""

from __future__ import annotations

from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.ShapeFix import ShapeFix_Shape
from OCP.TopoDS import TopoDS_Shape

DEFAULT_TOLERANCE = 1e-7
# Tolerances tried in order when the first check fails.
RETRY_TOLERANCES = (1e-6, 1e-5, 1e-4)


class InvalidGeometryError(RuntimeError):
    """Raised when a shape fails validation even after healing."""

    code = "geometry.invalid"


def is_valid(shape: TopoDS_Shape) -> bool:
    if shape.IsNull():
        return False
    return BRepCheck_Analyzer(shape).IsValid()


def heal(shape: TopoDS_Shape, tolerance: float) -> TopoDS_Shape:
    fixer = ShapeFix_Shape(shape)
    fixer.SetPrecision(tolerance)
    fixer.SetMaxTolerance(tolerance * 100)
    fixer.Perform()
    return fixer.Shape()


def validate(shape: TopoDS_Shape, what: str = "shape") -> TopoDS_Shape:
    """Return a valid version of ``shape`` or raise ``InvalidGeometryError``.

    The returned shape is the input when it is already valid, otherwise the
    first healed copy that passes the checker.
    """
    if is_valid(shape):
        return shape
    for tolerance in RETRY_TOLERANCES:
        healed = heal(shape, tolerance)
        if is_valid(healed):
            return healed
    raise InvalidGeometryError(
        f"{what} failed geometry validation and could not be healed "
        f"(tried tolerances {', '.join(str(t) for t in RETRY_TOLERANCES)})"
    )
