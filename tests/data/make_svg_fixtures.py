"""Write the SVG files chunk 6 item X6's tests read (Phase 2 chunk 6; the SPEC's X6), hand-written as Inkscape and
other programs write them, like ``make_dxf_fixtures.py``. Run from the repository root:
``.venv\\Scripts\\python.exe tests/data/make_svg_fixtures.py``.

- ``inkscape_mm.svg``: Inkscape 1.x's frame (``width="100mm"``, a viewBox in millimetres, its namedview, metadata
  and defs), a layer "Outline" holding a closed path in relative commands (h, v, z) and a group with a
  ``matrix(...)`` transform; a layer "Details" holding a cubic path with C and S, a quadratic with Q and T, an arc
  path, a circle, an ellipse, a line, a polyline, a polygon and a text (skipped).
- ``pixels.svg``: no units (pixels at 96 to the inch) and no viewBox: a 96 x 48 px rectangle (25.4 x 12.7 mm), one
  with rounded corners, a circle of radius 24 px (6.35 mm), an image (skipped) and a path whose data breaks off.
- ``nested.svg``: ``width="2in" height="1in" viewBox="0 0 200 100"`` (0.254 mm a user unit); a symbol with its own
  viewBox used twice, one ``use`` turned 90 degrees about a point, one ``use`` of a group that itself holds a
  ``use``; a circle under ``scale(2, 1)`` (an ellipse), an arc under ``skewX(30)`` (an elliptical arc), a nested
  ``svg`` with its own viewBox, and a foreignObject (skipped).
- ``malformed.svg``: an SVG cut off in the middle of a tag.
"""

from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent

INKSCAPE_MM = """<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<!-- Created with Inkscape (http://www.inkscape.org/) -->
<svg
   width="100mm"
   height="60mm"
   viewBox="0 0 100 60"
   version="1.1"
   id="svg1"
   inkscape:version="1.3.2 (091e20e, 2023-11-25)"
   sodipodi:docname="inkscape_mm.svg"
   xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"
   xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"
   xmlns="http://www.w3.org/2000/svg"
   xmlns:svg="http://www.w3.org/2000/svg">
  <sodipodi:namedview id="namedview1" pagecolor="#ffffff" bordercolor="#000000" inkscape:document-units="mm" />
  <defs id="defs1" />
  <metadata id="metadata1" />
  <g inkscape:label="Outline" inkscape:groupmode="layer" id="layer1">
    <path style="fill:none;stroke:#000000;stroke-width:0.264583" d="m 10,10 h 80 v 40 h -80 z" id="path1" />
    <g transform="matrix(0.5,0,0,0.5,50,30)" id="g1">
      <path style="fill:none;stroke:#000000" d="M -10,-10 L 10,-10 L 10,10 Z" id="path2" />
    </g>
  </g>
  <g inkscape:label="Details" inkscape:groupmode="layer" id="layer2">
    <path d="M 15,40 C 20,30 25,30 30,40 S 40,50 45,40" id="cubic" />
    <path d="m 15,20 q 5,-8 10,0 t 10,0" id="quad" />
    <path d="M 60,20 A 10,10 0 0 1 80,20" id="arc" />
    <circle cx="25" cy="30" r="3" id="circle1" />
    <ellipse cx="70" cy="40" rx="6" ry="3" id="ellipse1" />
    <line x1="50" y1="12" x2="50" y2="18" id="line1" />
    <polyline points="55,45 60,48 65,45" id="polyline1" />
    <polygon points="75,12 80,12 77.5,16" id="polygon1" />
    <text x="12" y="57" style="font-size:4px" id="text1"><tspan id="tspan1" x="12" y="57">JJ CAD</tspan></text>
  </g>
</svg>
"""

PIXELS = """<svg xmlns="http://www.w3.org/2000/svg" width="96" height="48">
  <rect x="0" y="0" width="96" height="48" />
  <rect x="8" y="8" width="40" height="32" rx="8" />
  <circle cx="72" cy="24" r="24" />
  <image x="0" y="0" width="10" height="10" href="photo.png" />
  <path d="M 60 4 L 70 4 L 70 x 80" />
</svg>
"""

NESTED = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2in" height="1in" viewBox="0 0 200 100">
  <defs>
    <symbol id="hole" viewBox="-1 -1 2 2">
      <circle cx="0" cy="0" r="1" />
    </symbol>
    <g id="tab"><line x1="0" y1="0" x2="10" y2="0" /></g>
    <g id="pair"><use xlink:href="#tab" /><use href="#tab" y="5" /></g>
  </defs>
  <use href="#hole" x="10" y="10" width="20" height="20" />
  <use xlink:href="#hole" x="40" y="10" width="20" height="20" transform="rotate(90 40 20)" />
  <use href="#pair" x="100" y="80" />
  <g transform="translate(150,30) scale(2,1)"><circle cx="0" cy="0" r="10" /></g>
  <g transform="translate(20,70) skewX(30)"><path d="M 0,0 A 10,10 0 0 1 20,0" /></g>
  <svg x="120" y="50" width="40" height="40" viewBox="0 0 10 10"><rect x="0" y="0" width="10" height="10" /></svg>
  <foreignObject x="0" y="0" width="10" height="10"><p xmlns="http://www.w3.org/1999/xhtml">note</p></foreignObject>
</svg>
"""

MALFORMED = """<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm" viewBox="0 0 10 10">
  <path d="M 0 0 L 10 10" /
"""


def main() -> None:
    for name, text in {"inkscape_mm.svg": INKSCAPE_MM, "pixels.svg": PIXELS, "nested.svg": NESTED, "malformed.svg": MALFORMED}.items():
        (HERE / name).write_text(text, encoding="utf-8", newline="\n")
        print("wrote", HERE / name)


if __name__ == "__main__":
    main()
