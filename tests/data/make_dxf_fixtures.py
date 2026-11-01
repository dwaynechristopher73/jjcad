"""Write the DXF test files (Phase 2 chunk 6 item X3): group codes written out by hand, as an AutoCAD-style file
holds them, never through ezdxf, so the reader is tested on files its own library did not write.

    .venv\\Scripts\\python.exe tests/data/make_dxf_fixtures.py

- ``r12_bracket.dxf``: AutoCAD R12 (AC1009), no units; an L bracket as an old-style closed POLYLINE with a bulge (6
  lines and an arc), two holes, an arc, a point and a text, on four layers.
- ``inch_plate.dxf``: R2000 (AC1015), ``$INSUNITS`` 1 (inches); a closed LWPOLYLINE rectangle (4 lines), a circle, an
  ellipse, a control-point spline, an MTEXT, a HATCH and a SOLID.
- ``no_units.dxf``: R2000, ``$INSUNITS`` 0; an open LWPOLYLINE with a half-turn bulge, an arc and an elliptical arc
  drawn with the extrusion (0, 0, -1), a fit-point spline, a line lifted to Z = 5 (flat), a sloping line and a 3DFACE
  (3D, skipped).
- ``block.dxf``: R12 with a BLOCKS section; a block HOLE (a circle on layer 0, two centre lines on CENTRE) inserted
  plain, scaled 2 by 1 and turned 90 degrees, and inside a block TAB (with a line) inserted turned 45 degrees at 1.5;
  one insert carries an attribute.
- ``malformed.dxf``: not DXF at all.
- ``damaged.dxf``: ``r12_bracket.dxf`` with its closing EOF lost; only ezdxf's recover mode reads it.
"""

from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent


def tags(*pairs) -> str:
    return "".join(f"{code:>3}\n{value}\n" for code, value in pairs)


def header(version: str, insunits: int | None) -> str:
    out = tags((0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, version))
    if insunits is not None:
        out += tags((9, "$INSUNITS"), (70, insunits))
    return out + tags((0, "ENDSEC"))


def layers(*names: str) -> str:
    out = tags((0, "SECTION"), (2, "TABLES"), (0, "TABLE"), (2, "LAYER"), (70, len(names)))
    for name in names:
        out += tags((0, "LAYER"), (2, name), (70, 0), (62, 7), (6, "CONTINUOUS"))
    return out + tags((0, "ENDTAB"), (0, "ENDSEC"))


def entities(body: str) -> str:
    return tags((0, "SECTION"), (2, "ENTITIES")) + body + tags((0, "ENDSEC"), (0, "EOF"))


def entity(kind, layer, subclass, *pairs, r2000=True, more=()) -> str:
    """An entity as its version writes it: R2000 and later put the subclass markers (group 100) before the layer and
    before the entity's own groups (``more`` is a second subclass's groups, an ARC's AcDbArc)."""
    if not r2000:
        return tags((0, kind), (8, layer), *pairs, *[p for _marker, *groups in more for p in groups])
    out = tags((0, kind), (100, "AcDbEntity"), (8, layer), (100, subclass), *pairs)
    for marker, *groups in more:
        out += tags((100, marker), *groups)
    return out


def line(layer, a, b, za=0.0, zb=0.0, r2000=False) -> str:
    return entity("LINE", layer, "AcDbLine", (10, a[0]), (20, a[1]), (30, za), (11, b[0]), (21, b[1]), (31, zb), r2000=r2000)


def circle(layer, c, r, r2000=False) -> str:
    return entity("CIRCLE", layer, "AcDbCircle", (10, c[0]), (20, c[1]), (30, 0.0), (40, r), r2000=r2000)


def arc(layer, c, r, a0, a1, extrusion=(0, 0, 1), r2000=False) -> str:
    return entity(
        "ARC",
        layer,
        "AcDbCircle",
        (10, c[0]),
        (20, c[1]),
        (30, 0.0),
        (40, r),
        (210, extrusion[0]),
        (220, extrusion[1]),
        (230, extrusion[2]),
        r2000=r2000,
        more=[("AcDbArc", (50, a0), (51, a1))],
    )


