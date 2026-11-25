"""Length units.

Every length in the document model is stored in millimetres. Display units
are a per-document setting applied only when formatting for, or parsing from,
the user.
"""

from __future__ import annotations

import re
from enum import Enum

MM_PER_INCH = 25.4
MM_PER_FOOT = 304.8


class Unit(str, Enum):
    """A design's length unit, Fusion's Unit Type list (chunk 6b item N26, backlog P33): Centimeter, Millimeter, Meter,
    Inch, Foot. Lengths stay stored in millimetres; the unit is what they are shown in and a bare number is read in."""

    MM = "mm"
    INCH = "in"
    CM = "cm"
    M = "m"
    FT = "ft"

    @property
    def to_mm_factor(self) -> float:
        return {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": MM_PER_INCH, "ft": MM_PER_FOOT}[self.value]

    @property
    def decimals(self) -> int:
        """Shown decimals: a micrometre or finer in each unit (mm 3, cm 4, m 6), inch 4 as shop drawings have it, foot 5."""
        return {"mm": 3, "cm": 4, "m": 6, "in": 4, "ft": 5}[self.value]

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
            "cm": cls.CM,
            "centimetre": cls.CM,
            "centimeter": cls.CM,
            "centimetres": cls.CM,
            "centimeters": cls.CM,
            "m": cls.M,
            "metre": cls.M,
            "meter": cls.M,
            "metres": cls.M,
            "meters": cls.M,
            "ft": cls.FT,
            "'": cls.FT,
            "foot": cls.FT,
            "feet": cls.FT,
        }
        try:
            return aliases[key]
        except KeyError:
            raise ValueError(f"Unknown unit: {text!r}") from None


def file_unit(name: str | None) -> Unit | None:
    """The design unit a file's own unit names (Phase 2.5 item E19, decision 298): a STEP file's length unit as the
    file spells it (``inch``, ``millimetre``, ``foot``), a DXF's or an SVG's by its short name. None for a file that
    states none, or one JJ CAD does not offer for a design (a mile, a point): the design made by opening the file
    then takes the default unit for new designs."""
    try:
        return Unit.parse(name) if name else None
    except ValueError:
        return None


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
        precision = unit.decimals
    number = f"{from_mm(value_mm, unit):.{precision}f}"
    if "." in number:
        number = number.rstrip("0").rstrip(".")
    if number in ("-0", ""):
        number = "0"
    return f"{number} {unit.value}"


_LENGTH_RE = re.compile(r"^\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*([a-zA-Z\"']*)\s*$")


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
