"""Chunk 4 spike A: text building time and validity through OCCT.

What the Text tool (chunk 4 item 12) and the text geometry of item 4 rest
on, measured before any limit is written:

  1  the system font list: ``Font_FontMgr`` initialisation and the names;
  2  build time (median of 5) for 1, 9 ("JJ CAD 42") and 40 characters in
     Arial, Times New Roman, Consolas and a font that is not installed,
     regular, bold and italic, at 2, 10 and 50 mm (``StdPrs_BRepFont`` +
     ``StdPrs_BRepTextBuilder``);
  3  ``BRepCheck_Analyzer`` on every result, with faces, wires and edges;
  4  what the outline curves are (line, B-spline, Bezier; degrees), which
     decides whether Explode Text needs an internal control-point B-spline
     entity;
  5  what "size" means: the cap height of "H" at size 10;
  6  a missing font: what Font_StrictLevel_Any gives (fallback) and what
     Font_StrictLevel_Strict gives;
  7  the region split of "JJ CAD 42" inside a rectangle, done here with
     OCCT (BRepAlgoAPI_Cut of the letters from the plate) since the sketch's
     own split handles lines and arcs only until item 4.

Run from the repo root inside .venv::

    python -u tools/spikes/sketch_text.py
"""

from __future__ import annotations

import os
import statistics
import sys
import time
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)

from OCP.BRepAdaptor import BRepAdaptor_Curve  # noqa: E402
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut  # noqa: E402
from OCP.BRepBndLib import BRepBndLib  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon  # noqa: E402
from OCP.BRepCheck import BRepCheck_Analyzer  # noqa: E402
from OCP.Bnd import Bnd_Box  # noqa: E402
from OCP.Font import Font_FontAspect, Font_FontMgr, Font_StrictLevel  # noqa: E402
from OCP.GeomAbs import GeomAbs_CurveType  # noqa: E402
from OCP.gp import gp_Ax3, gp_Pnt  # noqa: E402
from OCP.NCollection import NCollection_Utf8String  # noqa: E402
from OCP.StdPrs import StdPrs_BRepFont, StdPrs_BRepTextBuilder  # noqa: E402
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_WIRE  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TCollection import TCollection_AsciiString  # noqa: E402
from OCP.TopTools import TopTools_ListOfShape  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402

FONTS = ("Arial", "Times New Roman", "Consolas", "No Such Font 123")
ASPECTS = {"regular": Font_FontAspect.Font_FontAspect_Regular, "bold": Font_FontAspect.Font_FontAspect_Bold, "italic": Font_FontAspect.Font_FontAspect_Italic}
STRINGS = ("J", "JJ CAD 42", "Jack James LLC leather card holder 1234!")
SIZES = (2.0, 10.0, 50.0)
RUNS = 5


def count(shape, kind) -> int:
    n = 0
    ex = TopExp_Explorer(shape, kind)
    while ex.More():
        n += 1
        ex.Next()
    return n


def curve_kinds(shape) -> Counter:
    kinds: Counter = Counter()
    ex = TopExp_Explorer(shape, TopAbs_EDGE)
    while ex.More():
        curve = BRepAdaptor_Curve(TopoDS.Edge_s(ex.Current()))
        kind = curve.GetType()
        name = str(kind).split(".")[-1].replace("GeomAbs_", "")
        if kind == GeomAbs_CurveType.GeomAbs_BSplineCurve:
            name += f" deg {curve.BSpline().Degree()}"
        elif kind == GeomAbs_CurveType.GeomAbs_BezierCurve:
            name += f" deg {curve.Bezier().Degree()}"
        kinds[name] += 1
        ex.Next()
    return kinds


def bbox(shape) -> tuple[float, float, float, float]:
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    x0, y0, _z0, x1, y1, _z1 = box.Get()
    return x0, y0, x1, y1


def build(font_name: str, aspect, size: float, text: str, strict=Font_StrictLevel.Font_StrictLevel_Any):
    font = StdPrs_BRepFont(NCollection_Utf8String(font_name), aspect, size, strict)
    builder = StdPrs_BRepTextBuilder()
    return font, builder.Perform(font, NCollection_Utf8String(text), gp_Ax3())