R12_BRACKET = (
    header("AC1009", None)
    + layers("0", "OUTLINE", "HOLES", "DETAIL", "NOTES")
    + entities(
        tags((0, "POLYLINE"), (8, "OUTLINE"), (66, 1), (10, 0.0), (20, 0.0), (30, 0.0), (70, 1))
        + "".join(
            tags((0, "VERTEX"), (8, "OUTLINE"), (10, x), (20, y), (30, 0.0), (42, bulge))
            for x, y, bulge in [(0, 0, 0), (60, 0, 0), (60, 10, 0), (15, 10, -0.41421356237309503), (10, 15, 0), (10, 40, 0), (0, 40, 0)]
        )
        + tags((0, "SEQEND"), (8, "OUTLINE"))
        + circle("HOLES", (40, 5), 2.5)
        + circle("HOLES", (5, 30), 2.5)
        + arc("DETAIL", (50, 25), 5, 0, 180)
        + tags((0, "POINT"), (8, "DETAIL"), (10, 5.0), (20, 5.0), (30, 0.0))
        + tags((0, "TEXT"), (8, "NOTES"), (10, 20.0), (20, 30.0), (30, 0.0), (40, 3.0), (1, "BRACKET"))
    )
)

INCH_PLATE = header("AC1015", 1) + entities(
    entity("LWPOLYLINE", "PLATE", "AcDbPolyline", (90, 4), (70, 1), (10, 0.0), (20, 0.0), (10, 2.0), (20, 0.0), (10, 2.0), (20, 1.0), (10, 0.0), (20, 1.0))
    + circle("HOLES", (1.5, 0.5), 0.25, r2000=True)
    + entity("ELLIPSE", "HOLES", "AcDbEllipse", (10, 0.5), (20, 0.5), (30, 0.0), (11, 0.2), (21, 0.0), (31, 0.0), (40, 0.5), (41, 0.0), (42, 6.283185307179586))
    + entity(
        "SPLINE",
        "PLATE",
        "AcDbSpline",
        (70, 8),
        (71, 3),
        (72, 8),
        (73, 4),
        (74, 0),
        *[(40, k) for k in (0, 0, 0, 0, 1, 1, 1, 1)],
        *[p for x, y in [(0.2, 1.2), (0.8, 1.6), (1.2, 0.8), (1.8, 1.2)] for p in ((10, x), (20, y), (30, 0.0))],
    )
    + entity("MTEXT", "NOTES", "AcDbMText", (10, 0.1), (20, 1.5), (30, 0.0), (40, 0.1), (1, "PLATE 2 X 1"))
    + entity(
        "HATCH",
        "PLATE",
        "AcDbHatch",
        (10, 0.0),
        (20, 0.0),
        (30, 0.0),
        (210, 0.0),
        (220, 0.0),
        (230, 1.0),
        (2, "SOLID"),
        (70, 1),
        (71, 0),
        (91, 1),
        (92, 1),
        (72, 1),
        (73, 1),
        (93, 4),
        (10, 0.0),
        (20, 0.0),
        (10, 0.1),
        (20, 0.0),
        (10, 0.1),
        (20, 0.1),
        (10, 0.0),
        (20, 0.1),
        (97, 0),
        (75, 0),
        (76, 1),
        (98, 0),
    )
    + entity(
        "SOLID",
        "PLATE",
        "AcDbTrace",
        (10, 0.0),
        (20, 0.0),
        (30, 0.0),
        (11, 0.1),
        (21, 0.0),
        (31, 0.0),
        (12, 0.0),
        (22, 0.1),
        (32, 0.0),
        (13, 0.1),
        (23, 0.1),
        (33, 0.0),
    )
)

