"""A page of text drawn glyph by glyph as an SVG (Phase 2.5 item E28): the large drawing of the tests and the hands-on check.

``python tests/data/make_glyph_text.py <file.svg> [characters]`` writes one of 10,000 characters (279,649 curves, 0.7 MB) or
of the number given. ``glyph_text`` is what the tests call."""

from __future__ import annotations

import math
import sys
from pathlib import Path


def ring(cx: float, cy: float, rx: float, ry: float, sides: int, turn: int) -> str:
    """A closed outline of ``sides`` pieces round an ellipse, two cubics then a line, as a glyph's outline runs."""
    at = [(cx + rx * math.cos(turn * math.tau * k / sides), cy + ry * math.sin(turn * math.tau * k / sides)) for k in range(sides)]
    d = [f"M {at[0][0]:.6f} {at[0][1]:.6f}"]
    for k in range(1, sides + 1):
        (x0, y0), (x1, y1) = at[k - 1], at[k % sides]
        if k % 3:
            bx, by = cx + ((x0 + x1) / 2 - cx) * 1.04, cy + ((y0 + y1) / 2 - cy) * 1.04
            d.append(f"C {(x0 + bx) / 2:.6f} {(y0 + by) / 2:.6f} {(x1 + bx) / 2:.6f} {(y1 + by) / 2:.6f} {x1:.6f} {y1:.6f}")
        else:
            d.append(f"L {x1:.6f} {y1:.6f}")
    return " ".join(d) + " Z"


def glyph_text(characters: int) -> tuple[str, int]:
    """A text as Cairo's SVG surface writes one, which pdf2svg and the PDF converters built on it give for a page of
    a PDF: each of 80 glyphs a ``symbol`` holding one path, an outer and an inner outline of 12 to 44 pieces together
    (28 on average), and each character a ``use`` of its glyph at its place. Returns the file's text and the pieces
    the characters draw."""
    sizes = [12 + (n * 7) % 33 for n in range(80)]
    glyphs = "".join(
        f'<symbol overflow="visible" id="glyph0-{n}"><path style="stroke:none;" d="{ring(2.5, -3.5, 2.0, 3.3, max(6, size * 2 // 3), 1)} '
        f'{ring(2.5, -3.5, 1.2, 2.2, size - max(6, size * 2 // 3), -1)}"/></symbol>'
        for n, size in enumerate(sizes)
    )
    which = [(i * 37 + i // 7) % 80 for i in range(characters)]
    uses = "".join(f'<use xlink:href="#glyph0-{n}" x="{56.8 + (i % 90) * 5.3:.6f}" y="{70 + (i // 90) * 12.0:.6f}"/>' for i, n in enumerate(which))
    head = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="210mm" height="1400mm" viewBox="0 0 595 3968">'
    return f'{head}<defs><g>{glyphs}</g></defs><g id="surface1"><g style="fill:rgb(0%,0%,0%);fill-opacity:1;">{uses}</g></g></svg>', sum(
        sizes[n] for n in which
    )


if __name__ == "__main__":
    out = Path(sys.argv[1])
    text, pieces = glyph_text(int(sys.argv[2]) if len(sys.argv) > 2 else 10_000)
    out.write_text(text, encoding="utf-8")
    print(f"{out}: {pieces} curves")
