"""Text outlines through OCCT (``jjcad.kernel.text``, Phase 2 chunk 4 item 4).

Measured on Dwayne's PC before these checks were written (spike A in
``STATUS.md`` and this item's own run): "JJ CAD 42" in Arial at 10 mm is
121 pieces (lines and quadratic Beziers) laid out in 2.8 ms with each glyph
validated, 40 characters 14.4 ms, the font loaded once; "H" is 7.158 mm
tall at size 10 (the size is the em height); a character the font lacks
(a snowman in Arial) renders as the empty-box glyph and ``HasSymbol`` is
False for it, so it is refused by name; a font that is not installed is
refused before anything is built (spike A's access violation). The timing
limits take the spike's two tiers: 20 ms on a PC and 80 ms on the runner
for "JJ CAD 42", 60 ms and 240 ms for 40 characters.
"""

from __future__ import annotations

import math
import os
import time

import pytest

from jjcad.kernel import text

RUNNER = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("CI"))  # a headless test has no renderer: the tier is the shared runner
LIMIT_9_S = 0.080 if RUNNER else 0.020
LIMIT_40_S = 0.240 if RUNNER else 0.060


def bbox(pieces) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for curve in pieces:
        u0, u1 = curve.FirstParameter(), curve.LastParameter()
        for k in range(9):
            p = curve.Value(u0 + (u1 - u0) * k / 8)
            xs.append(p.X())
            ys.append(p.Y())
    return min(xs), min(ys), max(xs), max(ys)


def placed(string: str, origin=(0.0, 0.0), angle=0.0, width=100.0, height=20.0, **kw):
    letters = text.letters(string, "Arial", kw.pop("size", 10.0), spacing=kw.pop("spacing", 0.0))
    return letters, text.placed_pieces(letters, text.layout_matrix(letters, origin, angle, width, height, **kw))


def test_the_letters_are_valid_outlines_of_lines_and_beziers():
    from OCP.Geom2d import Geom2d_BezierCurve, Geom2d_Line, Geom2d_TrimmedCurve

    letters, pieces = placed("JJ CAD 42")
    assert len(pieces) == 121 == letters.piece_count()
    kinds = {type(p.BasisCurve()) for p in pieces}
    assert all(isinstance(p, Geom2d_TrimmedCurve) for p in pieces)
    assert kinds <= {Geom2d_Line, Geom2d_BezierCurve}, kinds
    assert letters.ascender == pytest.approx(9.0527, abs=1e-3) and letters.descender == pytest.approx(-2.1191, abs=1e-3)


def test_the_size_is_the_em_height():
    _letters, pieces = placed("H", v_align="bottom")
    x0, y0, x1, y1 = bbox(pieces)
    assert y1 - y0 == pytest.approx(7.158, abs=0.01)  # spike A: "H" at size 10 in Arial
    _letters, pieces = placed("H", size=20.0)
    x0, y0, x1, y1 = bbox(pieces)
    assert y1 - y0 == pytest.approx(14.316, abs=0.02)


def test_spacing_adds_after_every_character_but_the_last():
    plain = text.letters("JJJ", "Arial", 10.0)
    spaced = text.letters("JJJ", "Arial", 10.0, spacing=2.0)
    assert spaced.width == pytest.approx(plain.width + 4.0)


def test_alignment_places_the_block_in_the_frame():
    letters, left = placed("JJ", width=100.0, height=20.0, h_align="left", v_align="bottom")
    _l, right = placed("JJ", width=100.0, height=20.0, h_align="right", v_align="top")
    _l, centre = placed("JJ", width=100.0, height=20.0, h_align="center", v_align="middle")
    lx0, ly0, lx1, ly1 = bbox(left)
    rx0, ry0, rx1, ry1 = bbox(right)
    cx0, cy0, cx1, cy1 = bbox(centre)
    assert rx0 - lx0 == pytest.approx(100.0 - letters.width)  # right-aligned: moved by the spare width
    assert ry0 - ly0 == pytest.approx(20.0 - letters.height)  # top: moved by the spare height
    assert cx0 - lx0 == pytest.approx((100.0 - letters.width) / 2) and cy0 - ly0 == pytest.approx((20.0 - letters.height) / 2)
    assert ly0 >= -1e-9 and ry1 <= 20.0 + 1e-9  # inside the frame


def test_flips_mirror_inside_the_frame_and_the_angle_turns_it():
    _l, plain = placed("J", width=40.0, height=20.0)
    _l, flipped = placed("J", width=40.0, height=20.0, flip_h=True)
    px0, py0, px1, py1 = bbox(plain)
    fx0, fy0, fx1, fy1 = bbox(flipped)
    assert fx0 == pytest.approx(40.0 - px1) and fx1 == pytest.approx(40.0 - px0) and fy0 == pytest.approx(py0)
    _l, upside = placed("J", width=40.0, height=20.0, flip_v=True)
    ux0, uy0, ux1, uy1 = bbox(upside)
    assert uy0 == pytest.approx(20.0 - py1) and ux0 == pytest.approx(px0)
    _l, turned = placed("J", origin=(100.0, 50.0), angle=math.pi / 2, width=40.0, height=20.0)
    tx0, ty0, tx1, ty1 = bbox(turned)
    # a quarter turn about the frame corner: (x, y) -> (100 - y, 50 + x)
    assert tx0 == pytest.approx(100.0 - py1) and tx1 == pytest.approx(100.0 - py0)
    assert ty0 == pytest.approx(50.0 + px0) and ty1 == pytest.approx(50.0 + px1)


def test_refusals_are_plain_english():
    with pytest.raises(text.TextError, match="The font 'No Such Font 123' is not installed on this PC; choose another font"):
        text.letters("JJ", "No Such Font 123", 10.0)
    with pytest.raises(text.TextError, match="has no letter for '☃'"):
        text.letters("J☃", "Arial", 10.0)
    with pytest.raises(text.TextError, match="The text height must be more than zero"):
        text.letters("J", "Arial", 0.0)
    assert text.letters("  ", "Arial", 10.0).piece_count() == 0  # spaces need no glyph


def test_the_font_list_names_the_common_fonts():
    fonts = text.available_fonts()
    assert "Arial" in fonts and "Times New Roman" in fonts and len(fonts) > 3


@pytest.mark.timing
@pytest.mark.parametrize("string, limit", [("JJ CAD 42", LIMIT_9_S), ("Jack James LLC leather card holder 1234!", LIMIT_40_S)])
def test_building_the_letters_stays_within_the_spike_limits(string, limit):
    text.letters("warm", "Arial", 10.0)  # the font file loaded once
    times = []
    for _ in range(3):
        text.letters.cache_clear()
        start = time.perf_counter()
        letters = text.letters(string, "Arial", 10.0)
        text.placed_pieces(letters, text.layout_matrix(letters, (0.0, 0.0), 0.0, 200.0, 20.0))
        times.append(time.perf_counter() - start)
    best = min(times)
    line = f"{len(string)} characters: {best * 1000:.2f} ms, the best of 3 (the slowest {max(times) * 1000:.2f} ms; limit {limit * 1000:.0f} ms, {'runner' if RUNNER else 'PC'} tier)"
    print(line)
    assert best <= limit, line
