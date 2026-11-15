"""Text outlines from the system fonts through OCCT (Phase 2 chunk 4 item 4;
no Qt, no ``core`` imports).

Spike A (``tools/spikes/sketch_text.py``, STATUS chunk 4 spikes) measured
what this rests on: ``StdPrs_BRepFont`` renders a glyph as planar faces
whose edges are lines and degree-2 Bezier curves (TrueType outlines), every
build of four fonts in three styles and three sizes passed
``BRepCheck_Analyzer``, and the font size is the em height in millimetres
("H" at size 10 is 7.158 mm tall in Arial). **A font that was not found
must never be built:** at ``Font_StrictLevel_Strict`` a missing font made
``Perform`` die with an access violation, so ``letters`` looks the font up
with ``Font_FontMgr.FindFont`` first and names a missing one in plain
English.

Measured for this module (2026-10-19, before the checks were written):
``RenderGlyph`` takes the character as a string; a character the font has
no glyph for (a snowman or an emoji in Arial) still renders, as the font's
empty-box glyph, and a CJK character renders from OCCT's fallback font,
while ``FTFont().HasSymbol`` is False for all three. So a character the
chosen font lacks is refused by name (``HasSymbol``) rather than drawn as a
box; spaces and line breaks need no glyph.

The letters are laid out glyph by glyph (``AdvanceX`` with the next
character, which carries the kerning, plus the extra ``spacing``), so the
caller can align, flip and place them; ``letters`` is cached on its
arguments, so a redisplay reuses the outlines (text is built on OK, spike A).
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass
from typing import Any

DEFAULT_FONT = "Arial"


class TextError(ValueError):
    """A plain-English reason the text cannot be built."""

    code = "sketch.text.invalid"


@dataclass(frozen=True)
class Letters:
    """Outlines of a string laid out from the origin: x along the first
    baseline, y up, millimetres. ``lines`` holds, per line, its baseline y,
    its advance width and the (curve, first, last) pieces of its glyph edges
    as ``Geom2d`` curves at their place in the block."""

    lines: tuple[tuple[float, float, tuple[tuple[Any, float, float], ...]], ...]
    ascender: float
    descender: float  # negative: below the baseline
    line_spacing: float

    @property
    def width(self) -> float:
        return max((width for _y, width, _pieces in self.lines), default=0.0)

    @property
    def height(self) -> float:
        """From the first line's ascender to the last line's descender."""
        return self.ascender - self.descender + self.line_spacing * max(0, len(self.lines) - 1)

    def piece_count(self) -> int:
        return sum(len(pieces) for _y, _w, pieces in self.lines)


@functools.lru_cache(maxsize=1)
def available_fonts() -> tuple[str, ...]:
    """The family names of the installed fonts, sorted (26.6 ms the first time, spike A)."""
    from OCP.Font import Font_FontMgr

    fonts = Font_FontMgr.GetInstance_s().GetAvailableFonts()
    return tuple(sorted({f.FontName().ToCString() for f in fonts}, key=str.lower))


def _aspect(bold: bool, italic: bool):
    from OCP.Font import Font_FontAspect

    if bold and italic:
        return Font_FontAspect.Font_FontAspect_BoldItalic
    if bold:
        return Font_FontAspect.Font_FontAspect_Bold
    if italic:
        return Font_FontAspect.Font_FontAspect_Italic
    return Font_FontAspect.Font_FontAspect_Regular


@functools.lru_cache(maxsize=32)
def _font(name: str, bold: bool, italic: bool, height: float):
    from OCP.Font import Font_FontMgr, Font_StrictLevel
    from OCP.StdPrs import StdPrs_BRepFont
    from OCP.TCollection import TCollection_AsciiString

    level = Font_StrictLevel.Font_StrictLevel_Aliases
    found = Font_FontMgr.GetInstance_s().FindFont(TCollection_AsciiString(name), level, _aspect(bold, italic), False)
    if found is None:
        raise TextError(f"The font {name!r} is not installed on this PC; choose another font")
    font = StdPrs_BRepFont()
    if not font.FindAndInit(TCollection_AsciiString(name), _aspect(bold, italic), float(height), level):
        raise TextError(f"The font {name!r} could not be loaded; choose another font")
    return font


def _glyph_pieces(glyph, dx: float, dy: float) -> list[tuple[Any, float, float]]:
    """The glyph's edges as ``Geom2d`` curves moved by (dx, dy)."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GeomAPI import GeomAPI
    from OCP.gp import gp_Pln, gp_Vec2d
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    out = []
    explorer = TopExp_Explorer(glyph, TopAbs_EDGE)
    plane = gp_Pln()
    shift = gp_Vec2d(dx, dy)
    while explorer.More():
        edge = TopoDS.Edge_s(explorer.Current())
        adaptor = BRepAdaptor_Curve(edge)
        first, last = adaptor.FirstParameter(), adaptor.LastParameter()
        curve3d = BRep_Tool.Curve_s(edge, 0.0, 1.0)
        if curve3d is not None and last - first > 1e-12:
            curve2d = GeomAPI.To2d_s(curve3d, plane)
            curve2d.Translate(shift)
            out.append((curve2d, first, last))
        explorer.Next()
    return out