def main() -> None:
    print("1. Font list")
    t0 = time.perf_counter()
    mgr = Font_FontMgr.GetInstance_s()
    fonts = mgr.GetAvailableFonts()
    t1 = time.perf_counter()
    names = sorted({f.FontName().ToCString() for f in fonts})
    print(f"   GetInstance + GetAvailableFonts: {1000 * (t1 - t0):.1f} ms, {fonts.Size()} faces, {len(names)} family names")
    t0 = time.perf_counter()
    mgr.GetAvailableFonts()
    print(f"   second call: {1000 * (time.perf_counter() - t0):.2f} ms")
    for want in FONTS:
        print(f"   {want!r} installed: {want in names}")
    for font_name in ("Arial", "Times New Roman", "Consolas"):
        t0 = time.perf_counter()
        build(font_name, ASPECTS["regular"], 10.0, "JJ CAD 42")
        cold = time.perf_counter() - t0
        t0 = time.perf_counter()
        build(font_name, ASPECTS["regular"], 10.0, "JJ CAD 42")
        print(f"   first build in {font_name} (font file loaded): {1000 * cold:.2f} ms; the next: {1000 * (time.perf_counter() - t0):.2f} ms")

    print("\n2-4. Build time, validity, topology, curve kinds (median of 5)")
    print(f"   {'font':18} {'aspect':8} {'size':>5} {'chars':>5} {'ms':>8} {'valid':>5} {'faces':>5} {'wires':>5} {'edges':>5}  curves")
    all_kinds: Counter = Counter()
    invalid = []
    for font_name in FONTS:
        for aspect_name, aspect in ASPECTS.items():
            for size in SIZES:
                for text in STRINGS:
                    times = []
                    shape = None
                    for _ in range(RUNS):
                        t0 = time.perf_counter()
                        _font, shape = build(font_name, aspect, size, text)
                        times.append(time.perf_counter() - t0)
                    valid = (not shape.IsNull()) and BRepCheck_Analyzer(shape).IsValid()
                    kinds = curve_kinds(shape) if not shape.IsNull() else Counter()
                    all_kinds.update(kinds)
                    if not valid:
                        invalid.append((font_name, aspect_name, size, text))
                    if size == 10.0 or text == "JJ CAD 42":
                        print(f"   {font_name:18} {aspect_name:8} {size:5.0f} {len(text):5d} {1000 * statistics.median(times):8.2f} {str(valid):>5} {count(shape, TopAbs_FACE):5d} {count(shape, TopAbs_WIRE):5d} {count(shape, TopAbs_EDGE):5d}  {dict(kinds)}")
    print(f"   curve kinds over every build: {dict(all_kinds)}")
    print(f"   invalid results: {len(invalid)} {invalid[:6]}")

    print("\n5. What 'size' means")
    for font_name in ("Arial", "Times New Roman", "Consolas"):
        font, shape = build(font_name, ASPECTS["regular"], 10.0, "H")
        x0, y0, x1, y1 = bbox(shape)
        print(f"   {font_name}: 'H' at size 10 spans y {y0:.3f} to {y1:.3f} (cap height {y1 - y0:.3f} mm); ascender {font.Ascender():.3f}, descender {font.Descender():.3f}, line spacing {font.LineSpacing():.3f}")
        font, shape = build(font_name, ASPECTS["regular"], 10.0, "JJ CAD 42")
        x0, y0, x1, y1 = bbox(shape)
        print(f"      'JJ CAD 42' bbox x {x0:.2f}..{x1:.2f}, y {y0:.2f}..{y1:.2f}")

    print("\n6. A font that is not installed")
    # The first run of this spike built text at StrictLevel_Strict with the
    # missing font: OCCT printed "unable to find any font!" and the process
    # died with an access violation (0xC0000005) inside Perform. So the
    # font is looked up first and text is built only when it was found.
    for level_name, level in (("Any", Font_StrictLevel.Font_StrictLevel_Any), ("Aliases", Font_StrictLevel.Font_StrictLevel_Aliases), ("Strict", Font_StrictLevel.Font_StrictLevel_Strict)):
        found = mgr.FindFont(TCollection_AsciiString("No Such Font 123"), level, ASPECTS["regular"], False)
        name = found.FontName().ToCString() if found is not None else None
        font = StdPrs_BRepFont()
        ok = font.FindAndInit(TCollection_AsciiString("No Such Font 123"), ASPECTS["regular"], 10.0, level)
        line = f"   StrictLevel {level_name}: FindFont gives {name!r}, FindAndInit {ok}"
        if ok:
            shape = StdPrs_BRepTextBuilder().Perform(font, NCollection_Utf8String("JJ"), gp_Ax3())
            line += f", built {count(shape, TopAbs_EDGE)} edges"
        print(line)

    print("\n7. 'JJ CAD 42' (Arial, 10) cut out of a 120 x 30 rectangle with OCCT")
    _font, letters = build("Arial", ASPECTS["regular"], 10.0, "JJ CAD 42")
    poly = BRepBuilderAPI_MakePolygon(gp_Pnt(-5, -10, 0), gp_Pnt(115, -10, 0), gp_Pnt(115, 20, 0), gp_Pnt(-5, 20, 0), True)
    plate = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
    times = []
    result = None
    for _ in range(RUNS):
        t0 = time.perf_counter()
        cut = BRepAlgoAPI_Cut()
        args = TopTools_ListOfShape()
        args.Append(plate)
        tools = TopTools_ListOfShape()
        tools.Append(letters)
        cut.SetArguments(args)
        cut.SetTools(tools)
        cut.Build()
        result = cut.Shape()
        times.append(time.perf_counter() - t0)
    print(f"   cut {1000 * statistics.median(times):.1f} ms; valid {BRepCheck_Analyzer(result).IsValid()}; plate faces {count(result, TopAbs_FACE)}, wires {count(result, TopAbs_WIRE)} (outer plus one per letter outline hole), letters: faces {count(letters, TopAbs_FACE)}, wires {count(letters, TopAbs_WIRE)}, edges {count(letters, TopAbs_EDGE)}")


if __name__ == "__main__":
    main()