NO_UNITS = header("AC1015", 0) + entities(
    entity("LWPOLYLINE", "PROFILE", "AcDbPolyline", (90, 3), (70, 0), (10, 0.0), (20, 0.0), (42, 1.0), (10, 20.0), (20, 0.0), (10, 20.0), (20, 10.0))
    + arc("PROFILE", (10, 30), 5, 0, 90, extrusion=(0, 0, -1), r2000=True)
    + entity(
        "ELLIPSE",
        "PROFILE",
        "AcDbEllipse",
        (10, 40.0),
        (20, 0.0),
        (30, 0.0),
        (11, 8.0),
        (21, 0.0),
        (31, 0.0),
        (210, 0.0),
        (220, 0.0),
        (230, -1.0),
        (40, 0.5),
        (41, 0.0),
        (42, 3.141592653589793),
    )
    + entity(
        "SPLINE",
        "CURVES",
        "AcDbSpline",
        (70, 8),
        (71, 3),
        (72, 0),
        (73, 0),
        (74, 4),
        *[p for x, y in [(0, 50), (10, 60), (20, 50), (30, 60)] for p in ((11, x), (21, y), (31, 0.0))],
    )
    + line("CURVES", (0, 70), (30, 70), 5.0, 5.0, r2000=True)
    + line("CURVES", (0, 80), (30, 80), 0.0, 10.0, r2000=True)
    + entity(
        "3DFACE",
        "CURVES",
        "AcDbFace",
        *[p for i, (x, y, z) in enumerate([(0, 0, 0), (1, 0, 0), (1, 1, 1), (0, 1, 1)]) for p in ((10 + i, x), (20 + i, y), (30 + i, z))],
    )
)

BLOCK = (
    header("AC1009", None)
    + layers("0", "PARTS", "CENTRE")
    + (
        tags((0, "SECTION"), (2, "BLOCKS"))
        + tags((0, "BLOCK"), (8, "0"), (2, "HOLE"), (70, 2), (10, 0.0), (20, 0.0), (30, 0.0), (3, "HOLE"))
        + circle("0", (0, 0), 3)
        + line("CENTRE", (-4, 0), (4, 0))
        + line("CENTRE", (0, -4), (0, 4))
        + tags((0, "ATTDEF"), (8, "0"), (10, 0.0), (20, 5.0), (30, 0.0), (40, 1.0), (1, ""), (3, "SIZE"), (2, "SIZE"), (70, 0))
        + tags((0, "ENDBLK"), (8, "0"))
        + tags((0, "BLOCK"), (8, "0"), (2, "TAB"), (70, 0), (10, 0.0), (20, 0.0), (30, 0.0), (3, "TAB"))
        + line("0", (-10, 0), (10, 0))
        + tags((0, "INSERT"), (8, "0"), (2, "HOLE"), (10, 0.0), (20, 5.0), (30, 0.0))
        + tags((0, "ENDBLK"), (8, "0"))
        + tags((0, "ENDSEC"))
    )
    + entities(
        tags((0, "INSERT"), (8, "PARTS"), (66, 1), (2, "HOLE"), (10, 10.0), (20, 10.0), (30, 0.0))
        + tags((0, "ATTRIB"), (8, "PARTS"), (10, 10.0), (20, 15.0), (30, 0.0), (40, 1.0), (1, "M6"), (2, "SIZE"), (70, 0))
        + tags((0, "SEQEND"), (8, "PARTS"))
        + tags((0, "INSERT"), (8, "PARTS"), (2, "HOLE"), (10, 30.0), (20, 10.0), (30, 0.0), (41, 2.0), (42, 1.0), (50, 90.0))
        + tags((0, "INSERT"), (8, "PARTS"), (2, "TAB"), (10, 0.0), (20, 50.0), (30, 0.0), (41, 1.5), (42, 1.5), (50, 45.0))
    )
)

MALFORMED = "This is not a DXF file.\nIt was saved by something else\nand renamed.\n"

# the bracket with its closing EOF lost (a copy cut short): ezdxf's strict reader refuses it, its recover mode reads it
DAMAGED = R12_BRACKET.removesuffix(tags((0, "EOF")))


def main() -> None:
    for name, text in {
        "r12_bracket.dxf": R12_BRACKET,
        "inch_plate.dxf": INCH_PLATE,
        "no_units.dxf": NO_UNITS,
        "block.dxf": BLOCK,
        "malformed.dxf": MALFORMED,
        "damaged.dxf": DAMAGED,
    }.items():
        (HERE / name).write_text(text, encoding="ascii", newline="\r\n")
        print("wrote", HERE / name)


if __name__ == "__main__":
    main()
