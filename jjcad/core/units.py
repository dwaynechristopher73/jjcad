"""Length units.

Every length in the document model is stored in millimetres. Display units
are a per-document setting applied only when formatting for, or parsing from,
the user.
"""

from __future__ import annotations

import re
from enum import Enum

MM_PER_INCH = 25.4


class Unit(str, Enum):
    MM = "mm"
    INCH = "in"

    @property
    def to_mm_factor(self) -> float:
        return MM_PER_INCH if self is Unit.INCH else 1.0

    @classmethod
    def parse(cls, text: str) -> "Unit":
        key = text.strip().lower()
        aliases = {
            "mm": cls.MM,
            "millimetre": cls.MM,
            "millimeter": cls.MM,
            "millimetres": cls.MM,
            "millimeters": cls.MM,
            "in": cls.INCH,
            '"': cls.INCH,
            "inch": cls.INCH,
            "inches": cls.INCH,
        }
        try:
            return aliases[key]
        except KeyError:
            raise ValueError(f"Unknown unit: {text!r}") from None


def to_mm(value: float, unit: Unit) -> float:
    """Convert a length expressed in ``unit`` to millimetres."""
    return float(value) * unit.to_mm_factor


def from_mm(value_mm: float, unit: Unit) -> float:
    """Convert a length in millimetres to ``unit``."""
    return float(value_mm) / unit.to_mm_factor


def format_length(value_mm: float, unit: Unit, precision: int | None = None) -> str:
    """Format a stored length for display, e.g. ``"25.4 mm"`` or ``"1.000 in"``.

    Default precision is 3 decimals for millimetres and 4 for inches, which
    matches common shop drawing practice.
    """
    if precision is None:
        precision = 4 if unit is Unit.INCH else 3
    number = f"{from_mm(value_mm, unit):.{precision}f}"
    if "." in number:
        number = number.rstrip("0").rstrip(".")
    if number in ("-0", ""):
        number = "0"
    return f"{number} {unit.value}"


_LENGTH_RE = re.compile(r"^\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*([a-zA-Z\"]*)\s*$")


def parse_length(text: str, default_unit: Unit) -> float:
    """Parse user text such as ``"1.5 in"``, ``"12mm"`` or ``"3"`` into millimetres.

    A bare number is taken to be in ``default_unit``.
    """
    match = _LENGTH_RE.match(text)
    if not match:
        raise ValueError(f"Cannot parse length: {text!r}")
    number, unit_text = match.groups()
    unit = Unit.parse(unit_text) if unit_text else default_unit
    return to_mm(float(number), unit)
