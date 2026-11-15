"""A command's values (Phase 2.5 item E3a): a length or an angle given to a command is a number in database units
(millimetres, degrees: architecture rule 9) or an expression string that may carry its unit and name the design's
parameters, as Fusion's ``ValueInput`` takes a real or a string. A plain number inside a string is read in the
design's unit, as it is everywhere an expression is typed.
"""

from __future__ import annotations

from typing import Any

from jjcad.core.errors import code_of, coded
from jjcad.core.expressions import LENGTH, TEXT, ExpressionError, Quantity, evaluate, unit_kind


def names(document: Any) -> dict[str, Quantity]:
    """Every number the design's expressions may name: the user parameters and the model parameters."""
    out: dict[str, Quantity] = {}
    for name, record in document.parameters.items():
        kind = unit_kind(record.get("unit", "mm"))
        if kind != TEXT:
            out[name] = Quantity(float(record["value"]), kind)
    for m in document.model_parameters():
        out[m.name] = Quantity(float(m.value), unit_kind(m.unit))
    return out


def _quantity(document: Any, value: Any, name: str) -> Quantity:
    try:
        return evaluate(str(value), names(document), document.display_unit)
    except ExpressionError as exc:  # its own finer code stays (an unknown name's)
        raise coded(ExpressionError(f"{name}: {exc}"), code_of(exc) or "expression.invalid", params=(name,)) from None


def length_mm(document: Any, value: Any, name: str) -> float:
    """``value`` as a length in millimetres: a number as it is, a string evaluated in ``document``. ``name`` is the
    parameter's, for the refusal's sentence."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    quantity = _quantity(document, value, name)
    try:
        return quantity.length_mm(document.display_unit)
    except ExpressionError as exc:
        raise coded(ExpressionError(f"{name}: {exc}"), "expression.kind.mismatch", params=(name,)) from None


def angle_deg(document: Any, value: Any, name: str) -> float:
    """``value`` as an angle in degrees: a number as it is, a string evaluated in ``document``."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    quantity = _quantity(document, value, name)
    try:
        return quantity.angle_deg()
    except ExpressionError as exc:
        raise coded(ExpressionError(f"{name}: {exc}"), "expression.kind.mismatch", params=(name,)) from None


def linked_length(document: Any, value: Any, name: str) -> float | str:
    """A feature's length: the bare name of a user parameter that is a length stays the name, so the feature
    follows the parameter (as a feature's params have held one since Phase 0); anything else is its value in
    millimetres. A parameter of another kind is never a link, since a feature reads a linked value as millimetres:
    an angle's name is refused as it is inside an expression, and a plain number's is the number in the design's
    unit, as it is inside one."""
    if isinstance(value, str) and value.strip() in document.parameters:
        kind = unit_kind(document.parameters[value.strip()].get("unit", "mm"))
        if kind == TEXT:
            raise coded(ExpressionError(f"{name}: {value.strip()} is a Text parameter, not a length"), "expression.kind.mismatch", params=(name,))
        if kind == LENGTH:
            return value.strip()
    return length_mm(document, value, name)