@functools.lru_cache(maxsize=64)
def letters(string: str, font: str = DEFAULT_FONT, height: float = 5.0, bold: bool = False, italic: bool = False, spacing: float = 0.0) -> Letters:
    """The outlines of ``string`` in ``font`` at ``height`` (the em height,
    millimetres), laid out from the origin; ``spacing`` is added after every
    character. Raises ``TextError`` for a missing font, a character the font
    has no letter for, or a height that is not positive."""
    from OCP.BRepCheck import BRepCheck_Analyzer

    if not (height > 0 and math.isfinite(height)):
        raise TextError("The text height must be more than zero")
    face = _font(font, bool(bold), bool(italic), float(height))
    ft = face.FTFont()
    missing = sorted({ch for ch in string if not ch.isspace() and not ft.HasSymbol(ch)})
    if missing:
        listed = ", ".join(repr(ch) for ch in missing)
        raise TextError(f"The font {font!r} has no letter for {listed}; choose another font or remove {'it' if len(missing) == 1 else 'them'}")
    lines = []
    for number, line in enumerate(string.split("\n")):
        baseline = -face.LineSpacing() * number
        pen = 0.0
        pieces: list[tuple[Any, float, float]] = []
        for i, ch in enumerate(line):
            if not ch.isspace():
                glyph = face.RenderGlyph(ch)
                if not glyph.IsNull():
                    if not BRepCheck_Analyzer(glyph).IsValid():
                        raise TextError(f"The letter {ch!r} in {font!r} gives an invalid outline; choose another font")
                    pieces.extend(_glyph_pieces(glyph, pen, baseline))
            nxt = line[i + 1] if i + 1 < len(line) else "\0"
            pen += face.AdvanceX(ch, nxt) + (float(spacing) if i + 1 < len(line) else 0.0)
        lines.append((baseline, pen, tuple(pieces)))
    return Letters(tuple(lines), face.Ascender(), face.Descender(), face.LineSpacing())


def layout_matrix(letters_: Letters, origin: tuple[float, float], angle: float, width: float, height: float, h_align: str = "left", v_align: str = "bottom", flip_h: bool = False, flip_v: bool = False) -> list[tuple[float, float, float, float, float, float]]:
    """Per line, the 2D affine map (a11, a12, a13, a21, a22, a23) taking the
    letters' block coordinates into a frame: the frame's lower-left corner
    at ``origin`` turned by ``angle`` (radians), ``width`` by ``height``
    along its own axes. Each line is aligned on its own (left, center,
    right); the block as a whole (bottom, middle, top); a flip mirrors the
    letters inside the frame."""
    ux, uy = math.cos(angle), math.sin(angle)
    vx, vy = -uy, ux
    block = letters_.height
    if v_align == "top":
        top = height
    elif v_align == "middle":
        top = (height + block) / 2
    else:
        top = block
    first_baseline = top - letters_.ascender
    out = []
    for baseline, line_width, _pieces in letters_.lines:
        if h_align == "right":
            x0 = width - line_width
        elif h_align == "center":
            x0 = (width - line_width) / 2
        else:
            x0 = 0.0
        y0 = first_baseline + baseline  # baseline is 0 for the first line, negative below
        # frame-local: (x, y) -> (x0 + x, y0 + y - baseline), then the flips inside the frame
        sx, tx = (-1.0, width - x0) if flip_h else (1.0, x0)
        sy, ty = (-1.0, height - (y0 - baseline)) if flip_v else (1.0, y0 - baseline)
        # sketch = origin + (sx * x + tx) * u + (sy * y + ty) * v
        out.append((
            sx * ux, sy * vx, origin[0] + tx * ux + ty * vx,
            sx * uy, sy * vy, origin[1] + tx * uy + ty * vy,
        ))
    return out


def placed_pieces(letters_: Letters, matrices) -> list[Any]:
    """The letters' pieces as trimmed ``Geom2d`` curves in sketch millimetres."""
    from OCP.Geom2d import Geom2d_TrimmedCurve
    from OCP.gp import gp_Trsf2d

    out = []
    for (_baseline, _width, pieces), m in zip(letters_.lines, matrices):
        trsf = gp_Trsf2d()
        trsf.SetValues(*m)
        for curve, first, last in pieces:
            moved = curve.Transformed(trsf)
            u0, u1 = curve.TransformedParameter(first, trsf), curve.TransformedParameter(last, trsf)
            out.append(Geom2d_TrimmedCurve(moved, min(u0, u1), max(u0, u1)))
    return out
